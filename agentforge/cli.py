"""Command-line interface: `python -m agentforge {research,demo,doctor}`."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from agentforge.config import DEPTH_ROUNDS, ConfigError, load_settings
from agentforge.services.doctor import run_doctor
from agentforge.services.runner import DEMO_QUESTION, InputError, run_research


def _configure_logging(verbose: bool) -> None:
    # Windows consoles default to cp1252; CrewAI's event output includes Unicode symbols.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%H:%M:%S"))
    root = logging.getLogger("agentforge")
    root.handlers[:] = [handler]
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    root.propagate = False


def _report_outcome(outcome) -> int:
    print()
    print(f"Run status : {outcome.status}")
    print(f"Mode outputs in : {outcome.run_dir}")
    print(
        f"Research rounds : {outcome.research_rounds}   Revision rounds : {outcome.revision_rounds}"
    )
    if outcome.report_path:
        print(f"Report     : {outcome.report_path}")
        return 0
    print(f"No report published. Reason: {outcome.halt_reason}")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentforge",
        description="AgentForge: a multi-agent research workflow built with CrewAI Crews and Flows.",
    )
    parser.add_argument("--verbose", action="store_true", help="show debug logging")
    sub = parser.add_subparsers(dest="command", required=True)

    research = sub.add_parser("research", help="run live research (needs LLM and Serper keys)")
    research.add_argument("--topic", required=True, help="the research question")
    research.add_argument("--depth", choices=sorted(DEPTH_ROUNDS), default="standard")
    research.add_argument("--output", type=Path, default=None, help="output directory")

    demo = sub.add_parser("demo", help="run the synthetic demo (no keys, no network)")
    demo.add_argument("--topic", default=DEMO_QUESTION, help="question to show in the demo")
    demo.add_argument("--depth", choices=sorted(DEPTH_ROUNDS), default="standard")
    demo.add_argument("--output", type=Path, default=None, help="output directory")

    sub.add_parser("doctor", help="check the environment without revealing secret values")
    sub.add_parser("web", help="start the web app; open the address it prints in your browser")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _configure_logging(args.verbose)
    settings = load_settings()

    try:
        if args.command == "web":
            import subprocess

            app_path = Path(__file__).parent / "web" / "app.py"
            print("Starting AgentForge web app. Open the address shown below in your browser.")
            return subprocess.call(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    str(app_path),
                    "--server.headless=true",
                    "--browser.gatherUsageStats=false",
                ]
            )

        if args.command == "doctor":
            lines, ok = run_doctor(settings)
            print("\n".join(lines))
            return 0 if ok else 1

        if args.command == "demo":
            outcome = run_research(
                question=args.topic,
                mode="demo",
                depth=args.depth,
                settings=settings,
                output_root=args.output,
            )
            print("DEMO MODE: synthetic fixture data, not live research.")
            return _report_outcome(outcome)

        if args.command == "research":
            outcome = run_research(
                question=args.topic,
                mode="live",
                depth=args.depth,
                settings=settings,
                output_root=args.output,
            )
            return _report_outcome(outcome)
    except (ConfigError, InputError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
