"""
Suggested reminder times from a prescription's frequency (OD, BD, TDS, QID, 1-0-1, 0-0-1, HS, SOS, …).

Only TIMES are suggested — never a dose. The user can edit every time before saving. Accepts the English labels the
prescription reader produces ("Twice daily — morning & night (1-0-1)") as well as raw text ("1-0-1", "bd", "HS").
"""
from __future__ import annotations

import re

MORNING, AFTERNOON, EVENING, NIGHT, BEDTIME = "08:00", "14:00", "20:00", "21:00", "21:30"
# morning / afternoon / night slots of the Indian "1-0-1" style
_SLOT_TIMES = (MORNING, AFTERNOON, NIGHT)
_DASH_RE = re.compile(r"\b([0-2](?:\.5|½)?)\s*[-–]\s*([0-2](?:\.5|½)?)\s*[-–]\s*([0-2](?:\.5|½)?)(?:\s*[-–]\s*([0-2](?:\.5|½)?))?\b")


def suggest_times(frequency: str | None) -> dict:
    """{times: ["08:00", …], as_needed: bool, weekly: bool, once: bool, known: bool}.
    as_needed (SOS / PRN): no fixed times — the user adds a reminder only if they want one.
    known=False: the frequency could not be read — no times are invented, the user types them."""
    f = (frequency or "").lower()
    out = {"times": [], "as_needed": False, "weekly": False, "once": False, "known": True}

    m = _DASH_RE.search(f)
    if m:
        parts = [p for p in m.groups() if p is not None]
        if len(parts) == 4:  # 1-1-1-1: morning, noon, evening, night
            slots = ("08:00", "12:00", "16:00", "20:00")
        else:
            slots = _SLOT_TIMES
        out["times"] = [t for p, t in zip(parts, slots) if p not in ("0",)]
        return out
    if re.search(r"\b(sos|prn)\b|only when needed|when needed|as needed", f):
        out["as_needed"] = True
        return out
    if re.search(r"\bstat\b|immediately", f):
        out["once"] = True
        return out
    if re.search(r"\b(qid|qds|q\.i\.d)\b|four times", f):
        out["times"] = ["08:00", "12:00", "16:00", "20:00"]
        return out
    if re.search(r"\b(tds|tid|t\.d\.s|t\.i\.d)\b|three times|thrice", f):
        out["times"] = [MORNING, AFTERNOON, EVENING]
        return out
    if re.search(r"\b(bd|bid|b\.d|b\.i\.d)\b|twice|two times", f):
        out["times"] = [MORNING, EVENING]
        return out
    if re.search(r"\b(hs|h\.s)\b|bedtime|at night", f):
        out["times"] = [BEDTIME]
        return out
    if re.search(r"once\s+(a\s+)?week|weekly", f):
        out["times"] = [MORNING]
        out["weekly"] = True
        return out
    if re.search(r"\b(od|qd|o\.d)\b|once daily|once a day|\bdaily\b", f):
        out["times"] = [MORNING]
        return out
    out["known"] = False
    return out
