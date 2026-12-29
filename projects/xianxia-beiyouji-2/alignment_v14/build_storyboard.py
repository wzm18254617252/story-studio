#!/usr/bin/env python3
"""Build single-focus storyboards (no layered composition) for episodes 14..17.

Slices each manuscript at exact phrase boundaries; audio timing is anchored
afterwards by align_timing.py to measured Coli token onsets.
"""
import argparse
import json
import re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")

STYLE = (
    "工笔重彩国风，墨线勾勒加矿物重彩填色，石青石绿朱砂赭石藤黄主色，"
    "云纹程式化，庄重神秘，9:16竖构图。单一清晰主体、一镜一焦点，构图干净利落，"
    "不堆砌前景遮挡，不强行一图囊括多层叙事。"
    "无字幕无水印无边框；排除日系大眼、Q版、赛璐璐平涂、游戏厚涂立绘、"
    "照片写实、镜头光斑与发光魔法特效。"
)

LOCKS = {
    "daoshi": "妙乐天尊（本相与化道士皆同此貌），清癯鹤骨仙风，须发皆白、白发束髻戴白玉簪、长须垂胸，眉目慈悲而威严，身穿青灰宽袖道袍配石青滚边与白色内衫，手持拂尘。必须是面色温润的活人老道，严禁骷髅白骨鬼怪。始终同一套形象，不变色不换装。",
    "xuanhuang": "三十岁成年西霞国王玄晃（祖师转世、玉帝一魂化身），面庞英挺沉静、下颌分明、目光清贵，头戴金色帝王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，与第8、9集定大王玄明同一套红袍金冠成年形象，绝非少年或老者。",
    "dangmo": "金阙化身荡魔天尊，即得道受封后的成年玄晃，三十岁面庞英挺沉静、眉目清贵，头戴七宝冠，身穿玄黑底金色云龙纹黑龙袍，腰悬七星剑，神态威严清净。",
    "yudi": "玉帝，中年雍容威严，头戴平天冠垂十二旒，身穿玄金色十二章冕服，端坐御座，气度至尊，与黑龙袍荡魔天尊明显有别。",
    "sanqing": "三清，三位白须鹤发道尊，分著青、白、玄三色宽袖道袍，戴玉冠，清虚庄严，合为一列天尊班。",
    "denghua": "太阳宫邓化，中年天庭武将，银甲罩玄青战袍，短须端肃，执戟侍立。",
    "zhenjun": "天庭众真君与仙臣，青白玄各色天庭朝服执笏，分列肃立。",
    "jingluo_wang": "净洛国国王，四十五岁中年君王，面庞敦厚、略微发福、留短须，头戴金色帝王冠，身穿赭红色团龙纹锦袍配玄青滚边，与朱红袍成年玄晃不同。",
    "shansheng": "善胜皇后，三十余岁端庄温婉，头戴金凤冠，身穿藕荷色绣凤霞帔配月白滚边，神情慈和虔诚。",
    "gong_e": "净洛国宫娥，月白与浅青宫装，梳双环髻，端庄侍立。",
    "baby": "刚降生的男婴玄元太子，容貌清秀，裹在明黄绣龙襁褓中。",
    "xuanyuan": "十四岁少年玄元太子（祖师投胎），束发戴小金冠，身穿明黄色团龙纹锦袍配石青滚边，身形清瘦挺拔，眉目沉静而带忧思，绝非幼童、绝非成年男子。",
    "tangbo": "净洛国指挥汤伯，中年武将，银甲罩青蓝战袍，腰悬腰刀，神态忠直刚毅。",
    "taijian": "净洛国太监，青灰内侍袍，恭谨随行。",
    "doumu": "斗母元君，庄严慈惠的女仙，头戴凤形白玉冠，身穿月白配石青宽袖霞衣，足踏祥云，神态清净威严，绝非卖桃女子、皇后或凡俗妇人。",
    "zheng_cai": "净洛国校尉郑才，中年武将，银甲罩赭色战袍，执环首刀。",
    "wuchen": "净洛国文武群臣（赵全、孙越、冯元、王龙、王荣等），文臣青蓝绯袍执笏，武将银甲披袍。",
    "chenchun": "樵夫陈春，四十余岁朴实山民，粗褐短衣、束布巾、草鞋，肩挑柴担，面容敦厚。",
    "shimin": "净洛国古装市井百姓，布衣打扮，无现代服饰。",
}

ANCHORS = {}

UNIQUENESS = (
    "【角色唯一性硬约束】每幅画面中同一角色只出现一次，严禁出现两位国王、两位皇后、两位太子或两个道士；"
    "朱红袍成年玄晃、黑龙袍荡魔天尊与明黄袍十四岁玄元太子不得同框；"
    "严禁混入金黄龙袍老国王、七岁太子思音、十二岁太子继昌或藕荷襦裙卖桃女子；"
    "严禁骷髅、白骨、鬼怪形象；严禁画面中出现任何文字、牌匾、榜文、字幕或水印。"
)

INFO = {
    14: ("祖师得道见帝①（第十四集）", "manuscript14.txt", "images14", "image_prompts_v14.json", "character_bible_v14.json"),
    15: ("祖师得道见帝②（第十五集）", "manuscript15.txt", "images15", "image_prompts_v15.json", "character_bible_v15.json"),
    16: ("祖师得道见帝③（第十六集）", "manuscript16.txt", "images16", "image_prompts_v16.json", "character_bible_v16.json"),
    17: ("祖师得道见帝④（第十七集）", "manuscript17.txt", "images17", "image_prompts_v17.json", "character_bible_v17.json"),
}

