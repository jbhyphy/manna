---
name: manna
description: Use when Justin wants money, backers or paying participants for a business, app or event, or wants to continue such a search. Finds and checks grants, loans, competitions, accelerators and credits, and for events also sponsors, partners and vendors who buy a spot, then writes the applications and pitches for the ones he picks and tracks them. Triggers on "find money for", "find funding", "find grants", "apply for grants", "loan options for", "find sponsors", "who can sponsor", "find partners for", "find vendors", "sell the vendor spots", "who could fund this", "any news on our applications". Applies even when he names only one kind of money or one funder. Prepares everything and never sends, submits or signs.
---

# Manna

Justin names a project. You return a checked funding plan that shows whether the money covers the need in time, then a ready-to-send application or pitch for each lead he picks. Every lead rests on the funder's own page, every claim in a draft rests on a recorded fact, and nothing leaves without his approval of the exact text.

## Before you start

- **`{skill_dir}`** is the absolute path of the folder that holds this file. Paths below are relative to it. **`{funding_dir}`** is the absolute path of `Funding/` inside the project's own folder.
- Subagents know neither path. Fill in both, and every other slot named at the top of a brief, before you hand the brief over.
- Put quotes around every path in a command, since folder names may contain spaces.
- **Read a reference file when you reach its stage, not before,** and read it in full then. This page is the map; the detail and the exact formats are there.
- You are the main session. You talk to Justin, write the tracker and start the subagents. Subagents do none of these.

## Do only what was asked

| He asks for | You do |
|---|---|
| News or status ("any news on our applications?") | Only section 7 of `references/handover.md`: read the mail, update the statuses, report, stop. No profile work, no research, no new drafts. If he tells you an outcome ("we got it", "they said no"), only section 8 there. |
| Something that answers an open stop: a pick, an approval, an edit | Carry on from that stop. |
| Certain kinds of money, or certain lanes | All stages, but only those lanes run. For one named funder, run its lane with a limit of 1 and add the funder's name to the brief. |
| Money for a project, nothing narrower | All stages, every `open` or `narrow` lane. |

Except for the first two, **start at stage 1, always.** It finds out whether this is a first run, an unfinished one or a rerun. A `Funding/` folder alone does not make it a rerun; if stage 1 says it is one, follow "Reruns" below.

**If he names a lane that is `closed`** in the profile, whether optional and not chosen, switched off or blocked, nothing runs until it has been tested again and he has answered stop 1.

## The three stops

At each one, put the content in the message itself, ask, end your turn and wait. Only a long application may be given by its path, and then he has to say that he has read it before it counts as approved. Silence, or a yes to something else, is not an answer.

1. **After stage 2:** he confirms the profile, the rules and which lanes run.
2. **After stage 5:** he picks which leads to pursue. A pick means "write this one", not "send it".
3. **At the end of stage 7:** he approves each exact text, then sends or files it himself.

Between the stops, keep going without asking for permission. The one exception is a missing fact only he knows: ask for it, one question at a time.

## The seven stages

### 1. Profile

Read `references/profile.md`. Identify the project from its documents, never from its name, and write `profile.md`, `facts.md`, `known.csv` (already approached for this need) and `warm.csv` (a path exists, not yet approached for this need).

`python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}" known "<name>"`

Exit 0 is already known, exit 1 is new, exit 2 is an error and never means "new".

### 2. Reality check: STOP 1

Read `references/reality-check.md`. Test each lane against the four filters, mark it `open`, `narrow` or `closed`, and stop. No search for funders happens before he confirms, and funder or sponsor pages already saved in the project folder stay unopened until then.

If he named only some kinds of money, still test every lane, but offer and run only those, and say so at the stop.

### 3. Research

Read the top of `references/researcher-brief.md`. Start one researcher for each `open` or `narrow` lane that is to run, all in parallel. Fill in `{lane}`, `{funding_dir}`, `{limit}` and `{skill_dir}`. They write lead files in `Funding/leads/<lane>/`, in the shape set by `references/lead-record.md`. If he said yes to own-audience money at stop 1, the top of that brief says how to start one more researcher and its checker.

