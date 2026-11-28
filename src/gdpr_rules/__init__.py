"""Small building blocks for applying GDPR rules to a system's data map.

A teaching model of the regulation, not legal advice.
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date

# Article 6(1): the six lawful bases. Exactly one must fit each purpose.
LAWFUL_BASES = {
    "consent", "contract", "legal obligation",
    "vital interests", "public task", "legitimate interests",
}

# Article 9(1) special categories. A keyword list is only a smoke test:
# real detection needs a classifier and a human look.
SPECIAL_CATEGORY_WORDS = {
    "diabetic": "health", "insulin": "health", "pregnant": "health",
    "religion": "religion", "trade union": "trade union membership",
}


@dataclass
class Company:
    name: str
    established_in: str
    offers_to: list[str]
    monitors_eu_behaviour: bool
    eu_representative: str | None
    annual_turnover_eur: float


@dataclass
class Store:
    name: str
    what: str
    deletable: bool
    rows: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class Activity:
    """One row of an Article 30 record of processing activities."""
    purpose: str
    store: str
    basis: str | None
    retention_days: int | None
    data: list[str] = field(default_factory=list)
    lia_done: bool = False          # legitimate interests assessment written down
    consent_recorded: bool = False  # proof of consent (Art. 7(1))

    def problems(self) -> list[str]:
        out = []
        if self.basis is None:
            out.append("NO lawful basis")
        elif self.basis not in LAWFUL_BASES:
            out.append(f"unknown basis {self.basis!r}")
        elif self.basis == "legitimate interests" and not self.lia_done:
            out.append("no balancing test on file")
        elif self.basis == "consent" and not self.consent_recorded:
            out.append("no proof of consent")
        if self.retention_days is None:
            out.append("NO retention period")
        return out


def add_months(d: date, months: int) -> date:
    """Calendar-month arithmetic (5 Oct + 1 month = 5 Nov), clamped to month end."""
    m = d.month - 1 + months
    y, m = d.year + m // 12, m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def find_special_category(text: str) -> list[str]:
    low = text.lower()
    return sorted({cat for w, cat in SPECIAL_CATEGORY_WORDS.items()
                   if re.search(rf"\b{re.escape(w)}\b", low)})


def money(eur: float) -> str:
    if eur >= 1_000_000_000:
        return f"EUR {eur / 1e9:g}bn"
    return f"EUR {eur / 1e6:g}m"
