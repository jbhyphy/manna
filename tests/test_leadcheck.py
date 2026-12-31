import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from leadcheck import validate

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "leadcheck.py"


def good(lane="grants"):
    r = {
        "id": "river-arts-fund",
        "name": "River Arts Fund",
        "lane": lane,
        "country": "Exampleland",
        "gives": {"kind": "cash", "amount_min": 1000, "amount_max": 5000, "currency": "EUR"},
        "criteria": [
            {
                "text": "Applicant runs a public event",
                "status": "met",
                "source_url": "https://example.org/rules",
                "quote": "Open to organisers of public events.",
            }
        ],
        "sector_exclusions": [],
        "deadline": "2027-03-01",
        "time_to_cash_days": 90,
        "how_to_apply": "Online form",
        "apply_url": "https://example.org/apply",
        "path": "cold",
        "ai_written_answers": "unknown",
        "language": "English",
        "sources": [{"url": "https://example.org/fund", "checked": "2026-12-31", "primary": True}],
        "verified": True,
    }
    if lane in ("sponsors", "partners", "vendors"):
        r["apply_url"] = ""
        r["contact"] = {
            "name": "Sam Sample",
            "role": "Marketing lead",
            "channel": "sam@example.org",
            "found_via": "Company contact page",
        }
        r["fit_evidence"] = [{"text": "Sponsored a similar fair", "source_url": "https://example.org/news"}]
    if lane == "loans":
        r["gives"]["kind"] = "loan"
        r["loan_terms"] = {
            "apr": 8.5,
            "fees": "2% origination",
            "term_months": 36,
            "collateral": "none",
            "personal_guarantee": "yes",
        }
    return r


def has(record, needle):
    return any(needle in e for e in validate(record))


def test_valid_grant_passes():
    assert validate(good()) == []


def test_valid_sponsor_passes():
    assert validate(good("sponsors")) == []


def test_valid_loan_passes():
    assert validate(good("loans")) == []


def test_bad_lane():
    r = good()
    r["lane"] = "angels"
    assert has(r, "lane")


def test_met_needs_quote():
    r = good()
    r["criteria"][0].update(status="met", quote="")
    assert has(r, "quote")


def test_not_met_needs_source():
    r = good()
    r["criteria"][0].update(status="not_met", source_url="")
    assert has(r, "source_url")


def test_unknown_needs_no_quote():
    r = good()
    r["criteria"][0].update(status="unknown", quote="", source_url="")
    assert validate(r) == []


def test_placeholder_rejected():
    r = good()
    r["how_to_apply"] = "TBD"
    assert has(r, "how_to_apply")


@pytest.mark.parametrize("value", ["todo", " ? ", "N/A", "xxx", "Placeholder", "   "])
def test_every_placeholder_rejected(value):
    r = good("sponsors")
    r["contact"]["channel"] = value
    assert has(r, "contact.channel")


def test_bad_deadline():
    r = good()
    r["deadline"] = "next month"
    assert has(r, "deadline")


@pytest.mark.parametrize("value", ["2027-02-30", "20270301", "2027/03/01", None])
def test_deadline_must_be_a_real_iso_date(value):
    r = good()
    r["deadline"] = value
    assert has(r, "deadline")


def test_rolling_deadline_ok():
    r = good()
    r["deadline"] = "rolling"
    assert validate(r) == []


def test_sponsor_needs_contact():
    r = good("sponsors")
    del r["contact"]
    assert has(r, "contact")


def test_sponsor_needs_fit_evidence():
    r = good("sponsors")
    r["fit_evidence"] = []
    assert has(r, "fit_evidence")


def test_warm_needs_intro():
    r = good("sponsors")
    r["path"] = "warm"
    r["intro_via"] = ""
    assert has(r, "intro_via")


def test_loan_needs_terms():
    r = good("loans")
    del r["loan_terms"]
    assert has(r, "loan_terms")


@pytest.mark.parametrize(
    "key,value",
    [("apr", None), ("fees", ""), ("term_months", "tbd"), ("collateral", None), ("personal_guarantee", "maybe")],
)
def test_bad_loan_term_named(key, value):
    r = good("loans")
    r["loan_terms"][key] = value
    assert has(r, "loan_terms." + key)


def test_verified_needs_primary():
    r = good()
    r["verified"] = True
    r["sources"][0]["primary"] = False
    assert has(r, "primary")


def test_missing_field_named():
    r = good()
    del r["country"]
    assert has(r, "country")


@pytest.mark.parametrize(
    "key,value",
    [
        ("id", "River Fund"),
        ("gives", {"kind": "gold", "amount_min": None, "amount_max": None}),
        ("gives", {"kind": "cash", "amount_min": 5, "amount_max": None}),
        ("gives", {"kind": "cash", "amount_min": "5", "amount_max": None, "currency": "EUR"}),
        ("criteria", "none"),
        ("sector_exclusions", None),
        ("time_to_cash_days", 1.5),
        ("path", "lukewarm"),
        ("ai_written_answers", "maybe"),
        ("language", ""),
        ("sources", []),
        ("sources", [{"url": "https://example.org", "checked": "today", "primary": True}]),
        ("verified", "yes"),
        ("apply_url", ""),
    ],
)
def test_bad_value_named(key, value):
    r = good()
    r[key] = value
    assert has(r, key)


FUNDER_TERMS = {
    "payment": "80% at signing, 20% after the final report",
    "reports": "Final report within 60 days of the event",
    "security": "Bank guarantee for the advance",
    "clawback": "Unspent money is paid back",
}


