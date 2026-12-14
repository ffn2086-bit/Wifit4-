"""
core/adapter.py

Thin, auditable wrapper around the standard `airmon-ng` / `iw` tools for
listing wireless interfaces and toggling monitor mode on a USB adapter.
This module does not implement any new wireless capability -- it shells
out to the same upstream tools Wifite/Wifite2/Wifite3 already orchestrate,
and simply returns their output in a structured form for the TUI.

All functions here require that core.preflight.hardware_report().ready
is True and that the authorization gate has already been accepted by the
caller (ui/app.py enforces this before the Attacks/Scanner sections become
interactive) -- enforcement intentionally lives one layer up so this
module stays simple and testable.
"""
import re
import shutil
import subprocess
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class AdapterInfo:
    interface: str
    driver: Optional[str] = None
    monitor_mode: bool = False


def list_adapters() -> List[AdapterInfo]:
    if not shutil.which("iw"):
        return []
    try:
        out = subprocess.run(["iw", "dev"], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return []
    adapters = []
    current_iface = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("Interface"):
            current_iface = line.split()[-1]
            adapters.append(AdapterInfo(interface=current_iface))
        elif line.startswith("type") and adapters:
            adapters[-1].monitor_mode = ("monitor" in line)
    return adapters


def enable_monitor_mode(interface: str) -> dict:
    """
    Calls `airmon-ng start <interface>`. Returns a structured result dict
    instead of raising, so the UI can show a friendly error rather than a
    traceback. Requires airmon-ng to be installed (see preflight.py).
    """
    if not shutil.which("airmon-ng"):
        return {"ok": False, "message": "airmon-ng not found. Run: pkg install aircrack-ng"}
    try:
        result = subprocess.run(
            ["airmon-ng", "start", interface],
            capture_output=True, text=True, timeout=20,
        )
    except Exception as e:
        return {"ok": False, "message": f"airmon-ng failed to run: {e}"}

    # airmon-ng typically renames the interface (e.g. wlan0 -> wlan0mon)
    new_iface = None
    match = re.search(r"monitor mode (?:vif )?enabled (?:for [^\s]+ )?on (\S+)", result.stdout, re.I)
    if match:
        new_iface = match.group(1)

    return {
        "ok": result.returncode == 0,
        "message": result.stdout.strip() or result.stderr.strip(),
        "new_interface": new_iface or interface,
    }


def disable_monitor_mode(interface: str) -> dict:
    if not shutil.which("airmon-ng"):
        return {"ok": False, "message": "airmon-ng not found."}
    try:
        result = subprocess.run(
            ["airmon-ng", "stop", interface],
            capture_output=True, text=True, timeout=20,
        )
    except Exception as e:
        return {"ok": False, "message": f"airmon-ng failed to run: {e}"}
    return {"ok": result.returncode == 0, "message": result.stdout.strip() or result.stderr.strip()}
