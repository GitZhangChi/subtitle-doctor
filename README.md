# subtitle-doctor

Audit local SRT and ASS libraries, compare subtitle timing and merge Chinese and English SRT tracks.

检查字幕目录中的重复文件，寻找可配对的中英文字幕。通过相同对白比较两份字幕开头、中段和结尾的时间差。

## Quick start · 快速开始

Python 3.10+ · Standard library only

~~~sh
git clone https://github.com/GitZhangChi/subtitle-doctor.git
cd subtitle-doctor
python3 scripts/audit_library.py ./subtitles
python3 scripts/subtitle_check.py candidate.srt --compare reference.srt
python3 scripts/merge_srt.py zh.srt en.srt bilingual.srt --timeline zh
~~~

Compare tracks that share dialogue. A timing difference between subtitles cannot establish sync with video. Merge only aligned UTF-8 or BOM-marked UTF-16 SRT files. The output must be new.

比对需要共同对白，结果只能说明两份字幕的相对偏移。合并前请确认两轨已对齐。工具仅处理本地文件。

## Agent skill · 安装

Clone this repository into your agent's skills directory under the name **subtitle-doctor**. The entry point is [SKILL.md](SKILL.md). Keep the scripts directory beside it.

也可以直接使用命令行。以下离线测试无需账号或网络。

~~~sh
python3 scripts/test_subtitle_check.py
~~~

[MIT](LICENSE) © GitZhangChi

Language detection counts English cues with at least three words of two or more letters. Tracks with mostly short replies may be missed.
