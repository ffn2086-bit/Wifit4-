"""ui/theme.py -- color pair registration, called once at startup."""
import curses

PAIR_DEFAULT = 1
PAIR_HEADER = 2
PAIR_BUTTON = 3
PAIR_BUTTON_FOCUS = 4
PAIR_OK = 5
PAIR_WARN = 6
PAIR_DANGER = 7
PAIR_MUTED = 8


def init_theme():
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(PAIR_DEFAULT, curses.COLOR_WHITE, -1)
    curses.init_pair(PAIR_HEADER, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(PAIR_BUTTON, curses.COLOR_CYAN, -1)
    curses.init_pair(PAIR_BUTTON_FOCUS, curses.COLOR_BLACK, curses.COLOR_CYAN)
    curses.init_pair(PAIR_OK, curses.COLOR_GREEN, -1)
    curses.init_pair(PAIR_WARN, curses.COLOR_YELLOW, -1)
    curses.init_pair(PAIR_DANGER, curses.COLOR_RED, -1)
    curses.init_pair(PAIR_MUTED, curses.COLOR_WHITE, -1)
