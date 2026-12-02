#!/usr/bin/env python3
"""
Run Griffin Persona straight from this folder, no .deb install needed.

    pip install -r requirements.txt
    python3 run.py

System-changing actions still go through the privileged helper via pkexec,
but since the .deb (and its PolicyKit action) isn't installed in this mode,
point GRIFFIN_PERSONA_HELPER at the copy in this folder first:

    export GRIFFIN_PERSONA_HELPER="$(pwd)/helper/griffin-persona-helper"

Without the package's PolicyKit action installed, pkexec falls back to its
generic admin-auth prompt (and won't cache it for the session the way the
shipped .deb does) — fine for testing, just not the final UX.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from griffin_persona.main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
