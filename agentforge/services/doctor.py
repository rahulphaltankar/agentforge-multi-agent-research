"""`agentforge doctor`: reports readiness. It prints whether a setting is present, never its value."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

from agentforge.config import PROVIDER_KEY_VARIABLES, Settings

REQUIRED_PACKAGES = ["crewai", "crewai_tools", "pydantic", "httpx", "dotenv"]


def run_doctor(settings: Settings, env_file: Path = Path(".env")) -> tuple[list[str], bool]:
    """Return (report lines, all_live_ready)."""
    lines: list[str] = []
    ok = True

    def line(label: str, good: bool, detail: str = "") -> None:
        nonlocal ok
        ok = ok and good
        lines.append(
            f"[{'OK' if good else 'MISSING'}] {label}" + (f" - {detail}" if detail else "")
        )

    version = sys.version_info
    py_ok = (3, 10) <= (version.major, version.minor) < (3, 14)
    line(
        "Python version",
        py_ok,
        f"{version.major}.{version.minor}.{version.micro} (CrewAI requires >=3.10,<3.14)",
    )

    for package in REQUIRED_PACKAGES:
        try:
            importlib.import_module(package)
            line(f"package {package}", True)
        except ImportError:
            line(f"package {package}", False, "run scripts/setup.ps1")

    line(
        ".env file",
        env_file.is_file(),
        str(env_file) if env_file.is_file() else "not found; copy .env.example",
    )
    line("LLM_PROVIDER", bool(settings.provider), settings.provider or "not set")
    line("LLM_MODEL", bool(settings.model), settings.model or "not set")
    if settings.provider in PROVIDER_KEY_VARIABLES:
        key_var = PROVIDER_KEY_VARIABLES[settings.provider]
        line(
            key_var, bool(os.environ.get(key_var)), "set" if os.environ.get(key_var) else "not set"
        )
    line(
        "SERPER_API_KEY",
        bool(settings.serper_api_key),
        "set" if settings.serper_api_key else "not set",
    )

    out = settings.output_dir
    try:
        out.mkdir(parents=True, exist_ok=True)
        probe = out / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        line("output directory writable", True, str(out))
    except OSError as exc:
        line("output directory writable", False, f"{out}: {exc.__class__.__name__}")

    lines.append("")
    lines.append(
        "Demo mode needs no keys. Live mode needs LLM_PROVIDER, LLM_MODEL, the provider key and SERPER_API_KEY."
    )
    return lines, ok
