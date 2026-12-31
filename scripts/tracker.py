#!/usr/bin/env python3
"""Keep a project's tracker and answer "do we already know this name?".

Works on tracker.csv, rejected.csv and known.csv in one Funding folder, and ingest also on
the lead files and checker results under leads/.
"""
import argparse
import csv
import json
import os
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

from leadcheck import LANES, validate

COLUMNS = (
    "id", "name", "lane", "path", "amount_min", "amount_max", "currency", "deadline",
    "time_to_cash_days", "status", "last_action", "last_action_date", "draft_link", "lead_file",
)
REJECTED_COLUMNS = ("id", "name", "lane", "reason", "date")
STATUSES = (
    "found", "checked", "picked", "drafted", "approved", "sent", "replied", "won", "lost", "no_bid",
)
# The order a lead moves through. won and lost are both an end; no_bid is outside the order.
RANK = {status: i for i, status in enumerate(STATUSES[:-2])}
RANK.update(lost=RANK["won"])
VERDICTS = ("pass", "fail", "hold")
# Checked in this order; the first file holding the name is the answer.
KNOWN_FILES = (("tracker", "tracker.csv"), ("rejected", "rejected.csv"), ("known", "known.csv"))
LEGAL_FORMS = (
    "s r o", "s a", "llc", "inc", "ltd", "gmbh", "ug", "ag", "sro", "bv", "sa", "sarl", "co",
    "corp", "ev",
)
# Letters that Unicode does not split into a base letter and an accent.
PLAIN_LETTERS = str.maketrans({"ł": "l", "ø": "o", "đ": "d", "æ": "ae", "œ": "oe"})
# Punctuation that stands between two words, so it must not glue them together.
SEPARATORS = str.maketrans(dict.fromkeys(",&/_+", " "))


def normalize(name):
    """The form of a name used to decide whether two names are the same.

    Letters of non-Latin scripts are kept, so that such names do not all become empty.
    """
    text = unicodedata.normalize("NFKD", name.casefold().translate(PLAIN_LETTERS))
    kept = []
    for char in text.translate(SEPARATORS):
        # U+0300 to U+036F are the accents to strip. Other marks, such as Japanese
        # voicing marks, turn one word into another and stay.
        accent = "\u0300" <= char <= "\u036f"
        if char.isalnum() or (unicodedata.category(char).startswith("M") and not accent):
            kept.append(char)
        elif char.isspace() or unicodedata.category(char) == "Pd":
            kept.append(" ")
    result = " ".join("".join(kept).split())
    # Forms can be stacked ("Co., Ltd."). The space in the test means a name is never emptied.
    while True:
        for form in LEGAL_FORMS:
            if result.endswith(" " + form):
                result = result[: -len(form) - 1]
                break
        else:
            return result


def _read(path, standard):
    """Header, rows and encoding of a CSV file; an empty table if it does not exist.

    Raises ValueError rather than guess: a file read wrongly would report known names as new.
    """
    if not path.exists():
        return list(standard), [], "utf-8"
    encoding = "utf-8-sig" if path.read_bytes().startswith(b"\xef\xbb\xbf") else "utf-8"
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            table = [line for line in csv.reader(fh) if any(line)]
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError(f"{path}: cannot read, save it as UTF-8 CSV ({exc})") from exc
    if not table:
        return list(standard), [], encoding

    header, body = table[0], table[1:]
    if "name" not in header:
        raise ValueError(f'{path}: no "name" column (the file must be comma separated)')
    rows = []
    for line in body:
        if any(line[len(header):]):
            raise ValueError(f"{path}: row has more cells than there are columns: {line}")
        rows.append(line[: len(header)] + [""] * (len(header) - len(line)))
    # Spreadsheets often leave empty unnamed columns behind.
    keep = [i for i, column in enumerate(header) if column or any(row[i] for row in rows)]
    header = [header[i] for i in keep]
    if len(set(header)) != len(header):
        raise ValueError(f"{path}: two columns have the same name")
    return header, [dict(zip(header, (row[i] for i in keep))) for row in rows], encoding


def _write(path, header, rows, encoding, standard):
    """Replace a CSV file in one step, keeping its columns and adding missing standard ones."""
    header = header + [column for column in standard if column not in header]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with open(temp, "w", encoding=encoding, newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=header, restval="")
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, path)


