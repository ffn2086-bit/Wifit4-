"""
ui/app.py

The App owns the curses screen, the top tab bar (one Button per section),
a bottom StatusBar, and delegates the content region to whichever section
module is active. Sections implement a small interface:

    class SectionBase:
        def __init__(self, app): ...
        def draw(self, win, height, width): ...
        def handle_key(self, key): ...          # returns True if consumed
        def handle_click(self, y, x): ...        # returns True if consumed
        def on_enter(self): ...                   # called when tab becomes active
"""
import curses

from core.config import SECTIONS, APP_NAME, APP_VERSION
from ui.theme import init_theme, PAIR_HEADER
from ui.widgets import Button, StatusBar


class App:
    def __init__(self, stdscr, sections_factory):
        self.stdscr = stdscr
        self.status = StatusBar()
        self.active_key = SECTIONS[0][0]
        self.tab_buttons = []
        # sections_factory: dict[str, SectionBase] built lazily so each
        # section can depend on `self` (e.g. to push status messages).
        self.sections = sections_factory(self)
        self._build_tabs()
        self.sections[self.active_key].on_enter()

    def _build_tabs(self):
        self.tab_buttons = []
        for key, label in SECTIONS:
            self.tab_buttons.append(
                Button(label, key[0], (lambda k=key: self.switch_to(k)))
            )

    def switch_to(self, key):
        if key != self.active_key:
            self.active_key = key
            self.status.set(f"Switched to: {dict(SECTIONS)[key]}")
            self.sections[key].on_enter()

    def set_status(self, text, attr=curses.A_NORMAL):
        self.status.set(text, attr)

    # ---- drawing -------------------------------------------------------
    def draw(self):
        self.stdscr.erase()
        height, width = self.stdscr.getmaxyx()

        header = f" {APP_NAME} v{APP_VERSION} "
        self.stdscr.addstr(0, 0, header.ljust(width), curses.color_pair(PAIR_HEADER))

        x = 0
        for btn in self.tab_buttons:
            focused = (btn.key_hint == self.active_key[0])
            _, _, _, w = btn.draw(self.stdscr, 1, x, focused=focused)
            x += w + 1

        content_win = self.stdscr.derwin(height - 3, width, 2, 0)
        content_win.erase()
        self.sections[self.active_key].draw(content_win, height - 3, width)
        content_win.noutrefresh()

        self.status.draw(self.stdscr, height - 1, width)
        self.stdscr.noutrefresh()
        curses.doupdate()

    # ---- input -----------------------------------------------------------
    def handle_mouse(self, my, mx):
        # Tab bar hit-test first
        for btn in self.tab_buttons:
            if btn.contains(my, mx):
                btn.activate()
                return
        # Otherwise hand off to the active section, translated into its
        # content-window-relative coordinates (content starts at row 2).
        self.sections[self.active_key].handle_click(my - 2, mx)

    def run(self):
        curses.curs_set(0)
        self.stdscr.keypad(True)
        curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
        self.stdscr.timeout(150)  # periodic redraw tick for live scan views

        while True:
            self.draw()
            try:
                key = self.stdscr.getch()
            except curses.error:
                key = -1

            if key == -1:
                continue
            if key == curses.KEY_MOUSE:
                try:
                    _, mx, my, _, bstate = curses.getmouse()
                except curses.error:
                    continue
                if bstate & curses.BUTTON1_CLICKED or bstate & curses.BUTTON1_PRESSED:
                    self.handle_mouse(my, mx)
                continue
            if key in (ord('q'), ord('Q')):
                break

            # tab hotkeys (first letter of each section label)
            matched_tab = False
            for sec_key, _ in SECTIONS:
                if key in (ord(sec_key[0]), ord(sec_key[0].upper())):
                    self.switch_to(sec_key)
                    matched_tab = True
                    break
            if matched_tab:
                continue

            self.sections[self.active_key].handle_key(key)


def main(sections_factory):
    def _run(stdscr):
        init_theme()
        app = App(stdscr, sections_factory)
        app.run()

    curses.wrapper(_run)
