#!/usr/bin/env python3
"""
Export Team - Validate and export team configurations.

This script corresponds to Step 5 of the Studio Team Deployment workflow.
It validates a team configuration and exports it to a portable JSON file
suitable for deployment or sharing.

Usage:
    # Validate a team configuration
    python scripts/export_team.py --validate config/teams/calculator_team.json

    # Export with validation
    python scripts/export_team.py --source config/teams/calculator_team.json \
        --destination exports/calculator_team.json

    # Show help
    python scripts/export_team.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.export.serializer import TeamExporter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--source",
        help="Path to source team configuration JSON",
    )
    parser.add_argument(
        "--destination",
        help="Path to write the exported configuration",
    )
    parser.add_argument(
        "--validate",
        metavar="CONFIG",
        help="Validate a team configuration (no export)",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip validation during export",
    )

    args = parser.parse_args()
    exporter = TeamExporter()

    if args.validate:
        # Validation-only mode
        if not Path(args.validate).exists():
            logger.error("File not found: %s", args.validate)
            sys.exit(1)

        errors = exporter.validate(args.validate)

        if not errors:
            print(f"OK: {args.validate} is valid.")
        else:
            print(f"Found {len(errors)} issue(s) in {args.validate}:")
            for error in errors:
                print(f"  {error}")
            actual_errors = [e for e in errors if e.severity == "error"]
            if actual_errors:
                sys.exit(1)

    elif args.source and args.destination:
        # Export mode
        if not Path(args.source).exists():
            logger.error("Source file not found: %s", args.source)
            sys.exit(1)

        try:
            exporter.export(
                source=args.source,
                destination=args.destination,
                validate_first=not args.skip_validation,
            )
            print(f"Exported: {args.source} -> {args.destination}")
        except ValueError as e:
            logger.error("Export failed: %s", e)
            sys.exit(1)

    else:
        parser.print_help()
        print("\nProvide either --validate CONFIG or --source/--destination pair.")
        sys.exit(1)


if __name__ == "__main__":
    main()