def is_known(dir, name):
    """"tracker", "rejected" or "known" if the name is already on file, else None."""
    wanted = normalize(name)
    for place, filename in KNOWN_FILES:
        _, rows, _ = _read(Path(dir) / filename, ("name",))
        if wanted and any(normalize(row.get("name", "")) == wanted for row in rows):
            return place
    return None


def _lead(lead_path):
    """The lead record in a file, with the parts the tracker needs checked."""
    record = json.loads(Path(lead_path).read_text(encoding="utf-8-sig"))
    if not isinstance(record, dict) or not isinstance(record.get("gives", {}), dict):
        raise ValueError(f"{lead_path}: not a lead record")
    for field in ("id", "name", "lane"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise ValueError(f"{lead_path}: {field} is missing")
    if not normalize(record["name"]):
        raise ValueError(f"{lead_path}: name has no letters or digits")
    return record


def add(dir, lead_path):
    """Put a new lead in the tracker with status "found" and return its id."""
    record = _lead(lead_path)
    place = is_known(dir, record["name"])
    if place:
        raise ValueError(f"{record['name']!r} is already in {place}")
    path = Path(dir) / "tracker.csv"
    header, rows, encoding = _read(path, COLUMNS)
    if any(row.get("id") == record["id"] for row in rows):
        raise ValueError(f"id {record['id']!r} is already used in tracker")
    values = {**record, **record.get("gives", {}), "status": "found", "lead_file": str(lead_path)}
    for column in ("last_action", "last_action_date", "draft_link"):
        values[column] = ""
    rows.append({column: values.get(column) for column in COLUMNS})
    _write(path, header, rows, encoding, COLUMNS)
    return record["id"]


def _may_move(current, new):
    """Whether a status change needs no --force."""
    current = current.strip().lower()
    if current in ("", new) or new == "no_bid":
        return True
    # no_bid or a hand typed word has no place in the order, so leaving it needs --force.
    return current in RANK and RANK[new] >= RANK[current]


def set_status(dir, id, status, note=None, draft_link=None, force=False):
    """Change the status of one tracker row and record when and why.

    The note and draft link are kept as they are unless new ones are given.
    """
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r} (use one of {', '.join(STATUSES)})")
    path = Path(dir) / "tracker.csv"
    header, rows, encoding = _read(path, COLUMNS)
    matches = [row for row in rows if row.get("id") == id]
    if len(matches) != 1:
        problem = "unknown id" if not matches else "more than one row has id"
        raise ValueError(f"{problem} {id!r} in {path}")
    current = matches[0].get("status", "")
    if not force and not _may_move(current, status):
        raise ValueError(
            f"{id!r} is at {current!r}, moving it to {status!r} would go backwards "
            "(use --force if that is meant)"
        )
    matches[0].update(status=status, last_action_date=date.today().isoformat())
    if note is not None:
        matches[0]["last_action"] = note
    if draft_link is not None:
        matches[0]["draft_link"] = draft_link
    _write(path, header, rows, encoding, COLUMNS)


def _record_rejection(dir, record, reason):
    path = Path(dir) / "rejected.csv"
    header, rows, encoding = _read(path, REJECTED_COLUMNS)
    rows.append(
        {
            "id": record["id"],
            "name": record["name"],
            "lane": record["lane"],
            "reason": reason,
            "date": date.today().isoformat(),
        }
    )
    _write(path, header, rows, encoding, REJECTED_COLUMNS)


def _drop_row(dir, id):
    path = Path(dir) / "tracker.csv"
    header, rows, encoding = _read(path, COLUMNS)
    left = [row for row in rows if row.get("id") != id]
    if len(left) != len(rows):
        _write(path, header, left, encoding, COLUMNS)


def reject(dir, lead_path, reason, force=False):
    """Record a rejected lead and take the row with its id out of the tracker.

    A lead already picked or further is left alone unless forced.
    """
    record = _lead(lead_path)
    _, rows, _ = _read(Path(dir) / "tracker.csv", COLUMNS)
    for row in rows:
        status = row.get("status", "")
        in_play = status.strip().lower() not in ("", "found", "checked")
        if row.get("id") == record["id"] and in_play and not force:
            raise ValueError(
                f"{record['id']!r} is at {status!r} in the tracker, not rejecting it "
                "(use --force if that is meant)"
            )
    _record_rejection(dir, record, reason)
    _drop_row(dir, record["id"])


