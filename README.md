# Wifite4 (Termux Edition)

An educational / authorized wireless-security auditing lab tool for Termux,
inspired by Wifite3's workflow, rebuilt with a clickable terminal UI,
a wordlist/rule engine, a simulation lab, and AI-assisted analysis hooks.

## ⚠️ Scope & Authorization Gate

Wifite4 **only** operates against networks you own or are explicitly
authorized (in writing) to test. On first run — and every run — it shows
a mandatory authorization prompt (`core/preflight.py`) that must be
accepted before any live scanning/attack module unlocks. **Simulation Mode**
needs no authorization because it never touches real RF hardware or
real networks.

This codebase intentionally ships the live-attack modules (`core/adapter.py`,
`core/scanner.py`, the Attacks section) as **thin, auditable wrappers around
standard, publicly-documented Linux wireless tools** (`airmon-ng`,
`airodump-ng`, `aireplay-ng`, `hcxdumptool`, `wpa_supplicant`) — the same
tools Wifite/Wifite2/Wifite3 already orchestrate. We are not adding any new
attack technique beyond what those upstream tools already perform; Wifite4's
job is UI, workflow, scoring, wordlist management, and reporting on top of
them.

## Directory Layout

```
wifite4/
├── main.py                     # Entry point, curses init, section router
├── requirements.txt
├── core/
│   ├── config.py               # Paths, constants, user settings
│   ├── preflight.py            # Hardware checks + authorization gate
│   ├── adapter.py              # USB Wi-Fi adapter detection / monitor mode
│   ├── scanner.py              # airodump-ng wrapper -> structured targets
│   ├── vault.py                # SQLite-backed results/session vault
│   └── logger.py                # Structured logging to data/logs/
├── ui/
│   ├── app.py                  # Main curses event loop + section switcher
│   ├── widgets.py               # Button / Panel / ListView / StatusBar
│   ├── theme.py                  # Color pairs
│   └── sections/
│       ├── scanner_section.py
│       ├── attacks_section.py
│       ├── wordlists_section.py
│       ├── ai_section.py
│       ├── simulation_section.py
│       └── vault_section.py
├── wordlists/
│   ├── manager.py               # Load/filter/dedupe .txt wordlists
│   ├── rules.py                 # Mutation rule engine (leet, append, case)
│   └── profiles/                # Saved wordlist profile JSON files
├── ai/
│   ├── analyzer.py               # Local heuristic analysis + pluggable LLM hook
│   └── prompts.py                 # Prompt templates for the LLM hook
├── simulation/
│   ├── lab.py                     # Simulated targets & fake capture flow
│   └── fixtures/sample_targets.json
├── scoring/
│   └── score_engine.py            # Security posture scoring model
└── reports/
    └── report_generator.py        # Markdown/JSON/HTML report export
```

## Running it

```bash
pkg install python ncurses
pip install -r requirements.txt
python main.py
```

Mouse-clickable buttons require a terminal that reports xterm mouse events
(Termux's default terminal does). If mouse isn't available, every button is
also bound to a number/letter key shown on its label.
