import curses

from ui.sections import SectionBase
from ui.widgets import Button


class AttacksSection(SectionBase):
    """
    Placeholder for the next iteration. This section will wrap
    `aireplay-ng` (deauth, to force a handshake) and `hcxdumptool` /
    `hcxpcapngtool` (PMKID capture) the same way core/adapter.py and
    core/scanner.py wrap airmon-ng/airodump-ng -- thin, logged subprocess
    calls against a target the user selected (with saved score/context)
    in the Scanner section, never a freeform BSSID typed with no prior
    scan record.

    Planned buttons for the next pass:
      - "Capture Handshake (deauth)" -> aireplay-ng wrapper, writes .cap,
        registers the file via core.vault.add_capture().
      - "Capture PMKID"              -> hcxdumptool wrapper.
      - "Stop Attack"                 -> terminate the running subprocess.

    Kept out of this iteration so we can review/adjust the Scanner and
    overall UX first, per your "iterate step by step" request.
    """

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [
            Button("Back to Scanner", "b", lambda: self.app.switch_to("scanner")),
        ]

    def on_enter(self):
        self.app.set_status("Attacks: architecture stub -- select a target in Scanner first, "
                             "then we'll wire deauth/handshake/PMKID wrappers here next.")

    def draw(self, win, height, width):
        win.addstr(0, 1, "Attacks & Captures (coming in the next iteration)", curses.A_BOLD)
        lines = [
            "This tab will host:",
            "  - Handshake capture (aireplay-ng deauth wrapper)",
            "  - PMKID capture (hcxdumptool wrapper)",
            "  - A live subprocess status + Stop button",
            "",
            "Each action will require:",
            "  1. A target selected in the Scanner section (with vault record)",
            "  2. Authorization already confirmed in this session",
            "",
            "Press B or click below to jump back to Scanner.",
        ]
        for i, line in enumerate(lines):
            try:
                win.addstr(2 + i, 1, line[: width - 2])
            except curses.error:
                pass
        self.draw_buttons(win, len(lines) + 3, 1, self.buttons)
