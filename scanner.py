"""
core/scanner.py

Wraps `airodump-ng --write <prefix> --output-format csv` the same way
Wifite3 does, then parses the resulting CSV into plain dicts the rest of
the app (scoring, vault, AI analyzer) already understands.

This module intentionally does ONE thing -- run airodump-ng for a fixed
duration and parse its CSV -- rather than trying to re-implement 802.11
frame parsing ourselves. That keeps Wifite4 thin and auditable, matching
the architectural promise in README.md.

NOTE: This is the first-iteration version: a fixed-duration blocking scan.
A future iteration can stream partial CSV updates for a live-updating
ListView in ui/sections/scanner_section.py (left as a clearly marked TODO).
"""
import csv
import os
import shutil
import subprocess
import tempfile
import time
from typing import List


def scan_blocking(interface: str, duration_seconds: int = 15) -> List[dict]:
    """
    Runs airodump-ng on `interface` (must already be in monitor mode --
    see core/adapter.py) for `duration_seconds`, then parses the CSV.
    Returns a list of target dicts: bssid, essid, channel, encryption,
    signal, wps (best-effort -- WPS detection from airodump CSV alone is
    limited; a later iteration can cross-reference `wash` output for
    confirmed WPS-enabled APs).
    """
    if not shutil.which("airodump-ng"):
        return []

    with tempfile.TemporaryDirectory() as tmp:
        prefix = os.path.join(tmp, "scan")
        proc = subprocess.Popen(
            ["airodump-ng", "--write", prefix, "--output-format", "csv", interface],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            time.sleep(duration_seconds)
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

        csv_path = prefix + "-01.csv"
        if not os.path.exists(csv_path):
            return []
        return _parse_airodump_csv(csv_path)


def _parse_airodump_csv(path: str) -> List[dict]:
    """
    airodump-ng's CSV has two tables in one file: an AP table, a blank
    line, then a client table. We only need the AP table here.
    """
    targets = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()

    # Find the header row of the AP table (starts with "BSSID")
    try:
        header_idx = next(i for i, l in enumerate(lines) if l.strip().startswith("BSSID"))
    except StopIteration:
        return []

    reader = csv.reader(lines[header_idx + 1:])
    for row in reader:
        if not row or len(row) < 14:
            break  # blank line = end of AP table, start of client table
        bssid = row[0].strip()
        if not bssid:
            break
        try:
            channel = int(row[3].strip())
        except ValueError:
            channel = 0
        try:
            signal = int(row[8].strip())
        except ValueError:
            signal = -99
        privacy = row[5].strip()
        essid = row[13].strip()

        targets.append({
            "bssid": bssid,
            "essid": essid or "<hidden>",
            "channel": channel,
            "encryption": _normalize_encryption(privacy),
            "signal": signal,
            "wps": False,  # see docstring -- cross-reference with `wash` in a later iteration
        })
    return targets


def _normalize_encryption(privacy_field: str) -> str:
    privacy_field = privacy_field.upper()
    if "WPA3" in privacy_field:
        return "WPA3"
    if "WPA2" in privacy_field:
        return "WPA2"
    if "WPA" in privacy_field:
        return "WPA"
    if "WEP" in privacy_field:
        return "WEP"
    if "OPN" in privacy_field or "OPEN" in privacy_field:
        return "OPEN"
    return privacy_field or "UNKNOWN"
