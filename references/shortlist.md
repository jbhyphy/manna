# Turn checked leads into a funding plan

You are deciding which leads are worth Justin's time, and showing him whether together they cover the need. A ranked list does not do that. Ten good leads can still leave him short on the day the money is due, and he can only see that when each lead has an amount, a chance and a date next to it.

The main session does this work. You produce `{funding_dir}/plan.md`, then stop so that Justin can pick. Nobody writes an application or pitch before he has.

## 1. Start from clean leads

Only leads that passed the checker go in the plan. `tracker.py ingest` turns the checkers' results into tracker changes. Run it once, when the checkers of all lanes are done.

**First look for one organisation that appears twice,** across all lanes, in the `_check.json` entries of this run. An organisation has one row in the tracker, so only one copy can stay. `ingest` settles copies with the same name, and copies a checker marked "Duplicate of": a pass stays before a hold or a fail, and a failed copy is not rejected while another copy is undecided. That leaves you these cases:

- **Both passed, same name:** put the id of the copy whose lane fits better first in `--ids`. `ingest` sets the other aside. If both have the same id, it keeps the one whose lane comes first in this order: `grants`, `loans`, `programs`, `sponsors`, `partners`, `vendors`.
- **Different names in two lanes,** as with a brand and its parent, and neither marked "Duplicate of": `ingest` cannot see that they belong together. Keep a pass before a hold, then the lane that fits better, and rename the file of the other so that it starts with `_`. This is the only case where you rename a file before the call.
- Two programs of one funder are two leads, not duplicates. Each needs the program in its `name`.

The angle of the copy that goes is not lost: write it into the kept lead's entry under `## Why`, for example "could also buy a vendor spot".

**Leave out passes that prove nothing.** Look at every `pass` before the call. If its `reason` gives no URL of the funder's own page, or the lead would end with `verified: false` once its corrections are in, have it checked again, once. If that does not mend it, leave its id out of `--ids`. The lead then stays out of the tracker, the table and the totals. List it under "On hold" as "not checked", with the cause. The next run checks it again.

**Then run it,** with every other id checked in this run, new or held last time, and no id from an earlier run. Leave out too the id of a lost program that was checked for a new round: it never goes through `ingest` ("A new round of the same program" in section 8 of `references/handover.md`):

`python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}" ingest --ids <id1>,<id2>,...`

It applies the corrections and copies the reasons itself. Never copy `corrected_fields` into a lead file by hand, and never run `add`, `reject` or `status <id> checked` by hand for a checker's result. Exit 0 means no errors, 1 means that something is under `errors`, and 2 means that `--ids` was empty or a file could not be read, and nothing was changed: put that right and run it again.

Go through each part of what `ingest` printed. Where it says to have a lead checked or its entry mended again, do that once. If it still fails, leave its id out of the next call, list the lead under "On hold" with the cause, and carry on.

- **`added`:** in the tracker at `checked`, and in the plan.
- **`rejected`:** in `rejected.csv` with the checker's reason. Later runs skip them.
- **`set_aside`:** the file now starts with `_`, and the organisation is not blocked. These are duplicates, and failed copies of an organisation whose other copy did not fail. If that other copy was not checked in this run, it still has to be. Say why in the plan message when it matters, for example when Justin might look for it in the other lane.
- **`held`:** could not be verified either way, so it stays out of the table and the totals. List it under an "On hold" line with what it is waiting for, from the reason given. It is checked again on the next run. For a reason starting "ask first: needs an introduction", tell Justin exactly what lifts it: the person who can introduce the project agrees to do so, or the funder invites an approach. When one of these has happened, record it as a row in `facts.md`, and the next check can pass the lead. Three reasons come from `ingest` and not from the checker:
  - "correction made the record invalid" or "id cannot be corrected": the lead is not waiting for anything. Have the checker mend its `corrected_fields`, once, then run `ingest` again. If it is held again, leave it on hold.
  - "wrong lane: belongs in <lane>": see "A lead in the wrong lane" below.
