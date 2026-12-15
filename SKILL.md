---
name: subtitle-doctor
description: "Audit local SRT and ASS libraries, compare subtitle timing and merge Chinese and English SRT tracks. 检查字幕目录中的重复文件，寻找可配对的中英文字幕。通过相同对白比较两份字幕开头、中段和结尾的时间差。"
---

# subtitle-doctor

Run from the skill directory. Replace sample arguments with user-provided paths or inputs. Resolve relative input paths before changing directories. Ask before overwriting existing files or sharing data externally.

~~~sh
python3 scripts/audit_library.py ./subtitles
python3 scripts/subtitle_check.py candidate.srt --compare reference.srt
python3 scripts/merge_srt.py zh.srt en.srt bilingual.srt --timeline zh
~~~

Compare tracks that share dialogue. A timing difference between subtitles cannot establish sync with video. Merge only aligned UTF-8 or BOM-marked UTF-16 SRT files. The output must be new.

比对需要共同对白，结果只能说明两份字幕的相对偏移。合并前请确认两轨已对齐。工具仅处理本地文件。

Report the result, any output path and limitations. Do not claim success when a command fails.
