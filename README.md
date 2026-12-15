# Subtitle Doctor

**English** · [简体中文](README.zh-CN.md)

**Is the whole subtitle track late, or does the gap grow as you watch?** Compare matching English dialogue across SRT and ASS files, find duplicate subtitles and merge aligned Chinese and English SRT tracks. All processing stays on your machine.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/subtitle_check.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

The demo below finds 18 matches. A single shift would leave the ending out of step with the reference.

| Candidate − reference | Beginning | Middle | End |
| --- | ---: | ---: | ---: |
| Matched lines | 6 | 6 | 6 |
| Median delay | **+4.5 s** | **+10.5 s** | **+16.5 s** |

## Quick start

Use Python 3.10+ and Bash or Zsh. The Python scripts use only the standard library.

~~~sh
git clone https://github.com/GitZhangChi/subtitle-doctor.git
cd subtitle-doctor
~~~

Reproduce the table with the [synthetic test tracks](scripts/test_subtitle_check.py). No video or downloaded subtitles needed.

~~~sh
demo=$(mktemp -d)
python3 - "$demo" <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, "scripts")
from test_subtitle_check import srt
folder = Path(sys.argv[1])
(folder / "reference.srt").write_bytes(srt())
(folder / "candidate.srt").write_bytes(srt(2, drift=True))
PY
python3 scripts/subtitle_check.py "$demo/candidate.srt" --compare "$demo/reference.srt"
~~~

## Three everyday tasks

### 1. Compare two releases

~~~sh
python3 scripts/subtitle_check.py candidate.srt --compare reference.ass --report timing.json
~~~

Read `comparison.bands` and `samples`. Positive values mean the candidate starts later. Similar medians suggest a fixed offset. A jump can indicate a different cut. Always check against the video separately. Use a new report filename.

**Too few matches?** Matching uses at least four English words per line after normalization. `sufficient_matches` requires ten distinct matches and coverage of at least 10% of the shorter track by cue count. A Chinese-only track cannot serve as a reference for an English-only track.

### 2. Audit a season folder

~~~sh
python3 scripts/audit_library.py ./subtitles
~~~

The [read-only scan](scripts/audit_library.py) groups byte-identical files under `same_bytes`. Name files like `Show.S01E02.zh.srt` and `Show.S01E02.en.srt` in the same folder to surface `possible_pairs`. English detection can miss tracks dominated by short replies. Review pairs before merging.

### 3. Merge aligned SRT tracks

~~~sh
python3 scripts/merge_srt.py zh.srt en.srt bilingual.srt --timeline zh
~~~

Choose `zh` or `en` for the base timeline. The [merger](scripts/merge_srt.py) checks temporal coverage and refuses to overwrite an existing output. It expects UTF-8 or BOM-marked UTF-16 SRT. Inspection also accepts GB18030.

~~~srt
1
00:00:01,000 --> 00:00:03,000
末班车还没走。
The last train is still here.
~~~

## Use as an agent skill

For agents that read [SKILL.md](SKILL.md), install the whole repository. This example uses the user skills directory. If you already cloned the project, you can link that folder instead. Keep `scripts/` alongside the skill.

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/subtitle-doctor.git "$HOME/.agents/skills/subtitle-doctor"
~~~

> Compare these two subtitle files. Report the median offset for each third and the number of matches. Leave both originals untouched.

## Tests and feedback

~~~sh
python3 scripts/test_subtitle_check.py
~~~

[Open an issue](https://github.com/GitZhangChi/subtitle-doctor/issues/new) with your OS, Python version and a few synthetic cues with timestamps. Remove private data first.

If this saved you time, a GitHub star helps others find the project. · [MIT](LICENSE) © GitZhangChi