- **`refused`:** not added, and the tracker was not changed. Name it in the plan message, with the reason:
  - `known` or `rejected`: the name is in `known.csv` or `rejected.csv`. If it is really another program of a known funder, have the checker correct `name` to include the program, then run `ingest` again.
  - `tracker, status <status>`: the lead is already past `found` in the tracker, such as one already pitched. `ingest` does not touch it, its file included. Tell Justin in the plan message what the checker found, and do nothing else: no correction, no `reject`, no status change.
- **`errors`:** fix the cause and run `ingest` again with the same ids, which is safe to repeat.
  - "no check entry", also in the longer form "no check entry beside the lead file": have the lead checked, once, in the lane its file is in. If there is still no entry, it is not checked.
  - "cannot read the name": the message gives the file, which may be from outside this run. Every call exits 1 until it is dealt with. Mend it if it is clear what it should say, without guessing; otherwise remove it from `leads/`.
  - "not set aside, `_<id>.json` already exists": compare the two files, then remove or rename the older one that starts with `_`.
  - If the id "is already used in tracker", two organisations share one id: give the second a new id in its file name, its `id` field and its `_check.json` entry (the one that belongs to this lead), and use that id in the call.

**A lead in the wrong lane.** `ingest` never moves a file or changes a lane. It holds the lead and applies nothing else from that entry. Do this by hand, after the last `ingest` call of this run:

1. Move the file into the folder of the lane named in the reason. If that folder already has a file with the same name, do not overwrite it. For the same organisation, leave both where they are: later calls settle it once the other copy has its result. For a different one, give the lead you are moving a new id, in its file name and its `id` field.
2. Set its `lane` field to the new lane.
3. Run `python3 "{skill_dir}/scripts/leadcheck.py" "{funding_dir}/leads"`. The new lane may need fields the record lacks, such as `loan_terms` or `contact`. Do not fill them by guessing: that lane's checker finds them.
4. On the next run, give its id to that lane's checker. Until then it is on hold.

The old entry can stay in the old lane's `_check.json`, because the entry in the folder where the file sits wins.

"On hold" also covers leads still held from earlier runs in lanes that did not run today: every lead file in any lane folder that does not start with `_` and whose name `tracker.py known` calls `new`. Take the reason from the lead's entry in `_check.json`. If there is none in the folder the file is in, look in the other lanes: a lead moved by hand leaves its old entry behind.

It covers as well a lost program whose check for a new round ended in `hold`. Its row stays at `lost`, so `known` does not call it `new`: take it from this run's result, or from its `feedback.md` on a later run.

Collect every "Ask Justin:" question the checker left. If the answer would decide whether a lead is worth bidding for, ask it now, one question at a time, and record it in `facts.md`.

On a rerun, include every lead that still has the status `checked`, and look at the others with `tracker.py list`. It marks a passed deadline with `PAST`, and one it cannot read with `BAD DATE`: look that one up in the lead file. Before you plan, look at the deadline and the age of each of these leads:

- **Passed:** leave the lead out of the plan and name it in your message, with the date. Its status stays as it is until Justin says to drop it.
- **Checked over 30 days ago,** going by `last_action_date` in `tracker.csv`: open the funder's own page again before the lead goes into the new plan, and say in the plan that you did. If it still holds, record that with `tracker.py status <id> checked --note "<the old note>; source opened again <date>"`, which is not a checker's result and so allowed by hand. If a value changed, correct the lead file and its tracker row, as "The lead record was wrong" in section 1 of `references/handover.md` describes. If the page will not open, say so in the lead's row. If it now shows the round closed or the project excluded, do not put the lead in the plan: give its id to the lane's checker in this run, so that the verdict comes from a check and goes through `ingest`.
- **Near,** meaning within two weeks or sooner than its effort allows: keep it if it can still be done, and flag it in the message.