def test_optional_funder_fields_may_be_absent():
    r = good()
    assert not {"notice_needed_days", "budget_cycle", "unsolicited", "terms"} & set(r)
    assert validate(r) == []


@pytest.mark.parametrize(
    "key,value",
    [
        ("notice_needed_days", 0),
        ("notice_needed_days", 90),
        ("notice_needed_days", None),
        ("budget_cycle", "Budgets are set each October"),
        ("budget_cycle", "unknown"),
        ("unsolicited", "yes"),
        ("unsolicited", "no"),
        ("unsolicited", "unknown"),
        ("terms", FUNDER_TERMS),
        ("terms", {"reports": "One page report"}),
        ("terms", {}),
    ],
)
def test_optional_funder_field_accepted(key, value):
    r = good()
    r[key] = value
    assert validate(r) == []


@pytest.mark.parametrize(
    "key,value,named",
    [
        ("notice_needed_days", -1, "notice_needed_days"),
        ("notice_needed_days", True, "notice_needed_days"),
        ("notice_needed_days", False, "notice_needed_days"),
        ("notice_needed_days", 30.0, "notice_needed_days"),
        ("notice_needed_days", "90", "notice_needed_days"),
        ("budget_cycle", None, "budget_cycle"),
        ("budget_cycle", 10, "budget_cycle"),
        ("budget_cycle", " ", "budget_cycle"),
        ("budget_cycle", "TBD", "budget_cycle"),
        ("unsolicited", None, "unsolicited"),
        ("unsolicited", True, "unsolicited"),
        ("unsolicited", "maybe", "unsolicited"),
        ("unsolicited", ["yes"], "unsolicited"),
        ("terms", None, "terms"),
        ("terms", "Paid in advance", "terms"),
        ("terms", ["payment"], "terms"),
        ("terms", {"payment": ""}, "terms.payment"),
        ("terms", {"reports": None}, "terms.reports"),
        ("terms", {"security": "n/a"}, "terms.security"),
        ("terms", {"clawback": 5}, "terms.clawback"),
        ("terms", {"payment": "In advance", "penalty": "None"}, "terms.penalty"),
    ],
)
def test_bad_optional_funder_field_named(key, value, named):
    r = good()
    r[key] = value
    errors = validate(r)
    assert len(errors) == 1
    assert errors[0].startswith(named + ":")


def test_no_amount_needs_no_currency():
    r = good()
    r["gives"] = {"kind": "in_kind", "amount_min": None, "amount_max": None}
    r["time_to_cash_days"] = None
    assert validate(r) == []


def test_collects_every_error():
    r = good()
    del r["country"]
    r["lane"] = "angels"
    r["deadline"] = "soon"
    assert len(validate(r)) >= 3


def test_non_object_record():
    assert validate([]) != []


def run(path):
    return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)


def test_cli_exit_codes(tmp_path):
    ok = tmp_path / "good.json"
    ok.write_text(json.dumps(good()))
    bad = tmp_path / "bad.json"
    record = good()
    del record["country"]
    bad.write_text(json.dumps(record))

    result = run(tmp_path)
    assert result.returncode == 1
    assert "bad.json: " in result.stdout
    assert "good.json" not in result.stdout
    assert run(ok).returncode == 0


def test_cli_dir_skips_checker_and_hidden_files(tmp_path):
    lane = tmp_path / "grants"
    lane.mkdir()
    (lane / "good.json").write_text(json.dumps(good()))
    (lane / "_check.json").write_text("[]")
    (lane / "._good.json").write_bytes(b"\x00\x05\x16\x07\xff")
    result = run(tmp_path)
    assert (result.returncode, result.stdout) == (0, "")


def test_cli_reports_broken_json_and_missing_path(tmp_path):
    (tmp_path / "broken.json").write_text("{")
    result = run(tmp_path)
    assert result.returncode == 1
    assert "broken.json: " in result.stdout
    assert run(tmp_path / "nope").returncode == 1


def test_reference_examples_are_valid():
    text = (ROOT / "references" / "lead-record.md").read_text(encoding="utf-8")
    records = [json.loads(block) for block in re.findall(r"```json\n(.*?)```", text, re.S)]
    assert {r["lane"] for r in records} == {"sponsors", "grants"}
    for record in records:
        assert validate(record) == []


@pytest.mark.parametrize("make", [lambda d: d, lambda d: (d / "grants").mkdir() or d])
def test_cli_says_when_a_folder_has_no_leads(tmp_path, make):
    result = run(make(tmp_path))
    assert (result.returncode, result.stdout) == (0, "")
    assert result.stderr == f"{tmp_path}: no lead files found\n"


def test_cli_skips_hidden_and_underscore_folders(tmp_path):
    folder = tmp_path / "_funding"
    for name in ("_old", ".cache", "grants"):
        (folder / name).mkdir(parents=True)
    (folder / "_old" / "bad.json").write_text("{")
    (folder / ".cache" / "bad.json").write_text("{")
    (folder / "grants" / "good.json").write_text(json.dumps(good()))
    result = run(folder)
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_numbers_must_be_finite(value):
    r = good("loans")
    r["gives"]["amount_min"] = value
    r["loan_terms"]["apr"] = value
    r["time_to_cash_days"] = value
    for field in ("gives.amount_min", "loan_terms.apr", "time_to_cash_days"):
        assert has(r, field)
