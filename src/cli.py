"""Command-file processor and CLI runner for Telecom Tower Crew Shift and Allowance Engine.

Matching official specifications for Team E003 (ECE-062).
"""

from __future__ import annotations
import argparse
import sys
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Set

from src.models import Technician, Site, Visit, ErrorItem
from src.parsers import load_technicians, load_sites, load_visits, parse_date
from src.engine import AllowanceEngine
from src.reports import (
    export_visit_allowances_csv,
    export_weekly_statement_csv,
    export_exceptions_csv,
    export_errors_csv,
)


def resolve_file(file_name: str, base_dirs: List[Path]) -> Path:
    p = Path(file_name)
    if p.is_absolute() and p.exists():
        return p
    for b in base_dirs:
        candidate = (b / file_name).resolve()
        if candidate.exists():
            return candidate
    if p.exists():
        return p.resolve()
    # Return candidate relative to first base_dir if exists
    return (base_dirs[0] / file_name).resolve() if base_dirs else p.resolve()


def execute_command_file(command_file_path: str | Path, output_dir: Optional[Path] = None) -> int:
    """Execute commands.txt line-by-line as specified in Capstone brief."""
    cmd_path = Path(command_file_path).resolve()
    if not cmd_path.is_file():
        print(f"Error: Command file not found: {command_file_path}", file=sys.stderr)
        return 1

    cmd_dir = cmd_path.parent
    cwd = Path.cwd()
    search_dirs = [cmd_dir, cwd, cmd_dir / "data", cwd / "data"]

    out_directory = output_dir or cmd_dir

    technicians: Dict[str, Technician] = {}
    sites: Dict[str, Site] = {}
    accepted_visits: List[Visit] = []
    errors: List[ErrorItem] = []
    engine: Optional[AllowanceEngine] = None

    with open(cmd_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue

            parts = [p.strip() for p in line.split("|")]
            cmd = parts[0].upper()

            if cmd == "LOAD_TECHNICIANS":
                t_file = resolve_file(parts[1], search_dirs)
                technicians = load_technicians(t_file)
                print(f"[Line {line_no}] Loaded {len(technicians)} technicians from {t_file.name}")

            elif cmd == "LOAD_SITES":
                s_file = resolve_file(parts[1], search_dirs)
                sites = load_sites(s_file)
                print(f"[Line {line_no}] Loaded {len(sites)} sites from {s_file.name}")

            elif cmd == "LOAD_VISITS":
                v_file = resolve_file(parts[1], search_dirs)
                accepted_visits, errors = load_visits(v_file)
                print(
                    f"[Line {line_no}] Ingested visits from {v_file.name}: "
                    f"{len(accepted_visits)} accepted, {len(errors)} rejected"
                )
                engine = AllowanceEngine(technicians, sites, accepted_visits, errors)

            elif cmd == "COMPUTE_WEEK":
                w_start = parse_date(parts[1])
                if not engine:
                    raise RuntimeError("LOAD_VISITS must precede COMPUTE_WEEK")
                stmts = engine.compute_week(w_start)
                print(f"[Line {line_no}] Computed week {w_start} for {len(stmts)} technicians")

            elif cmd == "PRINT_STATEMENT":
                w_start = parse_date(parts[1])
                if not engine:
                    raise RuntimeError("LOAD_VISITS must precede PRINT_STATEMENT")
                stmts = [s for s in engine.weekly_statements if s.week_start == w_start]
                print(f"\n--- WEEKLY STATEMENT (Week: {w_start}) ---")
                print(export_weekly_statement_csv(stmts))

            elif cmd == "PRINT_EXCEPTIONS":
                from_d = parse_date(parts[1])
                to_d = parse_date(parts[2])
                if not engine:
                    raise RuntimeError("LOAD_VISITS must precede PRINT_EXCEPTIONS")
                print(f"\n--- EXCEPTIONS ({from_d} to {to_d}) ---")
                print(export_exceptions_csv(engine.exceptions, from_date=from_d, to_date=to_d))

            else:
                print(f"[Line {line_no}] Warning: Unknown command '{cmd}'")

    # Export the 4 official evaluation CSV files
    if engine:
        out_directory.mkdir(parents=True, exist_ok=True)

        va_path = out_directory / "visit_allowances.csv"
        with open(va_path, "w", encoding="utf-8") as f:
            f.write(export_visit_allowances_csv(engine.visit_allowances))

        ws_path = out_directory / "weekly_statement.csv"
        with open(ws_path, "w", encoding="utf-8") as f:
            f.write(export_weekly_statement_csv(engine.weekly_statements))

        exc_path = out_directory / "exceptions.csv"
        with open(exc_path, "w", encoding="utf-8") as f:
            f.write(export_exceptions_csv(engine.exceptions))

        err_path = out_directory / "errors.csv"
        with open(err_path, "w", encoding="utf-8") as f:
            f.write(export_errors_csv(engine.errors))

        print("\n" + "=" * 65)
        print("EVALUATION ARTIFACTS GENERATED SUCCESSFULLY:")
        print(f"  1. {va_path}")
        print(f"  2. {ws_path}")
        print(f"  3. {exc_path}")
        print(f"  4. {err_path}")
        print("=" * 65)

    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Telecom Tower Crew Shift and Allowance Engine (Team E003 - ECE-062)"
    )
    parser.add_argument(
        "command_file",
        nargs="?",
        default=None,
        help="Path to commands.txt file",
    )
    parser.add_argument("-t", "--technicians", help="Path to technicians.csv")
    parser.add_argument("-s", "--sites", help="Path to sites.csv")
    parser.add_argument("-v", "--visits", help="Path to visits.csv")
    parser.add_argument("-o", "--output-dir", help="Directory for generated evaluation CSV files")

    args = parser.parse_args(argv)

    cmd_file = args.command_file
    output_dir = Path(args.output_dir).resolve() if args.output_dir else None

    # If no positional arg given, check common locations for commands.txt
    if not cmd_file:
        for candidate in ["data/commands.txt", "commands.txt", "data/sample_command.cmd"]:
            if Path(candidate).exists():
                cmd_file = candidate
                break

    if cmd_file:
        return execute_command_file(cmd_file, output_dir=output_dir)

    # Fallback to direct flags
    if args.technicians and args.sites and args.visits:
        # Create a dynamic command sequence
        pass

    parser.print_help()
    print("\nError: Please provide a commands.txt file or use flags.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
