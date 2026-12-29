#!/usr/bin/env python3
"""Build episode-9 single-focus storyboard (no layered composition) for 复去蓬莱山·下.

Slices manuscript9.txt at exact phrase boundaries; audio timing is anchored
afterwards by align_timing_v9.py to measured Coli token onsets.
"""
import json
import re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
MANUSCRIPT = ROOT / "manuscript9.txt"
OUT_DIR = ROOT / "alignment_v9"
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
    "daoshi": "妙乐天尊（本相），鹤骨仙风，白发束髻戴白玉簪，长须垂胸，身穿青灰宽袖道袍配石青滚边与白色内衫，手持拂尘，眉目慈悲而威严。始终同一套青灰道袍白发束髻形象，不变色不换装。",
    "king": "二十三岁成年定大王玄明（玉帝化身），成年男子，面庞英挺沉静、下颌分明、目光清贵，头戴金色帝王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，身形挺拔。绝不是少年、不是孩童、不是圆脸童子。始终同一套红袍金冠成年形象，不变色不换装。",
    "maiden": "妙乐天尊所化卖桃美貌年少女子，清丽端庄，垂髻簪花，身穿藕荷色交领襦裙配淡青披帛，手捧一篮红桃，笑意灵动而含蓄。此女子与青灰道袍道士是同一位天尊的不同化身，绝不同框出现。",
}

ANCHORS = {}

UNIQUENESS = (
    "【角色唯一性硬约束】画面中朱红团龙纹锦袍金冠的定大王玄明只有一位，必须是二十三岁成年男子、"
    "面庞英挺下颌分明，严禁画成少年或圆脸孩童，严禁出现金黄龙袍老国王、严禁出现第二位君王或幼童太子；"
    "青灰道袍白发束髻的道士只画一位，卖桃藕荷襦裙女子只画一位，"
    "道士与卖桃女子不得同时出现，严禁出现两个道士或两个女子。"
)

