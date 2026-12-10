#!/usr/bin/env python3
"""Check the local wiki. Run: python3 llm-wiki/lint.py [wiki-root]."""

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
LINK = re.compile(r'(?<!!)\[[^\]\n]*\]\(\s*(<[^>\n]+>|[^\s)]+)(?:\s+[^\n)]*)?\s*\)')
FENCE = re.compile(r'^\s{0,3}(`{3,}|~{3,})')
INLINE = re.compile(r'(`+)(.*?)(?<!`)\1(?!`)', re.DOTALL)


def links(path):
    """Yield link destinations outside fenced and inline code."""
    fence = None
    for line in path.read_text(encoding='utf-8').splitlines():
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is None:
            for match in LINK.finditer(INLINE.sub('', line)):
                yield match.group(1).strip('<>')


def main(root):
    root = root.resolve()
    wiki = root / 'wiki'
    raw = root / 'raw'
    index = wiki / 'index.md'
    errors = []

    def error(path, message):
        errors.append(f'{path}: {message}')

    for required in (root / 'AGENTS.md', index, wiki / 'log.md'):
        if not required.is_file():
            error(required, 'required file is missing')

    topics = sorted(p for p in wiki.rglob('*.md') if p.name not in ('index.md', 'log.md'))
    raw_notes = set(raw.rglob('*.md')) if raw.is_dir() else set()
    cited_raw = set()
    index_targets = set()
    for path in sorted(root.rglob('*.md')):
        source = False
        for target in links(path):
            parts = urlsplit(target)
            if parts.scheme in ('http', 'https'):
                source = True
                continue
            if parts.scheme or parts.netloc or not parts.path:
                continue
            destination = Path(unquote(parts.path))
            if not destination.is_absolute():
                destination = path.parent / destination
            destination = destination.resolve()
            if not destination.exists():
                error(path, f'link target does not exist: {target}')
            if path == index:
                index_targets.add(destination)
            if destination in raw_notes:
                source = True
                if path.is_relative_to(wiki):
                    cited_raw.add(destination)
        if path in topics and not source:
            error(path, 'topic has no raw note or external URL source')

    for topic in topics:
        if topic.resolve() not in index_targets:
            error(index, f'missing link to topic: {topic.relative_to(root)}')
    for note in sorted(raw_notes - cited_raw):
        error(note, 'raw note has no inbound citation from wiki/')

    if errors:
        print('\n'.join(errors), file=sys.stderr)
        return 1
    print(f'Wiki lint passed: {len(topics)} topics, {len(raw_notes)} raw notes.')
    return 0


if __name__ == '__main__':
    if len(sys.argv) > 2:
        sys.exit('Usage: python3 llm-wiki/lint.py [wiki-root]')
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) == 2 else ROOT))
