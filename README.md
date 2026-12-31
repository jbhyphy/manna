# Manna

A Claude Code skill that finds money for one business or event and writes the asks.

It looks for grants, loans, programs, and for events sponsors, partners and vendors who buy a spot. A second model tries to knock out every lead. The owner gets a funding plan with amounts, deadlines, chances and gaps, picks from it, and gets an application or pitch for each pick, reviewed by a different model than the one that wrote it.

It prepares everything and never sends, submits or signs. It states no fact that is not in the project's facts list, never rewords a project to get past a funder's exclusion, and writes no draft for a funder that bans AI-written answers.

## Layout

- `SKILL.md`: the seven stages and three owner stops.
- `references/`: the briefs and file formats each stage reads.
- `scripts/`: lead validator, tracker and link check (Python standard library only).
- `tests/`: tests for the scripts. Run `python3 -m pytest tests -q`.
- `evals/`: an invented project and behaviour scenarios with recorded runs.

## Install

Clone it and link the folder into your Claude skills folder:

    ln -s "$(pwd)" ~/.claude/skills/manna

Then ask Claude to "find money for" a project. The briefs call the owner "Justin"; that is the person the skill was written for.

## Status

Script tests pass and the behaviour scenarios pass on an invented project. It has not yet been proven on live research or a full grant application.
