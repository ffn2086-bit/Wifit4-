"""
wordlists/manager.py

Loads .txt wordlists (one password/word per line), applies filters
(min/max length, charset constraints), dedupes, and can persist a
"profile" (a named, reusable combination of source file + filters +
mutation rules) as JSON under wordlists/profiles/.

Kept pure-python / stdlib so it runs identically inside Termux without
extra native deps.
"""
import json
import os
import time
from dataclasses import dataclass, field, asdict
from typing import Callable, Iterable, List, Optional

from core.config import WORDLIST_PROFILE_DIR


@dataclass
class WordlistFilter:
    min_length: int = 0
    max_length: int = 64
    require_digit: bool = False
    require_upper: bool = False
    require_lower: bool = False
    require_symbol: bool = False

    def matches(self, word: str) -> bool:
        if not (self.min_length <= len(word) <= self.max_length):
            return False
        if self.require_digit and not any(c.isdigit() for c in word):
            return False
        if self.require_upper and not any(c.isupper() for c in word):
            return False
        if self.require_lower and not any(c.islower() for c in word):
            return False
        if self.require_symbol and word.isalnum():
            return False
        return True


@dataclass
class WordlistProfile:
    name: str
    source_path: str
    filt: WordlistFilter = field(default_factory=WordlistFilter)
    rule_names: List[str] = field(default_factory=list)  # see wordlists/rules.py
    created_at: float = field(default_factory=time.time)
    word_count_cached: Optional[int] = None

    def to_json(self) -> dict:
        d = asdict(self)
        return d

    @staticmethod
    def from_json(d: dict) -> "WordlistProfile":
        filt = WordlistFilter(**d.get("filt", {}))
        return WordlistProfile(
            name=d["name"],
            source_path=d["source_path"],
            filt=filt,
            rule_names=d.get("rule_names", []),
            created_at=d.get("created_at", time.time()),
            word_count_cached=d.get("word_count_cached"),
        )


def iter_wordlist(path: str, encoding: str = "utf-8", errors: str = "ignore") -> Iterable[str]:
    """Stream a .txt wordlist line-by-line (memory-safe for huge lists)."""
    with open(path, "r", encoding=encoding, errors=errors) as f:
        for line in f:
            word = line.rstrip("\n\r")
            if word:
                yield word


def load_filtered(path: str, filt: WordlistFilter, dedupe: bool = True,
                   limit: Optional[int] = None) -> List[str]:
    seen = set()
    out = []
    for word in iter_wordlist(path):
        if not filt.matches(word):
            continue
        if dedupe:
            if word in seen:
                continue
            seen.add(word)
        out.append(word)
        if limit and len(out) >= limit:
            break
    return out


def count_words(path: str) -> int:
    count = 0
    for _ in iter_wordlist(path):
        count += 1
    return count


def save_profile(profile: WordlistProfile) -> str:
    out_path = os.path.join(WORDLIST_PROFILE_DIR, f"{profile.name}.json")
    with open(out_path, "w") as f:
        json.dump(profile.to_json(), f, indent=2)
    return out_path


def load_profile(name: str) -> WordlistProfile:
    path = os.path.join(WORDLIST_PROFILE_DIR, f"{name}.json")
    with open(path) as f:
        return WordlistProfile.from_json(json.load(f))


def list_profiles() -> List[str]:
    if not os.path.isdir(WORDLIST_PROFILE_DIR):
        return []
    return sorted(
        fn[:-5] for fn in os.listdir(WORDLIST_PROFILE_DIR) if fn.endswith(".json")
    )