def _lane_folders(dir):
    """The folders under leads/, known lanes first and in their order."""
    folders = [p for p in Path(dir).glob("leads/*") if p.is_dir() and p.name[0] not in "_."]
    return sorted(folders, key=lambda p: (LANES.index(p.name) if p.name in LANES else len(LANES), p.name))


def _check_entries(folder, ids):
    """The check entries of these ids in one lane folder, by id.

    Raises ValueError for a check file that cannot be read.
    """
    path = folder / "_check.json"
    if not path.exists():
        return {}
    try:
        entries = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        raise ValueError(f"{path}: cannot read as JSON ({exc})") from exc
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise ValueError(f"{path}: not a list of objects")
    return {entry["id"]: entry for entry in entries if entry.get("id") in ids}  # the last one counts


def _row_values(record, lead_path):
    """The tracker columns that come from the lead record and its file."""
    values = {**record, **record.get("gives", {}), "lead_file": str(lead_path)}
    columns = (
        "name", "lane", "path", "amount_min", "amount_max", "currency", "deadline",
        "time_to_cash_days", "lead_file",
    )
    return {column: values.get(column) for column in columns}


def _change_found_row(dir, own, changes):
    """Update the tracker row of a lead at "found", or remove it if changes is None.

    The row is looked up again by id, and by name and lane in case two leads were given one id.
    The lead file stands in for a blank lane.
    """
    def key(row):
        place = row.get("lane") or row.get("lead_file") or ""
        return row.get("id"), row.get("name"), row.get("status"), place

    path = Path(dir) / "tracker.csv"
    header, rows, encoding = _read(path, COLUMNS)
    left = []
    for row in rows:
        if key(row) == key(own):
            if changes is None:
                continue
            row = {**row, **changes}
        left.append(row)
    _write(path, header, left, encoding, COLUMNS)


def _has_file(row, listed):
    """Whether the lead file named in a tracker row exists.

    listed has the last three parts of every file under leads/, as lead_file can be relative
    to another folder than the current one.
    """
    lead_file = row.get("lead_file") or ""
    return Path(lead_file).parts[-3:] in listed or os.path.isfile(lead_file)


def _own_row(rows, path, record, only_file, listed):
    """The tracker row of this very lead, or None.

    It has the lead's id, and its lead file or its name. As another lane can hold a copy with
    the same id and name, the lane must match too, unless the row has none or this is the only
    file with that id (a file moved by hand). A row with no lane that names another existing
    file belongs to that one. Of several, one past "found" is returned first, so that a pitched
    lead is not missed.
    """
    matches = [
        row for row in rows
        if row.get("id") == record["id"]
        and (
            Path(row.get("lead_file") or "").parts[-3:] == path.parts[-3:]
            or normalize(row.get("name", "")) == normalize(record["name"])
            and (only_file or row.get("lane") in (None, "", record["lane"]))
            and (row.get("lane") or not _has_file(row, listed))
        )
    ]
    matches.sort(key=_at_found)
    return matches[0] if matches else None


def _at_found(row):
    return row.get("status", "").strip().lower() == "found"


def _peek(path):
    """The record in a lead file that need not be valid, or {} if there is none to read."""
    try:
        record = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def _names(*records):
    """The normalized names in these records, corrections or rows, as far as they have one."""
    found = [record.get("name") for record in records if isinstance(record, dict)]
    return {normalize(name) for name in found if isinstance(name, str)} - {""}


def _uncorrectable(record, corrections):
    """Why this check entry cannot be applied at all, or None."""
    if corrections.get("lane", record.get("lane")) != record.get("lane"):
        return f"wrong lane: belongs in {corrections['lane']}"
    if corrections.get("id", record.get("id")) != record.get("id"):
        return "id cannot be corrected"
    return None


def _duplicate_of(reason):
    """The id named by a reason starting "Duplicate of", or None."""
    match = re.match(r"\s*Duplicate of\s+([a-z0-9-]+)", reason)
    return match[1] if match else None


