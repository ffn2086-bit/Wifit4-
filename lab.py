"""
simulation/lab.py

Simulation Mode never opens a socket, never touches a network interface,
and never requires the authorization gate -- it operates entirely on the
bundled fixture file (or a user-authored one with the same schema) and
synthetic timers, so students can practice the Wifite4 workflow (target
selection -> "capture" -> scoring -> report) with zero real-world impact.
"""
import json
import random
import time
from dataclasses import dataclass, field
from typing import List, Optional

from core.config import SIMULATION_FIXTURES_DIR
import os


@dataclass
class SimulatedTarget:
    bssid: str
    essid: str
    channel: int
    encryption: str
    signal: int
    wps: bool
    captured: bool = False
    capture_type: Optional[str] = None


def load_fixture(filename: str = "sample_targets.json") -> List[SimulatedTarget]:
    path = os.path.join(SIMULATION_FIXTURES_DIR, filename)
    with open(path) as f:
        raw = json.load(f)
    return [SimulatedTarget(**item) for item in raw]


class SimulationSession:
    """
    Drives a fake capture workflow: pick a target, "run" a simulated
    handshake/PMKID/WEP-IV capture with a randomized but deterministic-ish
    delay, and mark it captured. Nothing here sends a single real packet.
    """

    def __init__(self, targets: Optional[List[SimulatedTarget]] = None, seed: Optional[int] = None):
        self.targets = targets or load_fixture()
        self.rng = random.Random(seed)
        self.log: List[str] = []

    def _capture_kind_for(self, target: SimulatedTarget) -> str:
        if target.encryption == "OPEN":
            return "none"
        if target.encryption == "WEP":
            return "iv_collection"
        if target.wps:
            return "pmkid"
        return "handshake"

    def simulate_capture(self, bssid: str) -> dict:
        target = next((t for t in self.targets if t.bssid == bssid), None)
        if not target:
            return {"ok": False, "message": f"No simulated target with BSSID {bssid}"}

        kind = self._capture_kind_for(target)
        if kind == "none":
            self.log.append(f"[{target.essid}] Open network -- nothing to capture.")
            return {"ok": True, "capture_type": "none", "message": "Open network, no handshake needed."}

        # Deterministic-feeling fake "progress" purely for UI teaching purposes.
        steps = {
            "handshake": ["Listening for client", "Deauth (simulated)", "4-way handshake captured"],
            "pmkid": ["Requesting PMKID (simulated)", "PMKID captured"],
            "iv_collection": ["Injecting ARP (simulated)", "Collecting IVs", "Enough IVs collected"],
        }[kind]
        for step in steps:
            self.log.append(f"[{target.essid}] {step}")
            time.sleep(0.05)  # tiny delay just so the UI shows motion; not a real attack timing

        target.captured = True
        target.capture_type = kind
        return {"ok": True, "capture_type": kind, "message": f"Simulated {kind} capture complete."}

    def reset(self):
        for t in self.targets:
            t.captured = False
            t.capture_type = None
        self.log.clear()
