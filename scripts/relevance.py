"""Admission rules for GospelWatch. Severity describes an event after admission."""
import re
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import yaml

with (Path(__file__).resolve().parents[1] / "config/exclusions.yml").open(encoding="utf-8") as f:
    EXCLUDED = {key for group in yaml.safe_load(f).values() for key in group}

FAITH = re.compile(
    r"\b(christians?|christianity|church(?:es)?|catholics?|pastors?|clergy|priests?|"
    r"bishops?|preachers?|believers?|missionar(?:y|ies)|evangel\w*|bibles?|gospel|"
    r"jesus|christ|worship\w*|monaster\w*|seminar(?:y|ies)|religious (?:expression|beliefs?|believers?|freedom|"
    r"liberty|persecution|minorities|practice|activities)|freedom of religion|"
    r"early rain|zion 8|sunday school|blasphemy|forced conversion|apostasy)\b", re.I
)
HARM = re.compile(
    r"\b(?:strike|genocide|pressure|warn|refus|kill|murder|slay|slain|shot|shoot|massacr|martyr|execut|behead|abduct|"
    r"arrest|detain|detention|imprison|prison|jail|sentence|indict|charge|trial|"
    r"pretrial|convict|interrogat|custody|bail|hostage|kidnap|captive|captivity|"
    r"attack|assault|raid|threat|violent|violence|beaten|tortur|harass|intimidat|"
    r"persecut|repress|crackdown|restrict|discriminat|disrupt|dispers|demolish|"
    r"demolition|confiscat|seiz|destroy|burn|bomb|vandal|closur|shutdown|shut down|"
    r"bann|block|barr|forc|deni|expel|deport|flee|displac|disappear|missing|"
    r"surveillance|acquit|releas|death threat|death sentence|death row|death penalty)\w*\b|"
    r"\b(?:ban|bans|dead|held|fled|struck|arson)\b", re.I
)
NON_REPORT = re.compile(
    r"^(?:share (?:on|via)|back to|subscribe|donate|opinion:|analysis:|devotional:|"
    r"podcast:|how to pray|join us)|\b(?:opens in new window|"
    r"opens nominations|(?:receives?|wins?) (?:an? )?[^.]*award|prayer (?:gathering|event|campaign)|days of prayer|"
    r"fundraiser|webinar|press conference to announce)\b", re.I
)


def article_link(url, title):
    parts = urlsplit(url)
    path = parts.path.rstrip("/")
    return bool(
        parts.scheme in ("http", "https") and parts.hostname and path
        and not parts.fragment and "share" not in parse_qs(parts.query, keep_blank_values=True)
        and not re.search(r"/(?:tag|category|author|page)(?:/|$)", path)
        and path not in ("/latest-news", "/uncensored-news", "/persecution-by-province")
        and parts.hostname.removeprefix("www.") + path not in EXCLUDED
        and title.strip() and not NON_REPORT.search(title.strip())
    )


def relevant(title, body=""):
    # Limit evidence to the headline and lead, avoiding related stories and footers.
    lead = " ".join(unescape(re.sub(r"<[^>]*>", " ", body)).split())[:600]
    text = title + " " + lead
    return bool((FAITH.search(title) or HARM.search(title))
                and FAITH.search(text) and HARM.search(text))
