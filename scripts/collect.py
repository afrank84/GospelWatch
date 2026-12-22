import json
import os
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin

import feedparser
import requests
import yaml
from bs4 import BeautifulSoup

from images import fetch_image, rss_image
from parse import parse_article
from relevance import article_link, relevant
from sources.china_aid import collect_china_aid


BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCES_FILE: str = os.path.join(BASE_DIR, "config", "sources.yml")
INCIDENTS_FILE: str = os.path.join(
	BASE_DIR,
	"web",
	"data",
	"incidents.json"
)

HISTORY_DIR: str = os.path.join(
	BASE_DIR,
	"web",
	"data",
	"history"
)


def load_yaml(path: str) -> dict[str, Any]:
	with open(path, "r", encoding="utf-8") as file:
		return yaml.safe_load(file)


def load_existing_incidents() -> list[dict[str, Any]]:
	if not os.path.exists(INCIDENTS_FILE):
		return []

	with open(INCIDENTS_FILE, "r", encoding="utf-8") as file:
		try:
			data: Any = json.load(file)

			if isinstance(data, list):
				return data

			return []

		except json.JSONDecodeError:
			return []


def save_incidents(incidents: list[dict[str, Any]]) -> None:
	with open(INCIDENTS_FILE, "w", encoding="utf-8") as file:
		json.dump(incidents, file, indent=2, ensure_ascii=False)


def save_history_snapshot(incidents: list[dict[str, Any]]) -> None:
	timestamp: str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

	history_file: str = os.path.join(HISTORY_DIR, f"{timestamp}.json")

	with open(history_file, "w", encoding="utf-8") as file:
		json.dump(incidents, file, indent=2, ensure_ascii=False)


def incident_exists(
	existing_incidents: list[dict[str, Any]],
	url: str
) -> bool:
	for incident in existing_incidents:
		if incident.get("url") == url:
			return True

	return False


def normalize_entry(
	source_name: str,
	entry: Any
) -> dict[str, Any]:
	title: str = getattr(entry, "title", "").strip()
	summary: str = getattr(entry, "summary", "").strip()
	link: str = getattr(entry, "link", "").strip()

	published: str = ""

	if hasattr(entry, "published"):
		published = str(entry.published)

	combined_text: str = f"{title}\n{summary}"

	parsed_data: dict[str, Any] = parse_article(combined_text)

	country: str = str(parsed_data["country"])

	if source_name == "ChinaAid":
		country = "China"

	incident: dict[str, Any] = {
		"title": title,
		"summary": summary,
		"source": source_name,
		"url": link,
		"published": published,
		"country": country,
		"severity": parsed_data["severity"],
		"tags": parsed_data["tags"],
		"matched_keywords": parsed_data["matched_keywords"],
		"collected_at": datetime.now(
			timezone.utc
		).isoformat()
	}

	return incident


def process_feed(
	source: dict[str, Any],
	incidents: list[dict[str, Any]]
) -> None:
	source_name: str = str(source.get("name", "Unknown"))
	source_url: str = str(source.get("url", ""))
	enabled: bool = bool(source.get("enabled", True))

	if not enabled:
		print(f"[SKIP RSS] {source_name} disabled")
		return

	print(f"[FETCH RSS] {source_name}")
	print(f"[URL] {source_url}")

	feed: Any = feedparser.parse(source_url)

	if hasattr(feed, "bozo") and feed.bozo:
		print(f"[ERROR RSS] Failed parsing feed: {source_name}")
		return

	entry_count: int = len(feed.entries)

	print(f"[RSS ENTRIES] {entry_count}")

	added_count: int = 0

	for entry in feed.entries:
		link: str = getattr(entry, "link", "").strip()

		if link == "":
			print("[SKIP RSS] Missing link")
			continue

		title: str = getattr(entry, "title", "").strip()

		print(f"[RSS ITEM] {title}")

		if incident_exists(incidents, link):
			print("[SKIP RSS] Already exists")
			continue

		incident: dict[str, Any] = normalize_entry(
			source_name,
			entry
		)

		if not article_link(link, title) or not relevant(title, incident["summary"]):
			print("[SKIP RSS] Non-incident article")
			continue

		incident["image_url"] = rss_image(entry) or fetch_image(link)
		incidents.append(incident)

		added_count += 1

		print(f"[ADD RSS] {title}")

	print(
		f"[DONE RSS] {source_name}: "
		f"{added_count} new incidents"
	)