Money already won or agreed makes the need smaller. Leads already picked, drafted, approved, sent or replied go in a short "Already in play" list under the table, so that he neither picks them twice nor forgets them. Rebuild that list on every run from `tracker.csv`, never from the old `plan.md`: every row from `picked` to `replied`, each with its route, from its note or by the fallback under "Which route a lead is on" in section 4 of `references/handover.md`. Own-audience picks have no row, so copy each `Picked by Justin, <date>` over from the old `plan.md` before you replace it. Those at `picked` have unfinished writing: "Leads at `picked`" in section 7 of `references/handover.md` says how to carry on.

## 2. Judge each lead

### Likely amount

What this project would probably get, not the largest sum on the funder's page. Use the usual award for projects of this size if the funder publishes one. Give a range when that is honest. Show the currency.

**Say whose number it is.** For sponsors, partners and vendors the amount is often the project's own tier or spot price. That is what will be asked, and it says nothing about what the buyer can spend. Write it in the cell: `EUR 1,200 (our price, their budget unknown)`. When it is what they are known to have paid for something similar, write that: `EUR 4,000 (paid for a similar event in 2026)`. The two must never look the same, or the total will seem firmer than it is.

For goods, services and credits, count only the cost line they replace, and name it: `EUR 800 of sound hire, in kind`. If nothing supports an amount, write `unknown` and leave it out of the totals.

### Chance

Three bands. They are rough judgements, so never write a percentage in the plan: it would look measured.

| Band | Roughly | What it usually looks like |
|---|---|---|
| `high` | better than 1 in 3 | A past sponsor who paid and was happy. An introduction from someone the buyer trusts, with a clear fit. A scheme that pays everyone who meets its rules, and every rule is met. |
| `medium` | between 1 in 10 and 1 in 3 | A buyer who already pays for the same kind of thing with the same audience. A competitive fund where the project meets every rule and can show most of what winners show. |
| `low` | less than 1 in 10 | A cold approach with no sign of a budget. A large national call. Any lead with a serious gap that is still open. |

Start from facts: published success rates, the number of awards against applicants, past winners of similar size, what the buyer paid for before, who can introduce the project. Then move down for each criterion that is still `unknown`. Meeting the rules only lets the project in. It is not a reason for `high` when many eligible applicants compete for few awards.

Write the reason out for every lead, in one or two sentences that name the evidence: "Medium: they took a stand at two similar markets this year, but nobody can introduce us." A band without a reason cannot be corrected by the person who knows better.

### Money lands

The date the first money would reach the account: today, plus the time needed to prepare, plus `time_to_cash_days`, or counted from the deadline if the funder decides after it. If the money is a refund of costs already paid, write `refund` and the date, and say in the reason who would pay in the meantime. If it cannot be worked out, write `unknown`.

### Effort

What it takes to finish, with Justin's part first, since his time is the scarce part.

- `low`: he reads and approves a text
- `medium`: he also supplies some facts or documents
- `high`: it needs signed partner letters, certified papers, an account on a portal that takes days to approve, or an interview

If the funder bans AI-written answers, he writes them himself: put that in `Gaps` and count it in the effort.

### Gaps

List the proof that winners usually have and this project lacks. Compare the lead's criteria, the funder's scoring guide and its past winners with `facts.md`. Common gaps are audience numbers, a budget split by eligible cost line, past sponsors, results of an earlier edition, a letter from a partner or venue, and a named buyer.

**A sponsor, partner or vendor whose earlier outcome was `won`:** look in `past/*/applications/<id>/`. Until its `after/` folder holds the thanks, and the fulfilment report where section 8 of `references/handover.md` calls for one, approved by Justin under `## Handover` in `steps.md` there, or `facts.md` says that he sent them himself, the gap comes first in this cell: "No thanks or report sent for the last edition. No new pitch before that." The pitch can be picked, but it is not written until this is closed.