def _correct(dir, item):
    """Merge the checker's corrections into the lead file, or hold the lead if they are not valid.

    A row at "found" gets them too, so that it can still be matched to the file by name.
    """
    path = item["path"]
    merged = {**item["record"], **item["corrections"]}
    if merged == item["record"]:
        return
    errors = validate(merged)
    if errors:
        item["verdict"] = "hold"
        item["reason"] = f"correction made the record invalid: {errors[0]}"
        return
    item["record"] = merged
    if item["verdict"] == "fail" and path.with_name(f"_{path.name}").exists():
        return  # it may have to stay where it is, and then a second run needs its old name too
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)
    if item["row"] is not None:
        _change_found_row(dir, item["row"], _row_values(merged, path))
        item["row"].update(name=merged["name"], lane=merged["lane"], lead_file=str(path))


def _settle_duplicates(items, aside, tracked):
    """Mark which leads stay and which lose, among those the checker called duplicates.

    Of two leads each marked a duplicate of the other, one stays: one that did not fail before
    one that did, then one with a tracker row, then the first. If an earlier run set one aside
    (aside has its id and the id it doubles), the other stays. If one is past "found" in the
    tracker (tracked, in the same form), the other loses.
    """
    ordered = sorted(items, key=lambda item: (item["verdict"] == "fail", item["row"] is None))
    for n, item in enumerate(ordered):
        double = _duplicate_of(item["reason"])
        item["stays"] = item["stays"] or (double, item["id"]) in aside
        item["loses"] = item["loses"] or (double, item["id"]) in tracked
        for other in ordered[n + 1 :]:
            mutual = (double, _duplicate_of(other["reason"])) == (other["id"], item["id"])
            if mutual and not item["loses"] and (other["id"], item["id"]) not in aside:
                item["stays"] = other["loses"] = True


