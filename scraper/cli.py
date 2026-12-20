"""Run one portal end to end: fetch -> parse cards -> normalise -> JSON + SQLite."""
from __future__ import annotations

import argparse
import json
from urllib.parse import urljoin

from .fetch import PoliteFetcher
from .normalize import normalize_listing
from .parse import parse_cards
from .store import ListingStore


def run(url: str, card_class: str, source: str, out: str, db: str, pages: int = 1) -> int:
    fetcher = PoliteFetcher()
    store = ListingStore(db)
    rows = []
    for page in range(1, pages + 1):
        page_url = url if page == 1 else f"{url}?page={page}"
        html = fetcher.fetch(page_url)
        for index, card in enumerate(parse_cards(html, card_class)):
            text = card["text"]
            if not text:
                continue
            listing = {
                "id": f"{source}:{page}:{index}:{card.get('href') or ''}",
                "source": source,
                "url": urljoin(page_url, card.get("href") or ""),
                "title": text[:120],
                "location": None,
                "raw_text": text,
                "specs": normalize_listing(text),
            }
            listing.update({k: v for k, v in listing["specs"].items() if k in ("year", "mileage_km", "price_egp")})
            store.upsert(listing)
            rows.append(listing)
    store.close()
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape car listings into JSON + SQLite")
    parser.add_argument("--url", required=True)
    parser.add_argument("--card-class", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--out", default="listings.json")
    parser.add_argument("--db", default="listings.db")
    parser.add_argument("--pages", type=int, default=1)
    args = parser.parse_args()
    count = run(args.url, args.card_class, args.source, args.out, args.db, args.pages)
    print(f"stored {count} listings")


if __name__ == "__main__":
    main()