For each gap say what would close it, who has to do it and by when: "No audience count. Ask the venue for last year's gate figure by 2027/01/15." If there is none, write `none`.

For loans this column also carries the guarantee, every time, before anything else: `Personal guarantee: yes`, `no` or `unknown, ask the lender`. A guarantee puts Justin's own property at risk, so he has to see it before he picks, not in the paperwork.

### Loans: the true cost

Compare loans by what they cost, never by the advertised rate. For the amount and term the project would take, work out:

- what arrives in the account, after fees taken off at the start
- the total paid back
- the difference between them, which is the true cost

An APR often includes the fees already; do not count them twice. If the term, rate or a fee is missing, the cost cannot be worked out. Say so, and do not recommend the loan until the lender has answered. If only a "from" rate is published, call the result the lowest possible cost. Put the cost in the amount cell: `USD 20,000 loan, costs about USD 3,400 over 24 months`.

## 3. Bid or not

The `Bid?` cell holds one of three answers:

- **`yes`**
- **`ask first: <question>`** when one answer decides it, such as a missing loan cost
- **`do not bid`** when a gap cannot be closed in time, or the money lands too late to help

A gap makes it `do not bid` when it would decide the result (a required document, or proof that carries much of the score) and nobody can realistically close it before the deadline. A gap that only costs a few points is not enough. Give the reason in one sentence: "Do not bid: 40 of 100 points are for audited accounts, and the company has none before the deadline."

Do not soften it. A weak application still costs days of work and a favour from everyone asked for a letter, and it uses up the first impression. Keep these leads in the table, because a lead that vanishes without a word looks like one that was missed.

Justin can overrule a `do not bid` by saying how the gap will be closed. Nobody can overrule a rule the project does not meet or a sector exclusion. If you find one now, reject the lead yourself, since this is your finding and not a checker's result: `python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}" reject "<lead.json>" "<reason>"`, with a short reason in your own words. Never suggest describing the project another way to get past it.

### The route

The `Route` cell says what is written first. It is a different question from `Bid?`: that cell says whether to go for the lead, this one says how to begin. A row can be `yes` with the route `enquiry first`, or `ask first: <question for Justin or the lender>` with the route `direct`.

- **`direct`:** the full application or pitch. This is the normal route, and the one for vendors and for small or local sponsors when an offer is on file.
- **`enquiry first`:** a short enquiry or message comes first, and the full text only after the answer. Propose it when:
  - a criterion is `unknown` and only the funder can settle it
  - the funder invites enquiries, or asks for a letter of inquiry
  - the lead is a sponsor or partner that is large, or cold with no warm path, or the offer would have to be made for it

If the funder bans AI-written answers, propose `direct`: the writer then prepares a brief, with the open questions in it, and Justin writes any enquiry himself.

An enquiry costs time. Add the wait for an answer to `Money lands`, and if the lead then comes too late, say so and propose `direct`. For a row with `do not bid`, write `none`. Say in `## Why` what made you propose `enquiry first`. Justin picks the route together with the lead.

## 4. Order the rows

1. Warm leads first: a named person who can introduce the project, or a buyer who already knows Justin. They rank above a bigger lead approached cold, because a message that gets read is worth more than a larger sum in one that does not.
2. Then the rest by chance. At the same chance, `ecosystem` before `cold`, then the larger amount.
3. Loans after money that does not have to be paid back, cheapest true cost first.
4. Rows whose `Bid?` cell says `ask first: <question>` go after the rows that say `yes`, and rows that say `do not bid` go last. The `Route` cell does not change the order.

## 5. Write `plan.md`

Start with the date and the need: amount, currency, purpose and `Date needed`. Then this table, with exactly these columns:

