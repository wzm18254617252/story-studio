# 仙侠评书赛道适配

当前赛道为 `track=xianxia-pingshu`（仙侠评书），`writing_profile=user-provided`，`content_mode=fiction`。
这是一条**流程编排型赛道**：文稿由用户提供，AI 不写作、不蒸馏风格、不建语料库；
封面由用户上传，正文图可按指令生成或由用户自行提供；配音与剪映草稿完全沿用项目本身。
本文件只声明本赛道相对总入口与配图模块的差异，其余规则一律复用。

## 定位声明（先读，避免误用）

- **不生成文稿**：本赛道关闭并跳过写作阶段。文稿（含口播定稿）由用户提供，是下游唯一文稿依据。
  Agent 不调用 history-writing / characterstory-writing / shanhaijing-writing 任何写作模块，
  不做出题、钩子、扩写、改稿、字数补齐或"蒸馏风格"类操作，也不对外声称有数据支撑的写作效果。
- **评书性质**：仙侠评书多为架空/演义式虚构讲述，按 `content_mode=fiction` 处理，不做史实核查，
  也不套历史叙事的史实表、人物故事的苦难弧线或山海经的原典核查。若用户文稿中确有需要核对的
  作品名、人物或设定，可按 [事实与风格优先级](fact-and-style.md) 的通用精神提示用户，
  但**不擅自改写用户文稿**。
- **文稿边界**：用户提供的文稿即定稿。只做排版、断句或明显笔误修正等不改变原意的整理，
  且需用户确认；不增补情节、不替换用词风格。项目 `manuscript.txt` 记录来源为用户。

## 文稿接收（写作阶段关闭）

1. 接收用户提供的文稿：文件、文件夹内文本或直接粘贴的文本均可，保存到项目 `manuscript.txt`
   或用户指定的文件名，记录来源 `source=user-provided`。
2. 在 `STORY_PROJECT.json` 记录 `track=xianxia-pingshu`、`writing_profile=user-provided`、
   `content_mode=fiction`，`last_request.stages.write=false`，`artifacts.manuscript` 指向真实文件。
   track 与 writing_profile 的字段含义见 [项目记录与版本](project-state.md)。
3. 不创建事实表、开头钩子候选等写作产物；`facts.md` / `hooks.md` 只在用户明确要求时建立。
4. 用户要求"顺便润色/扩写/改稿"时，属于临时开启写作，需明确确认后再做，并按总入口写作规则执行，
   不把润色结果冒充"用户原稿"。

## 配音：沿用项目本身

- 配音阶段不引入任何本赛道专用规则。按 [豆包配置与配音](doubao-voice.md) 与总入口"配音衔接"执行：
  配置豆包语音由 Agent 生成本期 MP3，或用户提供本期最终 MP3（本机 Coli 转录核对）。
- 缺最终配音时，必须先给出"配置豆包语音 / 用户自备 MP3"两条路径并等待选择，
  不因本赛道文稿来自用户而跳过该规则。
- 先音频后分镜的顺序不变：定稿文稿 → 最终配音 → 本机 Coli 转录并核对 → 带时间分镜 → 图片 → 草稿。
  已有且已核验的本期配音字幕可复用，不重复收费或伪造时间。

## 配图：本赛道的核心差异

仅配图开启时读取 [配图模块](../modules/history-image/GUIDE.md)，三种模式（storyboard / prompt /
generate）与先音频后分镜流程不变。以下规则覆盖模块默认值：

### 封面：用户上传一张，不由 AI 生成

- 本期封面**必须由用户提供一张图片**，作为唯一项目封面素材。接收文件后保存到项目
  （如 `cover/` 或用户指定位置），在 `STORY_PROJECT.json` 的 `artifacts.cover` 记录真实路径、
  sha256、比例和来源 `user-provided`。
- **不调用生图工具生成封面**，也不自动生成 `COVER_3x4.png` / `COVER_4x3.png`。
  配图模块"generate 后默认额外生成两张带标题封面"的规则在本赛道不适用；补图、重试、改图同样不生成封面。
- 用户只给文字描述而未给图片，不等于"已上传封面"：明确提示需提供图片，等待期间继续不依赖封面的工作。
- 用户上传的封面是既定素材，不做文字重排、标题叠加或风格改造，除非用户明确另行要求；
  用户要求本地叠加标题时按 [封面规则](../modules/history-image/references/cover-design.md) 执行并逐字核对中文。
- 封面不占正文分镜数；是否作为首镜/片尾进入正片由用户决定，默认仅作封面素材登记。
  缺封面不阻挡正文分镜与草稿，但本赛道封面来源固定为用户上传，不用 AI 图替代。

