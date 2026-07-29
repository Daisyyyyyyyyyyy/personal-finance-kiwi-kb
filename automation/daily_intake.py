#!/usr/bin/env python3
"""Compatibility wrapper for the daily intake entrypoint."""

from __future__ import annotations

import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
runpy.run_path(str(ROOT / "_system" / "automation" / "daily_intake.py"), run_name="__main__")
