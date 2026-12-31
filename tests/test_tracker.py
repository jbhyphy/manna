import csv
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from test_leadcheck import good
import tracker
from tracker import add, is_known, list_rows, normalize, reject, set_status

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "tracker.py"
COLUMNS = (
    "id,name,lane,path,amount_min,amount_max,currency,deadline,time_to_cash_days,"
    "status,last_action,last_action_date,draft_link,lead_file"
).split(",")


def lead(folder, name="Acme GmbH", lead_id="acme", deadline="2099-01-01", lane="grants"):
    record = {
        "id": lead_id,
        "name": name,
        "lane": lane,
        "path": "cold",
        "gives": {"kind": "cash", "amount_min": 1000, "amount_max": None, "currency": "EUR"},
        "deadline": deadline,
        "time_to_cash_days": 90,
    }
    file = folder / f"{lead_id}.json"
    file.write_text(json.dumps(record), encoding="utf-8")
    return file


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def run(folder, *args):
    def once():
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--dir", str(folder), *args], capture_output=True, text=True
        )

    result = once()
    if args[0] == "ingest":
        before = snapshot(folder)
        assert once().returncode == result.returncode and snapshot(folder) == before
    return result


def test_normalize_variants():
    assert normalize("Limitless Mfg LLC") == normalize("limitless-mfg") == normalize("LIMITLESS MFG.")


def test_normalize_accents():
    assert normalize("Šport Košice s.r.o.") == normalize("Sport Kosice")
    assert normalize("Łódź Øst") == normalize("Lodz Ost")


@pytest.mark.parametrize("form", "LLC Inc. Ltd GmbH UG AG sro s.r.o. BV SA SARL Co. Corp e.V.".split() + ["s. r. o."])
def test_normalize_legal_forms(form):
    assert normalize(f"Acme {form}") == "acme"


def test_normalize_keeps_what_is_not_a_trailing_form():
    assert normalize("Co") == "co"
    assert normalize("AG Works") == "ag works"
    assert normalize("Cisco") == "cisco"


def test_normalize_keeps_non_latin_names_apart():
    assert normalize("株式会社東京") != ""
    assert normalize("株式会社東京") != normalize("서울 문화재단")


def test_normalize_keeps_marks_that_change_the_word():
    assert normalize("ガス") != normalize("カス")


def test_add_then_known(tmp_path):
    assert add(tmp_path, lead(tmp_path)) == "acme"
    assert is_known(tmp_path, "ACME") == "tracker"
    assert is_known(tmp_path, "Other") is None
    path = tmp_path / "tracker.csv"
    assert path.read_text(encoding="utf-8").splitlines()[0] == ",".join(COLUMNS)
    [row] = read(path)
    assert row == {
        "id": "acme", "name": "Acme GmbH", "lane": "grants", "path": "cold",
        "amount_min": "1000", "amount_max": "", "currency": "EUR", "deadline": "2099-01-01",
        "time_to_cash_days": "90", "status": "found", "last_action": "",
        "last_action_date": "", "draft_link": "", "lead_file": str(tmp_path / "acme.json"),
    }


def test_add_refuses_duplicate(tmp_path):
    add(tmp_path, lead(tmp_path))
    second = lead(tmp_path, name="acme gmbh", lead_id="acme-2")
    with pytest.raises(ValueError, match="tracker"):
        add(tmp_path, second)
    result = run(tmp_path, "add", str(second))
    assert result.returncode == 1
    assert "tracker" in result.stderr
    assert len(read(tmp_path / "tracker.csv")) == 1


def test_add_refuses_an_id_already_used(tmp_path):
    add(tmp_path, lead(tmp_path))
    with pytest.raises(ValueError, match="id"):
        add(tmp_path, lead(tmp_path, name="Different Fund"))


def test_known_csv_blocks_add(tmp_path):
    (tmp_path / "known.csv").write_text("name,source\nAcme,mail\n", encoding="utf-8")
    with pytest.raises(ValueError, match="known"):
        add(tmp_path, lead(tmp_path))
    assert not (tmp_path / "tracker.csv").exists()


def test_reject_moves_and_blocks(tmp_path):
    file = lead(tmp_path)
    add(tmp_path, file)
    reject(tmp_path, file, "excludes our sector")
    assert read(tmp_path / "tracker.csv") == []
    assert is_known(tmp_path, "acme") == "rejected"
    assert read(tmp_path / "rejected.csv") == [
        {"id": "acme", "name": "Acme GmbH", "lane": "grants",
         "reason": "excludes our sector", "date": date.today().isoformat()}
    ]


def test_reject_a_lead_never_added(tmp_path):
    add(tmp_path, lead(tmp_path, name="Kept Fund", lead_id="kept"))
    reject(tmp_path, lead(tmp_path), "closed")
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["kept"]
    assert is_known(tmp_path, "Acme") == "rejected"


def test_status_change(tmp_path):
    add(tmp_path, lead(tmp_path))
    set_status(tmp_path, "acme", "picked", "chosen by owner")
    [row] = read(tmp_path / "tracker.csv")
    assert (row["status"], row["last_action"], row["last_action_date"]) == (
        "picked", "chosen by owner", date.today().isoformat()
    )


def test_bad_status(tmp_path):
    add(tmp_path, lead(tmp_path))
    with pytest.raises(ValueError, match="maybe"):
        set_status(tmp_path, "acme", "maybe")
    with pytest.raises(ValueError, match="nobody"):
        set_status(tmp_path, "nobody", "sent")
    assert run(tmp_path, "status", "acme", "maybe").returncode == 1
    assert run(tmp_path, "status", "nobody", "sent").returncode == 1
    assert read(tmp_path / "tracker.csv")[0]["status"] == "found"


def test_list_order_and_past(tmp_path):
    for i, deadline in enumerate(["unknown", "rolling", "2099-01-01", "2020-01-01"]):
        add(tmp_path, lead(tmp_path, name=f"Fund {i}", lead_id=f"fund-{i}", deadline=deadline))
    rows = list_rows(tmp_path)
    assert [r["deadline"] for r in rows] == ["2020-01-01", "2099-01-01", "rolling", "unknown"]
    assert [r["past"] for r in rows] == [True, False, False, False]


def test_list_filters(tmp_path):
    add(tmp_path, lead(tmp_path))
    add(tmp_path, lead(tmp_path, name="Bank", lead_id="bank", lane="loans"))
    set_status(tmp_path, "bank", "picked")
    assert [r["id"] for r in list_rows(tmp_path, lane="loans")] == ["bank"]
    assert [r["id"] for r in list_rows(tmp_path, status="found")] == ["acme"]
    assert list_rows(tmp_path, status="picked", lane="grants") == []