# 每项：切点短语、视觉锚点、情节摘要、单焦点画面描述、景别、出场角色、参考锚点
SHOTS = {
14: [
    {"cut": "则我来矣。", "visual_anchor": "承接上回：天尊半空同国王下来，嘱三年后有功再来",
     "beat_summary": "天尊携国王落地，约定三年为期",
     "description": "灵鹫山石岩前，青灰道袍白发束髻的妙乐天尊足踏祥云落于地面，与朱红团龙锦袍金冠的成年国王玄晃相对而立，抬手嘱其用心修行。",
     "focus": "云端落地的妙乐天尊", "shot_size": "中景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "渴则饮水。", "visual_anchor": "国王昼夜勤苦坐炼，饥则食松渴则饮水，三年苦修",
     "beat_summary": "国王昼夜坐炼，饥食松渴饮水",
     "description": "灵鹫山青松石畔，朱红团龙锦袍金冠的成年国王玄晃独自盘坐石上闭目坐炼，身侧一泓清泉与苍松，衣着虽旧仍整洁，神色沉静坚毅。",
     "focus": "青松石畔独坐苦修的玄晃", "shot_size": "中广景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "功成矣。", "visual_anchor": "三年满，天尊四问皆答不知，识其心死入道，微笑功成",
     "beat_summary": "天尊四问皆不知，赞其心灰功成",
     "description": "灵鹫山石岩下，青灰道袍白发束髻的妙乐天尊含笑颔首，面前朱红袍金冠成年国王玄晃垂手静立、神色空明，山色清寂。",
     "focus": "微笑赞许「功成矣」的妙乐天尊", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "入中天参玉皇。", "visual_anchor": "天尊赐五道祥云，令入中天参玉皇，国王叩拜同上天",
     "beat_summary": "赐五道祥云，师徒同登中天参玉皇",
     "description": "灵鹫山云起处，五道淡金祥云自山石间升起，青灰道袍妙乐天尊引朱红袍金冠国王玄晃踏云升向中天，衣袂飘然。",
     "focus": "踏五道祥云升天的师徒二人", "shot_size": "中广景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "三清庆贺。", "visual_anchor": "先至三清阁参见三清，三清庆贺",
     "beat_summary": "先至三清阁参见三清，三清庆贺得道",
     "description": "三清阁内，青白玄三色道袍的三清道尊端坐云床含笑庆贺，朱红袍金冠成年国王玄晃俯身行礼，殿宇清虚庄严。",
     "focus": "三清阁中受贺的玄晃", "shot_size": "中景", "characters": ["sanqing", "xuanhuang"], "refs": []},
    {"cut": "来见我主。", "visual_anchor": "次日早朝玉帝升殿，三清出班奏西霞国王得道来见",
     "beat_summary": "早朝三清出班，奏报西霞国王得道来见",
     "description": "南天金殿早朝，平天冠十二旒玄金冕服的玉帝端坐御座，三清之一出班执笏禀奏，众真君分列肃听。",
     "focus": "出班奏事的青袍道尊", "shot_size": "中景", "characters": ["yudi", "sanqing", "zhenjun"], "refs": []},
    {"cut": "任主自裁。", "visual_anchor": "帝宣进，国王三呼毕，众仙奏一魂化身任主自裁",
     "beat_summary": "众仙点明此乃玉帝一魂化身，任玉帝自裁",
     "description": "南天金殿丹墀下，朱红团龙锦袍金冠的成年国王玄晃躬身立在班前，身旁一位天庭仙臣执笏出列奏事，玉帝端坐御座凝望。",
     "focus": "丹墀下躬身待裁的玄晃", "shot_size": "中景", "characters": ["xuanhuang", "zhenjun", "yudi"], "refs": []},
    {"cut": "心中大悦，", "visual_anchor": "玉帝闻奏大惊，叫国王抬头，一见美貌心中大悦",
     "beat_summary": "玉帝令抬头，见其美貌心中大悦",
     "description": "南天金殿御座前，平天冠玄金冕服的玉帝端坐龙椅、面露欣喜，阶下朱红团龙锦袍金冠的成年国王玄晃缓缓抬头仰视玉帝，四目相对，朱红衣袍鲜亮端整。",
     "focus": "抬头仰视玉帝的朱红袍玄晃", "shot_size": "中近景", "characters": ["yudi", "xuanhuang"], "refs": []},
    {"cut": "同入同行。", "visual_anchor": "封金阙化身荡魔天尊，造九天迁软府，赐黑龙袍七星剑七宝冠绣墩同坐",
     "beat_summary": "封荡魔天尊，赐袍剑冠与绣墩同坐",
     "description": "南天金殿御案前，已换上玄黑底金龙纹黑龙袍、戴七宝冠、腰悬七星剑的荡魔天尊躬身谢恩，平天冠玉帝赐绣墩同坐，天光照耀。全图只有玉帝与荡魔天尊二人，严禁再出现第三位王者。",
     "focus": "受封谢恩的黑龙袍荡魔天尊", "shot_size": "中景", "characters": ["dangmo", "yudi"], "refs": []},
    {"cut": "庆贺朝散不题。", "visual_anchor": "国王谢恩，玉帝大设筵宴庆贺朝散",
     "beat_summary": "玉帝设宴庆贺，朝散",
     "description": "天庭筵宴上，黑龙袍七宝冠悬七星剑的荡魔天尊端坐绣墩，平天冠玉帝举杯相贺，仙乐仪仗肃穆，一派祥和。",
     "focus": "筵宴上受贺的荡魔天尊", "shot_size": "中景", "characters": ["dangmo", "yudi", "zhenjun"], "refs": []},
    {"cut": "为何不见一将？", "visual_anchor": "次日上帝去太阳宫，邓化出接，不见三十六员天将",
     "beat_summary": "祖师到太阳宫，不见三十六员天将",
     "description": "太阳宫宫门前，黑龙袍七宝冠悬七星剑的荡魔天尊负手而立，环顾空荡的宫院，银甲玄青战袍的邓化持戟躬身出接。",
     "focus": "环顾空宫的荡魔天尊", "shot_size": "中景", "characters": ["dangmo", "denghua"], "refs": []},
    {"cut": "俱下凡间去了。", "visual_anchor": "邓化禀原日玉帝一魂化身掌管，因贪堕凡，天将俱下凡",
     "beat_summary": "邓化禀明天将尽随前番化身下凡",
     "description": "太阳宫阶前，银甲玄青战袍的邓化单膝躬身禀报，黑龙袍七宝冠的荡魔天尊凝神静听，神色微沉，宫院空阔。",
     "focus": "躬身禀报的邓化", "shot_size": "中近景", "characters": ["denghua", "dangmo"], "refs": []},
    {"cut": "某当来日面君。", "visual_anchor": "祖师言既有此情，当来日面君",
     "beat_summary": "祖师决意次日面君奏明",
     "description": "太阳宫云阶上，黑龙袍七宝冠悬七星剑的荡魔天尊转身望向天宫方向，神色沉静决然，袖袍临风。",
     "focus": "云阶上决意面君的荡魔天尊", "shot_size": "中景", "characters": ["dangmo"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "悬念：三十六员天将去了何处，面君后如何发落",
     "beat_summary": "天将下凡之谜留悬念收尾",
     "description": "太阳宫空阔殿前，黑龙袍七宝冠的荡魔天尊独立云阶，远天宫阙隐现云海，四周寂无天将，留悬念。",
     "focus": "云阶独立的荡魔天尊背影", "shot_size": "中广景", "characters": ["dangmo"], "refs": []},
],
15: [
    {"cut": "乞我主上裁。", "visual_anchor": "承接上回：次日平明玉帝升殿，祖师奏天将走下凡乞上裁",
     "beat_summary": "早朝祖师奏天将尽走下凡，请玉帝裁断",
     "description": "南天金殿早朝，黑龙袍七宝冠悬七星剑的荡魔天尊出班俯身奏事，平天冠玄金冕服的玉帝端坐御座倾听，众真君肃立。",
     "focus": "出班奏事的荡魔天尊", "shot_size": "中景", "characters": ["dangmo", "yudi", "zhenjun"], "refs": []},
    {"cut": "则为妙矣。", "visual_anchor": "众臣奏令祖师去凡间收归天曹，帝依奏着祖师收天将",
     "beat_summary": "众臣议令祖师下凡收天将，玉帝依奏",
     "description": "南天金殿班列中，一位青袍仙臣执笏出列献策，平天冠玉帝颔首准奏，黑龙袍荡魔天尊侍立侧旁。",
     "focus": "执笏献策的仙臣", "shot_size": "中景", "characters": ["zhenjun", "yudi", "dangmo"], "refs": []},
    {"cut": "以问其故。", "visual_anchor": "祖师谢恩出朝忧闷，入兜率宫问妙乐天尊",
     "beat_summary": "祖师忧闷不知天将去向，径入兜率宫问师",
     "description": "兜率宫石阶前，黑龙袍七宝冠悬七星剑的荡魔天尊拾级缓行，眉宇间带着忧闷，宫门古松清寂。",
     "focus": "忧闷入兜率宫的荡魔天尊", "shot_size": "中景", "characters": ["dangmo"], "refs": []},
    {"cut": "弟子到此为何？", "visual_anchor": "妙乐天尊禅坛打坐，问弟子来意",
     "beat_summary": "妙乐天尊禅坛打坐，询问来意",
     "description": "兜率宫禅坛上，青灰道袍白发束髻的妙乐天尊端坐蒲团，抬目温和发问，黑龙袍七宝冠的荡魔天尊立于坛下。",
     "focus": "禅坛上发问的妙乐天尊", "shot_size": "中景", "characters": ["daoshi", "dangmo"], "refs": []},
    {"cut": "敬来请问师父。", "visual_anchor": "祖师诉太阳宫无一将、奉旨收复不知去向，敬问师父",
     "beat_summary": "祖师禀明无将与不知所往，求师指点",
     "description": "兜率宫禅坛前，黑龙袍七宝冠悬七星剑的荡魔天尊躬身拱手，向端坐蒲团的青灰道袍妙乐天尊恳切请教。",
     "focus": "躬身问师的荡魔天尊", "shot_size": "中近景", "characters": ["dangmo", "daoshi"], "refs": []},
    {"cut": "才得入极乐之界。", "visual_anchor": "天尊言四十二年灾难未满，此回天将收不得，更要投胎入凡受尽苦难",
     "beat_summary": "天尊点破四十二年灾难未满，须再投胎受苦",
     "description": "兜率宫禅坛上，青灰道袍白发束髻的妙乐天尊抬手正色开示，神情凝重慈悲，坛下黑龙袍荡魔天尊凝听震动。",
     "focus": "开示四十二年灾难的妙乐天尊", "shot_size": "中近景", "characters": ["daoshi", "dangmo"], "refs": []},
    {"cut": "今从何处投生？", "visual_anchor": "祖师问今从何处投生",
     "beat_summary": "祖师叩问投生之处",
     "description": "兜率宫禅坛前，黑龙袍七宝冠的荡魔天尊抬首发问，神色肃然，青灰道袍妙乐天尊含笑不语。",
     "focus": "叩问投生处的荡魔天尊", "shot_size": "中近景", "characters": ["dangmo", "daoshi"], "refs": []},
    {"cut": "飞入净洛国来。", "visual_anchor": "天尊指净洛国王无子善胜皇后求子，祖师化一道金光飞入净洛国",
     "beat_summary": "天尊指净洛国，祖师化金光飞下凡间",
     "description": "兜率宫云外，一道细长柔和的淡金光带自云端飘然而下，投向远处人间城郭，青灰道袍妙乐天尊立于云头目送。只画淡金光带，不画透明人形或发光光球。",
     "focus": "云端投向人间的淡金光带", "shot_size": "中广景", "characters": ["daoshi"], "refs": []},
    {"cut": "忽然睡去。", "visual_anchor": "善胜皇后御园烧夜香忽然睡去，金光投入腹中",
     "beat_summary": "善胜皇后御园夜香案前睡去，金光入腹",
     "description": "净洛国御园夜色下，金凤冠藕荷绣凤霞帔的善胜皇后伏在香案前微微阖眼，一缕细淡金光自夜空轻轻落向她身侧，衣袍完整无光球或胎儿影像。",
     "focus": "夜香案前阖目的善胜皇后", "shot_size": "中景", "characters": ["shansheng"], "refs": []},
    {"cut": "身怀有孕。", "visual_anchor": "皇后梦见吞一红日入腹，身怀有孕",
     "beat_summary": "皇后梦吞红日，身怀有孕",
     "description": "御园夜香案前，金凤冠藕荷霞帔的善胜皇后缓缓抬手轻抚衣襟，神情惊愕而温婉，夜空淡淡日影隐入云际，不画透明腹部。",
     "focus": "梦吞红日惊觉有孕的善胜皇后", "shot_size": "中近景", "characters": ["shansheng"], "refs": []},
    {"cut": "皇后气绝。", "visual_anchor": "开皇二十五年三月初三午时太子从后肋撞出，皇后气绝",
     "beat_summary": "太子降生，皇后气绝",
     "description": "净洛国寝宫锦榻旁，宫娥抱着裹在明黄绣龙襁褓中的新生男婴，金凤冠藕荷霞帔的善胜皇后安卧榻上闭目不动，殿内气氛骤然紧张，不画血腥与身体细部。",
     "focus": "襁褓中被抱起的新生男婴", "shot_size": "中景", "characters": ["baby", "gong_e", "shansheng"], "refs": []},
    {"cut": "苏醒人事。", "visual_anchor": "妙乐天尊念咒吹气入左肋，皇后渐渐返魂苏醒",
     "beat_summary": "天尊吹气救回皇后，渐渐返魂",
     "description": "寝宫榻前，青灰道袍白发束髻的妙乐天尊俯身抬手施救，榻上金凤冠藕荷霞帔的善胜皇后缓缓睁眼回过气息，宫娥侍立一侧。",
     "focus": "榻前施救的妙乐天尊", "shot_size": "中景", "characters": ["daoshi", "shansheng", "gong_e"], "refs": []},
    {"cut": "宫中如旧。", "visual_anchor": "紫雾罩宫九龙吐沫沐浴，天尊带龙腾空而去，宫中如旧",
     "beat_summary": "紫雾九龙沐浴太子，天尊带龙腾空",
     "description": "寝宫祥雾缭绕中，九条青龙盘绕为襁褓男婴沐浴，青灰道袍妙乐天尊踏云带龙升向梁间，宫娥执巾侍立，庄重灵异而无光斑特效。",
     "focus": "九龙环绕沐浴的襁褓男婴", "shot_size": "中广景", "characters": ["baby", "daoshi", "gong_e"], "refs": []},
    {"cut": "叫作玄元太子。", "visual_anchor": "宫娥奏国王，大喜抱出太子，取名玄元太子",
     "beat_summary": "国王喜抱新生太子，取名玄元太子",
     "description": "净洛国内殿，赭红团龙锦袍金冠的中年国王双手抱起明黄绣龙襁褓中的男婴，眉开眼笑，宫娥与近侍恭立贺喜。全图只有这一位净洛国王。",
     "focus": "喜抱玄元太子的净洛国王", "shot_size": "中近景", "characters": ["jingluo_wang", "baby", "gong_e"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "玄元太子长大后的因缘留待下回",
     "beat_summary": "太子初生，后事留悬念收尾",
     "description": "净洛国宫门暖灯下，赭红袍国王抱着明黄襁褓男婴立于阶前，远天紫雾未散，宫灯映照，留悬念。",
     "focus": "宫灯下抱子伫立的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "baby"], "refs": []},
],
16: [
    {"cut": "年有十四岁矣。", "visual_anchor": "承接上回：祖师投胎净洛国，年已十四岁",
     "beat_summary": "玄元太子长成十四岁少年",
     "description": "净洛国东宫书斋窗下，十四岁束发小金冠、明黄团龙锦袍配石青滚边的少年玄元太子临窗静立，眉目沉静带忧思，风度清瘦挺拔。",
     "focus": "东宫窗下十四岁的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "要去看灯。", "visual_anchor": "元宵放灯，太子奏父王要去看灯",
     "beat_summary": "元宵佳节，太子请出宫观灯",
     "description": "净洛国金殿上，赭红团龙锦袍金冠的净洛国王端坐龙椅，十四岁明黄锦袍小金冠的玄元太子出列拱手禀请出宫观灯。",
     "focus": "出列请观灯的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "jingluo_wang"], "refs": []},
    {"cut": "去看便回。", "visual_anchor": "父王戒夜出，太子请扮为民，国王依奏",
     "beat_summary": "太子请扮作平民，国王依允",
     "description": "金殿丹墀前，十四岁明黄锦袍少年玄元太子含笑拱手陈情，赭红袍净洛国王微微颔首允准，神色仍带叮嘱。",
     "focus": "请求扮民出宫的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan", "jingluo_wang"], "refs": []},
    {"cut": "去市观灯。", "visual_anchor": "着指挥汤伯同太监四名保太子出朝观灯",
     "beat_summary": "汤伯与四太监护太子出朝观灯",
     "description": "净洛国宫门外，银甲罩青蓝战袍的指挥汤伯执腰刀前导，十四岁明黄锦袍小金冠玄元太子随后出朝，数名青灰袍太监提灯相随。",
     "focus": "提灯导引太子的指挥汤伯", "shot_size": "中景", "characters": ["tangbo", "xuanyuan", "taijian"], "refs": []},
    {"cut": "饮乐壶浆欢庆。", "visual_anchor": "出朝门一箭路，灿烂花灯笙箫彩娥欢庆韵文",
     "beat_summary": "元宵灯市花灯高挂、笙箫喧天",
     "description": "净洛国元宵长街，成排彩扎花灯高悬，古装游人执灯欢庆，笙箫乐班列于街侧，夜色温暖热闹，不出现现代元素。",
     "focus": "长街高悬的灿烂花灯", "shot_size": "中广景", "characters": ["shimin"], "refs": []},
    {"cut": "不省人事。", "visual_anchor": "转南街见几个饮酒醉人东倒西歪",
     "beat_summary": "南街见醉汉东倒西歪",
     "description": "元宵南街灯影下，几名布衣醉汉东倒西歪倚墙酣睡，十四岁明黄锦袍少年玄元太子立于一旁驻足静看，神情淡淡。",
     "focus": "静看醉汉的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "shimin"], "refs": []},
    {"cut": "打将起来。", "visual_anchor": "转北街见孟姐家二人争风打斗",
     "beat_summary": "北街见二人争风打将起来",
     "description": "元宵北街素木门面的酒肆前，两名布衣男子争风扭打，旁人惊散，十四岁明黄锦袍少年玄元太子在灯影外凝望，神色沉静。酒肆门面不得悬挂任何牌匾、店招、灯笼字样或可读文字，严禁画面中出现任何文字。",
     "focus": "灯影外凝望争斗的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "shimin"], "refs": []},
    {"cut": "打得叫天叫地。", "visual_anchor": "转东街见偷银袋者被人乱打叫天叫地",
     "beat_summary": "东街见偷银者被众拳乱打",
     "description": "元宵东街灯下，一名偷银袋的布衣人被打得蜷身呼号，围观百姓围拢，十四岁明黄锦袍少年玄元太子伫立一旁眉头微蹙。",
     "focus": "眉头微蹙旁观的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "shimin"], "refs": []},
    {"cut": "则我何必为君？", "visual_anchor": "太子大声叹如何免得酒色财气四事，则何必为君",
     "beat_summary": "太子慨叹酒色财气之苦，何必为君",
     "description": "灯市街心，十四岁明黄团龙锦袍小金冠的玄元太子昂首扬声长叹，神色恳切激越，四周花灯映亮他的面庞，汤伯侍立稍后。",
     "focus": "灯下慨叹酒色财气的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan", "tangbo"], "refs": []},
    {"cut": "贫道有之。", "visual_anchor": "斗母元君变道士上前，言有脱酒色财气之方",
     "beat_summary": "化道士的斗母元君上前答有脱苦之方",
     "description": "灯市街心，头戴凤形白玉冠、月白石青霞衣的斗母元君所化道士从容上前揖礼，面容庄严慈惠，十四岁明黄锦袍玄元太子侧身相望。",
     "focus": "上前揖礼答话的斗母元君化身", "shot_size": "中近景", "characters": ["doumu", "xuanyuan"], "refs": []},
    {"cut": "可不是脱得？", "visual_anchor": "道士答弃父母别妻子随缘度日，便是脱得",
     "beat_summary": "道士以弃亲随缘答如何脱得四事",
     "description": "花灯之下，月白石青霞衣的斗母元君所化道士平缓抬手作答，十四岁明黄锦袍玄元太子凝神静听，神色若有所动。",
     "focus": "讲说随缘度日的斗母元君化身", "shot_size": "中近景", "characters": ["doumu", "xuanyuan"], "refs": []},
    {"cut": "咬牙欲斩道士。", "visual_anchor": "指挥汤伯见道士劝太子，咬牙欲斩道士",
     "beat_summary": "汤伯怒目拔刀欲斩道士",
     "description": "灯市街心，银甲罩青蓝战袍的指挥汤伯横眉怒目、手按腰刀护在十四岁明黄锦袍玄元太子身前，气氛骤紧。",
     "focus": "按刀怒目护主的汤伯", "shot_size": "中近景", "characters": ["tangbo", "xuanyuan"], "refs": []},
    {"cut": "乃斗母元君也。", "visual_anchor": "道士驾祥云腾空现本身，言道本无根吾乃斗母元君",
     "beat_summary": "道士腾空现斗母元君本相",
     "description": "元宵夜空祥云之上，头戴凤形白玉冠、月白石青霞衣的斗母元君现出本相，临风宣示「道本无根」，下方十四岁明黄锦袍玄元太子仰首震愕。",
     "focus": "祥云上现出本相的斗母元君", "shot_size": "中广景", "characters": ["doumu", "xuanyuan"], "refs": []},
    {"cut": "弟子情愿弃江山出家。", "visual_anchor": "太子望空拜愿弃江山出家",
     "beat_summary": "太子望空下拜，情愿弃江山出家",
     "description": "灯市街心，十四岁明黄团龙锦袍小金冠的玄元太子双膝跪地、望空合掌拜愿，神情坚定澄澈，花灯在侧映照。",
     "focus": "望空拜愿出家的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "天宫无位。", "visual_anchor": "元君言吾去矣君不进来天宫无位",
     "beat_summary": "元君留语「君不进来，天宫无位」腾云而去",
     "description": "元宵夜空，月白石青霞衣的斗母元君踏祥云渐行渐远，回身垂目留语，云气淡远，街市花灯在下方。",
     "focus": "踏云回身留语的斗母元君", "shot_size": "中景", "characters": ["doumu"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "太子大惊同汤伯回朝，留悬念",
     "beat_summary": "太子惊悟，与汤伯回朝，留悬念",
     "description": "净洛国宫道夜色下，十四岁明黄锦袍玄元太子与银甲青蓝战袍的汤伯并肩向宫门行去，太子频频回首望天，留悬念。",
     "focus": "回朝途中回首望天的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "tangbo"], "refs": []},
],
17: [
    {"cut": "欲去修行。", "visual_anchor": "承接上回：次日国王升殿，太子奏遇道人事欲去修行",
     "beat_summary": "太子早朝奏明遇道人事，请去修行",
     "description": "净洛国金殿上，赭红团龙锦袍金冠的净洛国王端坐龙椅，十四岁明黄锦袍小金冠玄元太子出列躬身奏请出家修行。",
     "focus": "出列奏请修行的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "jingluo_wang", "wuchen"], "refs": []},
    {"cut": "决不准汝之奏。", "visual_anchor": "国王言天下妖邪多岂有天仙度人，决不准奏",
     "beat_summary": "国王斥为妖邪，决不准太子出家",
     "description": "净洛国金殿御座前，赭红团龙锦袍金冠的净洛国王抬手沉声驳回，神色震怒，阶下十四岁明黄锦袍玄元太子俯首静立。",
     "focus": "震怒驳回的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "xuanyuan"], "refs": []},
    {"cut": "而昧正道。", "visual_anchor": "太子再奏神仙修行自古流传，安可昧正道",
     "beat_summary": "太子再奏修行正道不可不信",
     "description": "金殿丹墀下，十四岁明黄锦袍小金冠的玄元太子昂首从容再奏，语气恳切坚定，群臣屏息侧目。",
     "focus": "从容再奏的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan", "wuchen"], "refs": []},
    {"cut": "则何以改前过。", "visual_anchor": "太子言一旦而逝无常迅速，何以改前过",
     "beat_summary": "太子以无常迅速、改过无时劝父",
     "description": "金殿丹墀前，十四岁明黄锦袍玄元太子双手拱起，眉宇间带着恳切忧思，向御座上的净洛国王陈说无常之理。",
     "focus": "陈说无常之理的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan", "jingluo_wang"], "refs": []},
    {"cut": "则九族可超升矣。", "visual_anchor": "太子乞离宫出家，倘功成九族可超升",
     "beat_summary": "太子乞离宫出家，功成可超升九族",
     "description": "金殿之上，十四岁明黄团龙锦袍小金冠玄元太子双膝跪地仰奏，态度决然虔诚，赭红袍净洛国王面露愠色。",
     "focus": "跪乞离宫出家的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "jingluo_wang"], "refs": []},
    {"cut": "然后赦出。", "visual_anchor": "国王大怒，着校尉郑才囚太子冷宫候其回心",
     "beat_summary": "国王命郑才将太子囚入冷宫",
     "description": "金殿阶前，银甲罩赭色战袍执环首刀的校尉郑才躬身领旨，赭红袍净洛国王盛怒挥袖，十四岁明黄锦袍玄元太子立于一侧。",
     "focus": "领旨押太子的校尉郑才", "shot_size": "中景", "characters": ["zheng_cai", "jingluo_wang", "xuanyuan"], "refs": []},
    {"cut": "王退朝。", "visual_anchor": "郑才将太子囚去冷宫，王退朝",
     "beat_summary": "太子被押入冷宫，国王退朝",
     "description": "冷宫斑驳石门前，银甲赭袍的校尉郑才押着十四岁明黄锦袍小金冠玄元太子入内，太子回身一望，神色未改。",
     "focus": "被押入冷宫的玄元太子", "shot_size": "中景", "characters": ["zheng_cai", "xuanyuan"], "refs": []},
    {"cut": "必有思意。", "visual_anchor": "太子冷宫自思阴阳昼夜天堂地狱，前夜道士必有思意",
     "beat_summary": "冷宫中太子静思前夜道人所言",
     "description": "清冷幽寂的冷宫陋室，十四岁明黄锦袍小金冠的玄元太子独坐石榻，仰首凝思，窗外一缕微光，神情沉静不屈。",
     "focus": "冷宫石榻上凝思的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "有何不可？", "visual_anchor": "太子想在冷宫烧好香祷告，请元君指引修行路",
     "beat_summary": "太子决意焚香祷告，请元君指引",
     "description": "冷宫石案前，十四岁明黄锦袍玄元太子亲手摆好一只小香炉，神色笃定，似有所盼，室中空寂清冷。",
     "focus": "冷宫案前备香的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "当天祈祝。", "visual_anchor": "太子点动好香，当天祈祝",
     "beat_summary": "太子点燃好香，向天祈祝",
     "description": "冷宫石案前，十四岁明黄锦袍小金冠的玄元太子双手合掌跪于香烟袅袅的香案前，闭目虔诚祝告。",
     "focus": "香烟前跪祝的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "早作脱身之计。", "visual_anchor": "元君云头试探，劝太子从父命弃修行",
     "beat_summary": "斗母元君云头试探劝其从父命",
     "description": "冷宫上空淡淡云头，头戴凤形白玉冠、月白石青霞衣的斗母元君垂目下望，语带试探，神情慈严。",
     "focus": "云头垂目试探的斗母元君", "shot_size": "中景", "characters": ["doumu"], "refs": []},
    {"cut": "有死而已，", "visual_anchor": "太子誓心无变异，虽死不从父命",
     "beat_summary": "太子誓死不改出家初心",
     "description": "冷宫香烟前，十四岁明黄锦袍小金冠的玄元太子昂首跪立、目光坚定，朗声答誓不悔，神色凛然。",
     "focus": "誓死不从父命的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "此处非修行之所。", "visual_anchor": "元君赞真心，言冷宫非修行之所",
     "beat_summary": "元君称许真心，指出冷宫非修行处",
     "description": "冷宫云气微茫处，月白石青霞衣的斗母元君于半空含颔首，语气温和郑重，下方香案青烟直上。",
     "focus": "半空颔首称许的斗母元君", "shot_size": "中景", "characters": ["doumu"], "refs": []},
    {"cut": "那里可以行修。", "visual_anchor": "元君指离城八十五里武当山可以行修",
     "beat_summary": "元君指明八十五里外武当山可修行",
     "description": "冷宫上空云端，头戴凤形白玉冠的斗母元君抬手遥指远方青山，云气间隐约现出武当山青峰轮廓，十四岁明黄锦袍玄元太子仰首凝望。",
     "focus": "遥指武当山的斗母元君", "shot_size": "中景", "characters": ["doumu", "xuanyuan"], "refs": []},
    {"cut": "同汝离此。", "visual_anchor": "元君令闭两眼，驾祥云同太子离冷宫",
     "beat_summary": "元君嘱闭眼，驾云携太子离去",
     "description": "冷宫陋室内，十四岁明黄锦袍小金冠的玄元太子闭目静立，月白石青霞衣的斗母元君张开祥云护持其身旁，准备腾空。",
     "focus": "闭目待行的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan", "doumu"], "refs": []},
    {"cut": "直到武当山。", "visual_anchor": "元君抱太子于怀，驾祥云离冷宫直到武当山",
     "beat_summary": "祥云载二人飞抵武当山",
     "description": "武当山青峰之上，一朵祥云徐徐落下，月白石青霞衣的斗母元君怀抱闭目的十四岁明黄锦袍玄元太子，山风拂动云气。",
     "focus": "祥云降临武当山的斗母元君与太子", "shot_size": "中广景", "characters": ["doumu", "xuanyuan"], "refs": []},
    {"cut": "真乃神仙造化。", "visual_anchor": "武当山景：青山隐隐石壁，柳绿奇花，四周山色胜玉",
     "beat_summary": "武当山神仙造化景致",
     "description": "武当山清幽山谷，层叠青翠山岩与远峰隐隐、垂柳拂风、奇花点缀其间，山色如玉，云气澹荡，不出现任何人物。严禁出现碑石、墓碑、竖立的石牌或椭圆形孤立石壁。",
     "focus": "武当山青岩柳花的清幽胜景", "shot_size": "中广景", "characters": [], "refs": []},
    {"cut": "坐炼修行不题。", "visual_anchor": "太子拜元君为师，朝夕讲经说法坐炼修行",
     "beat_summary": "太子拜元君为师，武当山坐炼修行",
     "description": "武当山石壁下，十四岁明黄锦袍小金冠的玄元太子盘坐蒲团闭目坐炼，月白石青霞衣的斗母元君端坐其侧讲经，神态清寂。",
     "focus": "蒲团上坐炼的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "doumu"], "refs": []},
    {"cut": "斩了郑才，", "visual_anchor": "次日郑才奏不见太子，国王大怒斩郑才",
     "beat_summary": "郑才奏失太子，被国王怒斩",
     "description": "净洛国金殿阶下，银甲赭袍的校尉郑才俯首跪地请罪，赭红团龙锦袍金冠的净洛国王拍案震怒，群臣屏息。",
     "focus": "震怒降罪的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "zheng_cai", "wuchen"], "refs": []},
    {"cut": "留得太子者加封官职。", "visual_anchor": "赵全孙越冯元王龙王荣出班奏出榜张挂，赏金千两加封官职",
     "beat_summary": "赵全等五臣奏请出榜寻太子，赏金千两",
     "description": "净洛国金殿班列中，青蓝绯袍执笏的文臣赵全出列躬身献策，赭红袍净洛国王端坐倾听，众臣肃立。",
     "focus": "出班奏请出榜寻人的文臣", "shot_size": "中景", "characters": ["wuchen", "jingluo_wang"], "refs": []},
    {"cut": "于路上各处张挂。", "visual_anchor": "国王依奏出榜文，于路上各处张挂",
     "beat_summary": "榜文四路张挂，寻访太子",
     "description": "净洛国城门官道旁，两名差役将素纸榜文张挂于木牌之上，过往行人驻足围观，榜文上不出现任何可读文字。严禁画文字或可读榜文。",
     "focus": "城门道旁张挂榜文的差役", "shot_size": "中景", "characters": ["shimin"], "refs": []},
    {"cut": "奏知国王。", "visual_anchor": "樵夫陈春住武当山下，见一人同一道人入山，揭榜欲奏",
     "beat_summary": "樵夫陈春揭榜，欲奏太子行踪",
     "description": "净洛国城门榜牌前，粗褐短衣束布巾、肩挑柴担的中年樵夫陈春抬手揭下榜文，神情笃定，柴担倚在身旁。榜文上不出现任何文字。",
     "focus": "揭榜欲奏的樵夫陈春", "shot_size": "中近景", "characters": ["chenchun"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "陈春揭榜奏知国王，不知后来如何",
     "beat_summary": "揭榜引出下文，留悬念收尾",
     "description": "武当山巍峨青峰与城门远景相接处，樵夫陈春肩挑柴担回望深山，云气缭绕，前路未明，留悬念。",
     "focus": "回望武当深山的樵夫陈春", "shot_size": "中广景", "characters": ["chenchun"], "refs": []},
],
}


def build_prompt(s: dict, locks_text: str) -> str:
    return (
        "架空上古仙侠世界，西霞国、南天太阳宫、兜率宫、净洛国与武当山。\n"
        + s["description"]
        + "\n单一清晰主体："
        + s["focus"]
        + "。一镜一焦点，构图干净，不堆前景遮挡。\n"
        + "人物固定设定（本镜出场者务必严格一致，不变色不换装）：\n"
        + locks_text
        + "\n"
        + STYLE
        + "\n"
        + s.get("uniqueness", UNIQUENESS)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[14, 15, 16, 17])
    ep = ap.parse_args().ep
    label, ms_name, img_dir, prompts_name, bible_name = INFO[ep]
    out_dir = ROOT / f"alignment_v{ep}"
    if not out_dir.exists():
        out_dir.mkdir()
    manuscript = (ROOT / ms_name).read_text(encoding="utf-8")
    cursor = 0
    shots = []
    for i, s in enumerate(SHOTS[ep]):
        start = cursor
        idx = manuscript.find(s["cut"], cursor)
        if idx < 0:
            raise RuntimeError(f"ep{ep} cut not found sequentially for shot {i+1}: {s['cut']}")
        end = idx + len(s["cut"])
        cursor = end
        locks_text = "\n".join(f"{k}:{LOCKS[k]}" for k in s["characters"])
        sid = f"S{i+1:03d}"
        shots.append({
            "id": sid,
            "image_filename": f"{img_dir}/{sid}.jpg",
            "source_start": start,
            "source_end": end,
            "narration": manuscript[start:end],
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
            "estimated_duration": 0,
            "effective_chars": 0,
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
        "episode_label": label,
        "manuscript_file": ms_name,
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
        "density_note": "沿用实测语句长镜节奏；画面取消三层分层，单主体一焦点。配音与Coli逐字转录已先行完成，时间轴按实测token锚定。",
        "characters": LOCKS,
        "anchor_urls": ANCHORS,
        "shots": shots,
    }
    (ROOT / f"STORYBOARD{ep}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / bible_name).write_text(
        json.dumps({
            "episode": ep,
            "style": STYLE,
            "note": "承接第13集：国王灵鹫山坐炼三年功成，参玉皇封荡魔天尊；后因四十二年灾难未满再投胎净洛国为十四岁玄元太子，元宵得斗母元君点化赴武当山。单主体一焦点，不分层。",
            "characters": LOCKS,
            "anchor_urls": ANCHORS,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / prompts_name).write_text(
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
    print(f"ep{ep} OK: {len(shots)} shots, {len(manuscript)} chars, contiguous=True")
    print("chars/shot", [s["effective_chars"] for s in shots])


if __name__ == "__main__":
    main()