def ingest(dir, ids):
    """Take the checker's results for these lead ids into the files, across all lanes at once.

    A lead already past "found" is never touched. For the rest the order is fixed: corrections,
    set aside, reject, add, so that a failed or doubled copy of an organisation never blocks or
    resets the good one. Running it again changes nothing.
    """
    dir = Path(dir)
    ids = list(dict.fromkeys(ids))
    out = {key: [] for key in ("added", "rejected", "set_aside", "held", "refused", "errors")}
    # Names of organisations with a copy that is not a fail: a fail of one is never rejected.
    undecided = set()

    def error(lead_id, message, *corrections):
        out["errors"].append({"id": lead_id, "error": message})
        undecided.update(_names(*corrections))

    # Read every table before the first write, so that a broken one stops the whole run.
    _, tracker, _ = _read(dir / "tracker.csv", COLUMNS)
    _, rejected, _ = _read(dir / "rejected.csv", REJECTED_COLUMNS)
    _read(dir / "known.csv", ("name",))
    rejected_names = _names(*rejected)
    folders = _lane_folders(dir)
    entries = {folder: _check_entries(folder, ids) for folder in folders}
    # Files are found by listing, so that an unchecked id never becomes part of a path.
    files = {folder: {p.stem: p for p in folder.glob("*.json") if p.name[0] != "."} for folder in folders}
    listed = {path.parts[-3:] for found in files.values() for path in found.values()}
    names = {
        path: _names(_peek(path))
        for found in files.values() for stem, path in found.items() if stem[0] != "_"
    }

    def on_disk(lead_id, folders):
        """The records of this id in these folders, set aside or not."""
        stems = (lead_id, f"_{lead_id}")
        return [_peek(files[folder][stem]) for folder in folders for stem in stems if stem in files[folder]]

    items = []
    # Names that are in the tracker, so that another copy under them is set aside.
    taken = set()
    # (id, the id it is a duplicate of), for files already set aside and for leads past "found".
    aside_duplicates, tracked_duplicates = set(), set()
    for lead_id in ids:
        checked = {folder: entries[folder][lead_id] for folder in folders if lead_id in entries[folder]}
        if not re.fullmatch(r"[a-z0-9-]+", lead_id) or lead_id == "check":  # _check.json is taken
            fields = (entry.get("corrected_fields") for entry in checked.values())
            error(lead_id, "not a usable lead id", *fields, *on_disk(lead_id, folders))
            continue
        # A lead past "found" whose file is gone may be any of the files with its id.
        lost = [
            row for row in tracker
            if row.get("id") == lead_id and row.get("lead_file")
            and not _at_found(row) and not _has_file(row, listed)
        ]
        active = [folder for folder in folders if lead_id in files[folder]]
        present = [folder for folder in folders if folder in active or f"_{lead_id}" in files[folder]]
        # The entry beside the file counts. One from a lane without the file is used only if the
        # file has none and there is no doubt which entry goes with which file.
        pairs = [(folder, folder) for folder in present if folder in checked]
        bare = [folder for folder in active or present if folder not in checked]
        strays = [folder for folder in checked if folder not in present]
        if len(bare) == len(strays) == 1:
            pairs.append((bare[0], strays[0]))
        if not any(folder in (active or present) for folder, _ in pairs):
            if not strays:
                message = "no check entry"
            elif not present:
                message = f"no lead file {strays[0] / lead_id}.json"
            else:
                message = "no check entry beside the lead file, and no single one to use from another lane"
            fields = (checked[folder].get("corrected_fields") for folder in strays)
            unchecked = [folder for folder in folders if folder not in checked]
            error(lead_id, message, *fields, *on_disk(lead_id, unchecked))

        for folder, source in pairs:
            entry = checked[source]
            verdict = entry.get("verdict")
            reason = entry.get("reason") or ""
            corrections = entry.get("corrected_fields") or {}
            if verdict not in VERDICTS or not isinstance(reason, str) or not isinstance(corrections, dict):
                message = f"bad check entry in {source / '_check.json'}"
                error(lead_id, message, corrections, *on_disk(lead_id, [folder]))
                continue
            path = files[folder].get(lead_id)
            record = _peek(path or files[folder][f"_{lead_id}"])
            blocked = _uncorrectable(record, corrections)
            if lost:
                status = lost[0].get("status", "").strip().lower()
                out["refused"].append({"id": lead_id, "where": f"tracker, status {status}"})
                taken.update(_names(record, corrections))
                tracked_duplicates.add((lead_id, _duplicate_of(reason)))
                continue
            if path is None:
                out["set_aside"].append({"id": lead_id, "why": "already set aside"})
                aside_duplicates.add((lead_id, _duplicate_of(reason)))
                if verdict != "fail" or blocked:
                    undecided.update(_names(record, corrections))
                continue
            try:
                record = _lead(path)
                if record["id"] != lead_id:
                    raise ValueError(f"{path}: the id inside is {record['id']!r}")
            except (OSError, ValueError) as exc:
                error(lead_id, str(exc), corrections)
                continue
            # The lead's own row is found before any correction, under the old name.
            row = _own_row(tracker, path, record, len(active) == 1, listed)
            if row is not None and not _at_found(row):
                # It has had its result or has been pitched: nothing about it changes.
                status = row.get("status", "").strip().lower()
                if status == "checked" and verdict == "pass" and {**record, **corrections} == record:
                    out["added"].append(lead_id)
                else:
                    out["refused"].append({"id": lead_id, "where": f"tracker, status {status}"})
                taken.update(_names(record, corrections))
                tracked_duplicates.add((lead_id, _duplicate_of(reason)))
                continue
            both = _names(record, corrections)
            if blocked:
                verdict, reason, corrections = "hold", blocked, {}
            items.append(
                {"id": lead_id, "path": path, "record": record, "verdict": verdict, "reason": reason,
                 "corrections": corrections, "names": both, "row": row, "stays": False, "loses": False}
            )

    # Two copies can match one row if it does not say which file it is for: a good one gets it.
    claimed = []
    for item in sorted(items, key=lambda item: item["verdict"] == "fail"):
        if any(item["row"] is row for row in claimed):
            item["row"] = None
        elif item["row"] is not None:
            claimed.append(item["row"])

    # 1. Corrections.
    for item in list(items):
        try:
            _correct(dir, item)
        except (OSError, ValueError) as exc:
            error(item["id"], str(exc), item["corrections"])
            items.remove(item)

    # Every lead file on disk is a copy to protect, unless it failed or its name is out already.
    failed = [item["path"] for item in items if item["verdict"] == "fail"]
    reported = {problem["id"] for problem in out["errors"]}
    for path, found in names.items():
        if not found and path.stem not in reported:
            error(path.stem, f"{path}: cannot read the name")
        if path not in failed and (path.stem in ids or not found & rejected_names):
            undecided.update(found)
    for item in items:
        item["name"] = normalize(item["record"]["name"])
        if item["verdict"] != "fail":
            undecided.update(item["names"])

    # 2. Set aside. A row at "found" goes if its lead failed or is the lesser of two duplicates.
    _settle_duplicates(items, aside_duplicates, tracked_duplicates)
    leaving = [item["row"] for item in items if item["verdict"] == "fail" or item["loses"]]
    staying = [row for row in tracker if not any(row is gone for gone in leaving)]
    used_ids = {row.get("id") for row in staying}
    taken |= _names(*staying)
    for item in items:
        if item["row"] in staying:
            taken.update(item["names"])

    first_pass = {}  # by name, the passing lead that gets the tracker row
    for item in items:
        why = None
        marked = item["reason"].lstrip().startswith("Duplicate of")
        replaceable = item["row"] is None or item["verdict"] == "fail"
        if item["loses"] or (marked and not item["stays"] and replaceable):
            why = item["reason"]
        elif item["verdict"] == "fail":
            if item["names"] & taken:
                why = "name already in the tracker"
            elif item["names"] & undecided:
                why = "failed copy of an organisation that has another copy that did not fail"
        elif item["row"] is None and item["name"] in taken:
            why = "name already in the tracker"
        elif item["row"] is None and item["verdict"] == "pass" and item["id"] not in used_ids:
            if first_pass.setdefault(item["name"], item) is item:
                used_ids.add(item["id"])
        item["why"] = why
    for item in items:
        if not item["why"] and item["verdict"] != "fail" and item["row"] is None:
            if first_pass.get(item["name"], item) is not item:
                item["why"] = "another passing lead in this run has the same name"

    for item in items:
        if not item["why"]:
            continue
        aside = item["path"].with_name(f"_{item['path'].name}")
        try:
            # The row goes first: if the rename then fails, a second run still sets aside.
            if item["row"] is not None:
                _change_found_row(dir, item["row"], None)
            if aside.exists():
                raise ValueError(f"{item['path']}: not set aside, {aside.name} already exists")
            os.replace(item["path"], aside)
        except (OSError, ValueError) as exc:
            error(item["id"], str(exc))
        else:
            out["set_aside"].append({"id": item["id"], "why": item["why"]})
    remaining = [item for item in items if not item["why"]]

    for item in remaining:
        if item["verdict"] == "hold":
            out["held"].append({"id": item["id"], "reason": item["reason"]})

    # 3. Reject. One line for each name, however many copies failed.
    for item in remaining:
        if item["verdict"] != "fail":
            continue
        try:
            if item["name"] not in rejected_names:
                _record_rejection(dir, item["record"], item["reason"])
                rejected_names.add(item["name"])
            if item["row"] is not None:
                _change_found_row(dir, item["row"], None)
        except (OSError, ValueError) as exc:
            error(item["id"], str(exc))
        else:
            out["rejected"].append(item["id"])

    # 4. Add.
    for item in remaining:
        if item["verdict"] != "pass":
            continue
        try:
            if item["row"] is not None:
                _change_found_row(dir, item["row"], _row_values(item["record"], item["path"]))
            else:
                place = is_known(dir, item["record"]["name"])
                if place:
                    out["refused"].append({"id": item["id"], "where": place})
                    continue
                add(dir, item["path"])
            set_status(dir, item["id"], "checked", item["reason"])
        except (OSError, ValueError) as exc:
            error(item["id"], str(exc))
        else:
            out["added"].append(item["id"])
    return out


