import curses

from ui.sections import SectionBase
from ui.widgets import Button, ListView
from simulation.lab import SimulationSession
from scoring.score_engine import score_target
from core import vault


class SimulationSection(SectionBase):
    def __init__(self, app):
        super().__init__(app)
        self.session = SimulationSession()
        self.vault_session_id = None
        self.list_view = ListView(items=self.session.targets, on_select=self._on_select)
        self.buttons = [
            Button("Capture Selected", "c", self._capture_selected),
            Button("Reset Lab", "r", self._reset),
            Button("Save to Vault", "v", self._save_to_vault),
        ]

    def on_enter(self):
        self.app.set_status("Simulation Mode: safe practice, no real hardware/network touched.")

    def _on_select(self, target, idx):
        self.app.set_status(f"Selected (sim): {target.essid}")

    def _capture_selected(self):
        if not self.list_view.items:
            return
        target = self.list_view.items[self.list_view.selected_index]
        result = self.session.simulate_capture(target.bssid)
        self.app.set_status(result["message"])

    def _reset(self):
        self.session.reset()
        self.app.set_status("Simulation lab reset.")

    def _save_to_vault(self):
        if self.vault_session_id is None:
            self.vault_session_id = vault.start_session("simulation", notes="Lab practice session")
        for t in self.session.targets:
            target_dict = {
                "bssid": t.bssid, "essid": t.essid, "channel": t.channel,
                "encryption": t.encryption, "signal": t.signal, "wps": t.wps,
            }
            score = score_target(target_dict)
            target_dict["score"] = score.score
            vault.add_target(self.vault_session_id, target_dict)
        self.app.set_status(f"Saved {len(self.session.targets)} simulated targets to vault "
                             f"(session #{self.vault_session_id}).")

    def draw(self, win, height, width):
        win.addstr(0, 1, "Simulated Lab Targets (press C to fake-capture, V to save to vault)",
                   curses.A_BOLD)

        list_height = height - 8
        self.list_view.draw(
            win, 2, 1, list_height, width - 2,
            line_fmt=lambda t: (
                f"{t.essid:<24} {t.encryption:<6} ch{t.channel:<3} "
                f"{'[WPS]' if t.wps else '     '} "
                f"{'CAPTURED:' + t.capture_type if t.captured else ''}"
            ),
        )

        self.draw_buttons(win, list_height + 3, 1, self.buttons)

        log_y = list_height + 5
        win.addstr(log_y, 1, "Recent log:", curses.A_UNDERLINE)
        for i, entry in enumerate(self.session.log[-(height - log_y - 2):]):
            try:
                win.addstr(log_y + 1 + i, 1, entry[: width - 2])
            except curses.error:
                pass

    def handle_key(self, key):
        if key in (curses.KEY_UP,):
            self.list_view.move(-1)
            return True
        if key in (curses.KEY_DOWN,):
            self.list_view.move(1)
            return True
        if key in (curses.KEY_ENTER, 10, 13):
            self.list_view.activate()
            return True
        return False

    def handle_click(self, y, x):
        idx = self.list_view.click_to_index(y, x)
        if idx is not None:
            self.list_view.selected_index = idx
            self.list_view.activate()
            return True
        return super().handle_click(y, x)
