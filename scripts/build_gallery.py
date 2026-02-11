#!/usr/bin/env python3
"""
Build Gallery - Create and configure a component gallery.

This script corresponds to Step 2 of the Studio Team Deployment workflow.
It creates a component gallery (default or custom) and saves it to a JSON file.

Usage:
    # Create default gallery
    python scripts/build_gallery.py --output config/gallery/default.json

    # Create gallery from existing components
    python scripts/build_gallery.py --output config/gallery/custom.json \
        --name "My Custom Gallery" --author "Team Name"

    # Show help
    python scripts/build_gallery.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gallery.builder import GalleryBuilder, create_default_gallery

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
        "--output",
        default="config/gallery/default.json",
        help="Output path for the gallery JSON file (default: config/gallery/default.json)",
    )
    parser.add_argument(
        "--name",
        default="Default Gallery",
        help="Gallery display name (default: 'Default Gallery')",
    )
    parser.add_argument(
        "--author",
        default="",
        help="Gallery author name",
    )
    parser.add_argument(
        "--version",
        default="1.0.0",
        help="Gallery version (default: 1.0.0)",
    )
    parser.add_argument(
        "--description",
        default="Component gallery for AutoGen Studio.",
        help="Gallery description",
    )

    args = parser.parse_args()

    logger.info("Building gallery: %s", args.name)
    gallery = create_default_gallery()

    # Override metadata if specified
    gallery.metadata.author = args.author
    gallery.metadata.version = args.version
    gallery.metadata.description = args.description
    gallery.name = args.name

    # Save gallery
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    gallery.save(str(output_path))

    logger.info("Gallery saved to %s", args.output)
    logger.info(
        "  Teams: %d, Agents: %d, Models: %d, Tools: %d, Terminations: %d",
        len(gallery.teams),
        len(gallery.agents),
        len(gallery.models),
        len(gallery.tools),
        len(gallery.terminations),
    )


if __name__ == "__main__":
    main()