def _deadline_order(row):
    """Dated rows first by date, then rolling, then unknown or anything unreadable."""
    value = row["deadline"].strip().lower()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return 0, date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    return (1 if value == "rolling" else 2), ""


def list_rows(dir, status=None, lane=None):
    """Tracker rows sorted by deadline.

    Each has "past" set for a deadline before today and "bad_date" for one that cannot be read.
    """
    _, rows, _ = _read(Path(dir) / "tracker.csv", COLUMNS)
    selected = []
    for row in rows:
        row = {**dict.fromkeys(COLUMNS, ""), **row}
        if status in (None, row["status"]) and lane in (None, row["lane"]):
            group, day = _deadline_order(row)
            row["past"] = group == 0 and day < date.today().isoformat()
            row["bad_date"] = group == 2 and row["deadline"].strip().lower() != "unknown"
            selected.append(row)
    return sorted(selected, key=_deadline_order)


def _table(rows):
    columns = ("id", "name", "lane", "status", "deadline", "amount_min", "amount_max", "currency")
    lines = [list(columns) + [""]]
    for row in rows:
        cells = [" ".join(row[column].split()) for column in columns]
        lines.append(cells + ["PAST" if row["past"] else "BAD DATE" if row["bad_date"] else ""])
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(line, widths)).rstrip() for line in lines)