def test_hand_edited_file(tmp_path):
    path = tmp_path / "tracker.csv"
    path.write_bytes(
        "\ufeffname,owner_note,id,status,deadline\r\n"
        'Acme,"call Tuesday, early",acme,found,2020-01-01\r\n'
        "Beta,keep,beta,found,\r\n".encode("utf-8")
    )
    assert [r["id"] for r in list_rows(tmp_path)] == ["acme", "beta"]
    set_status(tmp_path, "acme", "sent", "mailed")
    header = path.read_text(encoding="utf-8-sig").splitlines()[0].split(",")
    assert header[:5] == ["name", "owner_note", "id", "status", "deadline"]
    assert sorted(header[5:]) == sorted(set(COLUMNS) - set(header[:5]))
    rows = read(path)
    assert [r["owner_note"] for r in rows] == ["call Tuesday, early", "keep"]
    assert rows[0]["status"] == "sent"
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")


def test_trailing_empty_columns_are_tolerated(tmp_path):
    (tmp_path / "tracker.csv").write_text("id,name,status,,\nacme,Acme,found,,\n", encoding="utf-8")
    set_status(tmp_path, "acme", "sent")
    assert read(tmp_path / "tracker.csv")[0]["name"] == "Acme"


@pytest.mark.parametrize(
    "content",
    [
        "id;name;status\nacme;Acme;found\n",  # spreadsheet saved with semicolons
        "Name,Source\nAcme,mail\n",  # no "name" column
        "name,source\nAcme,mail,stray\n",  # more cells than columns
    ],
)
def test_unreadable_file_is_an_error_not_new(tmp_path, content):
    (tmp_path / "known.csv").write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match="known.csv"):
        is_known(tmp_path, "Acme")
    result = run(tmp_path, "known", "Acme")
    assert result.returncode == 2
    assert result.stdout == ""


def test_wrong_encoding_is_an_error_not_new(tmp_path):
    (tmp_path / "known.csv").write_bytes("name,source\nM\u00fcller,mail\n".encode("latin-1"))
    result = run(tmp_path, "known", "Muller")
    assert result.returncode == 2
    assert "known.csv" in result.stderr


def test_awkward_text_round_trip(tmp_path):
    name = 'Müller, "Söhne" & Co'
    note = "first, second\nthird"
    add(tmp_path, lead(tmp_path, name=name))
    set_status(tmp_path, "acme", "replied", note)
    [row] = list_rows(tmp_path)
    assert (row["name"], row["last_action"]) == (name, note)
    assert is_known(tmp_path, name) == "tracker"


def test_cli_flow(tmp_path):
    funding = tmp_path / "Funding"
    file = lead(tmp_path, deadline="2020-01-01")
    result = run(funding, "known", "Acme")
    assert (result.returncode, result.stdout) == (1, "new\n")
    assert run(funding, "add", str(file)).returncode == 0
    result = run(funding, "known", "Acme")
    assert (result.returncode, result.stdout) == (0, "tracker\n")
    assert run(funding, "status", "acme", "picked", "--note", "yes").returncode == 0
    listing = run(funding, "list", "--status", "picked", "--lane", "grants").stdout
    assert "acme" in listing and "PAST" in listing
    assert run(funding, "reject", str(file), "closed").returncode == 1
    assert run(funding, "reject", str(file), "closed", "--force").returncode == 0
    assert run(funding, "known", "Acme").stdout == "rejected\n"
    assert "acme" not in run(funding, "list").stdout