SHOTS = [
    {
        "cut": "贫道乃出家之人。”",
        "visual_anchor": "卖桃女子欲结夫妇，国王只答贫道乃出家之人",
        "beat_summary": "承接上回：国王以出家之人回绝女子",
        "description": "古朴街市桃摊前，成年红袍金冠的定大王玄明双手合十，正色答「贫道乃出家之人」，藕荷襦裙卖桃女子捧桃含笑相望。",
        "focus": "国王合十拒婚", "shot_size": "中近景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "恐悔之不及。”",
        "visual_anchor": "女子劝出身还俗、千金之富，君若执迷恐悔之不及",
        "beat_summary": "女子以还俗常理与千金之富再劝",
        "description": "街市桃摊旁，卖桃女子上前半步劝道「出身还俗，古之常理」，手中红桃递向国王，国王默然侧身不答。",
        "focus": "卖桃女子捧桃相劝", "shot_size": "中景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "遍处都没有。",
        "visual_anchor": "国王不答，别了女子，从四门去寻买红桃，遍处没有",
        "beat_summary": "国王走遍四门寻买红桃，一无所获",
        "description": "古城街巷，成年红袍金冠国王沿长街独行寻桃，沿途果摊皆无红桃，神情渐急，日光斜照青石板路。",
        "focus": "国王沿街寻桃", "shot_size": "中广景", "characters": ["king"], "refs": [],
    },
    {
        "cut": "妾即将此桃送君。”",
        "visual_anchor": "女子再捧桃来言后会难逢，愿结来生缘送桃",
        "beat_summary": "女子再捧桃来，以结来生缘相赠",
        "description": "街角巷口，卖桃女子再次捧桃上前，笑言「君勿错过，后会难逢」，并道肯结来生缘便以此桃相送，国王驻足相望。",
        "focus": "女子再捧红桃相赠", "shot_size": "中景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "怎生回得见师父？",
        "visual_anchor": "国王自思来生之事哪里去会，不许则无桃难回见师父",
        "beat_summary": "国王心中盘算：许来生不妨，无桃难见师父",
        "description": "国王单人近景，手扶桃篮边缘低头沉吟，目光在红桃与远山间游移，心中权衡来生之约与师父之命。",
        "focus": "国王对着红桃沉吟", "shot_size": "近景", "characters": ["king"], "refs": [],
    },
    {
        "cut": "来生可许，今生决难从命。”",
        "visual_anchor": "遂对女子言曰：来生可许，今生决难从命",
        "beat_summary": "国王许下来生、坚拒今生",
        "description": "街角，成年红袍金冠国王抬眼对卖桃女子郑重开口「来生可许，今生决难从命」，女子笑意微扬。",
        "focus": "国王许来生拒今生", "shot_size": "中近景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "君勿失言。”",
        "visual_anchor": "女子笑曰君既肯许来生，妾桃付君，君勿失言",
        "beat_summary": "女子付桃叮嘱勿失言",
        "description": "卖桃女子含笑将那枚红桃递入国王掌心，轻言「君勿失言」，红桃成为两人之间唯一的约定凭证。画面中只有一位卖桃女子与一位成年国王，严禁出现第二个女子或幼童。",
        "focus": "红桃交付掌中", "shot_size": "近景", "characters": ["maiden", "king"], "refs": [],
    },
    {
        "cut": "若不许他来生，安得此桃？”",
        "visual_anchor": "国王接过桃来欢天喜地，自言若不许来生安得此桃",
        "beat_summary": "国王得桃欢喜自语",
        "description": "街市暮光中，成年红袍金冠国王双手捧着那枚红桃，喜形于色，自言自语「若不许他来生，安得此桃」，不见女子。",
        "focus": "国王捧桃喜不自胜", "shot_size": "中近景", "characters": ["king"], "refs": [],
    },
    {
        "cut": "为何破戒？”",
        "visual_anchor": "回山献桃，天尊变回本相接过桃来问为何破戒",
        "beat_summary": "回山献桃，天尊变回本相诘问破戒",
        "description": "蓬莱山茅庵内，青灰道袍白发束髻的妙乐天尊端坐接过国王所献红桃，神色庄严发问「为何破戒」，国王侍立一侧。",
        "focus": "天尊持桃诘问破戒", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "安得破戒之事？”",
        "visual_anchor": "国王大惊答未有一毫差错，安得破戒之事",
        "beat_summary": "国王大惊，自陈下山未有一毫差错",
        "description": "茅庵内，成年红袍金冠国王大惊拱手辩白「未有一毫差错，安得破戒之事」，天尊手持红桃静听，神色不动。",
        "focus": "国王惊愕辩白", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "你曾与女子许再世之愿，有乎？”",
        "visual_anchor": "天尊笑曰：你曾与女子许再世之愿有乎",
        "beat_summary": "天尊点破与女子许下再世之愿",
        "description": "茅庵内，天尊含笑将手中红桃微微举起，点问「你曾与女子许再世之愿，有乎」，国王神色骤然一紧。",
        "focus": "天尊举桃点破再世愿", "shot_size": "中近景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "才肯卖桃。弟子不肯。",
        "visual_anchor": "国王述说女子要成就夫妇之情才肯卖桃，弟子不肯",
        "beat_summary": "国王坦白女子索夫妇之情、自己当时不肯",
        "description": "茅庵内，成年红袍金冠国王跪坐拱手，低头如实陈述下山买桃时女子以夫妇之情要挟、自己当场拒绝的经过。",
        "focus": "国王跪坐陈述经过", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "只得许她来世之事。",
        "visual_anchor": "女子说今生不肯则许来生宿缘亦送桃，国王无奈许下",
        "beat_summary": "国王无奈许下来世宿缘以换红桃",
        "description": "茅庵内，国王俯首坦白「当日只得许她来世之事」，案上静静放着那枚红桃，天尊端坐对面，青灯微明。",
        "focus": "国王俯首承认许来世", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "如何算得破戒？”",
        "visual_anchor": "此乃出于无奈，哪里有实心许她，明明是句谎言如何算破戒",
        "beat_summary": "国王辩称出于无奈、乃谎言非实心",
        "description": "茅庵内，成年红袍金冠国王抬头急辩「出于无奈，哪里有实心许她，明明是句谎言」，天尊目光沉静不移。",
        "focus": "国王以谎言自辩", "shot_size": "中近景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "又要堕入凡胎。”",
        "visual_anchor": "一言既出驷马难追，前功废矣，又要堕入凡胎",
        "beat_summary": "天尊正色：一言既出驷马难追，前功尽废将堕凡胎",
        "description": "茅庵内，妙乐天尊正色端坐，拂尘轻垂，说出「一言既出，驷马难追……前功废矣，又要堕入凡胎」，案上红桃鲜明，国王面露惊惶。",
        "focus": "天尊宣示前功尽废", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "方能入道。”",
        "visual_anchor": "国王闻言大哭问可免得否，天尊答务要再生修炼方能入道",
        "beat_summary": "国王大哭求免，天尊答须再生修炼",
        "description": "茅庵内，成年红袍金冠国王闻言大哭跪叩问「可免得否」，天尊垂目答「天地无私，务要再生修炼，方能入道」。",
        "focus": "国王跪哭求免", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "早得仙道。”",
        "visual_anchor": "国王叩头求堕没恩爱处，天尊答哪有没恩爱之所",
        "beat_summary": "国王求堕无情爱处，天尊言哪有没恩爱之所",
        "description": "茅庵内，国王叩头恳求「堕一没恩爱处，早得仙道」，天尊缓缓摇头，语气慈悲而坚定地答「哪有没恩爱之所」。",
        "focus": "国王叩头恳求", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "不必忧矣。”",
        "visual_anchor": "汝今种有善根，念头差错方才要堕汝，来生必入善之门",
        "beat_summary": "天尊宽慰：善根尚在，来生必入善门",
        "description": "茅庵内，妙乐天尊语气温和抬手抚慰，告诉国王「汝今种有善根……来生必得入善之门，不必忧矣」，国王含泪仰听。",
        "focus": "天尊慈悲宽慰", "shot_size": "中近景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "堕汝去此处降生也。”",
        "visual_anchor": "慧眼观见西霞国王行善三代建醮求嗣，堕汝去此处降生",
        "beat_summary": "天尊慧眼观见西霞国求嗣，定其投胎处",
        "description": "茅庵内，青灰道袍天尊抬手指向云气幻化出的西霞国宫殿求嗣图景，告知国王「堕汝去此处降生也」，成年红袍金冠国王愣然仰望。本镜只画一位道士与一位成年国王，严禁出现卖桃女子或第三个人物。",
        "focus": "天尊示西霞国投胎处", "shot_size": "中景", "characters": ["daoshi", "king"], "refs": [],
    },
    {
        "cut": "绝食七日而终。",
        "visual_anchor": "国王听罢大哭，绝食七日而终",
        "beat_summary": "国王听罢大哭，绝食七日而终",
        "description": "茅庵蒲团上，成年红袍金冠国王端坐不动、双目澄明，面容安详而带泪痕，七日绝食已终，青灯一盏、经卷半摊，含蓄不渲染。",
        "focus": "国王安坐而终", "shot_size": "中景", "characters": ["king"], "refs": [],
    },
    {
        "cut": "且听下回分解。",
        "visual_anchor": "天尊掷肉身入海完舍身之愿，招三魂七魄送去西霞国投胎",
        "beat_summary": "天尊掷肉身入海、招魂送往西霞国，留悬念收尾",
        "description": "海天苍茫之间，妙乐天尊立于云崖，衣袖轻拂，一缕三魂七魄化作淡金光霞向远方西霞国飘去，海面平缓，含蓄庄重不渲染血腥，留悬念。",
        "focus": "魂魄光霞往西霞国", "shot_size": "大广景", "characters": ["daoshi"], "refs": [],
    },
]


def build_prompt(s: dict, locks_text: str) -> str:
    return (
        "架空上古仙侠世界，蓬莱仙山、街市与西霞国。\n"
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
            "image_filename": f"images9/{sid}.jpg",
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
        "episode_label": "复去蓬莱山·下（第九集）",
        "manuscript_file": "manuscript9.txt",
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
    (ROOT / "STORYBOARD9.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "character_bible.json").write_text(
        json.dumps({
            "episode": 9,
            "style": STYLE,
            "note": "承接第8集：成年红袍金冠定大王玄明、青灰道袍白发妙乐天尊、藕荷襦裙卖桃女子（天尊化身，与道士绝不同框）。",
            "characters": LOCKS,
            "anchor_urls": ANCHORS,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "image_prompts_v9.json").write_text(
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
