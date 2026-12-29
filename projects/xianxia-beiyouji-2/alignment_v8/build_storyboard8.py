#!/usr/bin/env python3
"""Build episode-8 single-focus storyboard (no layered composition) for 复去蓬莱山·上.

Slices manuscript8.txt at exact phrase boundaries; audio timing is anchored
afterwards by align_timing_v8.py to measured Coli token onsets.
"""
import json
import re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
MANUSCRIPT = ROOT / "manuscript8.txt"
OUT_DIR = ROOT / "alignment_v8"
if not OUT_DIR.exists():
    OUT_DIR.mkdir()

STYLE = (
    "工笔重彩国风，墨线勾勒加矿物重彩填色，石青石绿朱砂赭石藤黄主色，"
    "云纹程式化，庄重神秘，9:16竖构图。单一清晰主体、一镜一焦点，构图干净利落，"
    "不堆砌前景遮挡，不强行一图囊括多层叙事。"
    "无字幕无水印无边框；排除日系大眼、Q版、赛璐璐平涂、游戏厚涂立绘、"
    "照片写实、镜头光斑与发光魔法特效。"
)

LOCKS = {
    "daoshi": "妙乐天尊所化的道士，清癯中年道貌，鹤骨仙风，白发束髻戴白玉簪，长须垂胸，身穿青灰宽袖道袍配石青滚边与白色内衫，手持拂尘，眉目慈悲而威严。始终同一套青灰道袍白发束髻形象，不变色不换装。",
    "king": "二十三岁成年定大王玄明（玉帝化身），成年男子，面庞英挺沉静、下颌分明、目光清贵，头戴金色帝王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，身形挺拔。绝不是少年、不是孩童、不是圆脸童子。出家求道期间仍保持这套红袍金冠成年形象，不变色不换装。",
    "maiden": "妙乐天尊所化卖桃美貌年少女子，清丽端庄，垂髻簪花，身穿藕荷色交领襦裙配淡青披帛，手捧一篮红桃，笑意灵动而含蓄。此女子与青灰道袍道士是同一位天尊的不同化身，绝不同框出现。",
    "officials": "哥阁国文武群臣，中原朝服，文臣青蓝绯袍执笏，武将银甲披袍，肃立班列。",
    "queen": "哥阁国皇后，中年雍容端丽，头戴金凤冠，身穿石青色绣凤霞帔配朱红滚边，神情温婉哀依。",
    "taizi": "哥阁国太子思音，七岁男童，圆润童脸，束发戴小金冠，身穿明黄色团龙纹童袍配朱红滚边。",
}

ANCHORS = {}

UNIQUENESS = (
    "【角色唯一性硬约束】画面中朱红团龙纹锦袍金冠的定大王玄明只有一位，必须是二十三岁成年男子、"
    "面庞英挺下颌分明，严禁画成少年或圆脸孩童，严禁出现金黄龙袍老国王、严禁出现第二位君王或幼童太子；"
    "青灰道袍白发束髻的道士只画一位，卖桃藕荷襦裙女子只画一位，"
    "道士与卖桃女子不得同时出现，严禁出现两个道士或两个女子。"
)