def test_cli_add_bad_lead_file(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{}", encoding="utf-8")
    for path in (bad, tmp_path / "missing.json"):
        result = run(tmp_path, "add", str(path))
        assert result.returncode == 1
        assert "Traceback" not in result.stderr
    assert not (tmp_path / "tracker.csv").exists()


# --- normalize: separators and repeated legal forms


@pytest.mark.parametrize(
    "one,other",
    [
        ("Acme,Inc.", "Acme, Inc."),
        ("Smith&Co", "Smith & Co"),
        ("North/South", "North South"),
        ("North_South", "North South"),
        ("North+South", "North South"),
        ("Acme Co., Ltd.", "Acme"),
        ("Acme GmbH & Co", "Acme"),
    ],
)
def test_normalize_separators_and_stacked_forms(one, other):
    assert normalize(one) == normalize(other)


def test_normalize_never_drops_to_nothing():
    assert normalize("Co Ltd") == "co"
    assert normalize("AG & Co. Inc.") == "ag"


# --- status


def row_of(folder, lead_id="acme"):
    [row] = [r for r in read(folder / "tracker.csv") if r["id"] == lead_id]
    return row


@pytest.mark.parametrize(
    "first,then",
    [("sent", "found"), ("sent", "approved"), ("checked", "found"), ("won", "replied"), ("no_bid", "found")],
)
def test_status_refuses_backwards(tmp_path, first, then):
    add(tmp_path, lead(tmp_path))
    set_status(tmp_path, "acme", first, "as it was")
    with pytest.raises(ValueError, match="--force"):
        set_status(tmp_path, "acme", then, "new")
    result = run(tmp_path, "status", "acme", then)
    assert result.returncode == 1 and "--force" in result.stderr
    assert (row_of(tmp_path)["status"], row_of(tmp_path)["last_action"]) == (first, "as it was")
    assert run(tmp_path, "status", "acme", then, "--force").returncode == 0
    assert row_of(tmp_path)["status"] == then


@pytest.mark.parametrize("first,then", [("sent", "sent"), ("sent", "no_bid"), ("won", "lost"), ("found", "won")])
def test_status_allows_same_forward_and_no_bid(tmp_path, first, then):
    add(tmp_path, lead(tmp_path))
    set_status(tmp_path, "acme", first)
    set_status(tmp_path, "acme", then)
    assert row_of(tmp_path)["status"] == then


def test_status_guards_a_hand_typed_status(tmp_path):
    (tmp_path / "tracker.csv").write_text("id,name,status\nacme,Acme, Sent \n", encoding="utf-8")
    with pytest.raises(ValueError, match="--force"):
        set_status(tmp_path, "acme", "found")


def test_status_keeps_note_unless_given(tmp_path):
    add(tmp_path, lead(tmp_path))
    set_status(tmp_path, "acme", "picked", "chosen by owner")
    assert run(tmp_path, "status", "acme", "drafted").returncode == 0
    assert row_of(tmp_path)["last_action"] == "chosen by owner"
    assert row_of(tmp_path)["last_action_date"] == date.today().isoformat()
    assert run(tmp_path, "status", "acme", "drafted", "--note", "").returncode == 0
    assert row_of(tmp_path)["last_action"] == ""


def test_status_draft_link(tmp_path):
    add(tmp_path, lead(tmp_path))
    assert run(tmp_path, "status", "acme", "drafted", "--draft-link", "drafts/acme.md").returncode == 0
    assert row_of(tmp_path)["draft_link"] == "drafts/acme.md"
    assert run(tmp_path, "status", "acme", "approved").returncode == 0
    assert row_of(tmp_path)["draft_link"] == "drafts/acme.md"


# --- reject


@pytest.mark.parametrize("status", ["picked", "drafted", "approved", "sent", "replied", "won", "lost", "no_bid"])
def test_reject_refuses_a_lead_in_play(tmp_path, status):
    file = lead(tmp_path)
    add(tmp_path, file)
    set_status(tmp_path, "acme", status)
    with pytest.raises(ValueError, match="--force"):
        reject(tmp_path, file, "closed")
    result = run(tmp_path, "reject", str(file), "closed")
    assert result.returncode == 1 and "--force" in result.stderr
    assert row_of(tmp_path)["status"] == status
    assert not (tmp_path / "rejected.csv").exists()
    reject(tmp_path, file, "closed", force=True)
    assert read(tmp_path / "tracker.csv") == []


def test_reject_removes_by_id_never_by_name(tmp_path):
    add(tmp_path, lead(tmp_path, lead_id="acme-partners", lane="partners"))
    set_status(tmp_path, "acme-partners", "sent")
    reject(tmp_path, lead(tmp_path, lead_id="acme-sponsors", lane="sponsors"), "closed")
    assert row_of(tmp_path, "acme-partners")["status"] == "sent"


# --- list


def test_list_status_choices(tmp_path):
    result = run(tmp_path, "list", "--status", "maybe")
    assert result.returncode == 2 and "invalid choice" in result.stderr


@pytest.mark.parametrize("value", ["1/15/2026", "20260115", "2026-02-30", "soon", ""])
def test_list_shows_bad_date(tmp_path, value):
    (tmp_path / "tracker.csv").write_text(
        f"id,name,status,deadline\nbad,Bad,found,{value}\nroll,Roll,found,rolling\n"
        "unk,Unk,found,unknown\nday,Day,found,2099-01-01\n",
        encoding="utf-8",
    )
    assert [r["id"] for r in list_rows(tmp_path)] == ["day", "roll", "bad", "unk"]
    lines = run(tmp_path, "list").stdout.splitlines()
    assert [line.split()[0] for line in lines if line.endswith("BAD DATE")] == ["bad"]


# --- ingest


def put(folder, lane, lead_id="acme", name="Acme GmbH", **fields):
    record = {**good(lane), "id": lead_id, "name": name, **fields}
    path = folder / "leads" / lane / f"{lead_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def checks(folder, lane, *entries):
    path = folder / "leads" / lane / "_check.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(list(entries)), encoding="utf-8")


def entry(lead_id, verdict, reason="checked at source", **corrected):
    return {"id": lead_id, "verdict": verdict, "reason": reason, "corrected_fields": corrected}


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def twice(folder, ids):
    """Run ingest, check that a second run changes no byte, and give both results."""
    first = tracker.ingest(folder, ids)
    before = snapshot(folder)
    second = tracker.ingest(folder, ids)
    assert snapshot(folder) == before
    return first, second


def ingest(folder, ids):
    """The only way tests here run ingest, so that no case skips the second run."""
    return twice(folder, ids)[0]


def result_of(**filled):
    empty = {key: [] for key in ("added", "rejected", "set_aside", "held", "refused", "errors")}
    return {**empty, **filled}


def ids_of(items):
    return [item["id"] for item in items]


def test_ingest_adds_as_checked_and_rejects(tmp_path):
    path = put(tmp_path, "grants")
    put(tmp_path, "loans", "bank", "Bank")
    checks(tmp_path, "grants", entry("acme", "pass", "open to companies"))
    checks(tmp_path, "loans", entry("bank", "fail", "sector excluded"))
    assert ingest(tmp_path, ["acme", "bank"]) == result_of(added=["acme"], rejected=["bank"])
    [row] = read(tmp_path / "tracker.csv")
    assert (row["id"], row["status"], row["last_action"], row["lead_file"]) == (
        "acme", "checked", "open to companies", str(path),
    )
    [gone] = read(tmp_path / "rejected.csv")
    assert (gone["id"], gone["lane"], gone["reason"]) == ("bank", "loans", "sector excluded")


@pytest.mark.parametrize("partner_id", ["acme", "acme-partners"])
def test_ingest_failed_copy_does_not_lose_the_passing_one(tmp_path, partner_id):
    failed = put(tmp_path, "sponsors")
    put(tmp_path, "partners", partner_id, "Acme")
    checks(tmp_path, "sponsors", entry("acme", "fail", "no sponsorship budget"))
    checks(tmp_path, "partners", entry(partner_id, "pass"))
    out = ingest(tmp_path, list(dict.fromkeys(["acme", partner_id])))
    assert out["added"] == [partner_id]
    assert ids_of(out["set_aside"]) == ["acme"]
    assert out["rejected"] == out["errors"] == []
    assert not (tmp_path / "rejected.csv").exists()
    assert not failed.exists() and failed.with_name("_acme.json").exists()
    assert row_of(tmp_path, partner_id)["lane"] == "partners"


def test_ingest_keeps_the_first_pass_in_ids_order(tmp_path):
    put(tmp_path, "sponsors", "acme-s")
    put(tmp_path, "vendors", "acme-v", "Acme Inc.")
    checks(tmp_path, "sponsors", entry("acme-s", "pass"))
    checks(tmp_path, "vendors", entry("acme-v", "pass"))
    out = ingest(tmp_path, ["acme-v", "acme-s"])
    assert out["added"] == ["acme-v"] and ids_of(out["set_aside"]) == ["acme-s"]


def test_ingest_sets_aside_a_marked_duplicate(tmp_path):
    path = put(tmp_path, "grants", "twin", "Other Name")
    checks(tmp_path, "grants", entry("twin", "fail", "Duplicate of acme: same fund"))
    out = ingest(tmp_path, ["twin"])
    assert ids_of(out["set_aside"]) == ["twin"] and out["rejected"] == []
    assert not path.exists() and path.with_name("_twin.json").exists()
    assert not (tmp_path / "rejected.csv").exists()


@pytest.mark.parametrize("verdict", ["pass", "fail", "hold"])
def test_ingest_never_touches_a_name_already_tracked(tmp_path, verdict):
    add(tmp_path, lead(tmp_path, lead_id="acme-old", lane="partners"))
    set_status(tmp_path, "acme-old", "sent", "mailed on Monday")
    before = (tmp_path / "tracker.csv").read_bytes()
    path = put(tmp_path, "sponsors")
    checks(tmp_path, "sponsors", entry("acme", verdict))
    out = ingest(tmp_path, ["acme"])
    assert ids_of(out["set_aside"]) == ["acme"] and out["added"] == out["rejected"] == []
    assert not path.exists()
    assert (tmp_path / "tracker.csv").read_bytes() == before
    assert not (tmp_path / "rejected.csv").exists()


@pytest.mark.parametrize("verdict", ["pass", "fail"])
def test_ingest_leaves_its_own_tracked_lead_alone(tmp_path, verdict):
    path = put(tmp_path, "grants")
    add(tmp_path, path)
    set_status(tmp_path, "acme", "sent", "mailed")
    checks(tmp_path, "grants", entry("acme", verdict, "Duplicate of other"))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["acme"])
    assert out["refused"] == [{"id": "acme", "where": "tracker, status sent"}]
    assert snapshot(tmp_path) == before