### 正文图片：按指令生成，或用户自行提供

- 两种来源可混用，逐镜在分镜表记录 `image_source`：`generated`（按指令生成）或 `user-provided`（用户提供）。
- **按指令生成**：用户明确要求生成时进入 generate 模式，仅生成指定镜号/范围，复用已核验的定稿分镜与音文时间，
  画风与参考图流程见下节；提示词、预期文件名不构成生图授权。
- **用户提供**：用户自行提供的正文图片按镜号登记到 `images/`，记录来源与哈希。
  必须逐镜核验实际图片与当前音文、原文锚点、人物与事件的语义一致性
  （`observed_content` / `image_semantic_status`），不因"是用户给的"就跳过核验或默认匹配。
  图错、缺图或关键时间无依据时标明缺口，不冒充已核验成品。
- 只处理用户本次指定的镜号；不擅自为"用户提供的图"补生成其余镜头，也不把旧项目图片当本期素材。

### 画风与拆镜（沿用模块，按本赛道选择）

- 画风 `style_id` 独立确认，不因赛道强制绑定。仙侠题材推荐工笔重彩国风
  `shanhaijing-gongbi`（[风格规则](../modules/history-image/styles/shanhaijing-gongbi.md)，通用画风），
  用户指定其他画风从之；新项目未确认时先询问，不用旧文件夹名或封面风格反推。
- 用户提供的图片不受画风规则约束——画风只约束"生成"的图片；用户上传的封面也不参与画风选择。
- 拆镜默认 9:16 竖版、约 8 秒/图、首句有图、全文均衡，沿用 [文稿拆镜流程](../modules/history-image/references/manuscript-storyboard.md)
  与 [配图与口播节奏](../modules/history-image/references/narration-pacing.md)。
- 仙侠场景（宗门、飞剑、法宝、异兽、法术等）以用户文稿描述与本期设定为依据绘制，
  不包装成历史照片、考古结论或真实人物；首次实际生图时的首尾帧询问见配图模块，不重复询问已确认项。

## 剪映草稿：沿用项目本身

- 草稿阶段不引入本赛道专用规则，完全按 [草稿模块](../modules/render-history-video/GUIDE.md)
  与总入口"剪映草稿"执行：复用上游已核验的显示 start/end 与图片映射、语义与节奏核验、
  导出前跑 `check_handoff.py`、默认竖屏 1080×1920/30fps、默认只出剪映草稿。
- **字幕沿用项目本身的默认行为**：草稿默认带逐行字幕且与分镜对应。拆镜时为每个分镜写
  `shot.caption`（取该镜文稿短句；评书文稿由用户提供，字幕只取其原文、不替用户改写），
  脚本把字幕逐行写入、每行落在该镜 `start/end` 内。用户明确不要字幕时用 `--no-subtitles`。
- 用户提供的图片与生成的图片一视同仁，按同一分镜表的实际图片路径进 `plan.json`；
  用户上传的封面默认不进正文时间轴，除非用户明确要求作为首镜或视频封面。
- 缺图、图错或时间无依据时完成诊断并标明缺口，不交付为已核验成品，不暗中生成图片。
  缺少封面不阻挡正文草稿。

## 项目记录约定

在 [项目记录结构](project-state.md) 基础上，本赛道补充：

```json
{
  "track": "xianxia-pingshu",
  "content_mode": "fiction",
  "writing_profile": "user-provided",
  "last_request": { "stages": { "write": false, "illustrate": true, "draft": true } },
  "artifacts": {
    "manuscript": { "path": "manuscript.txt", "sha256": "实际哈希", "source": "user-provided" },
    "cover": { "path": "cover/COVER.png", "sha256": "实际哈希", "ratio": "实际比例", "source": "user-provided" }
  }
}
```

- `artifacts.cover` 只登记用户实际上传的图片；未上传时填 null，不写预期文件名或 AI 生成图。
- 逐镜 `image_source`、`observed_content`、`image_semantic_status` 记录在 `STORYBOARD.json`，
  不在 STORY_PROJECT.json 另维护一套切点。
- `last_request.stages` 只描述本次范围，不跨期继承；开关与素材变化时的复核范围见 project-state.md。

## 资源边界

- 本赛道无内置语料库、无"已蒸馏 DNA"声明、无专用写作模块、无 AI 生成封面流程；文稿与封面来自用户。
- 配音、转录、分镜、画风、草稿规则全部复用现有模块，本文件仅声明覆盖差异，不复制模块细节。
- 用户提供的文稿与图片属于用户数据，保存在项目目录，不写回技能源码目录。
- 新赛道注册与通用扩展规则见 [扩展说明](extending.md)。
