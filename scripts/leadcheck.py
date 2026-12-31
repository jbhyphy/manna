#!/usr/bin/env python3
"""Validate lead record files. The record shape is in references/lead-record.md."""
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

LANES = ("grants", "loans", "programs", "sponsors", "partners", "vendors")
OUTREACH_LANES = ("sponsors", "partners", "vendors")
KINDS = ("cash", "in_kind", "credit", "loan")
CRITERION_STATUSES = ("met", "not_met", "unknown")
PATHS = ("warm", "ecosystem", "cold")
GUARANTEE = ("yes", "no", "unknown")
AI_ANSWERS = ("allowed", "banned", "unknown")
UNSOLICITED = ("yes", "no", "unknown")
TERMS = ("payment", "reports", "security", "clawback")
PLACEHOLDERS = ("tbd", "todo", "?", "n/a", "xxx", "placeholder")


def _text(errors, value, field):
    """A required string: present, not blank and not a placeholder."""
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}: must be a non-empty string")
    elif value.strip().lower() in PLACEHOLDERS:
        errors.append(f"{field}: placeholder value {value!r}")


def _choice(errors, value, field, allowed):
    if value not in allowed:
        errors.append(f"{field}: must be one of {', '.join(allowed)} (got {value!r})")


def _number(value):
    """A finite number. NaN and infinity, which JSON readers accept, are not amounts."""
    if isinstance(value, float):
        return math.isfinite(value)
    return isinstance(value, int) and not isinstance(value, bool)


def _iso_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _objects(errors, value, field):
    """A list of objects: yields (label, object) for each item that is one."""
    if not isinstance(value, list):
        errors.append(f"{field}: must be a list")
        return
    for i, item in enumerate(value):
        label = f"{field}[{i}]"
        if isinstance(item, dict):
            yield label, item
        else:
            errors.append(f"{label}: must be an object")


def _gives(errors, gives):
    if not isinstance(gives, dict):
        errors.append("gives: must be an object")
        return
    _choice(errors, gives.get("kind"), "gives.kind", KINDS)
    amount_set = False
    for key in ("amount_min", "amount_max"):
        if key not in gives:
            errors.append(f"gives.{key}: missing (use null if not known)")
        elif gives[key] is not None:
            amount_set = True
            if not _number(gives[key]):
                errors.append(f"gives.{key}: must be a number or null")
    currency = gives.get("currency")
    if amount_set and not (isinstance(currency, str) and re.fullmatch(r"[A-Za-z]{3}", currency)):
        errors.append("gives.currency: must be 3 letters when an amount is set")


def _loan_terms(errors, terms):
    if not isinstance(terms, dict):
        errors.append("loan_terms: required for loans, as an object")
        return
    for key in ("apr", "fees", "term_months", "collateral"):
        if not _number(terms.get(key)):
            _text(errors, terms.get(key), f"loan_terms.{key}")
    _choice(errors, terms.get("personal_guarantee"), "loan_terms.personal_guarantee", GUARANTEE)


def _funder_terms(errors, record):
    """The optional fields on how the funder works. Each is checked only when present."""
    if "notice_needed_days" in record:
        days = record["notice_needed_days"]
        whole = isinstance(days, int) and not isinstance(days, bool)
        if days is not None and not (whole and days >= 0):
            errors.append("notice_needed_days: must be an integer of 0 or more, or null")
    if "budget_cycle" in record:
        _text(errors, record["budget_cycle"], "budget_cycle")
    if "unsolicited" in record:
        _choice(errors, record["unsolicited"], "unsolicited", UNSOLICITED)
    if "terms" in record:
        terms = record["terms"]
        if not isinstance(terms, dict):
            errors.append("terms: must be an object")
            return
        for key, value in terms.items():
            if key in TERMS:
                _text(errors, value, f"terms.{key}")
            else:
                errors.append(f"terms.{key}: unknown key (use {', '.join(TERMS)})")


