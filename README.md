# GospelWatch

GospelWatch is a lightweight, Git-native persecution monitoring system focused on tracking hostility toward Christians, churches, missionaries, evangelism, and religious freedom around the world.

The project uses scheduled GitHub Actions, YAML-driven rules, deterministic parsing, and static dashboards to collect and organize publicly available persecution news and incident reports.

No AI.
No opaque scoring.
No black-box processing.

Everything is transparent, auditable, versioned, and reproducible.

---

# Goals

- Track persecution-related incidents globally
- Aggregate reports from multiple watchdog organizations
- Normalize incident data into a common format
- Generate searchable historical datasets
- Provide map-based visibility into hostile regions
- Maintain a fully transparent rule-based pipeline
- Keep infrastructure lightweight and self-hostable

---

# Features

- Scheduled GitHub Actions collection pipeline
- YAML-driven configuration
- RSS and HTML scraping support
- Deterministic keyword classification
- Severity scoring
- Country and region tagging
- Static JSON exports
- SQLite incident database
- Interactive map support
- GitHub Pages dashboard support
- Git-based historical tracking

---

# Architecture

```text
Sources
  ↓
Collectors
  ↓
Keyword Matching
  ↓
Normalization
  ↓
SQLite / JSON
  ↓
Dashboard / Map / Alerts
```

---

# Repository Structure

```text
persecution-monitor/
├── .github/workflows/
│   └── collect.yml
├── config/
│   ├── sources.yml
│   ├── keywords.yml
│   └── alerts.yml
├── scripts/
│   ├── collect.py
│   ├── parse.py
│   └── generate_map.py
├── data/
│   ├── incidents.json
│   └── incidents.db
├── web/
│   ├── index.html
│   ├── app.js
│   └── map.js
└── requirements.txt
```

---

# Example Incident Record

```json
{
  "title": "Church burned in northern Nigeria",
  "country": "Nigeria",
  "severity": 15,
  "tags": [
    "church_attack"
  ],
  "source": "ICC",
  "published": "2026-05-06"
}
```

---

# Configuration Philosophy

GospelWatch is configuration-driven.

Most system behavior is controlled through YAML files instead of hardcoded logic.

This allows:
- transparent rule changes
- Git diff visibility
- contributor-friendly updates
- deterministic processing
- simplified auditing

Example:

```yaml
rules:
  - tag: killing
    severity: 10
    keywords:
      - killed
      - murdered
      - executed
```

---

# Data Sources

Potential sources include:
- Open Doors
- International Christian Concern
- Voice of the Martyrs
- Vatican News
- Local and regional news organizations
- Religious freedom watchdogs

Source quality and reliability may vary.

---

# Design Principles

- Static-first
- Git-native
- Minimal infrastructure
- Deterministic processing
- Human-readable data
- Long-term archival friendly
- Self-hostable
- Transparent scoring

---

# Running Locally

Install dependencies:

```bash
pip install -r requirements.txt
```

Run collector:

```bash
python scripts/collect.py
```

Generate map data:

```bash
python scripts/generate_map.py
```

---

# GitHub Actions

GitHub Actions collects reports every Monday at 00:00 UTC. Manual runs remain available.

Collection schedule:

```yaml
schedule:
  - cron: "0 0 * * 1"
```

---

# Future Ideas

- GeoJSON country heatmaps
- Incident timelines
- RSS export feeds
- Country severity trends
- Webhook notifications
- Historical analytics
- Incident verification scoring
- Regional watchlists
- Multi-source confirmation tracking

---

# Disclaimer

GospelWatch aggregates publicly available reporting from third-party sources.

Reports may contain inaccuracies, incomplete information, or differing interpretations depending on source origin and geopolitical context.

Users should verify critical information through multiple sources whenever possible.

---

# License

MIT

## Incident review

New reports need evidence of both a faith connection and hostility or a case
update in the headline and first 600 characters of the available lead. At least
one signal must appear in the headline. Generic HTML listings use headlines
alone. See scripts/relevance.py for the rules. Severity is a separate measure.

The collector skips navigation, social sharing and promotional links.
Add reviewed exclusions to config/exclusions.yml by reason, using the hostname
and path without a trailing slash or query string. Existing records often lack
article text, so only link and headline exclusions apply retroactively.
Dated snapshots preserve what was recorded at the time.

Run tests with `python -m unittest discover -s scripts -p 'test_*.py'`.

### Additional weekly RSS sources

- [Morning Star News](https://morningstarnews.org/feed/) covers attacks and legal cases affecting Christians.
- [Forum 18](https://www.forum18.org/syndication/forum18.xml) covers religious freedom in Europe and Central Asia.

Both use the existing relevance filter. Country detection takes the first recognized
whole country name in the headline, then checks the summary. Unrecognized places
still appear as Unknown. Duplicate URLs are skipped across runs.

### Feed thumbnails

The collector stores an optional HTTPS image_url on each new report. It checks
RSS media and enclosures first, then publisher Open Graph and featured images.
For ICC, an exact article URL match in the publisher's image sitemap is also
available. Only images from the corresponding publisher are accepted. No image
files are committed. Publishers may reuse illustrative images across stories.

Cards load images lazily and link to the original report. Missing, blocked or
tiny images fall back to a FlagCDN flag and country label. Unknown locations
use the GospelWatch wordmark. Image requests go directly to the external host.
