"""
wordlists/rules.py

A small, transparent mutation-rule engine (intentionally simple compared to
hashcat's rule syntax -- the goal here is teaching how mutation works, not
replacing hashcat). Each rule is a pure function str -> list[str].

Register new rules by adding to RULES and giving them a stable name so
WordlistProfile.rule_names can reference them.
"""
from typing import Callable, Dict, List

LEET_MAP = str.maketrans({
    "a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7",
})

COMMON_SUFFIXES = ["1", "12", "123", "!", "01", "2024", "2025", "2026"]


def rule_leetspeak(word: str) -> List[str]:
    leet = word.translate(LEET_MAP)
    return [leet] if leet != word else []


def rule_capitalize(word: str) -> List[str]:
    variants = {word.capitalize(), word.upper(), word.lower()}
    variants.discard(word)
    return list(variants)


def rule_append_common_suffix(word: str) -> List[str]:
    return [word + suf for suf in COMMON_SUFFIXES]


def rule_reverse(word: str) -> List[str]:
    rev = word[::-1]
    return [rev] if rev != word else []


RULES: Dict[str, Callable[[str], List[str]]] = {
    "leetspeak": rule_leetspeak,
    "capitalize": rule_capitalize,
    "append_common_suffix": rule_append_common_suffix,
    "reverse": rule_reverse,
}


def apply_rules(words: List[str], rule_names: List[str], cap: int = 200_000) -> List[str]:
    """
    Expand a base wordlist with the named rules. Always includes the
    original words. `cap` guards against accidental memory blowups on
    large source lists combined with many rules -- stop once reached.
    """
    out = list(words)
    seen = set(out)
    for word in words:
        for rule_name in rule_names:
            rule_fn = RULES.get(rule_name)
            if not rule_fn:
                continue
            for variant in rule_fn(word):
                if variant not in seen:
                    seen.add(variant)
                    out.append(variant)
                    if len(out) >= cap:
                        return out
    return out
