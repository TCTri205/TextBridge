#!/usr/bin/env python3
"""
sync_docs_index.py

Generates a README.md file in the root of the docs directory,
acting as a Table of Contents (Mục lục) for all markdown files.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def get_first_heading(file_path: Path) -> str:
    """Read the first H1 heading from a markdown file."""
    try:
        content = file_path.read_text(encoding="utf-8")
        for line in content.splitlines():
            # Match # Heading or ## Heading
            match = re.match(r'^#\s+(.+)$', line)
            if match:
                return match.group(1).strip()
    except Exception:
        pass
    
    # Fallback to filename if no H1 heading is found
    return file_path.stem.replace('_', ' ')


def generate_index(docs_dir: Path) -> str:
    """Generate Markdown index for docs directory."""
    lines = [
        "# TextBridge Documentation Index",
        "",
        "Welcome to the TextBridge documentation. This index is auto-generated to help you navigate.",
        ""
    ]
    
    # Get all subdirectories starting with numbers (e.g. 00_..., 01_...)
    subdirs = sorted([d for d in docs_dir.iterdir() if d.is_dir() and re.match(r'^\d{2}_', d.name)])
    
    for subdir in subdirs:
        # Create heading for directory, e.g. "01_Product_Requirements" -> "01 Product Requirements"
        dir_title = subdir.name.replace('_', ' ')
        lines.append(f"## {dir_title}")
        lines.append("")
        
        md_files = sorted(subdir.glob("*.md"))
        if not md_files:
            lines.append("*No document files found.*")
        else:
            for md_file in md_files:
                title = get_first_heading(md_file)
                # Ensure correct path conversion for GitHub Markdown
                rel_path = md_file.relative_to(docs_dir).as_posix()
                lines.append(f"- [{title}]({rel_path})")
                
        lines.append("")
        
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate docs directory index (README.md).")
    parser.add_argument("directory", nargs="?", default="docs", help="Docs directory path")
    parser.add_argument("--dry-run", action="store_true", help="Print instead of writing file")
    args = parser.parse_args()

    # Look for docs starting from the repo root or current dir
    target_dir = Path(args.directory).resolve()
    if not target_dir.is_dir():
        target_dir = Path(__file__).resolve().parents[1] / args.directory
        if not target_dir.is_dir():
            print(f"Error: Directory '{args.directory}' not found.")
            return 1

    print(f"Generating index for: {target_dir}")
    index_md = generate_index(target_dir)
    
    if args.dry_run:
        print("\n--- DRY RUN OUTPUT ---\n")
        print(index_md)
        return 0
        
    readme_path = target_dir / "README.md"
    readme_path.write_text(index_md + "\n", encoding="utf-8")
    print(f"Generated docs index at: {readme_path}")
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
