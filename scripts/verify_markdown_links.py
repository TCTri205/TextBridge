#!/usr/bin/env python3
"""
verify_markdown_links.py

Scans all Markdown files in a directory and verifies that local file references
and internal anchors exist.

Exit codes:
- 0: All links are valid.
- 1: One or more broken links were found.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

# Matches Markdown links e.g. [text](link)
MD_LINK_RE = re.compile(r'\[(?:[^\]]|\[[^\]]*\])*\]\(([^\)]+)\)')

# Matches HTML anchor tags e.g. <a href="link">
HTML_LINK_RE = re.compile(r'<a\s+(?:[^>]*?\s+)?href=["\']([^"\']+)["\']')


def is_external(url: str) -> bool:
    return url.startswith(("http://", "https://", "mailto:", "ftp://"))


def get_all_anchors(file_path: Path, content: str) -> set[str]:
    """Extract all valid anchor names from a markdown file."""
    anchors = set()
    for line in content.splitlines():
        # Handle standard markdown headings (e.g. ## My Header -> my-header)
        header_match = re.match(r'^(#{1,6})\s+(.+)$', line)
        if header_match:
            header_text = header_match.group(2).strip()
            # Basic Github Flavored Markdown anchor generation
            anchor = header_text.lower()
            anchor = re.sub(r'[^\w\- ]', '', anchor)
            anchor = anchor.replace(' ', '-')
            anchors.add(anchor)
        
        # Handle explicit anchors like {#my-anchor} or <a name="my-anchor">
        explicit_match = re.search(r'\{#([^\}]+)\}', line)
        if explicit_match:
            anchors.add(explicit_match.group(1))
            
        a_name_match = re.search(r'<a\s+(?:[^>]*?\s+)?name=["\']([^"\']+)["\']', line)
        if a_name_match:
            anchors.add(a_name_match.group(1))
            
        a_id_match = re.search(r'<a\s+(?:[^>]*?\s+)?id=["\']([^"\']+)["\']', line)
        if a_id_match:
            anchors.add(a_id_match.group(1))
            
    return anchors


def verify_links(docs_dir: Path) -> dict[Path, list[str]]:
    """Verify all Markdown links in docs_dir."""
    files = sorted(docs_dir.rglob("*.md"))
    
    # Pre-cache file contents and their anchors
    file_cache: dict[Path, str] = {}
    anchor_cache: dict[Path, set[str]] = {}
    
    for f in files:
        try:
            content = f.read_text(encoding="utf-8")
            file_cache[f] = content
            anchor_cache[f] = get_all_anchors(f, content)
        except Exception as e:
            print(f"Error reading {f}: {e}", file=sys.stderr)

    broken_links: dict[Path, list[str]] = {}

    for f in files:
        content = file_cache.get(f, "")
        
        # For line accurate reporting, keep a map of line number
        lines = content.splitlines()
        
        for i, line in enumerate(lines, 1):
            line_links = MD_LINK_RE.findall(line) + HTML_LINK_RE.findall(line)
            for raw_link in line_links:
                # Strip title if present in [text](link "title")
                link = raw_link.split()[0].strip() if " " in raw_link else raw_link
                
                if not link or is_external(link):
                    continue
                
                parsed = urlparse(link)
                target_path = parsed.path
                fragment = parsed.fragment
                
                target_file = f
                if target_path:
                    # Handle absolute warehouse links (e.g., /docs/...) relative to the repo root
                    if target_path.startswith('/'):
                        # Find the repo root by assuming 'docs' is at the root
                        repo_root = docs_dir.parent if docs_dir.name == 'docs' else docs_dir
                        target_file = (repo_root / target_path.lstrip('/')).resolve()
                    else:
                        # Resolve relative path
                        target_file = (f.parent / target_path).resolve()
                    
                # Verify file exists and is in the workspace
                if str(target_file) != str(f) and target_path:
                    if not target_file.is_file():
                        broken_links.setdefault(f, []).append(f"Line {i}: File not found -> '{link}'")
                        continue
                        
                # Verify fragment (anchor) exists
                if fragment:
                    if target_file not in anchor_cache:
                        # Re-calculate or just skip if it's outside our cached *.md
                        if target_file.suffix.lower() == ".md" and target_file.is_file():
                            try:
                                tgt_content = target_file.read_text(encoding="utf-8")
                                anchor_cache[target_file] = get_all_anchors(target_file, tgt_content)
                            except Exception:
                                anchor_cache[target_file] = set()
                        else:
                            # Not a markdown file, cannot verify anchors easily
                            continue
                    
                    if fragment not in anchor_cache.get(target_file, set()):
                        # We do a lenient check for fragments because GitHub slugification can be complex
                        # If strict mode is needed, this could be enforced.
                        # For now, flag it.
                        broken_links.setdefault(f, []).append(f"Line {i}: Anchor not found -> '{link}' (Anchor '{fragment}' missing in {target_file.name})")

    return broken_links


def main() -> int:
    # Ensure stdout handles utf-8 for Windows consoles
    if sys.platform == "win32":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        
    parser = argparse.ArgumentParser(description="Verify markdown links.")
    parser.add_argument("directory", nargs="?", default="docs", help="Directory to scan (default: docs)")
    args = parser.parse_args()

    # Look for docs starting from the repo root or current dir
    target_dir = Path(args.directory).resolve()
    if not target_dir.is_dir():
        # Fallback to looking relative to the script location
        target_dir = Path(__file__).resolve().parents[1] / args.directory
        if not target_dir.is_dir():
            print(f"Error: Directory '{args.directory}' not found.")
            return 1

    print(f"Scanning directory: {target_dir}")
    broken_links = verify_links(target_dir)

    if not broken_links:
        print("✅ All internal links are valid.")
        return 0

    print("\n❌ Broken links found:")
    total_broken = sum(len(errs) for errs in broken_links.values())
    for file_path, errors in broken_links.items():
        print(f"\n📄 {file_path.relative_to(target_dir.parent)}:")
        for err in errors:
            print(f"  - {err}")
            
    print(f"\nTotal broken links: {total_broken}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