@pytest.mark.parametrize("verdict,status", [("pass", "checked"), ("fail", None)])
def test_ingest_finishes_a_lead_left_at_found(tmp_path, verdict, status):
    add(tmp_path, put(tmp_path, "grants"))
    checks(tmp_path, "grants", entry("acme", verdict))
    ingest(tmp_path, ["acme"])
    assert [r["status"] for r in read(tmp_path / "tracker.csv")] == ([status] if status else [])


def test_ingest_ignores_entries_not_in_ids(tmp_path):
    old = put(tmp_path, "grants", "old", "Old Fund")
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("old", "pass", corrected_field="x"), entry("acme", "pass"))
    before = old.read_bytes()
    assert ingest(tmp_path, ["acme"])["added"] == ["acme"]
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["acme"]
    assert old.read_bytes() == before


def test_ingest_hold_changes_nothing(tmp_path):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "hold", "rules not out yet"))
    before = snapshot(tmp_path)
    assert ingest(tmp_path, ["acme"]) == result_of(held=[{"id": "acme", "reason": "rules not out yet"}])
    assert snapshot(tmp_path) == before


def test_ingest_applies_a_valid_correction(tmp_path):
    path = put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass", deadline="2027-05-05"))
    assert ingest(tmp_path, ["acme"])["added"] == ["acme"]
    assert json.loads(path.read_text(encoding="utf-8"))["deadline"] == "2027-05-05"
    assert row_of(tmp_path)["deadline"] == "2027-05-05"


def test_ingest_holds_an_invalid_correction(tmp_path):
    path = put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass", deadline="May"))
    before = path.read_bytes()
    out = ingest(tmp_path, ["acme"])
    [held] = out["held"]
    assert held["reason"].startswith("correction made the record invalid: deadline")
    assert out["added"] == []
    assert path.read_bytes() == before
    assert not (tmp_path / "tracker.csv").exists()


@pytest.mark.parametrize("filename,where", [("known.csv", "known"), ("rejected.csv", "rejected")])
def test_ingest_refuses_a_name_on_file(tmp_path, filename, where):
    (tmp_path / filename).write_text("name\nAcme\n", encoding="utf-8")
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass"))
    before = snapshot(tmp_path)
    assert ingest(tmp_path, ["acme"]) == result_of(refused=[{"id": "acme", "where": where}])
    assert snapshot(tmp_path) == before


def test_ingest_reports_an_id_taken_by_another_lead(tmp_path):
    put(tmp_path, "sponsors", name="First Org")
    put(tmp_path, "vendors", name="Second Org")
    checks(tmp_path, "sponsors", entry("acme", "pass"))
    checks(tmp_path, "vendors", entry("acme", "fail"))
    ingest(tmp_path, ["acme"])
    assert row_of(tmp_path)["name"] == "First Org"
    checks(tmp_path, "vendors", entry("acme", "pass"))
    (tmp_path / "rejected.csv").unlink()
    out = ingest(tmp_path, ["acme"])
    assert ids_of(out["errors"]) == ["acme"] and "already used" in out["errors"][0]["error"]


def test_ingest_stores_the_reason_unchanged(tmp_path):
    reason = 'Up to $50,000: "companies may apply", see `section 2`\nAsk Justin: revenue?'
    put(tmp_path, "grants")
    put(tmp_path, "loans", "bank", "Bank")
    checks(tmp_path, "grants", entry("acme", "pass", reason))
    checks(tmp_path, "loans", entry("bank", "fail", reason))
    ingest(tmp_path, ["acme", "bank"])
    assert row_of(tmp_path)["last_action"] == reason
    assert read(tmp_path / "rejected.csv")[0]["reason"] == reason


def test_ingest_errors(tmp_path):
    put(tmp_path, "grants", "unchecked", "Unchecked")
    put(tmp_path, "grants", "odd", "Odd")
    broken = put(tmp_path, "grants", "broken", "Broken")
    broken.write_text("{", encoding="utf-8")
    put(tmp_path, "grants")
    checks(
        tmp_path, "grants",
        entry("ghost", "pass"), entry("odd", "maybe"), entry("broken", "pass"), entry("acme", "pass"),
    )
    out = ingest(tmp_path, ["unchecked", "ghost", "odd", "broken", "acme"])
    assert ids_of(out["errors"]) == ["unchecked", "ghost", "odd", "broken"]
    assert out["added"] == ["acme"]


def test_ingest_twice_changes_nothing(tmp_path):
    put(tmp_path, "grants", "kept", "Kept Fund")
    put(tmp_path, "grants", "gone", "Gone Fund")
    put(tmp_path, "grants", "wait", "Wait Fund")
    put(tmp_path, "sponsors", "kept-copy", "Kept Fund")
    checks(
        tmp_path, "grants",
        entry("kept", "pass", deadline="2027-05-05"), entry("gone", "fail"), entry("wait", "hold"),
    )
    checks(tmp_path, "sponsors", entry("kept-copy", "fail"))
    ids = ["kept", "gone", "wait", "kept-copy"]
    first, second = twice(tmp_path, ids)
    for key in ("added", "rejected", "held", "refused", "errors"):
        assert second[key] == first[key]
    assert ids_of(second["set_aside"]) == ids_of(first["set_aside"]) == ["kept-copy"]


def test_ingest_cli(tmp_path):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass"))
    result = run(tmp_path, "ingest", "--ids", "acme, ghost")
    assert result.returncode == 1
    out = json.loads(result.stdout)
    assert out["added"] == ["acme"] and ids_of(out["errors"]) == ["ghost"]
    result = run(tmp_path, "ingest", "--ids", "acme")
    assert result.returncode == 0 and json.loads(result.stdout)["errors"] == []


@pytest.mark.parametrize("filename,content", [("leads/loans/_check.json", "{"), ("leads/loans/_check.json", "{}"), ("known.csv", "x;y\n")])
def test_ingest_unreadable_input_changes_nothing(tmp_path, filename, content):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass", deadline="2027-05-05"))
    bad = tmp_path / filename
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_text(content, encoding="utf-8")
    before = snapshot(tmp_path)
    result = run(tmp_path, "ingest", "--ids", "acme")
    assert result.returncode == 2 and result.stdout == ""
    assert "Traceback" not in result.stderr
    assert snapshot(tmp_path) == before


# --- ingest: undecided organisations, pitched leads


