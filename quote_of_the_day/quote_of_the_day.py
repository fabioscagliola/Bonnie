from datetime import datetime, timezone

import mwparserfromhell
import requests


today = datetime.now(timezone.utc)
page = f"Wikiquote:Quote of the day/{today:%B} {today.day}, {today.year}"

response = requests.get(
    "https://en.wikiquote.org/w/api.php",
    params={
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "prop": "revisions",
        "rvprop": "content",
        "rvslots": "main",
        "titles": page,
    },
    headers={
        "User-Agent": "Bonnie (https://github.com/fabioscagliola/Bonnie)"
    },
    timeout=15,
)
response.raise_for_status()

wikitext = response.json()["query"]["pages"][0]["revisions"][0]["slots"]["main"]["content"]

template = next(
    t for t in mwparserfromhell.parse(wikitext).filter_templates()
    if str(t.name).strip() == "Wikiquote:Quote of the day/Template"
)

quote = template.get("quote").value.strip_code()
author = template.get("author").value.strip_code()

text = f'{" ".join(quote.split())} — {" ".join(author.split())}'

print(text)

response = requests.post(
    "http://localhost:65535/text-scroller",
    json={
        "text": text,
        "disable_scrolling": False,
        "color": "255,255,255",
    },
    timeout=5,
)
response.raise_for_status()