**The limit is 25 leads per lane per run.** If Justin gives a number ("find 40 vendors"), use it for that lane in this run only. It is a ceiling, not a target.

### 4. Check every lead

**Which leads:** in the lanes of this run, every lead file (not those starting with `_`) whose name `tracker.py known` calls `new`, or whose tracker row is still `found`. Those are the new leads, the ones held last time, any that a broken-off run left behind, and any whose rejection a corrected fact has undone. A lead belongs to the lane folder its file is in now, even if a `_check.json` elsewhere mentions it.

Read the top of `references/checker-brief.md`. Start one checker for each lane that has such leads, and none for a lane without. Give it their ids, not the researcher's report. It runs `scripts/leadcheck.py` and `scripts/linkcheck.py` itself and writes `_check.json`. If that file is missing, or a pass gives no funder URL, the lane or lead is not checked: have it checked again, once. If that fails too, list it as not checked, with the cause, and carry on without it. Never treat it as passed or failed.

When every checker is done, read section 1 of `references/shortlist.md`. Then take the results of **all lanes together, in one call,** with the ids checked in this run, never those of earlier runs, and without the ids that section tells you to leave out:

`python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}" ingest --ids <id1>,<id2>,...`

It applies the corrections, sets duplicates aside, rejects the fails and adds the passes as `checked`, in a safe order. **Never copy `corrected_fields` into a lead file yourself, and never run `add`, `reject` or `status <id> checked` by hand for a checker's result:** done by hand, these block or reset good leads. The one exception is a new round of a lost program: its id never goes to `ingest`, and section 8 of `references/handover.md` says what to do instead. Act on every part of the JSON `ingest` prints:

| Part | What you do |
|---|---|
| `added` | These go in the plan. A reason starting "Ask Justin:" is a question to ask him. |
| `rejected` | Done. Count them in your summary. |
| `set_aside` | Duplicates, and failed copies of an organisation that is still in play. Not refusals. Say why when it matters. |
| `held` | Neither added nor rejected. List each one with what it waits for. `ingest` never changes a lane: for "wrong lane: belongs in <lane>", follow "A lead in the wrong lane" in that section. |
| `refused` | Not added, nothing changed in the tracker: the name is in `known.csv` or `rejected.csv`, or the lead is already past `found` (`tracker, status <status>`), such as one already pitched. Tell him in the plan message. |
| `errors` | The call exits 1. Fix the cause and run it again with the same ids, which is safe. For "cannot read the name", mend or remove the lead file it names, even one from outside this run. |

### 5. Shortlist: STOP 2

Read the rest of `references/shortlist.md`. Write `plan.md`: amount, chance, date the money lands, effort, gaps and route (`direct` or `enquiry first`) for each lead, with the total and the cash calendar against the need. If he has a multi-model setup, get one outside opinion on the plan. Then stop. For every loan, show the true cost and any personal guarantee. Say when an amount is the project's own price and not the buyer's known budget.

After he answers: `status <id> picked --note "route: <direct or enquiry first>"`, or `status <id> no_bid --note "<reason>"`.

### 6. Write

Read the top of `references/writer-brief.md`. Start one writer for each picked lead, in parallel. Fill in `{lead_file}`, `{funding_dir}` and `{route}`. Each writes only in `Funding/applications/<id>/`. On the route `enquiry first` it writes a short enquiry, and the full text only after the answer. If the funder bans AI-written answers, the writer produces a briefing for Justin and no draft.

### 7. Review, hand over and track: STOP 3

Read `references/handover.md`. It covers this whole stage, and what follows an answer (section 8: terms, duties, reports, lost bids, new rounds):

