#!/usr/bin/env python3
"""Read-only cue validation and dialogue timing comparison for SRT/ASS/SSA."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path
import re
from statistics import median
import sys


@dataclass(frozen=True)
class Cue:
    start: float
    end: float
    text: str


def decode_subtitle(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    for encoding in ('utf-8-sig', 'gb18030'):
        try:
            return data.decode(encoding)
        except UnicodeError:
            continue
    raise ValueError('Unsupported subtitle text encoding')


def seconds(value):
    if not re.fullmatch(r'\d+:\d{2}:\d{2}[.,]\d{1,3}', value.strip()):
        raise ValueError(f'Invalid subtitle timestamp: {value}')
    h, m, s = value.replace(',', '.').split(':')
    if int(m) >= 60 or float(s) >= 60:
        raise ValueError(f'Invalid subtitle timestamp: {value}')
    return int(h) * 3600 + int(m) * 60 + float(s)


def plain_text(text):
    return re.sub(r'\{[^}]*\}|<[^>]*>', '', text).replace('\\N', '\n').replace('\\n', '\n')


def read_cues(data, *, diagnostics=None):
    content = decode_subtitle(data).replace('\r\n', '\n').replace('\r', '\n')
    cues = []
    if re.search(r'^\[Events\]\s*$', content, re.M | re.I):
        fields = ['layer', 'start', 'end', 'style', 'name', 'marginl', 'marginr', 'marginv', 'effect', 'text']
        events = False
        for line in content.splitlines():
            if line.startswith('['):
                events = line.strip().lower() == '[events]'
            elif events and line.lower().startswith('format:'):
                fields = [x.strip().lower() for x in line.split(':', 1)[1].split(',')]
            elif events and line.lower().startswith('dialogue:'):
                values = line.split(':', 1)[1].lstrip().split(',', len(fields) - 1)
                if len(values) != len(fields) or not {'start', 'end', 'text'} <= set(fields):
                    raise ValueError('Malformed ASS dialogue or Events format')
                row = dict(zip(fields, values))
                cues.append(Cue(seconds(row['start']), seconds(row['end']), plain_text(row['text'])))
    else:
        for block in re.split(r'\n\s*\n', content.strip()):
            lines = block.splitlines()
            for index, line in enumerate(lines):
                if '-->' not in line:
                    continue
                match = re.fullmatch(r'\s*(\S+)\s*-->\s*(\S+)(?:\s+.*)?', line)
                if not match:
                    raise ValueError('Malformed SRT timing line')
                cues.append(Cue(seconds(match[1]), seconds(match[2]), plain_text('\n'.join(lines[index + 1:]))))
                break
            else:
                if diagnostics is not None and re.search(r'[\u4e00-\u9fff]|[A-Za-z]{2}', plain_text(block)):
                    diagnostics['untimed_blocks'] += 1
    if not cues:
        raise ValueError('No SRT/ASS/SSA dialogue cues found')
    if any(cue.end < cue.start for cue in cues):
        raise ValueError('Subtitle cue ends before it starts')
    return cues


def inspect_subtitle(data):
    diagnostics = {'untimed_blocks': 0}
    cues = read_cues(data, diagnostics=diagnostics)
    return {**diagnostics, 'cue_count': len(cues), 'first_start': min(c.start for c in cues),
            'last_end': max(c.end for c in cues),
            'zero_duration_text': sum(c.start == c.end and bool(c.text.strip()) for c in cues),
            'chinese_cues': sum(bool(re.search(r'[\u4e00-\u9fff]', c.text)) for c in cues),
            'english_cues': sum(len(re.findall(r'[A-Za-z]{2,}', c.text)) >= 3 for c in cues)}


def track_language(stats):
    """A cue-based screening result, never evidence that a track can be deleted."""
    minimum = max(1, stats['cue_count'] * .15)
    zh = stats['chinese_cues'] >= minimum
    en = stats['english_cues'] >= minimum
    if zh and en:
        return 'bilingual'
    if zh:
        return 'zh'
    return 'en' if en else 'unknown'


def dialogue_key(text):
    return ' '.join(re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower()))


def compare_subtitles(candidate, reference):
    """Compare matching English dialogue, never pair by cue number or shift data."""
    new, old = read_cues(candidate), read_cues(reference)
    lookup = defaultdict(list)
    for cue in old:
        key = dialogue_key(cue.text)
        if len(key.split()) >= 4:
            lookup[key].append(cue)
    pairs = []
    for cue in new:
        options = lookup.get(dialogue_key(cue.text), [])
        if options:
            original = min(options, key=lambda c: abs(c.start - cue.start))
            pairs.append((cue, original))
    duration = max(c.end for c in new)
    bands = []
    for i, name in enumerate(('beginning', 'middle', 'end')):
        values = [n.start - o.start for n, o in pairs
                  if duration * i / 3 <= n.start < duration * (i + 1) / 3
                  or (i == 2 and n.start == duration)]
        bands.append({'part': name, 'matched': len(values),
                      'median_seconds': round(median(values), 3) if values else None})
    samples = []
    if pairs:
        for fraction in (.1, .5, .9):
            n, o = min(pairs, key=lambda pair: abs(pair[0].start - duration * fraction))
            samples.append({'candidate_start': n.start, 'reference_start': o.start,
                            'delta_seconds': round(n.start - o.start, 3), 'text': n.text})
    reliable = len({dialogue_key(n.text) for n, _ in pairs}) >= 10 and len(pairs) >= min(len(new), len(old)) * .1
    return {'matched_dialogue': len(pairs), 'sufficient_matches': reliable,
            'delta_definition': 'candidate timestamp minus reference timestamp; not video offset',
            'bands': bands, 'samples': samples,
            'video_sync_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('subtitle', type=Path)
    parser.add_argument('--compare', type=Path, help='Reference subtitle; this never rewrites either file')
    parser.add_argument('--report', type=Path, help='Optional new JSON report; refuses overwrites')
    args = parser.parse_args()
    data = args.subtitle.read_bytes()
    result = {'file': str(args.subtitle), **inspect_subtitle(data)}
    if args.compare:
        result['comparison'] = compare_subtitles(data, args.compare.read_bytes())
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.report:
        with args.report.open('x', encoding='utf-8') as file:
            file.write(rendered + '\n')
    print(rendered)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, UnicodeError) as error:
        print(json.dumps({'error': 'invalid_subtitle', 'message': str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
