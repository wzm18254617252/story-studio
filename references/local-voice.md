# 本机默认配音（免费 edge-tts 云健）

用户已于 2026-12-28 将**全局默认配音**切换为本机免费语音：

- 引擎：`edge-tts==7.3.1`（本地合成，无需 API Key、不产生费用）
- 音色：云健 `zh-CN-YunjianNeural`，语速 `-5%`
- 配置位置：`~/.local/share/story-studio/tts_default.json`（用户数据目录，不在技能源码里）
- 入口脚本：`scripts/local_tts.py`（安装到用户数据目录的 Python 运行时，已装 `edge-tts==7.3.1`）

## 标准用法

定稿之后，用同一套参数生成配音：

```bash
python "<story-studio>/scripts/local_tts.py" \
  --text-file "<项目>/manuscript.txt" \
  --output "<项目>/narration.mp3"
```

脚本会：
- 读取 `tts_default.json` 中的默认音色与语速（可用 `--voice`/`--rate` 单次覆盖）；
- 拒绝覆盖已存在的 MP3（`--force` 才覆盖），避免误重做；
- MP3 为 24kHz mono，**不写 `.voice.json`**，下游按「自备 MP3」路线直接从音频计算 SHA-256、做 Coli 逐字转录与实测时间分镜；
- 输出 JSON 报告含 `engine`、`voice`、`rate`、`duration`、`audio_sha256`、`billed=false`。

## 与既有流程的衔接

`定稿 → 本机云健 MP3 → Coli sensevoice 逐字转录 → 实测时间分镜 → 生图 → 封面 → plan.json → 剪映草稿`

- 已有历史项目的 `.voice.json` 与 MP3 保持原样，不返工；其交接与语义记录中的豆包音色标注仍准确。
- 新项目若沿用 `alignment_v14/` 的 `align_timing.py`、`build_plan.py`、`build_storyboard_md.py`，无 `.voice.json` 时会自动标注 `voice_mode=provided` 与「用户自备 MP3（edge-tts zh-CN-YunjianNeural，-5%）」。
- Coli 转录务必串行，避免串音。

## 何时才用豆包

豆包 `seed-tts-2.0` 现在是**按需付费备选**，仅当用户明确要求豆包音色/声音复刻时，按 [豆包配置与配音](doubao-voice.md) 单独确认音色、资源、语速与 Key 后再调用 `scripts/doubao_tts.py`（须显式传 `--speaker`/`--resource-id` 或已确认配置）。默认不要发送任何付费语音请求。
