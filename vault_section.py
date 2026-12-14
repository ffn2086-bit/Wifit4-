import curses

from ui.sections import SectionBase
from ui.widgets import Button, ListView
from core import vault
from reports.report_generator import generate_markdown_report


class VaultSection(SectionBase):
    def __init__(self, app):
        super().__init__(app)
        self.sessions_view = ListView(items=[], on_select=self._on_select_session)
        self.targets_view = ListView(items=[])
        self.selected_session = None
        self.buttons = [
            Button("Refresh", "r", self._refresh),
            Button("Export Report", "e", self._export_report),
        ]

    def on_enter(self):
        self._refresh()

    def _refresh(self):
        self.sessions_view.set_items(vault.list_sessions())
        self.app.set_status(f"{len(self.sessions_view.items)} session(s) in vault.")

    def _on_select_session(self, session, idx):
        self.selected_session = session
        self.targets_view.set_items(vault.list_targets(session["id"]))

    def _export_report(self):
        if not self.selected_session:
            self.app.set_status("Select a session first.")
            return
        targets = vault.list_targets(self.selected_session["id"])
        path = generate_markdown_report(self.selected_session, targets)
        self.app.set_status(f"Report exported: {path}")

    def draw(self, win, height, width):
        win.addstr(0, 1, "Vault / Results & Reporting", curses.A_BOLD)

        col_split = width // 2
        win.addstr(2, 1, "Sessions:", curses.A_UNDERLINE)
        self.sessions_view.draw(
            win, 3, 1, height - 6, col_split - 2,
            line_fmt=lambda s: f"#{s['id']} [{s['mode']}] {s.get('notes','')}",
        )

        win.addstr(2, col_split + 1, "Targets in selected session:", curses.A_UNDERLINE)
        self.targets_view.draw(
            win, 3, col_split + 1, height - 6, width - col_split - 2,
            line_fmt=lambda t: f"{t.get('essid','?'):<20} {t.get('encryption','?'):<5} "
                                f"score={t.get('score')}",
        )

        self.draw_buttons(win, height - 2, 1, self.buttons)

    def handle_key(self, key):
        if key == curses.KEY_UP:
            self.sessions_view.move(-1)
            return True
        if key == curses.KEY_DOWN:
            self.sessions_view.move(1)
            return True
        if key in (curses.KEY_ENTER, 10, 13):
            self.sessions_view.activate()
            return True
        return False

    def handle_click(self, y, x):
        idx = self.sessions_view.click_to_index(y, x)
        if idx is not None:
            self.sessions_view.selected_index = idx
            self.sessions_view.activate()
            return True
        return super().handle_click(y, x)
