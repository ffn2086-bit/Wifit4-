import curses

from ui.sections import SectionBase
from ui.widgets import Button, ListView
from core import preflight, adapter, scanner, vault
from scoring.score_engine import score_target


class ScannerSection(SectionBase):
    """
    Live scanning. Requires:
      1. hardware_report().ready -- adapter + required tools present.
      2. authorization accepted for this process (self.app.authorized).
    Until both are true, this section only shows status/remediation text
    and a single "I Confirm Authorization" button -- no scan can start.
    """

    def __init__(self, app):
        super().__init__(app)
        self.hw = preflight.hardware_report()
        self.authorized = False
        self.adapters = adapter.list_adapters()
        self.adapter_view = ListView(items=self.adapters, on_select=self._select_adapter)
        self.selected_adapter = None
        self.targets_view = ListView(items=[], on_select=self._select_target)
        self.vault_session_id = None
        self.buttons = [
            Button("I Confirm Authorization", "c", self._confirm_authorization),
            Button("Enable Monitor Mode", "m", self._enable_monitor),
            Button("Scan 15s", "s", self._scan),
            Button("Re-check Hardware", "h", self._recheck_hw),
        ]

    def on_enter(self):
        self.app.set_status("Scanner: live mode requires authorization + a monitor-capable adapter.")

    def _confirm_authorization(self):
        self.authorized = True
        self.vault_session_id = vault.start_session("live", notes="Live scan session")
        self.app.set_status("Authorization confirmed for this session. Live actions unlocked.")

    def _recheck_hw(self):
        self.hw = preflight.hardware_report()
        self.adapters = adapter.list_adapters()
        self.adapter_view.set_items(self.adapters)
        self.app.set_status("Hardware re-checked.")

    def _select_adapter(self, ad, idx):
        self.selected_adapter = ad
        self.app.set_status(f"Selected adapter: {ad.interface}")

    def _enable_monitor(self):
        if not self.authorized:
            self.app.set_status("Confirm authorization first.")
            return
        if not self.selected_adapter:
            self.app.set_status("Select an adapter from the list first.")
            return
        result = adapter.enable_monitor_mode(self.selected_adapter.interface)
        self.app.set_status(result["message"][:200])
        if result.get("ok") and result.get("new_interface"):
            self.selected_adapter.interface = result["new_interface"]
            self.selected_adapter.monitor_mode = True

    def _scan(self):
        if not self.authorized:
            self.app.set_status("Confirm authorization first.")
            return
        if not self.selected_adapter or not self.selected_adapter.monitor_mode:
            self.app.set_status("Enable monitor mode on a selected adapter first.")
            return
        self.app.set_status("Scanning for 15s (this blocks the UI in this first iteration)...")
        targets = scanner.scan_blocking(self.selected_adapter.interface, duration_seconds=15)
        for t in targets:
            t["score"] = score_target(t).score
            if self.vault_session_id:
                vault.add_target(self.vault_session_id, t)
        self.targets_view.set_items(targets)
        self.app.set_status(f"Scan complete: {len(targets)} target(s) found and saved to vault.")

    def _select_target(self, target, idx):
        self.app.set_status(f"Selected target: {target.get('essid')}")

    def draw(self, win, height, width):
        win.addstr(0, 1, "Scanner & Target Selection", curses.A_BOLD)

        y = 2
        if not self.hw.ready:
            win.addstr(y, 1, "Hardware not ready:", curses.A_BOLD)
            y += 1
            for note in self.hw.notes:
                win.addstr(y, 1, ("- " + note)[: width - 2])
                y += 1
        else:
            win.addstr(y, 1, "Hardware checks passed.")
            y += 1

        win.addstr(y, 1, f"Authorization confirmed: {'YES' if self.authorized else 'NO'}")
        y += 2

        win.addstr(y, 1, "Detected adapters:", curses.A_UNDERLINE)
        self.adapter_view.draw(win, y + 1, 1, 4, width // 2 - 2,
                                line_fmt=lambda a: f"{a.interface} monitor={a.monitor_mode}")

        win.addstr(y, width // 2 + 1, "Targets found:", curses.A_UNDERLINE)
        self.targets_view.draw(win, y + 1, width // 2 + 1, 4, width // 2 - 2,
                                line_fmt=lambda t: f"{t.get('essid','?'):<18} score={t.get('score')}")

        self.draw_buttons(win, y + 6, 1, self.buttons)

    def handle_key(self, key):
        if key == curses.KEY_UP:
            self.adapter_view.move(-1)
            return True
        if key == curses.KEY_DOWN:
            self.adapter_view.move(1)
            return True
        if key in (curses.KEY_ENTER, 10, 13):
            self.adapter_view.activate()
            return True
        return False

    def handle_click(self, y, x):
        idx = self.adapter_view.click_to_index(y, x)
        if idx is not None:
            self.adapter_view.selected_index = idx
            self.adapter_view.activate()
            return True
        idx = self.targets_view.click_to_index(y, x)
        if idx is not None:
            self.targets_view.selected_index = idx
            self.targets_view.activate()
            return True
        return super().handle_click(y, x)
