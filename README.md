# arabic-car-listings

A dependency-free Python scraper for Egyptian car-classified portals: it extracts listings,
turns messy Arabic spec text into clean boolean flags, and writes JSON plus a SQLite table.

Built around the part that actually breaks in this job: the spec text.

| Raw Arabic spec | Normalised |
| --- | --- |
| `فابريكا بره وجوه` | `is_factory_paint: true` |
| `رشة حزام` | `is_factory_paint: false` |
| `اتوماتيك` / `أوتوماتيك` | `is_automatic: true` |
| `مانيوال` / `فتيس عادي` | `is_automatic: false` |
| `١٢٠ الف كم` | `mileage_km: 120000` |
| `1.25 مليون جنيه` | `price_egp: 1250000` |
| `ميتالك، اول مالك، استيراد` | `is_metallic/is_first_owner/is_imported: true` |

## What is in the box

- `scraper/fetch.py` - polite fetcher: per-domain rate limit, user-agent rotation, retry with
  backoff on 429/5xx, timeout.
- `scraper/parse.py` - card extractor for a configurable card class; each portal needs a short
  adapter, not a new scraper.
- `scraper/normalize.py` - Arabic digit/spec normalisation, price and mileage parsing.
- `scraper/store.py` - SQLite upsert keyed on the listing id (`first_seen` kept, `last_seen` updated).
- `scraper/cli.py` - `python -m scraper.cli --url ... --card-class ... --out listings.json --db listings.db`

## Run the tests

```
python3 -m unittest discover -s tests -v
```

Stdlib only: no BeautifulSoup, no requests, no installs, so the tests run anywhere.

## Honest limits

- A portal that renders listings client-side needs its JSON endpoint, not HTML parsing; the
  adapter for it is a `fetch_json` + field map.
- Rotating user agents and rate limiting reduce blocks; they do not defeat a Cloudflare
  challenge, and this repo does not try to.
