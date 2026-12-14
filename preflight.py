"""
core/preflight.py

Two independent gates:
  1. authorization_gate() -- a legal/ethical confirmation the user must accept
     before any LIVE (non-simulated) scan or attack module unlocks.
  2. hardware_report() -- read-only checks for an external adapter, monitor
     mode support, and the presence of the standard aircrack-ng / hcxtools
     suite. This never changes device state by itself.
"""
import shutil
import subprocess
from dataclasses import dataclass, field


REQUIRED_TOOLS = ["iw", "airmon-ng", "airodump-ng", "aireplay-ng"]
OPTIONAL_TOOLS = ["hcxdumptool", "hcxpcapngtool", "wpa_supplicant"]


@dataclass
class HardwareReport:
    missing_required: list = field(default_factory=list)
    missing_optional: list = field(default_factory=list)
    adapters: list = field(default_factory=list)   # list[str] interface names
    root_or_termux_api: bool = False
    ready: bool = False
    notes: list = field(default_factory=list)


def _which_all(tools):
    present, missing = [], []
    for t in tools:
        (present if shutil.which(t) else missing).append(t)
    return present, missing


def _list_wireless_interfaces():
    """Best-effort interface listing via `iw dev`. Returns [] if unavailable."""
    if not shutil.which("iw"):
        return []
    try:
        out = subprocess.run(
            ["iw", "dev"], capture_output=True, text=True, timeout=5
        ).stdout
    except Exception:
        return []
    interfaces = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("Interface"):
            interfaces.append(line.split()[-1])
    return interfaces


def hardware_report() -> HardwareReport:
    report = HardwareReport()
    _, missing_required = _which_all(REQUIRED_TOOLS)
    _, missing_optional = _which_all(OPTIONAL_TOOLS)
    report.missing_required = missing_required
    report.missing_optional = missing_optional
    report.adapters = _list_wireless_interfaces()

    if not report.adapters:
        report.notes.append(
            "No wireless interfaces detected. Plug in a USB Wi-Fi adapter "
            "that supports monitor mode (e.g. chipsets using rtl8812au, "
            "ath9k_htc, mt76) and ensure Termux:API / root access to it."
        )
    if missing_required:
        report.notes.append(
            "Missing required tools: " + ", ".join(missing_required) +
            ". Install via: pkg install aircrack-ng iw"
        )
    if missing_optional:
        report.notes.append(
            "Optional (recommended) tools not found: " + ", ".join(missing_optional) +
            ". PMKID capture needs hcxdumptool/hcxpcapngtool."
        )

    report.ready = (not missing_required) and bool(report.adapters)
    return report


def authorization_gate(accept_callback) -> bool:
    """
    accept_callback: a UI-layer function that presents AUTHORIZATION_TEXT
    and returns True/False based on explicit user confirmation.
    Kept decoupled from curses so it's unit-testable headlessly.
    """
    return bool(accept_callback())