def sort_incidents(
	incidents: list[dict[str, Any]]
) -> list[dict[str, Any]]:
	return sorted(
		incidents,
		key=lambda item: int(item.get("severity", 0)),
		reverse=True
	)

def process_html_source(
	source: dict[str, Any],
	incidents: list[dict[str, Any]]
) -> None:
	source_name: str = str(source.get("name", "Unknown"))
	source_url: str = str(source.get("url", ""))
	enabled: bool = bool(source.get("enabled", True))

	if not enabled:
		print(f"[SKIP] {source_name} disabled")
		return

	print(f"[FETCH HTML] {source_name}")
	print(f"[URL] {source_url}")

	try:
		response = requests.get(
			source_url,
			timeout=20,
			headers={
				"User-Agent": (
					"Mozilla/5.0 GospelWatch"
				)
			}
		)

		response.raise_for_status()

	except requests.RequestException as error:
		print(f"[ERROR] HTML request failed: {error}")
		return

	soup = BeautifulSoup(
		response.text,
		"html.parser"
	)

	article_links: list[Any] = []

	for selector in [
		"article a",
		"h1 a",
		"h2 a",
		"h3 a",
		".post a",
		".entry-title a",
		".elementor-post__title a"
	]:
		found_links: list[Any] = soup.select(selector)

		if len(found_links) > 0:
			article_links.extend(found_links)

	if len(article_links) == 0:
		print(
			f"[WARN] No article links found for "
			f"{source_name}"
		)
		return

	added_count: int = 0

	for link in article_links:
		href: str | None = link.get("href")

		if href is None:
			continue

		title: str = link.get_text(
			strip=True
		)

		if len(title) < 20:
			continue

		full_url: str = urljoin(
			source_url,
			href
		)

		if incident_exists(
			incidents,
			full_url
		):
			continue

		if not article_link(full_url, title) or not relevant(title):
			continue

		combined_text: str = title

		parsed_data: dict[str, Any] = parse_article(
			combined_text
		)

		incident: dict[str, Any] = {
			"title": title,
			"summary": "",
			"source": source_name,
			"url": full_url,
			"published": "",
			"country": parsed_data["country"],
			"severity": parsed_data["severity"],
			"tags": parsed_data["tags"],
			"matched_keywords": (
				parsed_data["matched_keywords"]
			),
			"collected_at": datetime.now(
				timezone.utc
			).isoformat()
		}

		incident["image_url"] = fetch_image(full_url)
		incidents.append(incident)

		added_count += 1

		print(f"[ADD HTML] {title}")

	print(
		f"[DONE HTML] {source_name}: "
		f"{added_count} incidents"
	)

def main() -> None:
	os.makedirs(HISTORY_DIR, exist_ok=True)

	os.makedirs(
		os.path.dirname(INCIDENTS_FILE),
		exist_ok=True
	)

	sources_config: dict[str, Any] = load_yaml(
		SOURCES_FILE
	)

	sources: list[dict[str, Any]] = (
		sources_config.get(
			"sources",
			[]
		)
	)

	incidents: list[dict[str, Any]] = (
		load_existing_incidents()
	)

	print(
		f"[INFO] Existing incidents: "
		f"{len(incidents)}"
	)

	for incident in incidents:
		source_name: str = str(
			incident.get("source", "")
		)

		if source_name == "ChinaAid":
			incident["country"] = "China"

	for source in sources:
		source_name: str = str(
			source.get("name", "")
		).lower()

		source_type: str = str(
			source.get("type", "rss")
		).lower()

		if source_type == "rss":
			process_feed(
				source,
				incidents
			)

			continue

		if source_name == "chinaaid":
			new_incidents: list[
				dict[str, Any]
			] = collect_china_aid()

			for incident in new_incidents:
				incident["country"] = "China"

				if not incident_exists(
					incidents,
					incident["url"]
				):
					incidents.append(
						incident
					)

			continue

		if source_type == "html":
			process_html_source(
				source,
				incidents
			)

			continue

		print(
			f"[SKIP] Unknown source type: "
			f"{source_type}"
		)

	# Historical records may lack the article body. Only apply known exclusions.
	incidents = sort_incidents([
		item for item in incidents if article_link(item["url"], item["title"])
	])

	save_incidents(
		incidents
	)

	save_history_snapshot(
		incidents
	)

	print(
		f"[DONE] Total incidents: "
		f"{len(incidents)}"
	)

if __name__ == "__main__":
	main()