def failed_and_other(folder, name="Acme GmbH"):
    """A failing copy "a1" in sponsors and a second copy "a2" of the organisation in partners."""
    return put(folder, "sponsors", "a1"), put(folder, "partners", "a2", name)


def assert_shielded(folder, failed, out):
    assert "a1" in ids_of(out["set_aside"]) and out["rejected"] == []
    assert not (folder / "rejected.csv").exists()
    assert not failed.exists() and failed.with_name("_a1.json").exists()


def test_fail_is_not_rejected_while_a_copy_is_held(tmp_path):
    failed, _ = failed_and_other(tmp_path, "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "hold", "rules not out"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["held"]) == ["a2"]


def test_fail_is_not_rejected_while_a_correction_is_invalid(tmp_path):
    failed, _ = failed_and_other(tmp_path)
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "pass", deadline="May"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["held"]) == ["a2"]


def test_fail_is_not_rejected_beside_a_mistyped_verdict(tmp_path):
    failed, _ = failed_and_other(tmp_path)
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "PASS"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == ["a2"]


def test_fail_is_not_rejected_beside_a_lead_that_does_not_load(tmp_path):
    failed, other = failed_and_other(tmp_path)
    other.write_text(json.dumps({"id": "a2", "name": "Acme"}), encoding="utf-8")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "pass"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == ["a2"]


def test_fail_is_not_rejected_beside_a_lead_with_no_check_entry(tmp_path):
    failed, _ = failed_and_other(tmp_path)
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == ["a2"]


@pytest.mark.parametrize("verdict", ["pass", "fail"])
def test_fail_is_not_rejected_when_a_correction_cannot_be_written(tmp_path, verdict):
    failed, other = failed_and_other(tmp_path)
    other.with_name("a2.json.tmp").mkdir()  # the write of the correction fails
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", verdict, deadline="2027-05-05"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == ["a2"]


def test_fail_is_rejected_when_the_errored_name_cannot_be_read(tmp_path):
    _, other = failed_and_other(tmp_path)
    other.write_text("{", encoding="utf-8")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "pass"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert out["rejected"] == ["a1"] and ids_of(out["errors"]) == ["a2"]


@pytest.mark.parametrize("corrected", [{"name": "Renamed Fund"}, {"lane": "loans"}])
@pytest.mark.parametrize("verdict", ["pass", "fail"])
@pytest.mark.parametrize("status", ["checked", "sent"])
def test_correction_never_touches_a_pitched_lead(tmp_path, corrected, verdict, status):
    path = put(tmp_path, "grants", loan_terms=good("loans")["loan_terms"])
    add(tmp_path, path)
    set_status(tmp_path, "acme", status, "mailed")
    checks(tmp_path, "grants", entry("acme", verdict, **corrected))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["acme"])
    assert out == result_of(refused=[{"id": "acme", "where": f"tracker, status {status}"}])
    assert snapshot(tmp_path) == before


def test_hold_on_a_pitched_lead_is_refused(tmp_path):
    add(tmp_path, put(tmp_path, "grants"))
    set_status(tmp_path, "acme", "sent")
    checks(tmp_path, "grants", entry("acme", "hold"))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["acme"])
    assert out == result_of(refused=[{"id": "acme", "where": "tracker, status sent"}])
    assert snapshot(tmp_path) == before


def test_pitched_row_is_found_by_its_lead_file(tmp_path):
    path = put(tmp_path, "grants")
    add(tmp_path, path)
    set_status(tmp_path, "acme", "sent")
    put(tmp_path, "grants", name="Renamed Fund")  # the file was edited after the pitch
    checks(tmp_path, "grants", entry("acme", "fail"))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["acme"])
    assert ids_of(out["refused"]) == ["acme"] and snapshot(tmp_path) == before


@pytest.mark.parametrize("verdict", ["pass", "hold"])
@pytest.mark.parametrize("second_id", ["a2", "a1"])
def test_good_copy_is_kept_when_the_one_at_found_fails(tmp_path, verdict, second_id):
    failed = put(tmp_path, "sponsors", "a1")
    add(tmp_path, failed)
    put(tmp_path, "partners", second_id, "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry(second_id, verdict))
    out = ingest(tmp_path, list(dict.fromkeys(["a1", second_id])))
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["set_aside"]) == ["a1"]
    rows = [] if not (tmp_path / "tracker.csv").exists() else read(tmp_path / "tracker.csv")
    if verdict == "pass":
        assert out["added"] == [second_id]
        assert [(r["id"], r["lane"], r["status"]) for r in rows] == [(second_id, "partners", "checked")]
    else:
        assert ids_of(out["held"]) == [second_id] and rows == []


def test_normalize_spaced_sa():
    assert normalize("Petrobras S/A") == normalize("Petrobras SA") == "petrobras"


@pytest.mark.parametrize("ids", ["", " , "])
def test_ingest_cli_needs_ids(tmp_path, ids):
    result = run(tmp_path, "ingest", "--ids", ids)
    assert result.returncode == 2 and result.stdout == "" and "--ids" in result.stderr


def test_correction_refreshes_a_row_left_at_found(tmp_path):
    path = put(tmp_path, "grants")
    add(tmp_path, path)
    gives = {"kind": "cash", "amount_min": 5, "amount_max": 9, "currency": "USD"}
    checks(tmp_path, "grants", entry(
        "acme", "pass", deadline="2027-05-05", name="Acme Fund", path="warm",
        intro_via="a friend", gives=gives, time_to_cash_days=7,
    ))
    out = ingest(tmp_path, ["acme"])
    assert out["added"] == ["acme"]
    row = row_of(tmp_path)
    columns = ("status", "name", "path", "amount_min", "amount_max", "currency", "deadline", "time_to_cash_days")
    assert [row[c] for c in columns] == ["checked", "Acme Fund", "warm", "5", "9", "USD", "2027-05-05", "7"]


@pytest.mark.parametrize("verdict", ["pass", "fail", "hold"])
def test_mutual_duplicates_keep_the_first_in_ids_order(tmp_path, verdict):
    second = put(tmp_path, "sponsors", "a1")
    first = put(tmp_path, "partners", "a2", "Acme")
    checks(tmp_path, "sponsors", entry("a1", verdict, "Duplicate of a2: same firm"))
    checks(tmp_path, "partners", entry("a2", verdict, "Duplicate of a1: same firm"))
    out = ingest(tmp_path, ["a2", "a1"])
    assert ids_of(out["set_aside"]) == ["a1"]
    assert first.exists() and not second.exists()
    key = {"pass": "added", "fail": "rejected", "hold": "held"}[verdict]
    assert (ids_of(out[key]) if key == "held" else out[key]) == ["a2"]