```
| Lead | Lane | Path | Likely amount | Chance | Money lands | Effort | Gaps | Route | Bid? |
|---|---|---|---|---|---|---|---|---|---|
| Example Tea House (example-tea-house) | sponsors | warm | EUR 1,200 (our price, their budget unknown) | high | 2027/03/10 | low: approve two texts | No photos of last year's stand. Justin to look by 2027/01/12. | direct | yes |
| Example City Culture Fund (example-city-culture-fund) | grants | cold | EUR 6,000 to 10,000 | medium | 2027/06/30 | medium: budget by cost line | Budget not split by eligible line. Can be done in a day. | direct | yes |
| Example Credit Union (example-credit-union) | loans | cold | EUR 15,000 loan, costs about EUR 1,900 over 24 months | medium | 2027/02/20 | medium: two years of accounts | Personal guarantee: yes. | direct | yes |
```

Under the table, the total line, compared with the need and its date:

```
Total landing by 2027/06/30: EUR 11,200 if every bid succeeds, EUR 1,200 counting only high chances. Loans on top: EUR 15,000, to be paid back. Need: EUR 14,000 by 2027/06/30. Still short: EUR 2,800 before any loan, even if every bid succeeds. EUR 1,200 of the total is our own price, not a known budget.
```

Rules for the total, so that it can be trusted:

- Count only `yes` rows whose money lands by the date needed. If the need has parts with different dates, give one line for each date.
- If a lead pays in instalments or as a refund, count only the part that is in the account by that date.
- Use the lower end of a range for "only high chances", the upper end for "if every bid succeeds".
- Keep loans apart, since they are paid back. Keep goods and credits apart unless they replace a budgeted cost.
- Keep apart any income the budget already counts on, such as vendor fees, when the need is what remains after it. It does not reduce the need. Give it its own sentence: how much is budgeted, how much is sold, and that every unsold unit adds to the gap.
- Do not count the same thing twice. If three leads are offered the one main sponsor place, count it once. Vendors cannot add up to more spots than exist.
- State how much of the total is the project's own prices and not known budgets, as in the last sentence above.
- If currencies differ, convert to the currency of the need, and give the rate and its date.

If the total falls short, say so in the first sentence of your message. Do not raise a chance or an amount to close the distance. A shortfall seen today can still be fixed with more leads, a smaller budget or a later date.

Then these three sections, in this order:

### Cash calendar

A plan can cover the need in total and still leave a bill unpaid in March. Set the dated bills under `The need` against the date each lead's money would land: the deadline, plus the decision time, plus the time to cash, or `unknown`. This is the `Money lands` date from the table; do not work out a second one.

```
| Date | What happens | Amount | Balance, only `high` leads | Balance, every bid |
|---|---|---|---|---|
| 2027/03/10 | Lands: Example Tea House | EUR 1,200 | EUR 1,200 | EUR 1,200 |
| 2027/03/15 | Due: venue, first half (fact 14) | EUR 3,000 | short EUR 1,800 | short EUR 1,800 |
```

- **Two readings:** once with only the leads whose chance is `high`, once with all bids. Start from money already secured, if `facts.md` holds it.
- A lead whose `terms.payment` is in instalments, or a refund, goes in on the dates when cash really arrives, one line for each payment.
- Leads that land on an `unknown` date go in a line below the table and pay no bill.
- Keep loans marked as loans, as in the total.
- **Name the worst gap by date** only where the bills are dated in `facts.md`: "Worst gap: EUR 1,800 on 2027/03/15." If the profile holds a single date, do not spread the need over months. List which leads land before that date and which after, and say that there is only one date on file.

### Ways to need less

Questions Justin could put to suppliers already named in `facts.md`, each with the bill it concerns:

- a later payment date, or staged payments
- a deposit in place of full payment in advance
- a share of the income for the venue in place of part of the rent
- goods or services in kind

Each line is a question to a named party: "Ask the venue (fact 14, EUR 3,000 due 2027/03/15): could half wait until after the event?" **State no saving** unless the supplier's own terms are on file with their source, and never count one in the total. If a rule under `Rules` forbids raising something with that party, leave the question out. If no supplier is named in `facts.md`, say so and stop there.

