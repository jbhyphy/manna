# Changelog

## 2026/12/31, Batch 2

- After the answer: a terms checklist before a deal counts as agreed, a list of duties with dates once it is won, a fulfilment report and renewal steps after the event, the reason and a feedback request when it is lost, and a way back in for the next round of the same program.
- Enquiry first: a second writing route that sends a short enquiry to a funder, or a short message with a call sheet to a large or cold sponsor, before any full application or offer. It names no price, and is reviewed on its own lines.
- Money from the project's own audience: tickets, deposits, pre-orders and reward crowdfunding are looked at beside the lanes, with fees and payout dates and no income forecast. Stop 1 also names the kinds of money the skill does not search.
- Needing less: the plan lists questions for suppliers, and a cash calendar that sets dated bills against the dates money would land.
- Lead time and what the funder takes: four optional fields in the lead record (`notice_needed_days`, `budget_cycle`, `unsolicited`, `terms`), checked by `scripts/leadcheck.py` and tested by the checker. Leads that are only too late go on a "Next edition" list.
- Restricted sectors: alcohol, cannabis, gambling, tobacco and adult brands need the local rule and a measured share of the audience over the legal age, otherwise the lead is held.
- Added behaviour scenarios 6 to 9 with their fixture files. They have not been run yet.
- After review round 1: a new round of a lost program is checked without touching the `lost` record until it passes, the route of a lead can be read from its folder when a note was overwritten, no renewal pitch is written before the thanks and the report, and a hold for a missing introduction says what lifts it.

## 2026/12/31

- Added the lead record shape (`references/lead-record.md`) and its validator (`scripts/leadcheck.py`).
- Added the tracker and the known-name check (`scripts/tracker.py`).
- Added the link check (`scripts/linkcheck.py`).
- Fixed the link check: a lookup failure with the network down or a temporary name server error is no longer reported as a dead link, non-Latin host names are checked, and a 404 to HEAD is retried with GET.
- Added `tracker.py ingest`, which takes checker results from all lanes into the tracker in a safe order; `status` refuses to go backwards and `reject` refuses a lead already picked unless `--force`; fixed name matching for `, & / _ +` and stacked legal forms, `BAD DATE` in `list`, and leadcheck on empty folders, hidden folders and NaN.
- Fixed `tracker.py ingest`: a failed copy is set aside, not rejected, while another copy of the organisation is undecided; a lead past `found` is never changed; a corrected lane moves the lead file; rows left at `found` are refreshed; two leads marked duplicates of each other keep one; `--ids` with no id is a usage error. `S/A` is matched as `SA`.
- Simplified `tracker.py ingest`: it no longer moves lead files, and a correction of `lane` or `id` holds the lead instead. The check entry beside the lead file counts before one in another lane. A failed copy is also set aside while an unchecked copy, or one with an unusable id, is on disk. Setting aside never overwrites an earlier `_<id>.json`, two failed copies give one line in `rejected.csv`, and of two mutual duplicates the one in the tracker is kept.
- Fixed `tracker.py ingest` for set-aside and hand-moved files: a failed copy is also set aside while a `_<id>.json` of an id in `--ids` ends in an error; every copy of an id is refused when its tracker row is past `found` and names a file that is gone; of two `found` rows with one id only the failing one is dropped; a row with no lane belongs to the file it names.
- Added the skill file (`SKILL.md`) and the nine files in `references/`: profile, reality check, researcher, lead record, checker, shortlist, writer, draft review and handover.
- Added the behaviour scenarios (`evals/scenarios.md`) with an invented fixture and two recorded runs, and fixed the briefs for what the runs showed.
- Added the `Sender name` line to the profile: outgoing texts are written in the first person under that name.
- Added the read-only LinkedIn lookup of the budget holder, for sponsors, partners and vendors.
- Added scoped runs and reruns: only the lanes he names, or only the news on open applications.
- Final review wave: unfinished leads are picked up again, corrected facts reopen old leads and reach the tracker, private details stay out of outside models, no invented offers, one retry for a failed check, and the fixture's `Funding/` files are now in git.
- After the last re-review: the plan goes to another model only with the owner's private details replaced by labels; leads at `picked` are resumed only after the profile is confirmed and never across a new need; a correction rejects picked or drafted leads only after the owner confirms it; a reopened source that now shows a closed round sends the lead back to the checker.
- Renamed the skill from funding-finder to Manna.
- First public version.
- Batch 2 review fixes: a new round never risks a recorded loss, the enquiry-first route is also read from the lead's folder, the thanks-before-next-pitch rule covers sponsors, partners and vendors only, saved funder material is told apart unopened. All eleven behaviour scenarios run on the final text.
