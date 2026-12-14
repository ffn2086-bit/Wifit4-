#!/usr/bin/env python3
"""
Wifite4 entry point.

Run with: python main.py

This only wires modules together -- all real logic lives in core/, ui/,
wordlists/, ai/, simulation/, scoring/, and reports/.
"""
from ui.app import main as run_app
from ui.sections.scanner_section import ScannerSection
from ui.sections.attacks_section import AttacksSection
from ui.sections.wordlists_section import WordlistsSection
from ui.sections.ai_section import AISection
from ui.sections.simulation_section import SimulationSection
from ui.sections.vault_section import VaultSection


def build_sections(app):
    return {
        "scanner": ScannerSection(app),
        "attacks": AttacksSection(app),
        "wordlists": WordlistsSection(app),
        "ai": AISection(app),
        "simulation": SimulationSection(app),
        "vault": VaultSection(app),
    }


if __name__ == "__main__":
    run_app(build_sections)
