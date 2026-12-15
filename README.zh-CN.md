# Subtitle Doctor

[English](README.md) · **简体中文**

**字幕从头到尾都慢几秒，还是越看越慢？** 比较 SRT 和 ASS 中的英文对白，按片段测量偏移，也可以给字幕库查重、合并已对齐的中英文 SRT。所有处理均在本地完成。

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/subtitle_check.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

下方示例匹配到 18 句对白。即使把开头调准，结尾与参考字幕仍会有时间差。

| 候选时间减去参考时间 | 开头 | 中段 | 结尾 |
| --- | ---: | ---: | ---: |
| 匹配对白数 | 6 | 6 | 6 |
| 延迟中位数 | **+4.5 s** | **+10.5 s** | **+16.5 s** |

## 快速开始

使用 Python 3.10 或更高版本。Python 脚本只依赖标准库。以下命令适用于 Bash 或 Zsh。

~~~sh
git clone https://github.com/GitZhangChi/subtitle-doctor.git
cd subtitle-doctor
~~~

用[测试脚本](scripts/test_subtitle_check.py)生成两条模拟字幕，复现上表。无需下载影片或字幕。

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

## 三种常用操作

### 1. 比对两个版本

~~~sh
python3 scripts/subtitle_check.py candidate.srt --compare reference.ass --report timing.json
~~~

查看 `comparison.bands` 和 `samples`。正数表示候选字幕出现得更晚。三段中位数相近时可能是固定偏移，突变可能与剪辑版本有关。还需对照视频确认。报告文件名必须未被使用。

**匹配太少？** 每条对白规范化后至少需要四个英文单词。`sufficient_matches` 要求至少十句不同的匹配对白，且匹配数达到较短字幕条数的 10%。纯中文轨和纯英文轨不能直接用来比对时间差。

### 2. 检查整季字幕目录

~~~sh
python3 scripts/audit_library.py ./subtitles
~~~

[只读扫描](scripts/audit_library.py)将内容完全相同的文件归入 `same_bytes`。同目录下的 `Show.S01E02.zh.srt` 和 `Show.S01E02.en.srt` 可按集号列入 `possible_pairs`。英文短句过多时可能漏判，合并前请抽查对白。

### 3. 合并已对齐的 SRT

~~~sh
python3 scripts/merge_srt.py zh.srt en.srt bilingual.srt --timeline zh
~~~

用 `zh` 或 `en` 选择基准时间轴。[合并脚本](scripts/merge_srt.py) 会检查时间覆盖率，拒绝覆盖已有文件。合并支持 UTF-8 或带 BOM 的 UTF-16 SRT，检查脚本还可以读取 GB18030。

~~~srt
1
00:00:01,000 --> 00:00:03,000
末班车还没走。
The last train is still here.
~~~

## 作为 Agent 技能使用

支持 [SKILL.md](SKILL.md) 的助手可以直接加载整个仓库。下面以用户级技能目录为例。已克隆仓库时，也可以将现有目录链接到技能目录，保留同级的 `scripts/`。

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/subtitle-doctor.git "$HOME/.agents/skills/subtitle-doctor"
~~~

> 对比这两份字幕，列出三段时间差的中位数和匹配数，保留原文件。

## 测试与反馈

~~~sh
python3 scripts/test_subtitle_check.py
~~~

[提交问题](https://github.com/GitZhangChi/subtitle-doctor/issues/new)时请附上操作系统、Python 版本和几行带时间戳的模拟字幕。请先移除隐私信息。

如果这个工具帮你解决了问题，欢迎给项目点个 Star。 · [MIT](LICENSE) © GitZhangChi
