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
| `notice_needed_days` | Optional. Days of notice or lead time the funder asks for before the event or start. A whole number of 0 or more, or `null`. |
| `budget_cycle` | Optional. When it sets its budget or decides, in words: "Budgets are set each October". |
| `unsolicited` | Optional. Whether it takes approaches it did not invite: `yes`, `no` or `unknown`. |
| `terms` | Optional. An object with any of these four keys and no other, each in words: `payment` (in advance, in instalments, as a refund), `reports` (what is due and when), `security` (a bank guarantee or similar that a grant or program asks for) and `clawback` (when money must be paid back). Leave out a key the funder says nothing about. A personal guarantee on a loan stays in `loan_terms`. |
| `language` | Language to apply or write in. |
| `sources` | At least one: `url`, `checked` (`YYYY-MM-DD`), `primary` (`true` when it is the funder's own page or document). |
| `verified` | `true` or `false`. Must be `false` when no source is primary. |

Never fill a needed field with `tbd`, `todo`, `?`, `n/a`, `xxx` or `placeholder`. These are rejected in any capitals. Where the field offers `unknown` or `null`, use that.

The four optional fields must each come from the funder's own page or document. A knock-out found while looking for them, such as "by invitation only", "registered charity required" or "we give product, not cash", also goes in `criteria` with its link and quote, because criteria are what the checker tests.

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
    },
    {
      "text": "Ask at least 60 days before the event",
      "status": "met",
      "source_url": "https://example.org/fund/rules",
      "quote": "Apply no later than 60 days before your event."
    }
  ],
  "sector_exclusions": [],
  "deadline": "2027-03-01",
  "time_to_cash_days": 120,
  "how_to_apply": "Fill in the online form and attach a budget.",
  "apply_url": "https://example.org/fund/apply",
  "path": "cold",
  "ai_written_answers": "unknown",
  "notice_needed_days": 60,
  "budget_cycle": "The board decides in April and October",
  "unsolicited": "yes",
  "terms": {
    "payment": "80% after signing, 20% after the final report",
    "reports": "Final report within 60 days of the event",
    "clawback": "Unspent money is paid back"
  },
  "language": "English",
  "sources": [
    {"url": "https://example.org/fund/rules", "checked": "2026-12-31", "primary": true}
  ],
  "verified": true
}
```

## Before you report back

Run `scripts/leadcheck.py` on your lead files before you report back: `python3 "{skill_dir}/scripts/leadcheck.py" "<lead file or folder>"`. It prints one line per problem and exits 1 if there is any. In a folder it skips files whose names start with `_` or `.`.
