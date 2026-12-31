# Reality check and lanes

You are deciding which kinds of money this project can actually get, before any search. The likeliest way for a run to fail is a confident shortlist of money the entity cannot receive. Testing each lane now costs minutes; finding out after the research and writing wastes the run and Justin's time.

You need a finished `{funding_dir}/profile.md`. You produce a `Lanes` table at the end of that file, then stop for Justin's approval.

Do not search for funders, start researchers or add leads until he has confirmed. The same goes for funder or sponsor material already in the project folder, such as saved pages, call texts or old lists of grants: leave it unopened until then. You are judging lanes, not funders, and one attractive page bends that judgement. On a rerun, read "When to skip the stop" first.

## 1. Pick the starting lanes

Take `Kind` from the profile's `What it is` section.

| Lane | Name in the files | Business | Event |
|---|---|---|---|
| Grants | `grants` | yes | yes (arts, culture, city, tourism) |
| Loans and credit | `loans` | yes | yes |
| Support schemes, competitions, accelerators, credits | `programs` | yes | yes |
| Sponsors | `sponsors` | no | yes |
| Partners | `partners` | optional | yes |
| Vendors (buy a spot) | `vendors` | no | yes |

What each lane means:

- `grants`: money from a public fund or foundation for a stated purpose, applied for and not paid back.
- `loans`: money that has to be paid back, from a bank, a public lender or a lending platform.
- `programs`: schemes a project enters or joins, which are public and regional support schemes, competitions, accelerators, and credits for services.
- `sponsors`: brands that pay to reach the project's audience.
- `partners`: organisations that give goods, space, services, media or legal standing in exchange for something, more often than cash.
- `vendors`: sellers who pay for a spot at the event.

If something fits both `grants` and `programs`, either is right: file it once, under `grants` if the funder calls it a grant.

- **yes:** test it against the filters. Only a filter or Justin closes it, never the reason "not a lane for this kind of project".
- **no:** record it as `closed` with the reason "not a lane for this kind of project". Do not test it.
- **optional:** test it, and run it only if Justin has asked for it. If he asked before the stop, add "Chosen by Justin, <date>" to the row's reason now, the same as when he asks in reply to it.

Justin can switch any lane off.

## 2. Test each lane against four filters

Answer the questions from the profile, and point to the profile line or fact number that decides each answer. Judge the lane as a whole: the funders of that kind that serve the places where the entity is registered, where the project happens, and where the owner lives. If the owner has more than one entity that could properly apply, test each and keep the best result.

What you know about how a kind of funder usually works is good enough here. Call it a judgement in the reason, and do not name a program, amount or deadline: nothing has been checked yet.

### Who can contract

Compare where the applicant is registered with where the lane's funders need it to be.

- Which entity would sign, what legal form does it have, and in which country or state is it registered?
- Do this lane's funders usually need an applicant registered locally, of a certain type such as a non-profit, or of a minimum age? Does this entity meet that?
- Does the lane depend on the owner, for example on citizenship, residence, credit history or a personal guarantee, and does the owner fit?

### Sector exclusions

- Which entries under `Sector flags` do funders in this lane commonly refuse?
- Does the refusal cover the whole project or only spending on the flagged part? If it covers any connected project, separating the costs does not help.
- Does the reverse apply: do the project's `Rules`, its venue or its host forbid taking money from the main payers in this lane?
- For `sponsors` and `vendors`: do the brands the project has in mind include any in a restricted sector (alcohol, cannabis and CBD, gambling, tobacco and vaping, adult)? If the profile says `Audience over the legal age: not measured`, the lane is at most `narrow` for those brands, with the condition "audience age share measured". Write it so that other brands are not held back by it: "Restricted-sector brands only with the audience age share measured; other brands without this condition."

### Eligible spending

- What will the money be spent on, line by line, according to `The need`?
- Which of those lines does this kind of money usually pay for, and which does it leave out, such as wages, equipment, debts or costs already paid?
- If the lane gives goods, services or credits instead of cash, which budget line would they replace? If none, they do not meet the need.
- Is this lane's income already counted in the budget, as vendor fees or ticket sales often are? Then it does not reduce the need. That does not close the lane, because the money still has to be raised. Its row must say that the money fills a budgeted line, which one and how much, and that every unsold unit adds to the gap.

### Time to cash