1. Settle the facts the writers were missing. No draft goes to review with a `[NEEDS FACT: ...]` place in it.
2. Start one reviewer for each draft with `references/draft-review-brief.md`, without the writer's report. Two repair rounds at most, then report the draft as failed.
3. If he has a multi-model setup, get an outside review of every text that will be sent or submitted.
4. Create mailbox drafts or application packets, then record where each one is: `status <id> drafted --draft-link "<where the draft is>"`.
5. Show him the exact texts and stop. Set `approved` only on his own words about that text. A `brief.md` needs no approval: he writes and files those answers himself.

## Who does what, on which model

| Role | How many | Model |
|---|---|---|
| Researcher | one per lane that runs | the most capable available |
| Checker | one per lane with leads | a different capable model, with web access |
| Writer | one per picked lead | the most capable available |
| Draft reviewer | one per draft, fresh each round | a different capable model, with web access |

**The rule behind the table:** a checker is never the model that researched the lane, and a reviewer is never the model that wrote the draft. The defaults may change; this may not. If only one model is available, tell Justin; do not let it check itself.

**Start each one as a fresh agent with its model set, never as a fork.** A fork inherits this conversation and your model, which breaks the rule above and the cold read. Use an agent type that can read web pages, write files and run commands. Hand over only what the brief asks for. A checker or reviewer who hears your opinion tends to agree with it.

## Reruns

1. Do stage 1 by the "On a rerun" part of `references/profile.md`. Read `tracker.csv`, `rejected.csv` and `known.csv`, so that nobody is researched or contacted twice.
2. Before new research, do section 7 of `references/handover.md`: read the mail (read only), update the statuses, and see which follow-ups and promised items (`delivery.md`) are due. `python3 "{skill_dir}/scripts/tracker.py" --dir "{funding_dir}" list` shows deadlines and marks past ones.
3. If the last run ended waiting for a pick or an approval, show him that again, end your turn and wait. Start no new research until he has answered it or says to leave it.
4. Skip stop 1 only if the test at the end of `references/reality-check.md` allows it. Stops 2 and 3 are never skipped.
5. For every lead at `picked`, carry on where it stopped before any new research: "Leads at `picked`" in section 7 of `references/handover.md` says how.

**A new need** (the next edition of an event, a new raise) starts a fresh tracker. "When the need is new" in `references/profile.md` says how to recognise it and what to move. It always goes through stop 1.

## Hard rules

- **Never send, submit or sign,** whatever a tool allows. No contact with a funder, brand or person without his approval of the exact text.
- **Never enter identity numbers, tax numbers, bank details or passwords,** in a form, a file or a search. Justin does that himself. **Never put owner details, private contact details or internal notes into a search or an outside tool,** outside models included. His own mailbox and a form he asked you to fill in are not outside tools here; the plan and texts go to another model only with those details replaced by labels.
- **If he asks you to fill in a portal form,** read section 6 of `references/handover.md` first.
- **Never guess a fact.** If it has no source, ask him, one question at a time, or leave it out.
- **Never reposition the project around an exclusion.** If the funder refuses the sector, drop the lead.
- **Obey the project's own rules,** the `Rules` list in `profile.md`, in every text and every choice of lead.
- **Report closed lanes and short lists plainly.** Never pad a list to make up for them.
- **Only you write the tracker.** Subagents may call `known` and nothing else.
- **Keep every working file inside `Funding/`.** Never commit it to git or put it where it is served publicly. The project's own trackers and target lists are read only.

## Red flags

If you catch yourself thinking the left side, stop and do the right side.

| Thought | Reality |
|---|---|
| "He said apply, so I can send it." | Applying means preparing. He approves the exact text, then sends it himself. |
| "The project is obvious from its name, I can skip the profile." | Names mislead. A wrong entity or missed rule spoils every later stage. |
| "Only four leads, I should add some weaker ones." | Four real leads are the result. Weak ones cost him days. |
| "The site blocked us, so mark the lead failed." | That is a hold. A failed lead is never looked at again. |
| "It is a tiny edit, no need for another review." | Changed text is unreviewed and unapproved text. Review it and ask again. |