# 每项：切点短语、视觉锚点、情节摘要、单焦点画面描述、景别、角色、参考锚点
SHOTS = [
    {
        "cut": "独自出朝而去。",
        "visual_anchor": "把王位传与太子思音，辞别了文武百官、皇后和太子，独自出朝而去",
        "beat_summary": "承接上回：国王传位太子，辞别朝门独自出家",
        "description": "哥阁国朝门外，成年朱红团龙纹锦袍金冠的定大王玄明背向朝门沿山道独行，石阶上文武群臣、皇后与七岁太子思音伫立目送，气氛庄重凄清。",
        "focus": "国王独自离朝的背影", "shot_size": "中广景", "characters": ["king", "officials", "queen", "taizi"], "refs": [],
    },
    {
        "cut": "忽见道士自前面而来。",
        "visual_anchor": "孤身行了一日，天色将晚，忽见道士自前面而来",
        "beat_summary": "暮色山道，道士迎面而来，国王下拜",
        "description": "黄昏荒山石径，青灰道袍白发束髻的道士自前方缓步而来，成年红袍金冠的定大王玄明立于道中停步，正欲下拜，暮霭沉沉。",
        "focus": "山道相逢的道士与国王", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "道士开口便道：“子来矣，事定矣。”",
        "visual_anchor": "国王下拜。道士曰：子来矣，事定矣",
        "beat_summary": "国王下拜，道士点破「子来矣，事定矣」",
        "description": "山道暮色中，成年红袍金冠的定大王玄明向道士躬身下拜，青灰道袍道士持拂尘垂手微笑，开口道「子来矣，事定矣」。",
        "focus": "道士点破来意", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "汝国富矣，今去矣。”",
        "visual_anchor": "何事不定？道士曰：汝国富矣，今去矣",
        "beat_summary": "国王答一心出家，道士以「国富今去」相试",
        "description": "山道旁，道士抬起拂尘指向远处云山，神色平静说出「汝国富矣，今去矣」，成年红袍金冠国王拱手肃立应答，神色坚定。",
        "focus": "道士举拂尘试心", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "去享受那份富贵？”",
        "visual_anchor": "一心出家慕道，何思复返故国享受",
        "beat_summary": "国王明志不返故国享受富贵",
        "description": "暮色山崖边，成年红袍金冠的定大王玄明双手合十，目光清定回绝故国富贵，青灰道袍道士立于其对侧静静相听。",
        "focus": "国王合十明志", "shot_size": "中近景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "何惧寒苦。”",
        "visual_anchor": "山中苦矣，饥又寒矣。弟子一心求师，何惧寒苦",
        "beat_summary": "道士以山中饥寒相试，国王答何惧寒苦",
        "description": "山风掠过石径，青灰道袍道士以「山中苦矣，饥又寒矣」相试，成年红袍金冠国王神色坦然而答「何惧寒苦」，衣袍在山风中微扬。",
        "focus": "国王不惧寒苦的坦然神态", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "跟我入蓬莱山。”",
        "visual_anchor": "道士微笑言曰：弟子既有真心出家，跟我入蓬莱山",
        "beat_summary": "道士微笑认可真心，引国王入蓬莱山",
        "description": "道士微微含笑，拂尘轻扬引路，山间云气自石径尽头升起；成年红袍金冠国王唯唯领命，随其后举步。",
        "focus": "道士含笑引路", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "直至蓬莱山中。",
        "visual_anchor": "国王唯唯领命，随后直至蓬莱山中",
        "beat_summary": "国王随道士一路行至蓬莱仙山",
        "description": "蓬莱山门石径，青松夹道、云气半开，青灰道袍道士在前引行，成年红袍金冠国王随后的背影渐入仙山。",
        "focus": "二人步入蓬莱山门", "shot_size": "中广景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "无易万年景价。",
        "visual_anchor": "桃红柳绿满眼，青山隐隐堪夸……岩中瀑泻甚交加，无易万年景价",
        "beat_summary": "蓬莱山仙景：桃柳鹤猿、青松奇花、岩瀑万年",
        "description": "蓬莱山洞天胜景：桃红柳绿掩映青山，白鹤掠过岩瀑，青松嫩柏间奇花盛放，一派万年不改的神仙造化。画面中不得出现任何人物、不得出现国王或道士或女子，只画山水花木鹤瀑。",
        "focus": "蓬莱山桃柳鹤瀑", "shot_size": "大广景", "characters": [], "refs": [],
    },
    {
        "cut": "日夜与国王讲经说法。",
        "visual_anchor": "引得国王在蓬莱山中建一茅庵，日夜与国王讲经说法",
        "beat_summary": "山中建茅庵，道士日夜讲经说法",
        "description": "蓬莱山茅庵内，青灰道袍白发道士坐于蒲团讲经，成年红袍金冠国王端坐案前静听，一盏青灯照着摊开的经卷，简朴清寂。",
        "focus": "茅庵内讲经说法", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "汝可下山去买来供我。”",
        "visual_anchor": "一日教国王坐炼之功，恐凡心未了，心生一计，命下山买桃",
        "beat_summary": "天尊教坐炼之功，借口爱食桃命国王下山",
        "description": "茅庵外石坪，道士端坐教国王坐炼之功后含笑开口，抬手示意下山买桃；成年红袍金冠国王盘坐相听，神色恭谨。",
        "focus": "道士设下买桃之计", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "也到街上去卖桃。",
        "visual_anchor": "国王下山买桃不题；天尊摇身一变，变一美貌年少女子去街上卖桃",
        "beat_summary": "国王下山买桃，天尊变卖桃女子下街",
        "description": "古朴街市桃摊前，妙乐天尊所化的藕荷襦裙垂髻年少女子手捧一篮鲜红桃子，笑意含蓄；街口处成年红袍金冠国王正走来问桃。",
        "focus": "卖桃女子捧桃而立", "shot_size": "中景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "亦不值千金。”",
        "visual_anchor": "女子索千两黄金，国王笑曰纵是一树结的亦不值千金",
        "beat_summary": "女子索千金一桃，国王笑答不值",
        "description": "街市桃摊前，卖桃女子捧出一枚硕大红桃索价千两黄金，成年红袍金冠国王含笑摇头答「不值千金」，二人对视，摊上桃篮鲜明。",
        "focus": "千金一桃的讨价", "shot_size": "中近景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "成就一对夫妇如何？”",
        "visual_anchor": "女子愿奉桃与君，成就一对夫妇如何",
        "beat_summary": "卖桃女子以奉桃为条件提出结为夫妇",
        "description": "街市桃摊旁，卖桃女子上前半步，双手捧桃笑言愿奉桃成就一对夫妇，成年红袍金冠国王面露怔色，一时未答。",
        "focus": "女子献桃提夫妇之约", "shot_size": "中近景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "且听下回分解。",
        "visual_anchor": "这一句出口，国王可就难了",
        "beat_summary": "国王面临夫妇之约，留悬念收尾",
        "description": "街市暮色渐起，卖桃女子捧桃含笑相候，成年红袍金冠国王立于桃摊前进退两难，手中拂尘未及抬起，留悬念。",
        "focus": "国王面对红桃的抉择", "shot_size": "中景", "characters": ["maiden", "king"], "refs": [],
    },
]