def main(argv):
    parser = argparse.ArgumentParser(prog="tracker.py", description=__doc__)
    parser.add_argument("--dir", required=True, help="the project's Funding folder")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("known", help="is this name already on file?").add_argument("name")
    commands.add_parser("add", help="add a lead file to the tracker").add_argument("lead")
    cmd = commands.add_parser(
        "status",
        help="change a lead's status",
        description="Change a lead's status. The order is found, checked, picked, drafted, "
        "approved, sent, replied, won or lost; no_bid is allowed from any status. Moving "
        "backwards, or out of no_bid, needs --force.",
    )
    cmd.add_argument("id")
    cmd.add_argument("status", help=", ".join(STATUSES))
    cmd.add_argument("--note", help="replace the last action text (kept if not given)")
    cmd.add_argument("--draft-link", help="set the draft_link column")
    cmd.add_argument("--force", action="store_true", help="allow moving backwards")
    cmd = commands.add_parser(
        "reject",
        help="reject a lead file",
        description="Record a lead file in rejected.csv and remove the tracker row with its id. "
        "A lead at picked or later is refused without --force.",
    )
    cmd.add_argument("lead")
    cmd.add_argument("reason")
    cmd.add_argument("--force", action="store_true", help="reject even if picked or later")
    cmd = commands.add_parser(
        "ingest",
        help="take checker results into the files",
        description="Take the checker results for these lead ids, from every lane, in a fixed "
        "order: apply corrections, set aside duplicates (renamed to _<id>.json), reject fails, "
        "add passes as checked. A lane or id is never corrected: such a lead is held. A fail is "
        "set aside, not rejected, while another copy of the organisation has not failed, "
        "checked or not. A lead past found in the tracker is not touched. Safe to run again. "
        "Prints one JSON object with added, rejected, set_aside, held, refused and errors. Exit 0 "
        "if errors is empty, 1 if not, 2 if an input file cannot be read.",
    )
    cmd.add_argument("--ids", required=True, help="comma separated ids of the leads checked in this run")
    cmd = commands.add_parser("list", help="show the tracker by deadline")
    cmd.add_argument("--status", choices=STATUSES)
    cmd.add_argument("--lane")
    args = parser.parse_args(argv)

    try:
        if args.command == "known":
            place = is_known(args.dir, args.name)
            print(place or "new")
            return 0 if place else 1
        if args.command == "add":
            print(f"added {add(args.dir, args.lead)}")
        elif args.command == "status":
            set_status(args.dir, args.id, args.status, args.note, args.draft_link, args.force)
        elif args.command == "reject":
            reject(args.dir, args.lead, args.reason, args.force)
        elif args.command == "ingest":
            ids = [part.strip() for part in args.ids.split(",") if part.strip()]
            if not ids:
                parser.error("ingest: --ids needs at least one lead id")
            result = ingest(args.dir, ids)
            print(json.dumps(result, indent=2))
            return 1 if result["errors"] else 0
        else:
            print(_table(list_rows(args.dir, args.status, args.lane)))
    except (OSError, ValueError) as exc:
        print(f"tracker.py: {exc}", file=sys.stderr)
        # "known" uses exit 1 to mean "new", so a failure there must not look like it.
        # For "ingest", 1 means some leads had errors and 2 that nothing could be read.
        return 2 if args.command in ("known", "ingest") else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