- Counting from today, how long do applying, the decision, the contract and the payment usually take together in this lane?
- Does that end before `Date needed`? If the need has several dates, which parts does it still reach?
- Is the money paid up front, or refunded after the project has spent its own? If refunded, who covers the gap?

## 3. Give each lane a result

| Result | When | Condition |
|---|---|---|
| `open` | It passes all four filters as things stand today. | `none` |
| `narrow` | It passes only if something stated is true or is done first. | Required |
| `closed` | At least one filter blocks it and no realistic condition would clear that in time. | `none` |

**Narrow** means the lane runs, but only inside its condition. The researcher will use the condition as a search limit, so write one that can be checked against a single lead: "Only funders that accept a company registered abroad" or "Only through a registered local partner that has agreed in writing by 2027/02/01". "May be difficult" is not a condition. If you cannot state one, the lane is not narrow.

A condition must be something the project can really do before the money is needed. If it needs a partner nobody has found yet, say so in the reason. It must never be a way of describing the project to get past a sector exclusion. An exclusion that covers the project closes the lane for those funders.

When you are unsure:

- If a missing profile fact would decide it, ask Justin, one question at a time, and record the answer in `facts.md` with the date.
- If he does not know, or it depends on rules that differ between funders, use `narrow` and make the condition the point each lead must prove.
- Do not mark a lane `open` to be encouraging, or `closed` because it looks like hard work.

Two kinds of row are `closed` without a filter blocking them: a lane that is not for this kind of project, and a lane Justin switched off or did not choose. Give that as the reason.

**A closed lane is a result, not a failure.** Report it plainly with its reason, and do not pad the list to make up for it. Knowing that a kind of money is out of reach saves weeks. If every lane is closed, say that, and say which single change would open the most useful one.

## 4. Save the table

Add this as the last section of `profile.md`, with one row for each of the six lanes, using the names in the files:

```
## Lanes

| Lane | Result | Reason | Condition |
|---|---|---|---|
```

`Reason` names the filter that decided the result and the fact behind it. For an open lane, name the filter that came closest to blocking it. For a lane whose income the budget already counts, add what the third filter asks for. Three rows from a made-up software app that needs money in five months:

```
| loans | open | Time to cash came closest: lenders usually decide within weeks, and the money is needed by 2027/05/31. The company is registered where it trades (fact 2). | none |
| grants | narrow | Eligible spending: the need is part development, part advertising (fact 9), and in my judgement public funds rarely pay for advertising. | Only grants that cover software development costs, for the development part of the need. |
| sponsors | closed | Not a lane for this kind of project. | none |
```

### Own-audience money

This is not a lane, and it gets no row in the table. Tickets, deposits, pre-orders and reward crowdfunding are money from the project's own buyers, so no funder can be researched and any amount would be a guess. It still matters, because it can arrive before other money does.

Go by what the profile says the project sells, and decide whether it could take money from its own buyers before `Date needed`: advance tickets, deposits, pre-orders or reward crowdfunding.

- **Apply the sector filter here too.** If there is a sector flag, the payment processor, ticketing platform and crowdfunding platform can each refuse it. For the ones the project already uses, read their own published rules, and give the link and quote. This is the one thing you may open on the web before the stop: it is not a search for funders, and nothing about the project goes into it. Do not look for other platforms yet. If you cannot read the rules, or no platform is chosen, say so.
- **Say if the budget already counts it.** Ticket or vendor income that is in the budget does not reduce the need. Taking it earlier only changes when it arrives.
- **Give no amount.**

Add one line under the table, never a row in it:

`Own-audience money: possible. Advance tickets could be sold from February (fact 12); the ticketing platform's rules allow licensed bars (link, quote). Justin: not asked`

The line starts `possible`, `not possible` or `not checked`, gives the reason, and ends with his answer: `Justin: yes, <date>`, `Justin: no, <date>` or `Justin: not asked`.

## 5. Stop for Justin's approval

This is the first of the run's three stops. Send him one message with these parts, in this order:

