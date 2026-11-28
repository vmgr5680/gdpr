"""Pin the results the article prints. If one of these fails, the article
and the code disagree: fix one of them, never just the test."""

import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gdpr_rules import Activity, add_months, find_special_category  # noqa: E402


@pytest.fixture(scope="module")
def out() -> str:
    return subprocess.run([sys.executable, str(ROOT / "parts" / "rules.py")],
                          capture_output=True, text=True, check=True, cwd=ROOT).stdout


def section(out, n):
    return out.split(f"== {n}.")[1].split("\n== ")[0]


def test_output_matches_committed_run(out):
    assert out == (ROOT / "runs" / "rules.out").read_text()


def test_scope_applies_and_representative_missing(out):
    s = section(out, 1)
    assert "GDPR applies:             YES" in s
    assert "MISSING - must appoint one in the EU" in s


def test_ten_rows_in_eight_places_and_health_data(out):
    s = section(out, 2)
    assert "total: 10 rows in 8 places" in s
    assert "['health'] in 3 stores" in s


def test_five_gaps_in_three_activities(out):
    assert "gaps: 5 across 3 of 6 activities" in section(out, 3)


def test_access_deadline(out):
    s = section(out, 4)
    assert "answer due the 5th of next month" in s
    assert "(a calendar month, not 30 days)" in s
    assert "+2 months, so the 5th three months on" in s
    assert "2026" not in s and "2027" not in s


def test_erasure_naive_vs_mapped(out):
    s = section(out, 5)
    assert "1 row gone, 9 rows left in 7 places" in s
    assert "deleted 8 rows in 6 stores; 2 need another route" in s


def test_refusal_and_counterfactual(out):
    s = section(out, 6)
    assert "score -47.8 vs threshold -40.0 -> REFUSED" in s
    assert "score is -22.8 -> APPROVED" in s


def test_breach_and_fines(out):
    s8 = section(out, 8)
    assert "became aware:   Thursday 09:30" in s8
    assert "by: Sunday 09:30" in s8
    s = section(out, 9)
    assert "max EUR 20m" in s and "max EUR 80m" in s


def test_month_arithmetic_clamps():
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2026, 11, 15), 2) == date(2027, 1, 15)


def test_activity_problems():
    assert Activity("x", "s", "contract", 30).problems() == []
    assert Activity("x", "s", None, None).problems() == ["NO lawful basis", "NO retention period"]
    assert Activity("x", "s", "consent", 30).problems() == ["no proof of consent"]


def test_special_category_word_boundary():
    assert find_special_category("I'm diabetic") == ["health"]
    assert find_special_category("prediabetic-free zone") == []
