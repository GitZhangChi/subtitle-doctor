#!/usr/bin/env python3
"""Merge authorized Chinese/English SRT tracks sharing the same media timeline.

Output follows one track's timing (Chinese by default) and attaches the other
track's dialogue to it, so text only changes at real cue boundaries instead of
flashing up partial lines at every sub-second boundary difference.
"""
import argparse
import re
from pathlib import Path
from subtitle_check import inspect_subtitle, track_language


def parse(data):
    encoding = 'utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
    text = data.decode(encoding).replace('\r\n', '\n').replace('\r', '\n')
    result = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.splitlines()
        index = next((i for i, line in enumerate(lines) if ' --> ' in line), None)
        if index is None:
            continue
        def milliseconds(value):
            h, m, s, ms = map(int, re.split('[:,]', value))
            return ((h * 60 + m) * 60 + s) * 1000 + ms
        start, end = map(milliseconds, lines[index].split(' --> '))
        cue = '\n'.join(lines[index + 1:])
        if end <= start or not cue:
            raise ValueError('Invalid SRT cue')
        result.append((start, end, cue))
    if not result:
        raise ValueError('No SRT cues')
    return result


def stamp(ms):
    h, rest = divmod(ms, 3600000)
    m, rest = divmod(rest, 60000)
    s, fraction = divmod(rest, 1000)
    return f'{h:02}:{m:02}:{s:02},{fraction:03}'


def coverage(zh, en):
    duration = sum(b-a for a, b, _ in zh)
    covered = sum(min(b, d)-max(a, c) for a, b, _ in zh for c, d, _ in en if min(b, d) > max(a, c))
    return covered / duration


def attach(base, other):
    """Map every other-track cue onto the base cues it overlaps.

    A cue attaches to each base cue it covers substantially, so a long line that
    spans two base cues stays on screen across both instead of blinking out. Cues
    meeting no base cue are returned separately to keep their own timing.
    """
    hits = [[] for _ in base]
    alone = []
    for j, (c, d, _) in enumerate(other):
        threshold = max(300, .3*(d-c))
        overlaps = [(min(b, d)-max(a, c), i) for i, (a, b, _) in enumerate(base) if min(b, d) > max(a, c)]
        if not overlaps:
            alone.append(j)
            continue
        strong = [i for overlap, i in overlaps if overlap >= threshold]
        for i in strong or [max(overlaps)[1]]:
            hits[i].append(j)
    return hits, alone


def lines_of(*tracks):
    seen = set()
    result = []
    for cue in tracks:
        for line in cue.splitlines():
            key = line.strip()
            if key and key not in seen:
                seen.add(key)
                result.append(line)
    return '\n'.join(result)


def merge(zh, en, timeline='zh'):
    # Require broad temporal coverage; agent must also confirm dialogue meaning at
    # start/middle/end. Timing coverage alone cannot prove correct media identity.
    if coverage(zh, en) < .8:
        raise ValueError('Tracks lack matching temporal coverage; do not auto-sync')
    base, other = (zh, en) if timeline == 'zh' else (en, zh)
    hits, alone = attach(base, other)
    cues = []
    for (start, end, text), attached in zip(base, hits):
        extra = [other[j][2] for j in attached]
        cues.append((start, end, lines_of(text, *extra) if timeline == 'zh' else lines_of(*extra, text)))
    cues += [(other[j][0], other[j][1], other[j][2]) for j in alone]
    cues.sort()
    merged = []
    for start, end, text in cues:
        if merged and merged[-1][2] == text and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]), text)
        else:
            merged.append((start, end, text))
    content = '\n\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}'
                          for i, (a, b, text) in enumerate(merged, 1)) + '\n'
    data = content.encode('utf-8-sig')
    if track_language(inspect_subtitle(data)) != 'bilingual':
        raise ValueError('Merged result is not bilingual')
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('chinese', type=Path)
    p.add_argument('english', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--timeline', choices=('zh', 'en'), default='zh',
                   help='track whose cue timing the merged file keeps (default zh)')
    args = p.parse_args()
    if args.output.suffix.lower() != '.srt':
        p.error('Merged subtitles require an .srt filename')
    data = merge(parse(args.chinese.read_bytes()), parse(args.english.read_bytes()), args.timeline)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as f:
        f.write(data)
    print(f'Merged on the {args.timeline} timeline without shifting it: {args.output}')


if __name__ == '__main__':
    main()