def validate(record):
    """Return every problem with a lead record. An empty list means it is valid."""
    if not isinstance(record, dict):
        return ["record: must be a JSON object"]
    errors = []
    lane = record.get("lane")
    outreach = lane in OUTREACH_LANES

    _text(errors, record.get("id"), "id")
    if isinstance(record.get("id"), str) and not re.fullmatch(r"[a-z0-9-]+", record["id"]):
        errors.append("id: must be a lowercase slug (a-z, 0-9, -)")
    for field in ("name", "country", "how_to_apply", "language"):
        _text(errors, record.get(field), field)
    _choice(errors, lane, "lane", LANES)
    _gives(errors, record.get("gives"))

    for label, item in _objects(errors, record.get("criteria"), "criteria"):
        _text(errors, item.get("text"), f"{label}.text")
        _choice(errors, item.get("status"), f"{label}.status", CRITERION_STATUSES)
        if item.get("status") in ("met", "not_met"):
            _text(errors, item.get("source_url"), f"{label}.source_url")
            _text(errors, item.get("quote"), f"{label}.quote")

    exclusions = record.get("sector_exclusions")
    if not isinstance(exclusions, list) or not all(isinstance(x, str) for x in exclusions):
        errors.append("sector_exclusions: must be a list of strings")

    deadline = record.get("deadline")
    if deadline not in ("rolling", "unknown") and not _iso_date(deadline):
        errors.append("deadline: must be YYYY-MM-DD, rolling or unknown")

    days = record.get("time_to_cash_days", "missing")
    if days is not None and (not isinstance(days, int) or isinstance(days, bool)):
        errors.append("time_to_cash_days: must be an integer or null")

    if not outreach:
        _text(errors, record.get("apply_url"), "apply_url")
    elif not isinstance(record.get("apply_url"), str):
        errors.append("apply_url: must be a string (may be empty)")

    _choice(errors, record.get("path"), "path", PATHS)
    if record.get("path") == "warm":
        _text(errors, record.get("intro_via"), "intro_via")

    if outreach:
        contact = record.get("contact")
        if not isinstance(contact, dict):
            errors.append(f"contact: required for {lane}, as an object")
        else:
            for key in ("name", "role", "channel", "found_via"):
                _text(errors, contact.get(key), f"contact.{key}")

    if outreach and not record.get("fit_evidence"):
        errors.append(f"fit_evidence: {lane} need at least one item")
    elif "fit_evidence" in record:
        for label, item in _objects(errors, record["fit_evidence"], "fit_evidence"):
            _text(errors, item.get("text"), f"{label}.text")
            _text(errors, item.get("source_url"), f"{label}.source_url")

    if lane == "loans":
        _loan_terms(errors, record.get("loan_terms"))

    _choice(errors, record.get("ai_written_answers"), "ai_written_answers", AI_ANSWERS)
    _funder_terms(errors, record)

    sources = record.get("sources")
    has_primary = False
    if not isinstance(sources, list) or not sources:
        errors.append("sources: must be a non-empty list")
    else:
        for label, item in _objects(errors, sources, "sources"):
            _text(errors, item.get("url"), f"{label}.url")
            if not _iso_date(item.get("checked")):
                errors.append(f"{label}.checked: must be YYYY-MM-DD")
            if not isinstance(item.get("primary"), bool):
                errors.append(f"{label}.primary: must be true or false")
            has_primary = has_primary or item.get("primary") is True

    verified = record.get("verified")
    if not isinstance(verified, bool):
        errors.append("verified: must be true or false")
    elif verified and not has_primary:
        errors.append("verified: must be false when no source is primary")

    return errors


def _lead_files(path):
    """A file as given, or every lead file under a folder.

    Names starting with "_" (checker output, set aside leads) or "." (hidden and macOS "._"
    files) are not leads, and neither is anything in a folder named that way.
    """
    if not path.is_dir():
        return [path]
    return sorted(
        p
        for p in path.rglob("*.json")
        if not any(part.startswith(("_", ".")) for part in p.relative_to(path).parts)
    )


def main(argv):
    if len(argv) != 1:
        print("usage: leadcheck.py <file.json | dir>", file=sys.stderr)
        return 2
    failed = False
    files = _lead_files(Path(argv[0]))
    if not files:
        print(f"{argv[0]}: no lead files found", file=sys.stderr)
    for file in files:
        try:
            errors = validate(json.loads(file.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            errors = [f"cannot read as JSON: {exc}"]
        for error in errors:
            print(f"{file}: {error}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