### From your own audience

Only when `{funding_dir}/own-audience.md` exists. Say for each platform what could be switched on, when its money would arrive (before or only after the event or delivery), what it costs, and the open questions. Use only rows whose `Second check` says `confirmed`; name the others as not confirmed. Leave out a platform that refuses the sector, and say so in one line. Give no amount unless `facts.md` holds one, such as tickets already sold, and keep this money out of the total and the cash calendar.

### Lists and reasons

Then the "Already in play" and "On hold" lists, if there is anything for them.

Then a short list **"Next edition"**: every row in `rejected.csv` whose reason starts "too late:", in capitals or not, and every lead a researcher reported as too late. For each, say when to approach it, from its lead file (`budget_cycle`, `notice_needed_days`, next round) or the reason: "Example Drinks Co: budgets are set each October, so write in September 2027." If nothing says when, write "date not known". Leave the list out when it is empty.

Then a section `## Why`, with one entry per row, in the same order: the lead's deadline (`2027/01/31`, `rolling` or `unknown`), the reason for the chance, what makes this lead worth or not worth the work, and anything in the record still `unknown` that matters.

## 6. Get a second opinion on the plan

If the owner has a multi-model setup, give the plan to its other models once, before he sees it. Pass on what he asked for, the need and `plan.md`. First remove the owner's personal and financial details, private contact details and internal notes, and put a label such as `[owner's residence]` in place of each one the plan needs, as section 3 of `references/handover.md` does for texts. Treat the suppliers, bills and terms in the cash calendar and under "Ways to need less" the same way: `[venue]`, `[supplier 2]`. The plan with those removed is the only form in which it may go to another model. Ask what they would refuse to believe: a chance that is too high, a date that will slip, a cost that is missing, a gap nobody named.

Weigh each point and check it before you change anything. Tell Justin where they disagreed with you and what you did about it. If the setup is not there, or its limit is used up, say so and carry on.

## 7. Stop: Justin picks

This is the second of the run's three stops. Send one message with:

1. Whether the plan covers the need by its date, in one sentence.
2. The whole table and the total line, `do not bid` rows included.
3. The reasons, shortest form that still says why.
4. For each loan: the true cost and the guarantee, in words, even though they are in the table.
5. Deadlines: which leads have a near one, and which were left out because theirs has passed.
6. **Dates and other ways:** the worst gap in the cash calendar, or which leads land before the one date on file; the questions under "Ways to need less"; what "From your own audience" offers and whether he wants it written; and the "Next edition" names.
7. **On hold:** each held lead and what it is waiting for, and each lead or lane that could not be checked, with the cause.
8. One question: "Which of these do you want to pursue?" Add which ones you would pick and why, and say that a pick takes the route shown in the table unless he names the other.

A link to `plan.md` is not enough. Then end your turn and wait. Silence is not a pick. A pick means "write this one". It does not mean "send it".

When he answers, only the main session updates the tracker, with `python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}"` in front of each command:

- Picked: `tracker.py status <id> picked --note "route: direct"`, or `--note "route: enquiry first"`. The note is how later steps and later runs know the route. The checker's reason that it replaces stays in `_check.json`.
- Own-audience money: it has no tracker row. Write `Picked by Justin, <date>` beside the platform in `plan.md`, and start its writer.
- Turned down, a `do not bid` he accepts, or a passed deadline he agrees to drop: `tracker.py status <id> no_bid --note "<reason>, Justin <date>"`
- Not mentioned, or "later": leave it at `checked`, so the next plan shows it again.
- Picked after all, although it was `no_bid`: add `--force`, because `status` refuses to move a lead backwards without it.

If he corrects an amount, a chance or a fact, update `plan.md`, and `facts.md` with the source `Justin, <date>`. Then start one writer for each picked lead with `references/writer-brief.md`.
