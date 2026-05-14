"""Root conftest: ensure the repo root is on sys.path so that
``import backend.*`` resolves to the local source tree regardless of
collection order or installed namespace packages."""
from __future__ import annotations

import sys
from pathlib import Path

# backend/ lives inside botsquad-studio/backend/, so the repo root (the
# directory that *contains* the backend/ package directory) is one level up.
_repo_root = str(Path(__file__).parent.parent)
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)
