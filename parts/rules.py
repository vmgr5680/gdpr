"""GDPR rules applied to one example app, one function per article section.

The app is illustrative: "HelpDesk AI", a support assistant run by a company
in Bengaluru that sells to customers in the EU. Every number the article
prints comes from running this file:

    python3 parts/rules.py > runs/rules.out

Index (article order):
    1. scope()               Article 3 and 27: does the GDPR apply at all?
    2. personal_data()       Article 4(1), 4(5), Recital 26: what counts
    3. lawful_basis()        Article 5, 6, 9: purpose, basis, retention per activity
    4. access_request()      Article 12(3), 15: deadline and what to hand over
    5. erasure_request()     Article 17: delete one table vs follow the map
    6. automated_decision()  Article 22 + CJEU C-203/22: explain a refusal
    7. processors()          Article 28, 44-46: who else gets the data, where
    8. breach_clock()        Article 33, 34: the 72-hour notification window
    9. fine_ceiling()        Article 83(4)-(5): the maximum, not the typical fine

This is a teaching model of the rules, not legal advice.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gdpr_rules import (  # noqa: E402
    Activity, Company, Store, add_months, find_special_category, money,
)

# --------------------------------------------------------------------------
# The example app. One customer, Maria Keller in Berlin (illustrative).
# --------------------------------------------------------------------------

COMPANY = Company(
    name="HelpDesk AI (illustrative)",
    established_in="India",
    offers_to=["DE", "FR", "IN", "US"],
    monitors_eu_behaviour=True,          # product analytics on EU visitors
    eu_representative=None,              # Article 27: not appointed yet
    annual_turnover_eur=40_000_000,
)

MARIA = {"name": "Maria Keller", "email": "maria.keller@example.de",
         "customer_id": "C-1042"}

# Every place the app writes Maria's data while handling one support case.
STORES = [
    Store("crm.customers", "customer record", deletable=True, rows=[
        "C-1042 | Maria Keller | maria.keller@example.de | Berlin"]),
    Store("chat.transcripts", "support chat", deletable=True, rows=[
        "C-1042: My order 77-310 arrived broken, I want a refund.",
        "C-1042: Please hurry, I'm diabetic and the insulin cooler was in that box."]),
    Store("llm.request_log", "prompts sent to the model", deletable=True, rows=[
        "prompt: Customer Maria Keller (maria.keller@example.de) says order 77-310 ...",
        "prompt: Summarise: '... I'm diabetic and the insulin cooler ...'"]),
    Store("memory.vectors", "assistant memory (embeddings)", deletable=True, rows=[
        "chunk m-88: Maria Keller prefers email; order 77-310 damaged; diabetic"]),
    Store("analytics.events", "product analytics", deletable=True, rows=[
        "user=sha256(maria.keller@example.de) event=refund_requested"]),
    Store("eval.dataset", "engineer's test set", deletable=True, rows=[
        "case 19: 'My order 77-310 arrived broken' (Maria Keller)"]),
    Store("backups.nightly", "nightly backup", deletable=False, rows=[
        "snapshot 2026-10-05 contains crm.customers, chat.transcripts"],
        note="log the erasure; re-apply it if restored; expires in 35 days"),
    Store("provider.llm_logs", "model provider's own logs", deletable=False, rows=[
        "provider retains API inputs up to 30 days (per contract)"],
        note="processor: send a deletion instruction under the contract"),
]

ACTIVITIES = [
    Activity("Answer support chats", "chat.transcripts", "contract",
             retention_days=365, data=["name", "email", "order ids", "chat text"]),
    Activity("Debug model prompts", "llm.request_log", "legitimate interests",
             retention_days=30, lia_done=True, data=["prompt text"]),
    Activity("Remember past issues", "memory.vectors", "legitimate interests",
             retention_days=None, lia_done=False, data=["chat summaries"]),
    Activity("Product analytics", "analytics.events", "legitimate interests",
             retention_days=395, lia_done=True, data=["hashed email", "events"]),
    Activity("Marketing emails", "crm.customers", "consent",
             retention_days=730, consent_recorded=False, data=["email"]),
    Activity("Evaluate the model", "eval.dataset", None,
             retention_days=None, data=["copied chats"]),
]


def header(n: int, title: str) -> None:
    print(f"\n== {n}. {title}")


# 1 ------------------------------------------------------------------------
def scope() -> None:
    header(1, "Scope: does the GDPR apply? (Art. 3, 27)")
    c = COMPANY
    eu = [x for x in c.offers_to if x in {"DE", "FR"}]
    print(f"established in EU:        no ({c.established_in})")
    print(f"offers goods/services to: {', '.join(eu)} -> Art. 3(2)(a) applies")
    print(f"monitors EU behaviour:    {'yes' if c.monitors_eu_behaviour else 'no'}"
          " -> Art. 3(2)(b) applies")
    applies = bool(eu) or c.monitors_eu_behaviour
    print(f"GDPR applies:             {'YES' if applies else 'no'}")
    print(f"EU representative (Art. 27): "
          f"{c.eu_representative or 'MISSING - must appoint one in the EU'}")


# 2 ------------------------------------------------------------------------
def personal_data() -> None:
    header(2, "Personal data: what counts (Art. 4(1), 4(5), Recital 26)")
    hits = 0
    for s in STORES:
        n = len(s.rows)
        hits += n
        print(f"{s.name:<20} {n} row(s) about Maria   ({s.what})")
    print(f"total: {hits} rows in {len(STORES)} places")
    print("note: sha256(email) is pseudonymous, not anonymous -> still personal data")
    special = [(s.name, w) for s in STORES for r in s.rows
               for w in find_special_category(r)]
    stores = sorted({n for n, _ in special})
    print(f"special category (Art. 9) found: {sorted({w for _, w in special})} "
          f"in {len(stores)} stores: {', '.join(stores)}")


# 3 ------------------------------------------------------------------------
def lawful_basis() -> None:
    header(3, "Purpose, lawful basis, retention per activity (Art. 5, 6)")
    gaps = 0
    for a in ACTIVITIES:
        problems = a.problems()
        gaps += len(problems)
        status = "ok" if not problems else "; ".join(problems)
        print(f"{a.purpose:<22} basis={a.basis or '-':<21} {status}")
    print(f"gaps: {gaps} across {sum(1 for a in ACTIVITIES if a.problems())}"
          f" of {len(ACTIVITIES)} activities")


# 4 ------------------------------------------------------------------------
def access_request(received: date = date(2026, 10, 5)) -> None:
    header(4, "Access request (Art. 12(3), 15)")
    due = add_months(received, 1)
    ext = add_months(due, 2)
    # Printed without the year so the article stays evergreen; the arithmetic
    # (one calendar month, plus two for complex requests) still runs on real dates.
    print(f"received on the {ordinal(received.day)}  -> answer due the {ordinal(due.day)}"
          " of next month (a calendar month, not 30 days)")
    print(f"complex or numerous requests: +2 months, so the {ordinal(ext.day)} three months on,"
          " telling her why within the first month")
    rows = sum(len(s.rows) for s in STORES)
    print(f"copy of the data: {rows} rows from {len(STORES)} places")
    print("plus, Art. 15(1) also requires:")
    for item in ("purposes", "categories of data", "recipients (incl. outside the EU)",
                 "retention period", "source of the data",
                 "existence of automated decisions + meaningful logic"):
        print(f"  - {item}")
    missing = [a.purpose for a in ACTIVITIES if a.basis is None or a.retention_days is None]
    print(f"cannot answer purpose/retention for: {', '.join(missing)}")


def ordinal(n: int) -> str:
    """1 -> 1st, 5 -> 5th, 22 -> 22nd."""
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


# 5 ------------------------------------------------------------------------
def erasure_request() -> None:
    header(5, "Erasure request (Art. 17)")
    naive_left = sum(len(s.rows) for s in STORES if s.name != "crm.customers")
    print(f"naive: DELETE FROM crm.customers WHERE id='C-1042' -> 1 row gone,"
          f" {naive_left} rows left in {len(STORES) - 1} places")
    deleted, deferred = 0, []
    for s in STORES:
        if s.deletable:
            deleted += len(s.rows)
        else:
            deferred.append(s)
    print(f"mapped: deleted {deleted} rows in "
          f"{sum(1 for s in STORES if s.deletable)} stores; "
          f"{len(deferred)} need another route:")
    for s in deferred:
        print(f"  {s.name:<18} {s.note}")


# 6 ------------------------------------------------------------------------
@dataclass
class Refund:
    amount_eur: float
    refunds_last_90d: int
    account_age_days: int
    weights: dict = field(default_factory=lambda: {
        "refunds_last_90d": -25, "account_age_days": 0.05, "amount_eur": -0.2})
    threshold: float = -40.0

    def score(self) -> float:
        return round(sum(getattr(self, k) * w for k, w in self.weights.items()), 1)

    def approved(self) -> bool:
        return self.score() >= self.threshold


def automated_decision() -> None:
    header(6, "Automated decision + explanation (Art. 22, CJEU C-203/22)")
    r = Refund(amount_eur=89.0, refunds_last_90d=2, account_age_days=400)
    print(f"refund request: EUR {r.amount_eur:.0f}, {r.refunds_last_90d} refunds in 90 days,"
          f" account {r.account_age_days} days old")
    print(f"score {r.score()} vs threshold {r.threshold} -> "
          f"{'APPROVED' if r.approved() else 'REFUSED'} (no human involved)")
    print("data used: refunds_last_90d, account_age_days, amount_eur")
    for k, w in r.weights.items():
        print(f"  {k:<18} x {w:>5} = {getattr(r, k) * w:>6.1f}")
    alt = Refund(amount_eur=89.0, refunds_last_90d=1, account_age_days=400)
    print(f"what would change it: with 1 refund in 90 days the score is {alt.score()}"
          f" -> {'APPROVED' if alt.approved() else 'REFUSED'}")
    print("her rights here: human review, express her view, contest (Art. 22(3))")


# 7 ------------------------------------------------------------------------
PROCESSORS = [
    ("model provider (US)", True, "EU-US Data Privacy Framework"),
    ("vector DB host (EU)", True, "none needed (stays in EU)"),
    ("email service (US)", False, "Standard Contractual Clauses"),
]


def processors() -> None:
    header(7, "Processors and transfers (Art. 28, 44-46)")
    for name, dpa, mech in PROCESSORS:
        flag = "ok" if dpa else "MISSING Art. 28 contract"
        print(f"{name:<22} contract: {flag:<25} transfer: {mech}")


# 8 ------------------------------------------------------------------------
def breach_clock(aware: datetime = datetime(2026, 10, 8, 9, 30)) -> None:
    header(8, "Breach notification (Art. 33, 34)")
    print(f"became aware:   {aware:%A %H:%M}")
    print(f"notify the supervisory authority by: {aware + timedelta(hours=72):%A %H:%M}"
          "  (72 hours, a weekend does not pause it)")
    print("tell affected people too if high risk (Art. 34): exposed chats include health data -> yes")


# 9 ------------------------------------------------------------------------
def fine_ceiling() -> None:
    header(9, "Fine ceilings (Art. 83(4)-(5))")
    for turnover in (COMPANY.annual_turnover_eur, 2_000_000_000):
        upper = max(20_000_000, 0.04 * turnover)
        lower = max(10_000_000, 0.02 * turnover)
        print(f"turnover {money(turnover):>8}: max {money(upper)} (principles, rights, transfers)"
              f" / {money(lower)} (other duties)")
    print("these are ceilings; actual fines weigh Art. 83(2) factors")


if __name__ == "__main__":
    print("GDPR rules applied to HelpDesk AI (illustrative example, not legal advice)")
    for fn in (scope, personal_data, lawful_basis, access_request, erasure_request,
               automated_decision, processors, breach_clock, fine_ceiling):
        fn()