def build_prompt(s: dict, locks_text: str) -> str:
    return (
        "架空上古仙侠世界，哥阁国与蓬莱仙山。\n"
        + s["description"]
        + "\n单一清晰主体："
        + s["focus"]
        + "。一镜一焦点，构图干净，不堆前景遮挡。\n"
        + "人物固定设定（本镜出场者务必严格一致，不变色不换装）：\n"
        + locks_text
        + "\n"
        + STYLE
        + "\n"
        + UNIQUENESS
    )


def main():
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    cursor = 0
    shots = []
    for i, s in enumerate(SHOTS):
        start = cursor
        idx = manuscript.find(s["cut"], cursor)
        if idx < 0:
            raise RuntimeError(f"cut not found sequentially for shot {i+1}: {s['cut']}")
        end = idx + len(s["cut"])
        text = manuscript[start:end]
        cursor = end
        han = len(re.findall(r"[\u4e00-\u9fff]", text))
        locks_text = "\n".join(f"{k}:{LOCKS[k]}" for k in s["characters"])
        sid = f"S{i+1:03d}"
        shots.append({
            "id": sid,
            "image_filename": f"images8/{sid}.jpg",
            "source_start": start,
            "source_end": end,
            "narration": text,
            "visual_anchor": s["visual_anchor"],
            "beat_summary": s["beat_summary"],
            "description": s["description"],
            "visual_focus": s["focus"],
            "shot_size": s["shot_size"],
            "character_ids": s["characters"],
            "reference_roles": s["refs"],
            "reference_images": [ANCHORS[r] for r in s["refs"]],
            "prompt": build_prompt(s, locks_text),
            "audio_start": None,
            "audio_end": None,
            "estimated_duration": round(han / 3.8, 1),
            "effective_chars": han,
            "timing_status": "unavailable",
            "generation_status": "pending",
            "image_semantic_status": "pending",
        })
    for i, s in enumerate(shots):
        nxt = shots[i + 1]["source_start"] if i + 1 < len(shots) else len(manuscript)
        s["source_end"] = nxt
        s["narration"] = manuscript[s["source_start"]:nxt]
        s["effective_chars"] = len(re.findall(r"[\u4e00-\u9fff]", s["narration"]))
        s["estimated_duration"] = round(s["effective_chars"] / 3.8, 1)
    assert "".join(s["narration"] for s in shots) == manuscript

    data = {
        "mode": "audio_first_then_storyboard",
        "project": "xianxia-beiyouji-2",
        "episode_label": "复去蓬莱山·上（第八集）",
        "manuscript_file": "manuscript8.txt",
        "manuscript": manuscript,
        "style_id": "shanhaijing-gongbi",
        "model": "agnes-image-2.5-flash",
        "aspect_ratio": "9:16",
        "resolution": "2K",
        "images_per_shot": 1,
        "timing_status": "unavailable",
        "timing_basis": None,
        "opening_image_from_video_start": True,
        "target_shots": len(shots),
        "density_note": "沿用实测语句长镜节奏（约10秒/镜）；画面取消三层分层，单主体一焦点。配音与Coli逐字转录已先行完成，时间轴按实测token锚定。",
        "characters": LOCKS,
        "anchor_urls": ANCHORS,
        "shots": shots,
    }
    (ROOT / "STORYBOARD8.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "character_bible.json").write_text(
        json.dumps({
            "episode": 8,
            "style": STYLE,
            "note": "承接第7集：成年红袍金冠定大王玄明拜师出家后仍用同一形象；妙乐天尊化身青灰道袍白发道士，与卖桃藕荷襦裙年少女子为同一位天尊的不同化身，绝不同框。",
            "characters": LOCKS,
            "anchor_urls": ANCHORS,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "image_prompts_v8.json").write_text(
        json.dumps({
            "model": "agnes-image-2.5-flash",
            "size": "2K",
            "ratio": "9:16",
            "n": 1,
            "style": STYLE,
            "character_locks": LOCKS,
            "shots": [
                {
                    "id": s["id"], "roles": s["character_ids"], "refs": s["reference_roles"],
                    "focus": s["visual_focus"], "prompt": s["prompt"],
                }
                for s in shots
            ],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"OK: {len(shots)} shots, {len(manuscript)} chars, contiguous=True")
    print("chars/shot", [s["effective_chars"] for s in shots])


if __name__ == "__main__":
    main()
