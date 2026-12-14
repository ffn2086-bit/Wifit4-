"""
ai/analyzer.py

Two layers, intentionally separated:

1. LocalHeuristicAnalyzer -- zero network calls, zero API keys, works fully
   offline in Termux. Turns a target + its ScoreResult into a plain-English
   teaching explanation ("why did this score low, what does WPS mean,
   what would a real attacker likely try next, conceptually").

2. LLMBackedAnalyzer -- an OPTIONAL pluggable hook for a user who wants to
   point this at an actual language model API for deeper, free-form
   Q&A ("explain PMKID attacks to me like I'm new to this"). It is fully
   inert until the user supplies their own `call_fn` -- Wifite4 ships no
   API keys and makes no silent network calls.

Both layers only ever discuss mechanics at a conceptual/educational level
(how attacks work and why defenses matter) -- neither one is wired to
generate or execute new attack code.
"""
from dataclasses import dataclass
from typing import Callable, List, Optional

from scoring.score_engine import ScoreResult, score_target


EXPLANATIONS = {
    "OPEN": "Open networks send all traffic in cleartext -- anyone nearby can read it. "
            "There is no handshake to capture because there is no encryption key to derive.",
    "WEP": "WEP's RC4-based key schedule is fundamentally broken; enough captured IVs "
           "(initialization vectors) let the key be recovered mathematically. Any modern "
           "AP should be migrated off WEP immediately.",
    "WPA": "Original WPA (TKIP) inherited several RC4-era weaknesses and is considered "
           "legacy; WPA2/WPA3 should be used instead.",
    "WPA2": "WPA2's 4-way handshake can be captured and then checked offline against a "
            "wordlist/rule set -- this is why passphrase strength matters so much more "
            "than the protocol itself once a handshake is captured.",
    "WPA3": "WPA3's SAE (Simultaneous Authentication of Equals) handshake resists classic "
            "offline dictionary attacks against a captured handshake, which is why it "
            "scores highest in this model.",
}

WPS_NOTE = (
    "WPS (Wi-Fi Protected Setup) PIN mode has historically been vulnerable to "
    "online/offline PIN-guessing attacks (e.g. Pixie Dust-class weaknesses in some "
    "chipset implementations). Disabling WPS removes this attack surface entirely."
)


@dataclass
class Explanation:
    summary: str
    bullets: List[str]
    suggested_lab_exercises: List[str]


class LocalHeuristicAnalyzer:
    """Fully offline. No network access, no API key, safe default."""

    def explain_target(self, target: dict, result: Optional[ScoreResult] = None) -> Explanation:
        result = result or score_target(target)
        encryption = (target.get("encryption") or "OPEN").upper()
        bullets = list(result.factors)

        mechanic = EXPLANATIONS.get(encryption, "Unrecognized encryption type.")
        bullets.append(mechanic)
        if target.get("wps"):
            bullets.append(WPS_NOTE)

        summary = (
            f"{target.get('essid', 'Unknown SSID')} scored {result.score:.0f}/100 "
            f"(grade {result.grade}). Encryption: {encryption}."
        )

        exercises = self._suggest_exercises(encryption, bool(target.get("wps")))
        return Explanation(summary=summary, bullets=bullets, suggested_lab_exercises=exercises)

    def _suggest_exercises(self, encryption: str, wps: bool) -> List[str]:
        ex = []
        if encryption == "OPEN":
            ex.append("Simulate traffic sniffing on an open network you own to see what is exposed.")
        elif encryption == "WEP":
            ex.append("In Simulation Mode, walk through why IV collection breaks WEP's key schedule.")
        elif encryption in ("WPA", "WPA2"):
            ex.append("Capture a handshake on your own lab AP, then test passphrase strength with "
                       "a wordlist + rule profile from the Wordlists section.")
            if wps:
                ex.append("Disable WPS on your own lab AP and compare the before/after score.")
        elif encryption == "WPA3":
            ex.append("Compare WPA3-SAE's resistance to offline attacks against the WPA2 case.")
        ex.append("Generate a report for this session and review the scoring rationale as a class/group.")
        return ex


class LLMBackedAnalyzer:
    """
    Optional. `call_fn` is supplied by the user/operator, e.g. a function
    that calls an LLM API with a prompt and returns text. Wifite4 does not
    embed any API key or default endpoint.
    """

    def __init__(self, call_fn: Optional[Callable[[str], str]] = None):
        self.call_fn = call_fn

    def available(self) -> bool:
        return self.call_fn is not None

    def ask(self, question: str, context: Optional[dict] = None) -> str:
        if not self.call_fn:
            return ("No LLM backend configured. Set ai.analyzer.LLMBackedAnalyzer.call_fn "
                    "to a function(prompt:str)->str, e.g. wrapping your own API call, to "
                    "enable free-form Q&A. Local heuristic analysis still works without this.")
        from ai.prompts import build_teaching_prompt
        prompt = build_teaching_prompt(question, context or {})
        return self.call_fn(prompt)
