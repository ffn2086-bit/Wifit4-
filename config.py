"""
core/config.py
Central paths & constants. Nothing in here executes network or wireless
operations — it's pure configuration so every other module imports from
one source of truth.
"""
import os

APP_NAME = "Wifite4"
APP_VERSION = "0.1.0-dev"

# Root of the project (parent of this file's directory)
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_DIR = os.path.join(ROOT_DIR, "data")
LOG_DIR = os.path.join(DATA_DIR, "logs")
VAULT_DB_PATH = os.path.join(DATA_DIR, "vault.sqlite3")
WORDLIST_PROFILE_DIR = os.path.join(ROOT_DIR, "wordlists", "profiles")
SIMULATION_FIXTURES_DIR = os.path.join(ROOT_DIR, "simulation", "fixtures")
REPORTS_DIR = os.path.join(DATA_DIR, "reports")

for d in (DATA_DIR, LOG_DIR, WORDLIST_PROFILE_DIR, REPORTS_DIR):
    os.makedirs(d, exist_ok=True)

# Section identifiers — used by ui/app.py router and each section module
SECTIONS = [
    ("scanner", "Scanner & Targets"),
    ("attacks", "Attacks & Captures"),
    ("wordlists", "Wordlists & Rules"),
    ("ai", "AI Analysis"),
    ("simulation", "Simulation / Lab Mode"),
    ("vault", "Vault & Reports"),
]

# Authorization gate must be accepted once per process launch before any
# live-hardware section (scanner/attacks) becomes interactive.
AUTHORIZATION_TEXT = (
    "Wifite4 is an authorized security-auditing and educational lab tool.\n"
    "By continuing you confirm that:\n"
    "  1. You own every network you scan or test, OR you hold explicit,\n"
    "     written authorization from the network owner to test it.\n"
    "  2. You will comply with all local, state/provincial, and federal law.\n"
    "  3. You understand Simulation Mode is available for practice with no\n"
    "     authorization required, because it never touches real hardware.\n"
)
