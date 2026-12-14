"""
ui/widgets.py

Minimal, dependency-free widget set built on stdlib curses.
Every clickable widget registers its screen-space bounding box into the
App's hit-test list each frame; app.py turns BUTTON1_CLICKED mouse events
into a hit-test lookup and calls the widget's on_activate().

Termux note: the default Termux terminal app reports xterm-style mouse
events, so `curses.mousemask(curses.ALL_MOUSE_EVENTS)` works out of the box.
If a user's terminal doesn't support mouse reporting, every Button also
shows a bracketed key hint (e.g. "[S]can") that triggers the same action.
"""
import curses

from ui.theme import PAIR_BUTTON, PAIR_BUTTON_FOCUS, PAIR_MUTED


class Button:
    def __init__(self, label, key_hint, on_activate, enabled=True):
        """
        label: visible text, e.g. "Scan"
        key_hint: single character the user can press instead of clicking,
                  e.g. "s" -- rendered as "[S]can" if it's the first letter.
        on_activate: callable()
        """
        self.label = label
        self.key_hint = key_hint.lower()
        self.on_activate = on_activate
        self.enabled = enabled
        self.bounds = (0, 0, 0, 0)  # y, x, height, width -- set on draw

    def render_text(self):
        idx = self.label.lower().find(self.key_hint)
        if idx == -1:
            return f"[{self.key_hint.upper()}] {self.label}"
        return f"{self.label[:idx]}[{self.label[idx].upper()}]{self.label[idx+1:]}"

    def draw(self, win, y, x, focused=False):
        text = f" {self.render_text()} "
        attr = curses.color_pair(PAIR_BUTTON_FOCUS if focused else PAIR_BUTTON)
        if not self.enabled:
            attr = curses.color_pair(PAIR_MUTED) | curses.A_DIM
        if focused:
            attr |= curses.A_BOLD
        try:
            win.addstr(y, x, text, attr)
        except curses.error:
            pass  # off-screen edge case, ignore rather than crash the TUI
        self.bounds = (y, x, 1, len(text))
        return self.bounds

    def contains(self, my, mx):
        y, x, h, w = self.bounds
        return y <= my < y + h and x <= mx < x + w

    def activate(self):
        if self.enabled and self.on_activate:
            self.on_activate()


class Panel:
    """A bordered region with a title, used to group widgets visually."""

    def __init__(self, title, y, x, height, width):
        self.title = title
        self.y, self.x, self.height, self.width = y, x, height, width

    def draw(self, stdscr):
        win = stdscr.derwin(self.height, self.width, self.y, self.x)
        win.erase()
        win.box()
        if self.title:
            win.addstr(0, 2, f" {self.title} ", curses.A_BOLD)
        return win


class ListView:
    """Scrollable, clickable list -- used for target lists, wordlist entries, etc."""

    def __init__(self, items=None, on_select=None):
        self.items = items or []
        self.on_select = on_select
        self.selected_index = 0
        self.scroll_offset = 0
        self.bounds = (0, 0, 0, 0)

    def set_items(self, items):
        self.items = items
        self.selected_index = min(self.selected_index, max(0, len(items) - 1))

    def move(self, delta):
        if not self.items:
            return
        self.selected_index = max(0, min(len(self.items) - 1, self.selected_index + delta))

    def activate(self):
        if self.items and self.on_select:
            self.on_select(self.items[self.selected_index], self.selected_index)

    def draw(self, win, y, x, height, width, line_fmt=str):
        visible = height
        if self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        elif self.selected_index >= self.scroll_offset + visible:
            self.scroll_offset = self.selected_index - visible + 1

        for row in range(visible):
            idx = self.scroll_offset + row
            if idx >= len(self.items):
                break
            text = line_fmt(self.items[idx])[: max(0, width - 1)]
            attr = curses.A_REVERSE if idx == self.selected_index else curses.A_NORMAL
            try:
                win.addstr(y + row, x, text.ljust(width - 1), attr)
            except curses.error:
                pass
        self.bounds = (y, x, visible, width)

    def click_to_index(self, my, mx):
        y, x, h, w = self.bounds
        if y <= my < y + h and x <= mx < x + w:
            idx = self.scroll_offset + (my - y)
            if idx < len(self.items):
                return idx
        return None


class StatusBar:
    def __init__(self):
        self.text = ""
        self.attr = curses.A_NORMAL

    def set(self, text, attr=curses.A_NORMAL):
        self.text = text
        self.attr = attr

    def draw(self, stdscr, y, width):
        try:
            stdscr.addstr(y, 0, self.text.ljust(width - 1)[: width - 1], self.attr)
        except curses.error:
            pass
