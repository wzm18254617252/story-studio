#!/usr/bin/env python3
"""Build single-focus storyboards (no layered composition) for episodes 10..13.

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
    "daoshi": "妙乐天尊所化的道士，清癯鹤骨仙风，须发皆白、白发束髻戴白玉簪、长须垂胸，眉目慈悲而威严，身穿青灰宽袖道袍配石青滚边与白色内衫，手持拂尘。必须是面色温润的活人老道，严禁骷髅白骨鬼怪。始终同一套形象，不变色不换装。",
    "tianfu": "西霞国王李天富，四五十岁中年君王，面庞敦厚威严、浓眉留短须，头戴金色帝王冠，身穿玄青色团龙纹锦袍配金色绣线与朱红滚边，体态沉稳。与朱红团龙袍的成年国王玄晃明显不同。",
    "baby": "刚降生的男婴玄晃，容貌端正清秀，裹在明黄绣龙襁褓中，安睡于宫娥怀中。",
    "teen": "十五岁少年太子玄晃，束发戴小金冠，面庞英挺沉静、目光清贵，身穿明黄色团龙纹锦袍配朱红滚边，身形挺拔，绝非幼童。",
    "xuanhuang": "三十岁成年西霞国王玄晃（祖师转世、玉帝一魂化身），面庞英挺沉静、下颌分明、目光清贵，头戴金色帝王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，与第8、9集定大王玄明同一套红袍金冠成年形象，绝非少年或老者。",
    "mo_queen": "莫善玄皇后，中年雍容端丽，头戴金凤冠，身穿石青色绣凤霞帔配朱红滚边，神情哀戚含泪。",
    "fan_queen": "西霞国正宫皇后范氏，年轻端丽温婉，头戴金凤冠，身穿藕荷色绣凤霞帔配淡青滚边。",
    "jichang": "十二岁太子继昌，束发戴小金冠，明黄色团龙纹童袍配朱红滚边，眉目聪慧伶俐，绝非婴儿或幼童。",
    "officials": "西霞国文武群臣，中原朝服，文臣青蓝绯袍执笏，武将银甲披袍，肃立班列。",
    "hantong": "驾前指挥韩通，披银甲罩朱红战袍，手持金瓜钺斧，武将打扮。",
    "guards": "驾前指挥李通、吴进与御林军，银甲执戟，队列整齐。",
}

ANCHORS = {}

UNIQUENESS = (
    "【角色唯一性硬约束】每幅画面中同一角色只出现一次，严禁出现两位国王、两位皇后、两位太子或两个道士；"
    "玄青袍中年国王李天富与朱红袍成年国王玄晃（或明黄袍少年太子玄晃）不得同框，"
    "严禁混入金黄龙袍老国王、七岁太子思音或藕荷襦裙卖桃女子；"
    "严禁骷髅、白骨、鬼怪形象；严禁画面中出现任何文字、牌匾、榜文、字幕或水印。"
)

INFO = {
    10: ("天尊二度玉帝①（第十集）", "manuscript10.txt", "images10", "image_prompts_v10.json", "character_bible_v10.json"),
    11: ("天尊二度玉帝②（第十一集）", "manuscript11.txt", "images11", "image_prompts_v11.json", "character_bible_v11.json"),
    12: ("天尊二度玉帝③（第十二集）", "manuscript12.txt", "images12", "image_prompts_v12.json", "character_bible_v12.json"),
    13: ("天尊二度玉帝④（第十三集）", "manuscript13.txt", "images13", "image_prompts_v13.json", "character_bible_v13.json"),
}

# 每项：切点短语、视觉锚点、情节摘要、单焦点画面描述、景别、出场角色、参考锚点
SHOTS = {
10: [
    {"cut": "送去西霞国中投胎不题。", "visual_anchor": "天尊招转三魂七魄，送去西霞国中投胎",
     "beat_summary": "承接上回：天尊送三魂七魄往西霞国投胎",
     "description": "祥云之上，青灰道袍白发束髻的妙乐天尊持拂尘合掌，望向云下人间，云气向远方西霞国飘去。",
     "focus": "云端送魂投胎的妙乐天尊", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "当如之何？”", "visual_anchor": "西霞国王李天富年至四十无子，升殿聚众文武议立嗣",
     "beat_summary": "李天富四十无子，升殿与文武议传位之事",
     "description": "西霞国金殿之上，玄青团龙锦袍金冠的中年国王李天富端坐龙椅，开口与两侧文武群臣议论无子传位之忧。",
     "focus": "殿上忧心无嗣的李天富", "shot_size": "中景", "characters": ["tianfu", "officials"], "refs": []},
    {"cut": "天赐一子，未可知也。”", "visual_anchor": "文官彭良、彭理、周士荣，武官郭春、曰日吉奏请斋戒建醮求嗣",
     "beat_summary": "众臣奏请虔心斋戒建醮，求天赐一子",
     "description": "金殿班列中，一位青蓝绯袍执笏的文官出列俯身奏事，玄青袍国王李天富倾耳静听，神色稍动。",
     "focus": "执笏奏请建醮的文臣", "shot_size": "中景", "characters": ["officials", "tianfu"], "refs": []},
    {"cut": "择日建醮。", "visual_anchor": "国王依奏，着殿前指挥孟英搭坛择日建醮",
     "beat_summary": "孟英奉旨搭设求嗣醮坛、择定吉日",
     "description": "王宫广场上，殿前指挥孟英督率人夫搭起一座青布幔帐的祈嗣醮坛，香案整齐，天光清朗。只画搭坛的武将孟英与人夫，严禁出现皇后、国王或任何着霞帔凤冠的女子。",
     "focus": "搭坛设醮的指挥孟英", "shot_size": "中广景", "characters": [], "refs": []},
    {"cut": "亲自登坛行香。", "visual_anchor": "至吉日，莫善玄皇后同国王亲自登坛行香",
     "beat_summary": "吉日国王与莫善玄皇后亲自登坛行香",
     "description": "醮坛香案前，石青绣凤霞帔金凤冠的莫善玄皇后双手拈香虔诚礼拜，玄青袍国王李天富立于一侧同行香礼。",
     "focus": "登坛拈香祈嗣的莫善玄皇后", "shot_size": "中景", "characters": ["mo_queen", "tianfu"], "refs": []},
    {"cut": "掷入皇后肚中。", "visual_anchor": "天尊慧眼一见，将三魂七魄掷入皇后肚中",
     "beat_summary": "天尊云端慧眼观见，送三魂七魄入皇后胎中",
     "description": "云端之上，青灰道袍白发束髻的妙乐天尊垂目抬手，一缕淡金云气自袖中轻轻飘向下方坛前，神情庄严。",
     "focus": "云端慧眼送魂的妙乐天尊", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "国王大喜，大宴群臣。", "visual_anchor": "醮罢一月皇后果然身怀有孕，国王大喜大宴群臣",
     "beat_summary": "皇后有孕，国王大喜设宴庆贺",
     "description": "宫中盛宴上，玄青袍国王李天富举杯含笑，身侧莫善玄皇后安坐抚腹，文武群臣起身贺喜，气氛欢洽。",
     "focus": "举杯庆贺得嗣的李天富", "shot_size": "中景", "characters": ["tianfu", "mo_queen", "officials"], "refs": []},
    {"cut": "未见分娩。", "visual_anchor": "皇后身怀有孕三年零六十日，未见分娩",
     "beat_summary": "怀胎三年零六十日仍未分娩，皇后忧闷",
     "description": "幽静内宫榻前，石青霞帔的莫善玄皇后轻抚隆起的腹部独坐，眉宇间带着久不分娩的忧色，宫灯映照。",
     "focus": "抚腹忧闷的莫善玄皇后", "shot_size": "中近景", "characters": ["mo_queen"], "refs": []},
    {"cut": "欲杀汝矣。”", "visual_anchor": "国王升殿大怒，宣皇后出宫，疑为不正之胎欲杀之",
     "beat_summary": "国王疑胎不正，升殿大怒欲杀皇后",
     "description": "金殿之上，玄青袍国王李天富拍案震怒，厉声诘问立于阶下的莫善玄皇后，群臣屏息肃立。",
     "focus": "震怒诘问的李天富", "shot_size": "中景", "characters": ["tianfu", "mo_queen", "officials"], "refs": []},
    {"cut": "愿自尽见陛下。”", "visual_anchor": "皇后跪奏求回宫三日，若再不生愿自尽",
     "beat_summary": "皇后含泪跪求回宫三日以待分娩",
     "description": "金殿丹墀下，莫善玄皇后双膝跪地含泪仰奏，金凤冠微垂，玄青袍国王李天富怒色稍息，侧身倾听。",
     "focus": "跪地含泪求限三日的皇后", "shot_size": "中近景", "characters": ["mo_queen", "tianfu"], "refs": []},
    {"cut": "丧吾命矣！”", "visual_anchor": "皇后回宫两行珠泪，自叹怀此异胎丧命",
     "beat_summary": "皇后回宫落泪，自叹前生作孽将丧此命",
     "description": "内宫窗下，莫善玄皇后以帕拭泪，两行珠泪涟涟，孤坐灯前，神情凄楚哀惋。",
     "focus": "拭泪自叹的莫善玄皇后", "shot_size": "中近景", "characters": ["mo_queen"], "refs": []},
    {"cut": "曾在母肚中八十三年。”", "visual_anchor": "腹中儿开口劝娘，举太上老君在母肚八十三年之例",
     "beat_summary": "腹中孩儿出声劝慰，引太上老君八十三年旧例",
     "description": "内宫榻前，莫善玄皇后端坐榻边，双手轻抚隆起的腹部，侧耳低听，神情由悲转惊，衣袍完整遮覆腹部。严禁画透明腹部、胎儿影像、发光圆球或任何光效。",
     "focus": "抚腹惊听儿语的皇后", "shot_size": "中近景", "characters": ["mo_queen"], "refs": []},
    {"cut": "不孝自然。”", "visual_anchor": "皇后答儿：若三日后不生，父将戮母，不孝自然",
     "beat_summary": "皇后含悲叮嘱腹中儿务须三日内降生",
     "description": "内宫灯下，莫善玄皇后低首抚腹，泪水未干，对着腹部低声叮嘱，语气凄切而殷切。",
     "focus": "含悲叮嘱腹中儿的皇后", "shot_size": "中近景", "characters": ["mo_queen"], "refs": []},
    {"cut": "只恐惊动老娘。”", "visual_anchor": "儿答：今夜戌时离怀，只恐惊动老娘",
     "beat_summary": "腹中儿许诺今夜戌时降生",
     "description": "内宫暖灯下，莫善玄皇后抚腹稍稍抬头，惊疑之中露出一丝希冀，静静等候腹中回音。",
     "focus": "静候儿音的莫善玄皇后", "shot_size": "中近景", "characters": ["mo_queen"], "refs": []},
    {"cut": "宫娥纷纷然趋侍。", "visual_anchor": "皇后腹痛隐隐有叫产之声，宫娥纷纷趋侍",
     "beat_summary": "皇后临盆腹痛，宫娥纷纷趋侍",
     "description": "内宫产房中，莫善玄皇后倚榻蹙眉临产，几名宫娥手持巾帕热水匆匆趋前侍候，气氛紧张。",
     "focus": "临产腹痛的莫善玄皇后", "shot_size": "中景", "characters": ["mo_queen"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "这一声叫产，宫娥趋侍，悬念留待下回",
     "beat_summary": "临盆之际留悬念收尾",
     "description": "产房烛火摇曳，莫善玄皇后倚榻临盆，宫娥环侍在侧，全员屏息等候孩儿降生，留悬念。",
     "focus": "烛影下待产的皇后", "shot_size": "中景", "characters": ["mo_queen"], "refs": []},
],
11: [
    {"cut": "宫娥纷纷趋侍。", "visual_anchor": "上回腹中儿许今夜戌时离怀，叫产声起宫娥趋侍",
     "beat_summary": "承接上回：皇后腹痛临盆，宫娥趋侍",
     "description": "内宫产房灯影下，莫善玄皇后倚榻临产，宫娥执巾帕围侍左右，静待戌时降生。",
     "focus": "临盆待产的莫善玄皇后", "shot_size": "中景", "characters": ["mo_queen"], "refs": []},
    {"cut": "满室异香。", "visual_anchor": "紫雪元年三月初三日戌时祖师离母腹，毫光闪闪满室异香",
     "beat_summary": "戌时祖师降生，毫光异香满室",
     "description": "产房锦榻上，宫娥双手托起裹在明黄绣龙襁褓中的新生男婴，室内祥光氤氲、香气缭绕，莫善玄皇后虚弱含笑注视。",
     "focus": "襁褓中降生的男婴", "shot_size": "中近景", "characters": ["baby", "mo_queen"], "refs": []},
    {"cut": "心中大喜。", "visual_anchor": "宫娥抱太子出见国王，国王御眼观看容貌端正心中大喜",
     "beat_summary": "国王见新生太子容貌端正，心中大喜",
     "description": "王宫内殿，玄青团龙锦袍金冠的李天富双手接过宫娥抱来的明黄襁褓男婴，端详之下喜形于色。",
     "focus": "抱看新生太子的李天富", "shot_size": "中近景", "characters": ["tianfu", "baby"], "refs": []},
    {"cut": "众臣退朝。", "visual_anchor": "次日平明升殿大排筵宴，众臣庆贺，取名玄晃太子",
     "beat_summary": "升殿庆贺，代太子取名玄晃",
     "description": "金殿筵宴上，李天富抱明黄襁褓太子端坐龙椅，文武群臣俯身庆贺，喜气盈殿。",
     "focus": "抱太子受百官庆贺的李天富", "shot_size": "中景", "characters": ["tianfu", "baby", "officials"], "refs": []},
    {"cut": "尔等之意如何？”", "visual_anchor": "十五年后国王五十八岁，升殿议传位于太子玄晃",
     "beat_summary": "十五年后李天富年迈，升殿议传位玄晃",
     "description": "金殿之上，玄青袍金冠的李天富须发添霜，端坐龙椅向阶下文武说出传位之意，十五岁明黄团龙袍太子玄晃侍立一旁。",
     "focus": "议传位的李天富", "shot_size": "中景", "characters": ["tianfu", "teen", "officials"], "refs": []},
    {"cut": "跪接玉玺。", "visual_anchor": "国王亲捧国玺付太子，太子行二十四拜跪接玉玺",
     "beat_summary": "李天富亲授国玺，十五岁玄晃跪接",
     "description": "金殿丹墀前，李天富双手捧起金印国玺，十五岁明黄团龙袍太子玄晃双膝跪地、双手恭接，群臣肃立观礼。",
     "focus": "授受国玺的一刻", "shot_size": "中近景", "characters": ["tianfu", "teen", "officials"], "refs": []},
    {"cut": "治太平基业一十五年。", "visual_anchor": "李天富退养老宫，玄晃十五岁登基治太平基业一十五年，选三十六宫七十二妃",
     "beat_summary": "玄晃登基，大赦天下，治太平基业十五年",
     "description": "金殿龙椅上，明黄团龙锦袍小金冠的成年初期君王玄晃端坐临朝，册立仪仗肃穆，文武班列朝拜。",
     "focus": "登基临朝的玄晃", "shot_size": "中景", "characters": ["teen", "officials"], "refs": []},
    {"cut": "聪明伶俐。", "visual_anchor": "正宫皇后范氏生下一子名继昌，年十二岁聪明伶俐",
     "beat_summary": "范氏皇后生十二岁太子继昌，聪明伶俐",
     "description": "内宫廊下，藕荷绣凤霞帔金凤冠的范氏皇后含笑牵着十二岁小金冠明黄童袍的太子继昌，孩儿眉目聪慧。",
     "focus": "范氏皇后与十二岁太子继昌", "shot_size": "中景", "characters": ["fan_queen", "jichang"], "refs": []},
    {"cut": "欲要转祖师回头。", "visual_anchor": "妙乐天尊送祖师投胎后三十年，恐其迷却本来面目，驾祥云下西霞城外",
     "beat_summary": "三十年后天尊恐祖师迷性，驾云下西霞国",
     "description": "西霞国城外云头，青灰道袍白发束髻的妙乐天尊持拂尘立于祥云之上，俯望城中宫阙，神色凝重。",
     "focus": "云端俯望西霞城的妙乐天尊", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "若泥壁如来。", "visual_anchor": "天尊变作一道士在路旁坐下不言不语，若泥壁如来",
     "beat_summary": "天尊化道士坐路旁，不言不动若泥壁",
     "description": "王道旁青石上，青灰宽袖道袍白发长须的道士端坐如泥塑，双目微阖、拂尘搁膝，任凭车马在前亦不动声色。",
     "focus": "路旁静坐不动的道士", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "道士动身回礼毕。" , "visual_anchor": "前官喝去不动，国王住驾出辇来与道士施礼，道士动身回礼",
     "beat_summary": "国王奇之，下辇与路旁道士施礼",
     "description": "御道旁，朱红团龙锦袍金冠的成年国王玄晃离了车辇，向青石上端坐的青灰道袍道士拱手施礼，道士起身回礼。",
     "focus": "国王下辇向道士施礼", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "必有其故？”", "visual_anchor": "国王问道士因甚坐于路上不言不语，必有其故",
     "beat_summary": "国王动问静坐路旁之故",
     "description": "御道旁，朱红袍金冠国王玄晃立身发问，青灰道袍白发道士持拂尘平静相答，二人相对而立。",
     "focus": "国王问话、道士应答", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "指陛下阴间来世之路。”", "visual_anchor": "道士言前官指阳间今生路，臣来指阴间来世路",
     "beat_summary": "道士点破所指非阳间今生路，乃阴间来世路",
     "description": "御道旁，青灰道袍白发道士抬手从容言道「臣来指陛下阴间来世之路」，朱红袍国王玄晃神色一凛，凝目细听。",
     "focus": "点破来世之路的道士", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "且听下回分解。", "visual_anchor": "国王听言惊疑，悬念留待下回",
     "beat_summary": "国王惊疑不定，留悬念收尾",
     "description": "御道暮色渐起，朱红袍金冠国王玄晃驻足凝视青灰道袍道士，面露惊疑，道士神情莫测，留悬念。",
     "focus": "惊疑驻足的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
],
12: [
    {"cut": "不由得动问。", "visual_anchor": "上回道士自称能指阴间来世之路，国王动问",
     "beat_summary": "承接上回：国王追问来世之说",
     "description": "御道旁，朱红团龙锦袍金冠的国王玄晃向青灰道袍白发道士拱手追问，道士持拂尘静立相待。",
     "focus": "追问来世之说的玄晃", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "莫非仙乎？”", "visual_anchor": "国王问能指来生之路莫非仙乎，道士答山人也",
     "beat_summary": "国王问道士莫非是仙，道士自称山人",
     "description": "路旁古松下，青灰道袍白发道士含笑答「山人也」，神态淡然，朱红袍国王玄晃肃然相望。",
     "focus": "自称山人的青灰道袍道士", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "虽百世可知也。”", "visual_anchor": "道士曰知今生即知来世，知乐极即知生悲，虽百世可知",
     "beat_summary": "道士阐释知今生即知来世之理",
     "description": "路旁古松下，青灰道袍白发道士徐徐抬手讲论「知今生即知来世」，朱红袍国王玄晃凝神倾听。",
     "focus": "论说今生来世的道士", "shot_size": "中景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "久后终是一枯骸。”", "visual_anchor": "道士引梁武帝诗：名利虚花水上鸥……久后终是一枯骸",
     "beat_summary": "道士诵梁武帝诗点破名利虚幻",
     "description": "御道旁，青灰道袍白发道士负手缓声吟诵诗句，神色苍凉，朱红袍国王玄晃默然伫听，四周云影淡远。",
     "focus": "吟诵梁武帝诗的道士", "shot_size": "中景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "指示孤之来因。”", "visual_anchor": "国王请道士回朝中指示来因",
     "beat_summary": "国王请道士入朝指示自己来因",
     "description": "御道旁，朱红团龙袍金冠国王玄晃向道士拱手相邀回朝，态度恳切，道士垂目未即应答。",
     "focus": "拱手相邀的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "决不敢入地狱之门。”", "visual_anchor": "道士假作战惊大哭，言十岁出家四十五不敢错念头，决不敢入地狱之门",
     "beat_summary": "道士佯作惊惧大哭，拒入朝中",
     "description": "御道旁，青灰道袍白发道士忽地退后半步、掩面作惊惧大哭之状，拂尘坠于腕间，朱红袍国王玄晃愕然相视。",
     "focus": "佯作惊哭拒入朝的道士", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "呼驾前指挥韩通斩道士。" , "visual_anchor": "国王闻言大怒，呼驾前指挥韩通斩道士",
     "beat_summary": "国王被触怒，命韩通斩道士",
     "description": "御道前，朱红袍金冠国王玄晃勃然变色抬手下令，银甲朱袍持金瓜钺斧的指挥韩通应声上前，道士立于阶前神色不改。",
     "focus": "震怒下令的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "hantong", "daoshi"], "refs": []},
    {"cut": "原是甚人降生？”", "visual_anchor": "道士容貌不改，反问国王原是甚人降生",
     "beat_summary": "道士临刀不改容，反问国王本来身世",
     "description": "御道刀斧之前，青灰道袍白发道士神色从容，抬目反问朱红袍国王玄晃「我主原是甚人降生」，国王一怔。",
     "focus": "临刀从容反问的道士", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "照之便见。”", "visual_anchor": "道士言可命取水一盆照之便见，国王命韩通取水",
     "beat_summary": "道士请取水一盆照见前因",
     "description": "御道旁，青灰道袍道士从容示意备水一盆，银甲指挥韩通捧来铜盆清水，朱红袍金冠国王玄晃侧目注视。全图只有一位朱红袍金冠国王、一位青灰道袍道士、一位银甲韩通，严禁出现第二位戴金冠的君王或第二位国王。",
     "focus": "吩咐备水照验的道士", "shot_size": "中景", "characters": ["daoshi", "hantong", "xuanhuang"], "refs": []},
    {"cut": "一仙与玉帝对镜讲话。" , "visual_anchor": "国王一照，见一仙与玉帝对镜讲话",
     "beat_summary": "水盆初照，现仙与玉帝对镜讲话",
     "description": "铜盆清水置案上，朱红袍金冠国王玄晃俯身照水，水面淡淡映出一位仙人与玉帝相对而语的朦胧影象，道士侍立一侧。",
     "focus": "俯身照水盆的国王玄晃", "shot_size": "中近景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "在田耕锄。" , "visual_anchor": "国王再照，见小盆中有一头牛在田耕锄",
     "beat_summary": "水盆再照，现一头耕牛在田锄地",
     "description": "铜盆清水置案上，朱红袍国王玄晃再次俯身凝视，水面淡淡映出一头牛在田间耕锄的影象，青灰道袍道士静观其侧。",
     "focus": "再照水盆的国王玄晃", "shot_size": "中近景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "此现三世之形容。”", "visual_anchor": "道士点破玉帝乃陛下一魂化身，今生不修来世即为牛，现三世形容",
     "beat_summary": "道士点破三世：玉帝化身、今生当修、来世为牛",
     "description": "水盆案旁，青灰道袍白发道士正色抬手点化，朱红袍国王玄晃僵立凝听，神色震动，面前铜盆清水微澜。",
     "focus": "点破三世因果的道士", "shot_size": "中近景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "向前斩道士。" , "visual_anchor": "国王疑道士行妖法，传旨令韩通向前斩道士",
     "beat_summary": "国王疑是妖法，再命韩通斩道士",
     "description": "御道前，朱红袍金冠国王玄晃面露疑怒再次抬手，银甲持钺斧的指挥韩通跨步逼近青灰道袍道士。",
     "focus": "疑妖再下令的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "hantong", "daoshi"], "refs": []},
    {"cut": "驾云腾起半空中。" , "visual_anchor": "道士吹一口气将韩通吹倒在地，驾云腾起半空",
     "beat_summary": "道士吹倒韩通，驾云腾空",
     "description": "御道半空，青灰道袍白发道士足踏祥云腾起，拂尘轻扬，下方银甲指挥韩通跌倒在地，朱红袍国王玄晃惊抬头仰望。",
     "focus": "腾空而起的青灰道袍道士", "shot_size": "中广景", "characters": ["daoshi", "hantong", "xuanhuang"], "refs": []},
    {"cut": "欲求赦前罪过。" , "visual_anchor": "国王见道士腾空悔之不及，望空下拜求赦前罪",
     "beat_summary": "国王悔悟，望空下拜求赦",
     "description": "御道之上，朱红团龙锦袍金冠的国王玄晃双膝跪地、望空下拜，神色悔恨诚恳，仰望云端道士。",
     "focus": "望空下拜悔过的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "万劫不复回。”" , "visual_anchor": "道士半空微笑吟偈：富贵谁不欲……万劫不复回",
     "beat_summary": "道士半空吟偈，点破乐极为悲、为牛难回",
     "description": "祥云之上，青灰道袍白发道士临风微笑缓声吟偈，拂尘轻垂，神情慈悲而肃然；下方俯首跪听者必须是身穿朱红团龙纹锦袍、戴金色帝王冠的成年国王玄晃。全图只有一位道士与一位朱红袍国王，严禁把下方国王画成青绿袍服或群臣。",
     "focus": "云端微笑吟偈的道士", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "何处修行？”" , "visual_anchor": "国王大惊伏地，愿归依仙长，问何处修行",
     "beat_summary": "国王伏地愿归依，叩问修行处",
     "description": "御道尘土间，朱红袍金冠国王玄晃五体投地伏地叩问，姿态恭谨，诚心归依。",
     "focus": "伏地求问修行处的国王玄晃", "shot_size": "中近景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "早入灵鹫山。”" , "visual_anchor": "道士空中答：真心归佛道，早入灵鹫山",
     "beat_summary": "道士指明灵鹫山修行",
     "description": "半空祥云上，青灰道袍白发道士垂手作答，遥指远处灵鹫山方向，山影隐约于云气之间。",
     "focus": "云端指示灵鹫山的道士", "shot_size": "中景", "characters": ["daoshi"], "refs": []},
    {"cut": "且听下回分解。" , "visual_anchor": "国王唯唯依命，于青华亭坐下，将向群臣宣大事",
     "beat_summary": "国王青华亭落座，将宣出家大事，留悬念",
     "description": "青华亭中，朱红袍金冠国王玄晃独自端坐石凳，神色已定，亭外群臣肃候，留悬念。",
     "focus": "青华亭中端坐的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang"], "refs": []},
],
13: [
    {"cut": "宣告大事。" , "visual_anchor": "上回道士指明灵鹫山，国王于青华亭坐下将宣大事",
     "beat_summary": "承接上回：青华亭国王将宣告出家",
     "description": "青华亭内，朱红团龙锦袍金冠的国王玄晃端坐，亭外文武群臣列侍，气氛凝重。",
     "focus": "青华亭落座的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "officials"], "refs": []},
    {"cut": "各以忠心扶国。" , "visual_anchor": "国王宣告弃国出家去灵鹫山，命回朝立太子继昌即位",
     "beat_summary": "国王宣告弃国出家，命立继昌即位",
     "description": "青华亭前，朱红袍金冠国王玄晃抬手平声宣告，群臣俯首静听，神色愕然。",
     "focus": "宣告弃国出家的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "officials"], "refs": []},
    {"cut": "免有他日之悔。”" , "visual_anchor": "众臣俯伏谏阻，言凡胎岂能为仙、此必妖术，乞参详",
     "beat_summary": "众臣俯伏力谏，疑为妖术",
     "description": "青华亭阶下，青蓝绯袍执笏的文臣俯伏在地苦苦劝谏，朱红袍国王玄晃端坐不为所动。",
     "focus": "俯伏力谏的文臣", "shot_size": "中景", "characters": ["officials", "xuanhuang"], "refs": []},
    {"cut": "不必多言。" , "visual_anchor": "王曰去心难留，非卿等可谏，死不入国",
     "beat_summary": "国王去意已决，死不入国",
     "description": "青华亭中，朱红袍金冠国王玄晃神色决然，抬手止住众臣再谏，语气斩钉截铁。",
     "focus": "去意决然的国王玄晃", "shot_size": "中近景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "方才放心。" , "visual_anchor": "众臣又奏请带数百人保驾",
     "beat_summary": "众臣恳请数百人随行保驾",
     "description": "青华亭阶下，几名武将银甲披袍出列躬身奏请派数百人保驾，神态恳切忧惧。",
     "focus": "奏请派兵保驾的武将", "shot_size": "中景", "characters": ["officials"], "refs": []},
    {"cut": "方才回朝。" , "visual_anchor": "国王笑拒保驾，众臣眼送国王至望不见处方回朝",
     "beat_summary": "国王笑拒保驾，孤身远去，众臣目送回朝",
     "description": "山道入口，朱红袍金冠国王玄晃独自沿石径渐行渐远，身后青华亭下文武群臣伫立目送，直至望不见处。",
     "focus": "孤身入山的国王玄晃背影", "shot_size": "中广景", "characters": ["xuanhuang", "officials"], "refs": []},
    {"cut": "听吾说法。" , "visual_anchor": "国王孤身入灵鹫山，天尊先在石岩壁下坐定，国王拜求指引迷路",
     "beat_summary": "灵鹫山石岩下，天尊令国王起立听法",
     "description": "灵鹫山石岩壁下，青灰道袍白发束髻的妙乐天尊端坐蒲团，朱红袍金冠的国王玄晃跪拜于前，拜求指引迷路。",
     "focus": "石岩下端坐说法的妙乐天尊", "shot_size": "中景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "又说一遍。" , "visual_anchor": "天尊说本来面目、阴阳地狱轮回，再说苦行坐忘修炼",
     "beat_summary": "天尊讲说本来面目、轮回与苦行坐忘",
     "description": "灵鹫山石岩下，青灰道袍白发道士抬手讲说轮回与苦行坐忘之理，朱红袍国王玄晃俯首静听，山色清寂。",
     "focus": "讲说轮回修炼的妙乐天尊", "shot_size": "中景", "characters": ["daoshi", "xuanhuang"], "refs": []},
    {"cut": "讲经说法。" , "visual_anchor": "国王对天受戒，天尊代受五戒、讲经说法",
     "beat_summary": "国王对天跪受五戒，天尊代受戒律",
     "description": "灵鹫山石岩前，朱红袍金冠国王玄晃对天跪下受戒，青灰道袍白发天尊立于其侧代为授戒，神态庄严。",
     "focus": "对天跪受五戒的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang", "daoshi"], "refs": []},
    {"cut": "渴饮流泉。" , "visual_anchor": "天尊驾云上天，撇下国王一人在山修炼，饥食青松渴饮流泉",
     "beat_summary": "天尊驾云离去，国王独山苦修饥食青松渴饮流泉",
     "description": "灵鹫山青松石畔，朱红袍金冠的国王玄晃单人盘坐于石上苦修，身侧一泓清泉与松枝，云上天尊已远去。",
     "focus": "山中独坐苦修的国王玄晃", "shot_size": "中广景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "说了一遍。" , "visual_anchor": "众臣回见皇后太子，从头诉说道士驾空、国王入灵鹫山一事",
     "beat_summary": "众臣回朝禀报，皇后太子大哭",
     "description": "王宫灵堂般的暖灯内，藕荷霞帔的范氏皇后与十二岁明黄童袍太子继昌相拥痛哭，阶下文武群臣垂首禀报。",
     "focus": "闻报痛哭的皇后与太子继昌", "shot_size": "中景", "characters": ["fan_queen", "jichang", "officials"], "refs": []},
    {"cut": "设宴群臣。" , "visual_anchor": "先立太子继昌即位，国号嗣祥元年，大赦天下设宴群臣",
     "beat_summary": "依众臣议先立继昌即位，改元嗣祥",
     "description": "金殿之上，十二岁太子继昌头戴小金冠、身穿明黄团龙童袍登临龙椅，范氏皇后立于侧，文武群臣朝拜。继昌必须是约十二岁孩童面容与身量，严禁画成成年男子或青年；画面中只有一位孩童继昌与一位范氏皇后，不得出现其他君王。",
     "focus": "登基即位的十二岁继昌", "shot_size": "中景", "characters": ["jichang", "fan_queen", "officials"], "refs": []},
    {"cut": "候接父回。" , "visual_anchor": "四十九日后太子传旨排三乘车驾：自坐、太后坐、空行候接父回",
     "beat_summary": "四十九日满，备三乘车驾去灵鹫山寻父",
     "description": "宫门前，三乘华丽车驾依次排开，其中一乘空着等候接父回宫，明黄童袍太子继昌登车，官员捧香随行。",
     "focus": "备好三乘车驾的寻父队伍", "shot_size": "中广景", "characters": ["jichang"], "refs": []},
    {"cut": "直至灵鹫山。" , "visual_anchor": "大小官员各带好香一路焚点，李通吴进带三千御林军保驾至灵鹫山",
     "beat_summary": "焚香列队，李通吴进率御林军护驾入山",
     "description": "山道之上，银甲执戟的指挥李通、吴进率御林军整齐开道，官员沿途焚香，笙箫鼓乐缓缓向灵鹫山行来。",
     "focus": "护驾入山的御林军队列", "shot_size": "中广景", "characters": ["guards"], "refs": []},
    {"cut": "满山寻之不见。" , "visual_anchor": "直抵灵鹫山下，满山寻之不见",
     "beat_summary": "抵灵鹫山下，满山遍寻不见父王",
     "description": "灵鹫山青松幽谷间，明黄童袍太子继昌与范氏皇后由御林军簇拥着沿山径四处寻望，山色空寂无人。",
     "focus": "山中寻父的太子继昌与皇后", "shot_size": "中广景", "characters": ["jichang", "fan_queen", "guards"], "refs": []},
    {"cut": "骨瘦如柴。" , "visual_anchor": "四面青松鹤舞猿吟，大石壁深八丈余，国王坐在团上不似人形骨瘦如柴",
     "beat_summary": "石壁深处寻见国王枯坐，骨瘦如柴不似人形",
     "description": "灵鹫山四面青松、鹤舞猿吟的大石壁深处，朱红团龙锦袍金冠的国王玄晃枯坐蒲团之上，面容清癯骨瘦如柴、静默不语，形态近乎入定。",
     "focus": "石壁深处枯坐清癯的国王玄晃", "shot_size": "中景", "characters": ["xuanhuang"], "refs": []},
    {"cut": "半言不答。" , "visual_anchor": "皇后太子看见相抱大哭，跪告父回，国王默默而坐半言不答",
     "beat_summary": "皇后太子跪请父回，国王默然不答",
     "description": "大石壁内，朱红团龙锦袍金冠的国王玄晃端坐蒲团、双目微阖默然不答；范氏皇后与十二岁太子继昌跪在他面前相抱哭泣、叩请回宫。全图只有这三人，国王必须端坐不得跪下，严禁画成三人并排跪地。",
     "focus": "跪告父回的皇后与太子", "shot_size": "中景", "characters": ["fan_queen", "jichang", "xuanhuang"], "refs": []},
    {"cut": "不知吹去何方。" , "visual_anchor": "一刹时间风云大作狂风，将国王不知吹去何方",
     "beat_summary": "风云骤起狂风卷走国王，不知去向",
     "description": "灵鹫山石壁前狂风大作、云雾翻卷，石壁内的蒲团已空无一人，黑云与白雾在山壑间激荡，皇后太子惊惶退避。",
     "focus": "狂风卷雾后的空石壁", "shot_size": "中广景", "characters": ["fan_queen", "jichang"], "refs": []},
    {"cut": "不见父王。" , "visual_anchor": "云收雾散，皇后太子不见父王，太子大哭",
     "beat_summary": "云散不见父王，太子放声大哭",
     "description": "云收雾散的灵鹫山石壁前，十二岁明黄童袍太子继昌跪地仰天大哭，范氏皇后掩面悲立，石壁内空空如也。",
     "focus": "跪地痛哭寻父不见的太子继昌", "shot_size": "中景", "characters": ["jichang", "fan_queen"], "refs": []},
    {"cut": "且听下回分解。" , "visual_anchor": "众臣劝回朝出榜张挂寻访，太子同母回朝，不知后来如何",
     "beat_summary": "众臣劝回朝出榜寻访，母子回朝留悬念",
     "description": "灵鹫山山道回望处，太子继昌与范氏皇后在御林军护送下缓缓回朝，回首云深不知处的石壁山峰，留悬念。",
     "focus": "回望灵鹫山寻父队背影", "shot_size": "中广景", "characters": ["jichang", "fan_queen", "guards"], "refs": []},
],
}


def build_prompt(s: dict, locks_text: str) -> str:
    return (
        "架空上古仙侠世界，西霞国与灵鹫山。\n"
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", type=int, required=True, choices=[10, 11, 12, 13])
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
            "note": "承接第9集：天尊送三魂七魄投胎西霞国为玄晃；李天富为中年玄青袍国王，玄晃为朱红袍成年国王（与第8/9集玄明同一魂魄形象）。单主体一焦点，不分层。",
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
