"""
scoring/score_engine.py

A transparent, explainable scoring model -- not a black box. Produces a
0-100 "security posture" score plus the list of factors that contributed,
so the AI Analysis section and reports can explain *why* a target scored
the way it did (this is the pedagogical point of the module).

Score is HIGHER = more secure. This is a defensive/educational heuristic,
not a guarantee of actual crackability or time-to-compromise.
"""
from dataclasses import dataclass, field
from typing import List


ENCRYPTION_BASE_SCORE = {
    "OPEN": 0,
    "WEP": 10,
    "WPA": 35,
    "WPA2": 65,
    "WPA3": 90,
}


@dataclass
class ScoreResult:
    score: float
    grade: str
    factors: List[str] = field(default_factory=list)


def _grade_for(score: float) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 50:
        return "C"
    if score >= 30:
        return "D"
    return "F"


def score_target(target: dict) -> ScoreResult:
    """
    target: dict with keys bssid, essid, encryption, wps(bool), signal(int),
    optionally 'essid_entropy_hint' (bool) describing whether ESSID looks
    like a default/manufacturer name (lower score) vs custom (neutral).
    """
    factors = []
    encryption = (target.get("encryption") or "OPEN").upper()
    base = ENCRYPTION_BASE_SCORE.get(encryption, 20)
    score = base
    factors.append(f"Base score for {encryption}: {base}")

    if target.get("wps"):
        score -= 25
        factors.append("WPS enabled: -25 (WPS PIN/PBC is a common weak point)")

    essid = (target.get("essid") or "")
    if essid and any(default in essid.lower() for default in
                      ("default", "linksys", "netgear", "dlink", "tplink", "xfinity")):
        score -= 10
        factors.append("ESSID looks like an unmodified factory default: -10")

    signal = target.get("signal")
    if isinstance(signal, (int, float)) and signal > -40:
        # Very strong signal implies the tester/attacker is very close --
        # noted for lab awareness, not a vulnerability of the AP itself.
        factors.append("Very strong signal suggests close physical proximity (informational only)")

    score = max(0, min(100, score))
    return ScoreResult(score=score, grade=_grade_for(score), factors=factors)


def score_many(targets: List[dict]) -> List[ScoreResult]:
    return [score_target(t) for t in targets]
