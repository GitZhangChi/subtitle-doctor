#!/usr/bin/env python3
"""Read-only inventory of delivered subtitles or a folder of staged tracks."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path

import re
from subtitle_check import inspect_subtitle, track_language


def episode_ids(text):
    episodes = set()
    for season, start, end in re.findall(r'S(\d{1,2})E(\d{1,3})(?!\d)(?:-E?(\d{2,3})(?!\w))?', text, re.I):
        first = int(start)
        last = int(end) if end and int(end) == first + 1 else first
        episodes.update(f'S{int(season):02d}E{number:02d}' for number in range(first, last + 1))
    return episodes


def scan(root):
    root = root.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    rows, other, skipped = [], [], []
    digests = defaultdict(list)
    tracks = defaultdict(lambda: {'zh': [], 'en': []})

    def fail(error):
        raise error  # An inaccessible directory cannot be reported as empty.

    for directory, dirs, names in os.walk(root, onerror=fail):
        dirs.sort()
        base = Path(directory)
        for name in sorted(dirs + names):
            path = base / name
            relative = str(path.relative_to(root))
            if path.is_symlink():
                skipped.append(relative)
            elif name in dirs:
                continue
            elif not path.is_file():
                skipped.append(relative)
            elif path.suffix.lower() not in ('.ass', '.srt'):
                other.append(relative)
            else:
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                digests[digest].append(relative)
                episodes = sorted(episode_ids(name))
                record = {'path': relative, 'sha256': digest, 'episodes': episodes}
                rows.append(record)
                try:
                    stats = inspect_subtitle(data)
                except ValueError as error:
                    record.update(language='invalid', error=str(error))
                    continue
                language = track_language(stats)
                record.update(language=language, **stats)
                if (language in ('zh', 'en') and path.suffix.lower() == '.srt'
                        and episodes and not stats['untimed_blocks']):
                    tracks[(str(base.relative_to(root)), tuple(episodes))][language].append(relative)
    # Only suggest pairs. Keep all alternate offsets and releases for dialogue checks.
    pairs = [dict(folder=folder, episodes=list(episodes), **sources)
             for (folder, episodes), sources in tracks.items() if sources['zh'] and sources['en']]
    return {'counts': dict(Counter(row['language'] for row in rows)), 'files': rows,
            'same_bytes': [paths for paths in digests.values() if len(paths) > 1],
            'possible_pairs': pairs, 'other_files': other, 'skipped': skipped}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    print(json.dumps(scan(args.directory), ensure_ascii=False, indent=2))
