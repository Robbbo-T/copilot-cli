#!/usr/bin/env python3
"""
attach_image.py

Small CLI to convert image files into embeddable data-URIs or local references
for pasting into Copilot/chat prompts. Supports drag-and-drop paths in terminals
and multiple files. Outputs JSON or Markdown.

Usage:
  python scripts/attach_image.py <path1> [<path2> ...] [--format json|md] [--inline|--local]

Examples:
  # Convert single image to data-URI JSON
  python scripts/attach_image.py assets/screenshot.png --format json --inline

  # Output markdown image links referencing local files
  python scripts/attach_image.py assets/*.png --format md --local

"""
from __future__ import annotations

import argparse
import base64
import imghdr
import json
import os
import sys
from typing import List, Dict


def is_image_file(path: str) -> bool:
    if not os.path.isfile(path):
        return False
    kind = imghdr.what(path)
    return kind is not None


def to_data_uri(path: str) -> str:
    """Return a data URI for the given image file."""
    mime = None
    kind = imghdr.what(path)
    if kind:
        # map imghdr kinds to mime types
        if kind == 'jpeg':
            mime = 'image/jpeg'
        else:
            mime = f'image/{kind}'
    else:
        # fallback
        mime = 'application/octet-stream'

    with open(path, 'rb') as f:
        data = f.read()
    b64 = base64.b64encode(data).decode('ascii')
    return f'data:{mime};base64,{b64}'


def build_output(paths: List[str], inline: bool, fmt: str) -> Dict:
    entries = []
    for p in paths:
        abs_p = os.path.abspath(p)
        if not os.path.exists(abs_p):
            entries.append({'path': p, 'error': 'not_found'})
            continue
        if not is_image_file(abs_p):
            entries.append({'path': p, 'error': 'not_image'})
            continue

        if inline:
            uri = to_data_uri(abs_p)
            entries.append({'path': p, 'type': 'inline', 'data': uri})
        else:
            entries.append({'path': p, 'type': 'local', 'data': abs_p})

    if fmt == 'json':
        return {'files': entries}
    else:
        # markdown
        md_lines = []
        for e in entries:
            if 'error' in e:
                md_lines.append(f"- {e['path']}: ERROR {e['error']}")
            elif e['type'] == 'inline':
                md_lines.append(f"![{os.path.basename(e['path'])}]({e['data']})")
            else:
                md_lines.append(f"![{os.path.basename(e['path'])}]({e['data']})")
        return {'markdown': '\n\n'.join(md_lines), 'files': entries}


def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description='Attach images from project directory for Copilot')
    p.add_argument('paths', nargs='+', help='Image paths (supports globbing by the shell)')
    p.add_argument('--format', choices=['json', 'md'], default='json', help='Output format')
    group = p.add_mutually_exclusive_group()
    group.add_argument('--inline', action='store_true', help='Embed images as data-URIs')
    group.add_argument('--local', action='store_true', help='Reference local absolute paths')
    return p.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    args = parse_args(argv)
    inline = args.inline
    if not args.inline and not args.local:
        # default: inline
        inline = True

    out = build_output(args.paths, inline, args.format)
    if args.format == 'json':
        json.dump(out, sys.stdout, indent=2)
        sys.stdout.write('\n')
    else:
        sys.stdout.write(out.get('markdown', ''))
        sys.stdout.write('\n')

    # exit code non-zero if any error entries
    for e in out.get('files', []):
        if 'error' in e:
            return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
