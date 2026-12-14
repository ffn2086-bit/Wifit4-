import curses

from ui.sections import SectionBase
from ui.widgets import Button, ListView
from wordlists.manager import WordlistFilter, WordlistProfile, load_filtered, save_profile, list_profiles
from wordlists.rules import RULES, apply_rules


class WordlistsSection(SectionBase):
    def __init__(self, app):
        super().__init__(app)
        self.source_path = ""
        self.filt = WordlistFilter(min_length=8, max_length=63)
        self.active_rules = []
        self.preview = []
        self.profile_list_view = ListView(items=list_profiles(), on_select=self._load_profile)
        self.buttons = [
            Button("Load Path", "l", self._prompt_load_path),
            Button("Toggle Leetspeak", "t", lambda: self._toggle_rule("leetspeak")),
            Button("Toggle Suffixes", "x", lambda: self._toggle_rule("append_common_suffix")),
            Button("Build Preview", "b", self._build_preview),
            Button("Save Profile", "s", self._save_profile),
        ]

    def on_enter(self):
        self.app.set_status("Wordlists: point this at any .txt file (one word per line).")

    def _toggle_rule(self, name):
        if name in self.active_rules:
            self.active_rules.remove(name)
        else:
            self.active_rules.append(name)
        self.app.set_status(f"Active rules: {', '.join(self.active_rules) or '(none)'}")

    def _prompt_load_path(self):
        # Minimal inline path entry via curses; a dedicated modal/input
        # widget can replace this in a later iteration.
        curses.echo()
        self.app.stdscr.addstr(0, 0, " " * 80)
        self.app.stdscr.addstr(0, 0, "Enter .txt path: ")
        self.app.stdscr.refresh()
        path = self.app.stdscr.getstr(0, 18, 200).decode("utf-8", errors="ignore").strip()
        curses.noecho()
        if path:
            self.source_path = path
            self.app.set_status(f"Source set: {path}")

    def _build_preview(self):
        if not self.source_path:
            self.app.set_status("Set a source .txt path first (Load Path).")
            return
        try:
            words = load_filtered(self.source_path, self.filt, limit=5000)
        except Exception as e:
            self.app.set_status(f"Failed to load wordlist: {e}")
            return
        if self.active_rules:
            words = apply_rules(words, self.active_rules, cap=20000)
        self.preview = words[:200]  # cap what we render, not what we compute
        self.app.set_status(f"Preview built: {len(words)} words after filters/rules "
                             f"(showing first {len(self.preview)}).")

    def _save_profile(self):
        if not self.source_path:
            self.app.set_status("Nothing to save -- set a source path first.")
            return
        name = f"profile_{len(list_profiles()) + 1}"
        profile = WordlistProfile(
            name=name, source_path=self.source_path, filt=self.filt, rule_names=self.active_rules,
        )
        path = save_profile(profile)
        self.profile_list_view.set_items(list_profiles())
        self.app.set_status(f"Saved profile '{name}' -> {path}")

    def _load_profile(self, name, idx):
        from wordlists.manager import load_profile
        profile = load_profile(name)
        self.source_path = profile.source_path
        self.filt = profile.filt
        self.active_rules = profile.rule_names
        self.app.set_status(f"Loaded profile '{name}'.")

    def draw(self, win, height, width):
        win.addstr(0, 1, "Wordlists & Rule Engine", curses.A_BOLD)
        win.addstr(1, 1, f"Source: {self.source_path or '(none set)'}")
        win.addstr(2, 1, f"Filter: length {self.filt.min_length}-{self.filt.max_length}")
        win.addstr(3, 1, f"Active rules: {', '.join(self.active_rules) or '(none)'} "
                         f"(available: {', '.join(RULES.keys())})")

        self.draw_buttons(win, 5, 1, self.buttons)

        win.addstr(7, 1, "Saved profiles:", curses.A_UNDERLINE)
        self.profile_list_view.draw(win, 8, 1, 5, width // 3)

        win.addstr(7, width // 3 + 2, "Preview (first 200 after filters/rules):", curses.A_UNDERLINE)
        for i, word in enumerate(self.preview[: height - 9]):
            try:
                win.addstr(8 + i, width // 3 + 2, word[: width - (width // 3) - 3])
            except curses.error:
                pass

    def handle_key(self, key):
        if key == curses.KEY_UP:
            self.profile_list_view.move(-1)
            return True
        if key == curses.KEY_DOWN:
            self.profile_list_view.move(1)
            return True
        if key in (curses.KEY_ENTER, 10, 13):
            self.profile_list_view.activate()
            return True
        return False

    def handle_click(self, y, x):
        idx = self.profile_list_view.click_to_index(y, x)
        if idx is not None:
            self.profile_list_view.selected_index = idx
            self.profile_list_view.activate()
            return True
        return super().handle_click(y, x)
