import requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin

from images import article_image
from parse import parse_article
from relevance import article_link, relevant


BASE_URL: str = "https://chinaaid.org/latest-news/"


def collect_china_aid() -> list[dict[str, Any]]:
	incidents: list[dict[str, Any]] = []

	print("[FETCH HTML] ChinaAid")
	print(f"[URL] {BASE_URL}")

	try:
		response = requests.get(
			BASE_URL,
			timeout=20,
			headers={
				"User-Agent": (
					"Mozilla/5.0 GospelWatch"
				)
			}
		)

		response.raise_for_status()

	except requests.RequestException as error:
		print(
			f"[ERROR] ChinaAid request failed: "
			f"{error}"
		)

		return incidents

	soup = BeautifulSoup(
		response.text,
		"html.parser"
	)

	article_links: list[Any] = soup.select(
		"h2.entry-title a"
	)

	if len(article_links) == 0:
		article_links = soup.select(
			"article a"
		)

	print(
		f"[INFO] ChinaAid article links: "
		f"{len(article_links)}"
	)

	seen_urls: set[str] = set()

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
			BASE_URL,
			href
		)

		if full_url in seen_urls:
			continue

		seen_urls.add(full_url)

		if not article_link(full_url, title):
			continue

		article_text: str = ""
		image_url = None

		print(f"[FETCH ARTICLE] {full_url}")

		try:
			article_response = requests.get(
				full_url,
				timeout=20,
				headers={
					"User-Agent": (
						"Mozilla/5.0 GospelWatch"
					)
				}
			)

			article_response.raise_for_status()

			article_soup = BeautifulSoup(
				article_response.text,
				"html.parser"
			)

			image_url = article_image(full_url, article_soup)
			paragraphs = article_soup.select(
				".entry-content p, .elementor-widget-theme-post-content p"
			) or article_soup.select("article p")

			article_text = " ".join(
				p.get_text(
					" ", strip=True
				)
				for p in paragraphs
			)

			print(
				f"[INFO] Article text length: "
				f"{len(article_text)}"
			)

		except requests.RequestException as error:
			print(
				f"[ERROR] Article request failed: "
				f"{error}"
			)

		if not relevant(title, article_text):
			continue

		combined_text: str = (
			title + "\n" + article_text
		)

		parsed_data: dict[str, Any] = (
			parse_article(
				combined_text
			)
		)

		incident: dict[str, Any] = {
			"title": title,
			"summary": "",
			"source": "ChinaAid",
			"url": full_url,
			"image_url": image_url,
			"published": "",
			"country": "China",
			"severity": parsed_data["severity"],
			"tags": parsed_data["tags"],
			"matched_keywords": (
				parsed_data["matched_keywords"]
			),
			"collected_at": datetime.now(
				timezone.utc
			).isoformat()
		}

		incidents.append(incident)

		print(f"[ADD] {title}")

	print(
		f"[DONE] ChinaAid incidents: "
		f"{len(incidents)}"
	)

	return incidents