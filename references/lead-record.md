# Lead record

One lead is one JSON object in its own file, `<id>.json`. Every later step reads this shape.

| Field | What goes in it |
|---|---|
| `id` | Short lowercase name using only a-z, 0-9 and `-`. |
| `name` | The name of the fund, lender, program or organisation. |
| `lane` | `grants`, `loans`, `programs`, `sponsors`, `partners` or `vendors`. |
| `country` | Where the funder or organisation is. |
| `gives` | `kind` is `cash`, `in_kind`, `credit` or `loan`. `amount_min` and `amount_max` are numbers, or `null` if not known. `currency` is a 3 letter code whenever an amount is set. |
| `criteria` | A list, one item per rule the funder sets: `text`, `status` (`met`, `not_met` or `unknown`), `source_url`, `quote`. `met` and `not_met` need both the link and the quoted passage. |
| `sector_exclusions` | List of sectors the funder will not fund. May be empty. |
| `deadline` | `YYYY-MM-DD`, `rolling` or `unknown`. |
| `time_to_cash_days` | Whole number of days until money arrives, or `null`. |
| `how_to_apply` | The steps, in words. |
| `apply_url` | Link to apply. May be empty (`""`) only for sponsors, partners and vendors. |
| `path` | `warm`, `ecosystem` or `cold`. |
| `intro_via` | Who can introduce us. Needed when `path` is `warm`. |
| `contact` | Needed for sponsors, partners and vendors: `name`, `role`, `channel`, `found_via`. |
| `fit_evidence` | Why they fit: a list of `text` and `source_url`. Sponsors, partners and vendors need at least one. |
| `loan_terms` | Needed for loans: `apr`, `fees`, `term_months`, `collateral` (a number or words, `unknown` if not published) and `personal_guarantee` (`yes`, `no` or `unknown`). |
| `ai_written_answers` | `allowed`, `banned` or `unknown`: what the funder says about AI-written answers. |
| `language` | Language to apply or write in. |
| `sources` | At least one: `url`, `checked` (`YYYY-MM-DD`), `primary` (`true` when it is the funder's own page or document). |
| `verified` | `true` or `false`. Must be `false` when no source is primary. |

Never fill a needed field with `tbd`, `todo`, `?`, `n/a`, `xxx` or `placeholder`. These are rejected in any capitals. Where the field offers `unknown` or `null`, use that.

## Sponsor example (made up)

```json
{
  "id": "example-drinks-co",
  "name": "Example Drinks Co",
  "lane": "sponsors",
  "country": "Exampleland",
  "gives": {"kind": "cash", "amount_min": 2000, "amount_max": 5000, "currency": "EUR"},
  "criteria": [
    {"text": "Sponsors public events with adult audiences", "status": "unknown", "source_url": "", "quote": ""}
  ],
  "sector_exclusions": ["gambling"],
  "deadline": "rolling",
  "time_to_cash_days": null,
  "how_to_apply": "Email the brand partnerships lead with the sponsor deck.",
  "apply_url": "",
  "path": "warm",
  "intro_via": "A past exhibitor who worked with them",
  "contact": {
    "name": "Sam Sample",
    "role": "Brand partnerships lead",
    "channel": "sam@example.org",
    "found_via": "Company press page"
  },
  "fit_evidence": [
    {"text": "Sponsored a city street fair", "source_url": "https://example.org/news/street-fair"}
  ],
  "ai_written_answers": "unknown",
  "language": "English",
  "sources": [
    {"url": "https://example.org/partnerships", "checked": "2026-12-31", "primary": true}
  ],
  "verified": true
}
```

## Grant example (made up)

```json
{
  "id": "example-city-culture-fund",
  "name": "Example City Culture Fund",
  "lane": "grants",
  "country": "Exampleland",
  "gives": {"kind": "cash", "amount_min": null, "amount_max": 10000, "currency": "EUR"},
  "criteria": [
    {
      "text": "Event is open to the public",
      "status": "met",
      "source_url": "https://example.org/fund/rules",
      "quote": "Funded events must be open to the public."
    }
  ],
  "sector_exclusions": [],
  "deadline": "2027-03-01",
  "time_to_cash_days": 120,
  "how_to_apply": "Fill in the online form and attach a budget.",
  "apply_url": "https://example.org/fund/apply",
  "path": "cold",
  "ai_written_answers": "unknown",
  "language": "English",
  "sources": [
    {"url": "https://example.org/fund/rules", "checked": "2026-12-31", "primary": true}
  ],
  "verified": true
}
```

## Before you report back

Run `scripts/leadcheck.py` on your lead files before you report back: `python3 "{skill_dir}/scripts/leadcheck.py" "<lead file or folder>"`. It prints one line per problem and exits 1 if there is any. In a folder it skips files whose names start with `_` or `.`.