1. **Profile summary.** At most ten short lines: what it is, who applies and where it is registered, how much, for what, by when, sector flags, sending mailbox, sender name (add who it is only if the profile has a line "The sender is not the owner"), and anything still `Not known`. On a rerun, start with what changed since he last confirmed.
2. **Rules.** The whole list from the profile with its sources, not a summary. He is the only one who can spot a missing rule.
3. **Lanes.** The full table, closed lanes included. If `partners` is optional here, came out `open` or `narrow`, and he has not asked for it, add one line: "Partners is optional for a business and will not run unless you ask for it." Then two short parts under the table:
   - **Own-audience money:** the line from section 4, in plain words. If it is `possible`, say that you will look into it only if he asks for it. If he asked for only some other kinds of money, mention it and leave it there.
   - **Not searched:** equity investment, and loans from friends and family. This skill leaves them out on purpose. Name them so that he knows, and do not advise on them.
4. **One question:** "Is anything here wrong or missing, and do you confirm that these lanes run: <the open and narrow lanes>?" Leave out of this list an optional lane he has not asked for, so that a plain yes does not start it. If he asked for only some kinds of money, list only those, and say that the other lanes were tested but will not run this time. Leave their rows as tested.

Put the content in the message itself. A link to `profile.md` is not enough.

Then end your turn and wait. Only a clear yes from Justin to this message confirms it. Silence, an earlier general go-ahead, or an answer about something else does not.

When he replies:

- **He corrects something.** Update `profile.md`, and `facts.md` with the source `Justin, <date>`. Test again every lane the correction touches, except rows that record his own decision (see "Keep Justin's own decisions" below), show him what changed, and ask again. If there are leads on file, also do "When a corrected fact touches old leads" in `references/profile.md`.
- **He switches a lane off.** Set it to `closed` with the reason "Switched off by Justin, <date>" and the condition `none`.
- **He asks for the optional lane.** Keep its tested result and add "Chosen by Justin, <date>" to the reason. If it tested `closed`, treat it as the next case.
- **He wants a closed lane to run.** Ask what has changed or what you have wrong, then test it again with his answer. If it still tests `closed` and he still wants it, set it to `narrow`, with his instruction and date in the reason and the unsolved problem as the condition each lead must overcome.
- **He confirms.** First, if an optional lane is `open` or `narrow` and he has not asked for it, set it to `closed` with the reason "Optional, not chosen by Justin, <date>" and the condition `none`. Set his answer in the `Own-audience money` line: `yes` only if he asked for it, otherwise `no`, since a plain yes confirms the lanes and nothing else. Then add this line under the table as the last line of the file, with the current date and time, and start the research: `Confirmed by Justin: 2026/12/31 14:05`

Only `open` and `narrow` lanes run, and only those he asked for if he named some.

## When to skip the stop

On a rerun, skip the stop when `profile.md` is unchanged since Justin confirmed it and he is not asking for a closed lane. That is so when all four are true:

1. The file ends with a `Confirmed by Justin` line.
2. The file was not modified after the time on that line, allowing a few minutes for saving it.
3. The rerun check in `references/profile.md` found nothing to correct, and testing the time to cash filter again from today's date leaves every lane's result and condition the same. Leave out of that test the rows that record Justin's own decision (see below). Time passes even when the project stands still, and a lane that was open in spring can be too slow by summer.
4. This request does not name a lane whose row is `closed`.

Then tell Justin in one line that the profile and lanes are unchanged since that date and which lanes are running, and go on to the research without waiting.

If any of the four fails, or you cannot tell, delete the old `Confirmed by Justin` line if there is one, test the lanes again, update the table and make the full stop.

**When he asks for a closed lane,** test it again and make the full stop, even if the profile is unchanged. This includes a row that reads "Optional, not chosen by Justin" or "Switched off by Justin": his new request replaces that decision. For the optional lane, or one he switched off, put the tested result in the row and add "Chosen by Justin, <date>" to the reason. If it tests `closed`, say why at the stop, and follow "He wants a closed lane to run" above if he still wants it.

**Keep Justin's own decisions.** Unless he is asking for that lane now, do not test again a row whose reason records one: a lane he switched off, an optional lane he did not choose, or a `narrow` he set. Carry the row forward as it is, with its original date. If the facts behind it have changed, say so next to the lanes table, tell him what changed, and ask in the same message whether he wants to keep his decision. It stands until he changes it. An optional lane he chose earlier still counts as asked for, but its result is tested again like any other; keep "Chosen by Justin, <date>" in its reason.

The same goes for his answer in the `Own-audience money` line. If the line is missing because the profile is older than this step, that alone does not force the stop: put the question in the plan message at stop 2.