def test_mutual_duplicates_never_reject_beside_a_pass(tmp_path):
    put(tmp_path, "sponsors", "a1")
    put(tmp_path, "partners", "a2", "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail", "Duplicate of a2"))
    checks(tmp_path, "partners", entry("a2", "pass", "Duplicate of a1"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert out["added"] == ["a2"] and ids_of(out["set_aside"]) == ["a1"] and out["rejected"] == []


# --- ingest: lane and id are never corrected


@pytest.mark.parametrize("verdict", ["pass", "fail", "hold"])
@pytest.mark.parametrize("at_found", [True, False])
@pytest.mark.parametrize("corrected,note", [
    ({"lane": "loans"}, "wrong lane: belongs in loans"),
    ({"id": "renamed"}, "id cannot be corrected"),
])
def test_lane_and_id_corrections_are_held(tmp_path, verdict, at_found, corrected, note):
    path = put(tmp_path, "grants", loan_terms=good("loans")["loan_terms"])
    if at_found:
        add(tmp_path, path)
    checks(tmp_path, "grants", entry("acme", verdict, deadline="2027-05-05", **corrected))
    before = snapshot(tmp_path)
    assert ingest(tmp_path, ["acme"]) == result_of(held=[{"id": "acme", "reason": note}])
    assert snapshot(tmp_path) == before


def test_unchanged_lane_and_id_do_not_block_other_corrections(tmp_path):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass", lane="grants", id="acme", name="Acme Fund"))
    assert ingest(tmp_path, ["acme"])["added"] == ["acme"]
    assert row_of(tmp_path)["name"] == "Acme Fund"


def test_wrong_lane_copy_shields_a_failed_one(tmp_path):
    failed, _ = failed_and_other(tmp_path)
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "fail", lane="vendors"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert out["held"] == [{"id": "a2", "reason": "wrong lane: belongs in vendors"}]


# --- ingest: which check entry counts


def test_entry_beside_the_file_wins(tmp_path):
    path = put(tmp_path, "loans")  # moved here by hand from grants
    checks(tmp_path, "grants", entry("acme", "hold", lane="loans"))
    checks(tmp_path, "loans", entry("acme", "pass", "fresh"))
    assert ingest(tmp_path, ["acme"]) == result_of(added=["acme"])
    row = row_of(tmp_path)
    assert (row["lane"], row["last_action"], row["lead_file"]) == ("loans", "fresh", str(path))


def test_entry_beside_a_set_aside_file_wins(tmp_path):
    path = put(tmp_path, "loans")
    path.rename(path.with_name("_acme.json"))
    checks(tmp_path, "grants", entry("acme", "pass"))
    checks(tmp_path, "loans", entry("acme", "fail"))
    assert ingest(tmp_path, ["acme"]) == result_of(set_aside=[{"id": "acme", "why": "already set aside"}])


def test_entry_of_another_lane_is_used_when_there_is_no_other(tmp_path):
    put(tmp_path, "loans")
    checks(tmp_path, "grants", entry("acme", "pass", lane="loans"))
    assert ingest(tmp_path, ["acme"]) == result_of(added=["acme"])


def test_two_entries_in_other_lanes_are_not_guessed_between(tmp_path):
    put(tmp_path, "loans")
    checks(tmp_path, "grants", entry("acme", "pass"))
    checks(tmp_path, "programs", entry("acme", "fail"))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["acme"])
    assert ids_of(out["errors"]) == ["acme"] and snapshot(tmp_path) == before


def test_entry_of_a_copy_is_not_used_for_an_unchecked_one(tmp_path):
    failed = put(tmp_path, "sponsors", "a1")
    other = put(tmp_path, "partners", "a1", "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    out = ingest(tmp_path, ["a1"])
    assert_shielded(tmp_path, failed, out)
    assert other.exists()


@pytest.mark.parametrize("status", ["found", "sent"])
def test_tracked_lead_moved_by_hand_keeps_its_row(tmp_path, status):
    old = put(tmp_path, "grants")
    add(tmp_path, old)
    set_status(tmp_path, "acme", status)
    old.unlink()
    path = put(tmp_path, "loans")
    checks(tmp_path, "loans", entry("acme", "pass"))
    out = ingest(tmp_path, ["acme"])
    assert path.exists()
    row = row_of(tmp_path)
    if status == "found":
        assert out == result_of(added=["acme"])
        assert (row["status"], row["lane"], row["lead_file"]) == ("checked", "loans", str(path))
    else:
        assert out == result_of(refused=[{"id": "acme", "where": "tracker, status sent"}])
        assert row["status"] == "sent"


# --- ingest: copies that are not decided


@pytest.mark.parametrize("has_entry", [True, False])
@pytest.mark.parametrize("bad_id", ["a_2", "A2"])
def test_fail_is_not_rejected_beside_an_unusable_id(tmp_path, bad_id, has_entry):
    failed = put(tmp_path, "sponsors", "a1")
    put(tmp_path, "partners", bad_id, "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", *([entry(bad_id, "pass")] if has_entry else []))
    out = ingest(tmp_path, ["a1", bad_id])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == [bad_id]


@pytest.mark.parametrize("lane", ["partners", "sponsors"])
@pytest.mark.parametrize("at_found", [True, False])
def test_fail_is_not_rejected_beside_a_file_outside_the_batch(tmp_path, at_found, lane):
    failed = put(tmp_path, "sponsors", "a1")
    if at_found:
        add(tmp_path, failed)
    other = put(tmp_path, lane, "a2", "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    out = ingest(tmp_path, ["a1"])
    assert_shielded(tmp_path, failed, out)
    assert other.exists() and out["errors"] == []
    assert not at_found or read(tmp_path / "tracker.csv") == []


def test_set_aside_file_outside_the_batch_does_not_shield(tmp_path):
    put(tmp_path, "sponsors", "a1")
    put(tmp_path, "partners", "_a2", "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    assert ingest(tmp_path, ["a1"]) == result_of(rejected=["a1"])


def test_unreadable_file_outside_the_batch_is_reported(tmp_path):
    put(tmp_path, "sponsors", "a1")
    put(tmp_path, "partners", "a2").write_text("{", encoding="utf-8")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    out = ingest(tmp_path, ["a1"])
    assert ids_of(out["errors"]) == ["a2"] and out["rejected"] == ["a1"]


def test_id_with_path_or_glob_characters_reaches_no_file(tmp_path):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("../grants/acme", "pass"), entry("*", "pass"))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["../grants/acme", "*"])
    assert ids_of(out["errors"]) == ["../grants/acme", "*"] and snapshot(tmp_path) == before


def test_held_copy_of_a_passing_lead_is_set_aside(tmp_path):
    held, _ = failed_and_other(tmp_path)
    checks(tmp_path, "sponsors", entry("a1", "hold"))
    checks(tmp_path, "partners", entry("a2", "pass"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert out["added"] == ["a2"] and ids_of(out["set_aside"]) == ["a1"] and not held.exists()


# --- ingest: rows at found, duplicates, names of set aside files


@pytest.mark.parametrize("columns", ["id,name,lane,status", "id,name,status"])
@pytest.mark.parametrize("second_id", ["a1", "a2"])
@pytest.mark.parametrize("corrected", [{}, {"name": "Acme Holding"}])
def test_found_row_is_dropped_in_a_hand_made_tracker(tmp_path, columns, second_id, corrected):
    row = {"id": "a1", "name": "Acme GmbH", "lane": "sponsors", "status": "found"}
    first = {"id": "z", "name": "Zed", "lane": "sponsors", "status": "found"}
    lines = [columns] + [",".join(r[c] for c in columns.split(",")) for r in (first, row)]
    (tmp_path / "tracker.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    failed = put(tmp_path, "sponsors", "a1")
    put(tmp_path, "sponsors", "z", "Zed")
    put(tmp_path, "partners", second_id, "Acme")
    # whichever row goes first, the file is rewritten with every column before the second goes
    checks(tmp_path, "sponsors", entry("z", "fail"), entry("a1", "fail", **corrected))
    checks(tmp_path, "partners", entry(second_id, "pass"))
    out = ingest(tmp_path, list(dict.fromkeys(["z", "a1", second_id])))
    assert out["rejected"] == ["z"] and out["added"] == [second_id] and out["errors"] == []
    assert not failed.exists() and [r["id"] for r in read(tmp_path / "rejected.csv")] == ["z"]
    rows = read(tmp_path / "tracker.csv")
    assert [(r["id"], r["lane"], r["status"]) for r in rows] == [(second_id, "partners", "checked")]


def test_two_found_rows_one_fails(tmp_path):
    for lane, lead_id in (("sponsors", "a1"), ("partners", "a2")):
        put(tmp_path, lane, lead_id)
    (tmp_path / "tracker.csv").write_text(
        "id,name,lane,status\na1,Acme,sponsors,found\na2,Acme,partners,sent\n", encoding="utf-8"
    )
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "fail"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert ids_of(out["set_aside"]) == ["a1"] and ids_of(out["refused"]) == ["a2"]
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["a2"]
    assert not (tmp_path / "rejected.csv").exists()


@pytest.mark.parametrize("name", ["Acme", "Acme Foundation"])
@pytest.mark.parametrize("tracked,status", [
    (["a1"], "found"), (["a1", "a2"], "found"), (["a1"], "checked"),
])
def test_mutual_duplicates_keep_the_tracked_one(tmp_path, name, tracked, status):
    paths = dict(zip(("a1", "a2"), failed_and_other(tmp_path, name)))
    rows = [f"{i},{'Acme' if i == 'a1' else name},{paths[i].parent.name},found" for i in tracked]
    (tmp_path / "tracker.csv").write_text("\n".join(["id,name,lane,status", *rows]) + "\n", encoding="utf-8")
    set_status(tmp_path, "a1", status)
    checks(tmp_path, "sponsors", entry("a1", "pass", "Duplicate of a2"))
    checks(tmp_path, "partners", entry("a2", "pass", "Duplicate of a1"))
    ids = ["a2", "a1"] if len(tracked) == 1 else ["a1", "a2"]
    out = ingest(tmp_path, ids)
    assert out["added"] == ["a1"] and ids_of(out["set_aside"]) == ["a2"] and out["errors"] == []
    assert [(r["id"], r["status"]) for r in read(tmp_path / "tracker.csv")] == [("a1", "checked")]


def test_mutual_duplicate_at_found_loses_to_one_already_checked(tmp_path):
    failed_and_other(tmp_path, "Acme Foundation")
    (tmp_path / "tracker.csv").write_text(
        "id,name,lane,status\na1,Acme,sponsors,checked\na2,Acme Foundation,partners,found\n",
        encoding="utf-8",
    )
    checks(tmp_path, "sponsors", entry("a1", "pass", "Duplicate of a2"))
    checks(tmp_path, "partners", entry("a2", "pass", "Duplicate of a1"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert out["added"] == ["a1"] and ids_of(out["set_aside"]) == ["a2"]
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["a1"]


def test_mutual_duplicate_at_found_that_fails_gives_way_to_a_pass(tmp_path):
    failed, _ = failed_and_other(tmp_path, "Acme Foundation")
    add(tmp_path, failed)
    checks(tmp_path, "sponsors", entry("a1", "fail", "Duplicate of a2"))
    checks(tmp_path, "partners", entry("a2", "pass", "Duplicate of a1"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert_shielded(tmp_path, failed, out)
    assert out["added"] == ["a2"]
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["a2"]


@pytest.mark.parametrize("at_found", [True, False])
def test_setting_aside_never_overwrites(tmp_path, at_found):
    failed, _ = failed_and_other(tmp_path)
    if at_found:
        add(tmp_path, failed)
    older = put(tmp_path, "sponsors", "_a1", "Older")
    kept = older.read_bytes(), failed.read_bytes()
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry("a2", "pass"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert (older.read_bytes(), failed.read_bytes()) == kept
    [problem] = out["errors"]
    assert problem["id"] == "a1" and "_a1.json already exists" in problem["error"]
    assert out["added"] == ["a2"] and out["set_aside"] == out["rejected"] == []
    assert [r["id"] for r in read(tmp_path / "tracker.csv")] == ["a2"]


@pytest.mark.parametrize("at_found", [True, False])
@pytest.mark.parametrize("second_id", ["a1", "a2"])
def test_two_failed_copies_give_one_rejected_line(tmp_path, second_id, at_found):
    first = put(tmp_path, "sponsors", "a1")
    if at_found:
        add(tmp_path, first)
    put(tmp_path, "partners", second_id, "Acme")
    checks(tmp_path, "sponsors", entry("a1", "fail"))
    checks(tmp_path, "partners", entry(second_id, "fail"))
    out = ingest(tmp_path, list(dict.fromkeys(["a1", second_id])))
    assert out == result_of(rejected=["a1", second_id])
    assert len(read(tmp_path / "rejected.csv")) == 1
    assert not at_found or read(tmp_path / "tracker.csv") == []


def test_failed_duplicate_left_at_found_is_set_aside(tmp_path):
    failed = put(tmp_path, "sponsors", "a1")
    add(tmp_path, failed)
    checks(tmp_path, "sponsors", entry("a1", "fail", "Duplicate of other"))
    out = ingest(tmp_path, ["a1"])
    assert_shielded(tmp_path, failed, out)
    assert read(tmp_path / "tracker.csv") == []


def test_held_duplicate_at_found_keeps_its_row_beside_a_pass(tmp_path):
    held, _ = failed_and_other(tmp_path, "Acme Foundation")
    add(tmp_path, held)
    checks(tmp_path, "sponsors", entry("a1", "hold", "Duplicate of a2"))
    checks(tmp_path, "partners", entry("a2", "pass"))
    out = ingest(tmp_path, ["a1", "a2"])
    assert out["added"] == ["a2"] and ids_of(out["held"]) == ["a1"] and held.exists()


def test_renamed_held_lead_keeps_its_row_in_a_hand_made_tracker(tmp_path):
    path = put(tmp_path, "grants")
    (tmp_path / "tracker.csv").write_text("id,name,status\nacme,Acme,found\n", encoding="utf-8")
    checks(tmp_path, "grants", entry("acme", "hold", name="Renamed Fund"))
    assert ids_of(ingest(tmp_path, ["acme"])["held"]) == ["acme"]
    row = row_of(tmp_path)
    assert (row["name"], row["status"], row["lead_file"]) == ("Renamed Fund", "found", str(path))


def test_renamed_fail_that_cannot_be_set_aside_stays_as_it_is(tmp_path):
    failed, _ = failed_and_other(tmp_path)
    put(tmp_path, "sponsors", "_a1", "Older")
    checks(tmp_path, "sponsors", entry("a1", "fail", name="Renamed Fund"))
    checks(tmp_path, "partners", entry("a2", "hold"))
    before = failed.read_bytes()
    out = ingest(tmp_path, ["a1", "a2"])
    assert ids_of(out["errors"]) == ["a1"] and out["rejected"] == []
    assert failed.read_bytes() == before and not (tmp_path / "rejected.csv").exists()


# --- ingest: set aside files with an error, files moved by hand


@pytest.mark.parametrize("bad_id,verdict", [("b1", "maybe"), ("b1", None), ("a_2", "pass")])
def test_fail_is_not_rejected_beside_a_set_aside_file_with_an_error(tmp_path, bad_id, verdict):
    failed = put(tmp_path, "grants", "a1", "Acme")
    other = put(tmp_path, "loans", f"_{bad_id}", "ACME Inc")
    checks(tmp_path, "grants", entry("a1", "fail"))
    checks(tmp_path, "loans", *([entry(bad_id, verdict)] if verdict else []))
    out = ingest(tmp_path, ["a1", bad_id])
    assert_shielded(tmp_path, failed, out)
    assert ids_of(out["errors"]) == [bad_id] and other.exists()


@pytest.mark.parametrize("verdict", ["maybe", None, "pass"])
def test_set_aside_file_not_in_ids_does_not_shield_whatever_its_entry(tmp_path, verdict):
    put(tmp_path, "grants", "a1", "Acme")
    put(tmp_path, "loans", "_b1", "ACME Inc")
    checks(tmp_path, "grants", entry("a1", "fail"))
    checks(tmp_path, "loans", *([entry("b1", verdict)] if verdict else []))
    assert ingest(tmp_path, ["a1"]) == result_of(rejected=["a1"])


def test_bad_entry_of_another_organisation_with_the_same_id_does_not_shield(tmp_path):
    put(tmp_path, "grants", "a1", "Acme")
    put(tmp_path, "loans", "_a1", "Zed")
    checks(tmp_path, "grants", entry("a1", "fail"))
    checks(tmp_path, "loans", entry("a1", "maybe"))
    out = ingest(tmp_path, ["a1"])
    assert out["rejected"] == ["a1"] and ids_of(out["errors"]) == ["a1"]


@pytest.mark.parametrize("verdict", ["pass", "fail", "hold"])
@pytest.mark.parametrize("status", ["checked", "sent"])
def test_pitched_lead_moved_by_hand_beside_a_copy_is_not_touched(tmp_path, status, verdict):
    old = put(tmp_path, "grants", "a1", "Acme")
    add(tmp_path, old)
    set_status(tmp_path, "a1", status)
    old.unlink()
    for lane in ("loans", "programs"):
        put(tmp_path, lane, "a1", "Acme")
        checks(tmp_path, lane, entry("a1", verdict))
    before = snapshot(tmp_path)
    out = ingest(tmp_path, ["a1"])
    assert out == result_of(refused=[{"id": "a1", "where": f"tracker, status {status}"}] * 2)
    assert snapshot(tmp_path) == before


def test_checked_lead_is_known_by_its_file_from_any_folder(tmp_path, monkeypatch):
    put(tmp_path, "grants")
    checks(tmp_path, "grants", entry("acme", "pass"))
    monkeypatch.chdir(tmp_path)
    assert ingest(Path("."), ["acme"]) == result_of(added=["acme"])
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")  # the relative lead_file leads nowhere from here
    assert ingest(tmp_path, ["acme"]) == result_of(added=["acme"])


@pytest.mark.parametrize("columns", ["id,name,lane,status", "id,name,status,lead_file"])
@pytest.mark.parametrize("failing,passing", [("grants", "loans"), ("loans", "grants")])
@pytest.mark.parametrize("corrected", [{}, {"name": "Acme Holding"}])
def test_two_found_rows_with_one_id_only_the_failing_one_goes(tmp_path, columns, failing, passing, corrected):
    lines = [columns]
    for lane in ("grants", "loans"):
        path = put(tmp_path, lane, "a1", "Acme")
        row = {"id": "a1", "name": "Acme", "lane": lane, "status": "found", "lead_file": str(path)}
        lines.append(",".join(row[c] for c in columns.split(",")))
    (tmp_path / "tracker.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    checks(tmp_path, failing, entry("a1", "fail", **corrected))
    checks(tmp_path, passing, entry("a1", "pass", **corrected))
    out = ingest(tmp_path, ["a1"])
    assert out["added"] == ["a1"] and ids_of(out["set_aside"]) == ["a1"]
    assert out["errors"] == [] and out["rejected"] == []
    row = row_of(tmp_path, "a1")
    assert (row["lane"], row["status"]) == (passing, "checked")


def test_corrected_lead_moved_by_hand_at_found_is_added(tmp_path):
    old = put(tmp_path, "grants")
    add(tmp_path, old)
    old.unlink()
    put(tmp_path, "loans")
    checks(tmp_path, "loans", entry("acme", "pass", name="Acme Fund"))
    assert ingest(tmp_path, ["acme"]) == result_of(added=["acme"])
    row = row_of(tmp_path)
    assert (row["name"], row["lane"], row["status"]) == ("Acme Fund", "loans", "checked")


def test_row_without_a_lane_belongs_to_the_file_it_names(tmp_path):
    kept = put(tmp_path, "grants", "a1", "Acme")
    failed = put(tmp_path, "loans", "a1", "Acme")
    (tmp_path / "tracker.csv").write_text(
        f"id,name,lane,status,lead_file\na1,Acme,,found,{kept}\n", encoding="utf-8"
    )
    checks(tmp_path, "loans", entry("a1", "fail"))
    out = ingest(tmp_path, ["a1"])
    assert_shielded(tmp_path, failed, out)
    row = row_of(tmp_path, "a1")
    assert (row["status"], row["lead_file"]) == ("found", str(kept)) and kept.exists()
