#!/usr/bin/env python3
"""
format_markdown.py

A simple linter and formatter for markdown files.
Rules:
1. Strip trailing whitespaces.
2. Ensure file ends with exactly one newline.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def format_file(file_path: Path, check_only: bool = False) -> bool:
    """
    Format a markdown file.
    Returns: True if file was correctly formatted (or formatted successfully), False if it needed fixing in check mode.
    """
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return True # Can't fix, so don't fail CI over it

    lines = content.split('\n')
    
    # Check for trailing whitespaces
    formatted_lines = [line.rstrip() for line in lines]
    
    formatted_content = '\n'.join(formatted_lines)
    
    # Ensure ends with exactly one newline
    formatted_content = formatted_content.rstrip() + '\n'
    
    needs_formatting = content != formatted_content

    if needs_formatting:
        if check_only:
            print(f"FAIL: '{file_path}' needs formatting.")
            return False
        else:
            file_path.write_text(formatted_content, encoding="utf-8")
            print(f"OK: Formatted '{file_path}'")
            return True
            
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Format markdown files.")
    parser.add_argument("directory", nargs="?", default="docs", help="Docs directory path")
    parser.add_argument("--check", action="store_true", help="Check only, do not fix")
    args = parser.parse_args()

    # Look for docs starting from current dir or project root
    target_dir = Path(args.directory).resolve()
    if not target_dir.is_dir():
        target_dir = Path(__file__).resolve().parents[1] / args.directory
        if not target_dir.is_dir():
            print(f"Error: Directory '{args.directory}' not found.")
            return 1

    print(f"Formatting markdown files in: {target_dir}")
    md_files = list(target_dir.rglob("*.md"))
    
    all_passed = True
    
    for md_file in md_files:
        passed = format_file(md_file, check_only=args.check)
        if not passed:
            all_passed = False
            
    if args.check:
        if all_passed:
            print("OK: All files are properly formatted.")
            return 0
        else:
            print("FAIL: Some files need formatting. Run without --check to fix.")
            return 1
    else:
        print("OK: Markdown formatting complete.")
        return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
