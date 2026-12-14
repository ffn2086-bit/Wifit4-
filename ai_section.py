import curses

from ui.sections import SectionBase
from ui.widgets import Button, ListView
from ai.analyzer import LocalHeuristicAnalyzer
from scoring.score_engine import score_target
from core import vault


class AISection(SectionBase):
    """
    Lets the user pick any target saved in the Vault (from either a live
    session or a Simulation session) and get a plain-English, factor-by-
    factor explanation of its score plus suggested lab exercises.
    """

    def __init__(self, app):
        super().__init__(app)
        self.analyzer = LocalHeuristicAnalyzer()
        self.targets = []
        self.list_view = ListView(items=[], on_select=self._on_select)
        self.explanation_lines = ["Select a target on the left to see an AI-assisted breakdown."]
        self.buttons = [Button("Refresh from Vault", "r", self._refresh)]

    def on_enter(self):
        self._refresh()

    def _refresh(self):
        self.targets = []
        for session in vault.list_sessions():
            self.targets.extend(vault.list_targets(session["id"]))
        self.list_view.set_items(self.targets)
        self.app.set_status(f"Loaded {len(self.targets)} target(s) from vault for analysis.")

    def _on_select(self, target_row, idx):
        result = score_target(target_row)
        explanation = self.analyzer.explain_target(target_row, result)
        lines = [explanation.summary, ""]
        lines.append("Why it scored this way:")
        lines.extend(f"  - {b}" for b in explanation.bullets)
        lines.append("")
        lines.append("Suggested lab exercises:")
        lines.extend(f"  - {e}" for e in explanation.suggested_lab_exercises)
        self.explanation_lines = lines

    def draw(self, win, height, width):
        win.addstr(0, 1, "AI Analysis -- pick a vault target for an explained score breakdown",
                   curses.A_BOLD)
        col_split = width // 3

        self.list_view.draw(
            win, 2, 1, height - 4, col_split - 2,
            line_fmt=lambda t: f"{t.get('essid','?'):<20} {t.get('encryption','?'):<5}",
        )

        try:
            win.vline(2, col_split, curses.ACS_VLINE, height - 4)
        except curses.error:
            pass

        for i, line in enumerate(self.explanation_lines[: height - 5]):
            try:
                win.addstr(2 + i, col_split + 2, line[: width - col_split - 3])
            except curses.error:
                pass

        self.draw_buttons(win, height - 2, 1, self.buttons)

    def handle_key(self, key):
        if key == curses.KEY_UP:
            self.list_view.move(-1)
            return True
        if key == curses.KEY_DOWN:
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
