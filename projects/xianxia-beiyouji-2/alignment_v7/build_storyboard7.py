#!/usr/bin/env python3
"""Build layered storyboard for 北游记·天尊点化玉帝 (manuscript7).

Slices manuscript7.txt at exact phrase boundaries (38 shots, ~10s/shot),
each with explicit foreground / midground / background narrative layers.
No audio timing is fabricated here: align_timing_v7.py anchors every shot
boundary to a measured Coli token onset afterwards.
"""
import json
import re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
MANUSCRIPT = ROOT / "manuscript7.txt"
OUT_DIR = ROOT / "alignment_v7"
if not OUT_DIR.exists():
    OUT_DIR.mkdir()

STYLE = (
    "工笔重彩国风，墨线勾勒加矿物重彩填色，石青石绿朱砂赭石藤黄主色，"
    "云纹程式化，庄重神秘，9:16竖构图。叙事分层构图：前景、中景、远景"
    "各有明确视觉角色，以一图承载完整场景层次，不堆单一特写。"
    "无字幕无水印无边框；排除日系大眼、Q版、赛璐璐平涂、游戏厚涂立绘、"
    "照片写实、镜头光斑与发光魔法特效。"
)

LOCKS = {
    "daoshi": "妙乐天尊所化的道士，清癯中年道貌，鹤骨仙风，白发束髻戴白玉簪，长须垂胸，身穿青灰宽袖道袍配石青滚边与白色内衫，眉目慈悲而威严。始终同一套青灰道袍白发束髻形象，不变色不换装。",
    "xuanming_teen": "十三岁少年定大王玄明，眉清目秀，头顶束发戴金色少年王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，身形修长英气沉静。始终同一套红袍金冠少年王形象，不变色不换装。",
    "xuanming_adult": "二十三岁成年定大王玄明（玉帝化身），面庞英挺沉静、目光清贵，头戴金色帝王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，身形挺拔。始终同一套红袍金冠成年王形象，与十三岁少年王为同一人、只是年长十岁。",
    "zhaoshineng": "南军保驾将军、总兵赵士能，中年中原将领，浓眉长须，头戴金边银盔，身穿银甲配朱红战袍，威严持重。",
    "taizi": "哥阁国太子思音，七岁男童，圆润童脸，束发戴小金冠，身穿明黄色团龙纹童袍配朱红滚边，神情依恋柔弱。",
    "queen": "哥阁国皇后，中年雍容端丽，头戴金凤冠，身穿石青色绣凤霞帔配朱红滚边，神情温婉哀依。",
    "officials": "哥阁国文武群臣，中原朝服，文臣青蓝绯袍执笏，武将银甲披袍，肃立班列。",
    "fanbing": "西蕃兵将，高鼻深目、黑色卷曲络腮胡，头缠赭红或墨绿头巾、戴异域铁盔，身穿赭石色鳞甲与异域战袍。",
}

ANCHORS = {
    "xuanming": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_jZGXWzF9uke6z7m3cJN0TdgILSdh15FH/output.png",
    "king": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_i8L4NC0pvGHv3b7OZtAsUDou5IEkEch8/output.png",
    "envoy": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_mBLbOQPHxJEzEClzwcymQihEVfAF4Aov/output.png",
}

# 每项：切点短语（该镜口播最后一个字所在短语）、视觉锚点、情节摘要、画面描述、三层、景别机位、角色、参考锚点
SHOTS = [
    {
        "cut": "可谁来揭榜呢？",
        "visual_anchor": "只得贴出皇榜，招一员上将退敌",
        "beat_summary": "承接上集：剑关被围，定大王贴出皇榜",
        "description": "哥阁国五凤楼前，黄绫皇榜高悬榜亭，榜下军士与百姓仰望议论；远处剑关方向烽烟隐约，云天之上霞光微动。",
        "layers": ("前景：榜下仰望议论的军士百姓与榜亭石栏", "中景：高悬的黄绫皇榜与执榜守卫", "背景：五凤楼朱檐、远山与剑关方向一缕烽烟"),
        "shot_size": "中广景", "viewpoint": "略仰视纵深", "characters": ["officials"], "refs": [],
    },
    {
        "cut": "到后来就难还原了。",
        "visual_anchor": "妙乐天尊在空中，见玉帝化身降生在哥阁国为王",
        "beat_summary": "云端妙乐天尊观玉帝化身，忧其破金身难还原",
        "description": "九霄云端，妙乐天尊凭云俯瞰下界哥阁国金城，神情凝重若有所思；云海之下隐约现出金殿龙椅的王者光晕。",
        "layers": ("前景：翻卷的程式化云纹与拂尘轻搭云头", "中景：白发青灰道袍的妙乐天尊凭云俯瞰", "背景：云海裂隙下哥阁国金城与金殿淡淡金光"),
        "shot_size": "中景", "viewpoint": "云端俯瞰", "characters": ["daoshi"], "refs": [],
    },
    {
        "cut": "伸手就把那张皇榜揭了下来。",
        "visual_anchor": "变作一个道士，按下云头，来到五凤楼前揭榜",
        "beat_summary": "妙乐天尊摇身变道士，下凡五凤楼揭榜",
        "description": "五凤楼前，青灰道袍道士抬手揭下黄绫皇榜，榜亭守卫惊愕后退；云端尚留一缕渐散的白云。",
        "layers": ("前景：道士伸手上前揭榜的宽袖与榜角", "中景：道士清癯从容的侧身与守卫惊愕让开", "背景：五凤楼重檐、围观人群与高空散云"),
        "shot_size": "中景", "viewpoint": "略仰视三分之二侧面", "characters": ["daoshi", "officials"], "refs": [],
    },
    {
        "cut": "定大王传旨：宣进来。",
        "visual_anchor": "有一道士前来楼前揭榜。定大王传旨：宣进来",
        "beat_summary": "次日升殿，传表官奏道士揭榜，定王宣进",
        "description": "哥阁国金殿，传表官跪在丹墀下高举揭榜文书急奏，龙椅上十三岁少年定大王按案传旨，两班文武侧目。",
        "layers": ("前景：传表官跪奏、双手呈上揭榜文书", "中景：两班文武分列惊望", "背景：丹墀龙椅上红袍金冠的十三岁定大王扬手宣进"),
        "shot_size": "大广景对称", "viewpoint": "由殿门望向龙座", "characters": ["xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "退得这五万蕃兵？”",
        "visual_anchor": "卿揭了孤的榜文，有什么本领退得这五万蕃兵",
        "beat_summary": "道士山呼毕，定大王问其退兵本领",
        "description": "金殿之上，道士立于殿心不卑不亢，十三岁定大王坐于龙椅垂问，殿外隐约见关防急报的旗影。",
        "layers": ("前景：道士拂尘垂手、青灰道袍下摆", "中景：殿心道士山呼毕肃立回禀的姿态", "背景：龙椅上少年定大王探身发问、群臣屏息"),
        "shot_size": "中景纵深", "viewpoint": "从道士身侧望向龙座", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "臣能一战破蕃兵，如风偃草。”",
        "visual_anchor": "能令飞沙走石，呼风唤雨，一战破蕃兵如风偃草",
        "beat_summary": "道士自陈异人传授，能呼风唤雨一战破蕃兵",
        "description": "金殿内道士从容奏对，指尖轻扬处殿外云气翻涌作势；少年定大王凝神倾听，两班文武惊疑交语。",
        "layers": ("前景：道士抬手作势、案前笏板与茶盏", "中景：道士神色淡定奏对「如风偃草」", "背景：定大王凝神、两班文武惊疑交语"),
        "shot_size": "中景", "viewpoint": "三分之二侧面", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "道士说：“不用一人。”",
        "visual_anchor": "卿这一去要多少兵马？道士答不用一人",
        "beat_summary": "定王大悦问带多少兵，道士答不用一人",
        "description": "金殿问答：少年定大王转喜发问带兵之数，道士合十微笑答「不用一人」，定大王手中玉圭微顿，满朝文武哗然侧目。",
        "layers": ("前景：道士宽袖合拢、拂尘轻搭臂弯", "中景：道士从容含笑的正面神态", "背景：龙椅上定大王微怔、群臣交头接耳"),
        "shot_size": "中近景分层", "viewpoint": "正面略仰", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "国王听罢大喜。",
        "visual_anchor": "孤只怕卿寡不敌众。陛下不必忧虑，小臣自有分晓",
        "beat_summary": "定王忧寡不敌众，道士称自有分晓，王大喜",
        "description": "金殿上定大王倾身表露忧虑，道士拱手笃定回奏，殿外旌旗与关报形成「五万蕃兵」的压迫远景。",
        "layers": ("前景：定大王按案倾身的朱红龙袍袖口", "中景：道士拱手笃定答「自有分晓」", "背景：殿门外隐约的烽烟、羽书快马与群臣紧绷神情"),
        "shot_size": "中广景", "viewpoint": "由王座侧望殿门纵深", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "只在关上候着。",
        "visual_anchor": "来到剑关，与保驾将军赵士能相见已毕",
        "beat_summary": "道士谢恩出朝，至剑关与赵士能相见",
        "description": "剑关关城之上，道士与银甲朱袍的总兵赵士能拱手相见，城下南军列阵、关外蕃兵营垒隐约可见。",
        "layers": ("前景：城砖垛口与赵士能抱拳的银甲手", "中景：道士与赵士能于关楼相揖交谈", "背景：关内南军旌旗、关外远处蕃兵营盘与尘烟"),
        "shot_size": "中广景", "viewpoint": "关楼内侧平视", "characters": ["daoshi", "zhaoshineng", "officials"], "refs": ["king"],
    },
    {
        "cut": "小军飞马来报：蕃兵围关辱骂！",
        "visual_anchor": "次日平明，蕃兵又在关下索战",
        "beat_summary": "平明蕃兵关下索战，小军飞马急报",
        "description": "剑关城下尘烟四起，异域蕃兵列阵叫阵；一骑南军小军飞马奔上关道，高举马鞭急报。",
        "layers": ("前景：飞马急报的小军与扬起的尘土", "中景：关下高鼻深目的蕃兵举戈索战", "背景：剑关高耸城楼与关内待命的南军旗阵"),
        "shot_size": "全景分层", "viewpoint": "由关道俯望关下", "characters": ["fanbing", "officials"], "refs": ["envoy"],
    },
    {
        "cut": "吩咐一声：大开关门！",
        "visual_anchor": "披发仗剑，手持一把七星剑，捧一碗清水，念动真言咒语",
        "beat_summary": "道士登关楼披发仗剑，持七星剑捧清水念咒开关",
        "description": "剑关关楼之上，道士披发仗剑，右手七星剑、左手捧一碗清水，口中念动真言，吩咐大开关门；赵士能与众将惊立一侧。",
        "layers": ("前景：清水一碗与七星剑剑锋、翻卷道袍", "中景：披发仗剑的道士立于垛口念咒下令", "背景：缓缓开启的沉重关门与关下蓄势的蕃兵"),
        "shot_size": "中景", "viewpoint": "略仰视关楼", "characters": ["daoshi", "zhaoshineng", "fanbing"], "refs": ["envoy"],
    },
    {
        "cut": "道士在关楼上高声喝号。",
        "visual_anchor": "一霎时天昏地暗，飞沙走石，自空而来，一直打向北方",
        "beat_summary": "天昏地暗飞沙走石打向北方，道士关楼喝号",
        "description": "关门大开，漫天黄沙巨石自空卷起直扑北方蕃营，天地骤暗；道士立于关楼高举七星剑喝号，风动云涌。",
        "layers": ("前景：掠过垛口的飞石与狂卷沙浪", "中景：关楼上道士仗剑喝号、袍发飞扬", "背景：天昏地暗中直压向北面蕃营的沙石洪流"),
        "shot_size": "大广景", "viewpoint": "关楼侧上方俯瞰", "characters": ["daoshi", "fanbing"], "refs": ["envoy"],
    },
    {
        "cut": "一个个休想走脱。",
        "visual_anchor": "南兵看见，一涌杀出助战。蕃兵走避不及",
        "beat_summary": "南兵涌出助战，五万蕃兵溃败无所逃",
        "description": "沙石之中南兵呐喊涌出关门助战，异域蕃兵阵势大乱、丢盔弃戈溃散退避（含蓄处理，不渲染血腥）；远山昏黄。",
        "layers": ("前景：倒地的异域铁盔、断折戈矛与翻卷沙尘", "中景：南兵举刀涌出关门、蕃兵慌乱溃散", "背景：遮天沙石压向溃军、昏暗天光"),
        "shot_size": "全景分层", "viewpoint": "关门内望向战场", "characters": ["fanbing", "officials"], "refs": ["envoy"],
    },
    {
        "cut": "惟见尸骸满阵中。",
        "visual_anchor": "后仰止余先生观到此处，有诗叹曰",
        "beat_summary": "后仰止余先生作诗叹飞沙退五万蕃兵",
        "description": "云散风定后的古战场全景：沙石渐息，满阵倒伏的戈矛甲胄与静默军旗，远处孤云低垂，气氛苍凉（克制含蓄，不渲染血腥）。",
        "layers": ("前景：风停后散落沙地的异域头盔与断旗", "中景：空寂战场上层层倒伏的兵刃与甲片", "背景：云散天开、远山灰青与一缕残烟"),
        "shot_size": "大远景", "viewpoint": "高处俯瞰战场", "characters": ["fanbing"], "refs": ["envoy"],
    },
    {
        "cut": "定大王大喜，宣进殿来，山呼已毕。",
        "visual_anchor": "打死蕃兵五万，不留一命，领众将回转朝中",
        "beat_summary": "天尊收法领众回朝，传表官奏捷定王宣进",
        "description": "哥阁国金殿，传表官跪呈捷报，道士领赵士能等众将进殿，十三岁定大王大喜起身宣召，群臣肃立称贺。",
        "layers": ("前景：传表官高举得胜表章跪于丹墀", "中景：道士与赵士能等将入殿山呼", "背景：龙椅上定大王喜色起身、两班文武拱手"),
        "shot_size": "大广景对称", "viewpoint": "由殿门望向龙座", "characters": ["daoshi", "xuanming_teen", "zhaoshineng", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "道士奏道：“臣不愿为官。”",
        "visual_anchor": "寡人封卿为一品当朝，拜为国师。臣不愿为官",
        "beat_summary": "定王封一品国师，道士辞不受官",
        "description": "金殿上定大王下旨封赏，道士微微躬身拱手辞谢，案上国师印绶与诰命展开未受，群臣注视。",
        "layers": ("前景：御案上摊开的诰命与一品印绶", "中景：道士合掌躬身辞谢「不愿为官」", "背景：龙椅上定大王诧异、群臣私语"),
        "shot_size": "中景", "viewpoint": "三分之二侧面", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "道士说：“臣也不要此。”",
        "visual_anchor": "莫非要金宝美女？臣也不要此",
        "beat_summary": "定王试探金宝美女，道士一概辞却",
        "description": "殿内内侍捧金盘珠玉与锦帛侍立一侧，定大王含笑相询，道士轻轻摇头辞却，定大王探身追问「然则卿要何事」。",
        "layers": ("前景：内侍捧盘中的金珠玉璧与彩帛", "中景：道士淡然摇头辞却、拂尘微摆", "背景：定大王于龙椅上试探发问并追问所求、宫娥执扇"),
        "shot_size": "中景", "viewpoint": "由金盘侧望龙座", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "再来请受封赏。”",
        "visual_anchor": "往终南山见师父，过十余载再来请受封",
        "beat_summary": "道士只求往终南山见师父，十余载后再受封",
        "description": "道士拱手陈明心愿，身后云气隐约现出终南山青翠峰影与山间道观；定大王默然颔首。",
        "layers": ("前景：道士拱手作别、拂尘垂落", "中景：道士从容陈述终南山之愿", "背景：殿门外云雾间终南山远影与定大王沉吟"),
        "shot_size": "中景", "viewpoint": "由殿内望向殿门远山", "characters": ["daoshi", "xuanming_teen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "已有十年，还生下一子。",
        "visual_anchor": "不觉时光似箭，日月如梭，享太平天下已有十年，还生下一子",
        "beat_summary": "十年光阴，道士辞去，定大王享太平并生一子",
        "description": "十年后的哥阁国皇宫：长大的定大王玄明与皇后抱看幼子思音，宫娥退立，殿外一派太平盛世；角落一缕白云暗示天尊离去。",
        "layers": ("前景：皇后怀抱明黄童袍的幼太子思音", "中景：成年红袍金冠定大王玄明含笑注视妻儿", "背景：富丽宫阙、宫娥执扇与殿外晴空流云"),
        "shot_size": "中景", "viewpoint": "宫室内平视", "characters": ["xuanming_adult", "queen", "taizi"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "本欲度金阙还原；",
        "visual_anchor": "妙乐天尊在天宫打坐，见哥阁国王渐渐灭了本来面目",
        "beat_summary": "天宫打坐，天尊见国王渐失本来面目，忆十年前退兵",
        "description": "天宫云台，妙乐天尊端坐打坐，眉间微蹙；面前云气幻化出下界金殿中沉迷富贵的成年国王，以及十年前剑关飞沙退兵的旧影。",
        "layers": ("前景：云台蒲团、香炉轻烟与天尊垂膝道袍", "中景：闭目打坐的妙乐天尊", "背景：云屏上金银宫阙中的国王幻影与剑关沙石旧影"),
        "shot_size": "中景纵深", "viewpoint": "正面略仰", "characters": ["daoshi", "xuanming_adult"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "恐怕害了金身不便。",
        "visual_anchor": "因其无子，今有子矣，若不速度，恐害金身不便",
        "beat_summary": "天尊思量今已有子，宜速度以免害金身",
        "description": "云台前幻影转为成年国王携幼子思音的图景，妙乐天尊睁目起身，神色转决，云阶下凡路已开。",
        "layers": ("前景：云台上翻卷的祥云与天尊起身拂袖", "中景：妙乐天尊目光坚定、决意下凡", "背景：云屏中国王与幼太子并肩的凡间幻影"),
        "shot_size": "中景", "viewpoint": "三分之二侧面", "characters": ["daoshi", "xuanming_adult", "taizi"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "国王问道：“卿今日来意，欲为官否？”",
        "visual_anchor": "立即下凡，入宫来见国王。国王问道：卿今来意，欲为官否",
        "beat_summary": "天尊再下凡入宫，成年定大王问来意是否为官",
        "description": "十年后的金殿，白发青灰道袍道士立于金阶，红袍金冠的成年定大王坐于龙椅发问，两班文武列立。",
        "layers": ("前景：金阶下道士的青灰道袍与拂尘", "中景：道士肃立金阶不语", "背景：龙椅上成年定大王垂问、群臣侧目"),
        "shot_size": "大广景对称", "viewpoint": "由殿门望向龙座", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "急别恩和爱，免堕见无常。”",
        "visual_anchor": "常闻汉武帝，爱及秦始皇……急别恩和爱，免堕见无常",
        "beat_summary": "道士立于金阶朗声念偈，劝君急别恩爱",
        "description": "金殿之上道士立于金阶昂然诵偈，声音回荡于雕梁；成年定大王听罢神色一震，群臣愕然。",
        "layers": ("前景：金阶砖缝与道士持拂尘的手", "中景：道士正面朗声念偈、仙风凛然", "背景：龙椅上定大王震动、两班文武惊愕"),
        "shot_size": "中景", "viewpoint": "略仰视正面", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "道士说：“为君至矣。”",
        "visual_anchor": "卿何人也？天中人也。何以至此？为君至矣",
        "beat_summary": "国王惊问来历，道士答天中人、为君而至",
        "description": "金殿问答层层推进：成年定大王连声追问，道士立于金阶从容答「天中人也」「为君至矣」，殿中寂静。",
        "layers": ("前景：定大王扶住龙案的手与玉圭", "中景：道士从容作答的侧影", "背景：龙椅上定大王惊疑不定、群臣屏息静听"),
        "shot_size": "中景纵深", "viewpoint": "由王座侧望金阶", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "道士道：“贫道见君久恋富贵，不知回头。",
        "visual_anchor": "为孤何事？贫道见君久恋富贵，不知回头",
        "beat_summary": "道士点破久恋富贵、不知回头",
        "description": "道士缓步上前，目光沉静指向王座与身后宫阙，成年定大王神色一紧；远处内宫隐约见幼太子思音身影。",
        "layers": ("前景：道士伸指轻点的宽袖与拂尘", "中景：道士正色劝喻的神情", "背景：龙椅上定大王怔然、殿门深处太子思音与宫娥剪影"),
        "shot_size": "中景", "viewpoint": "三分之二侧面", "characters": ["daoshi", "xuanming_adult", "taizi", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "则可免死。”",
        "visual_anchor": "弃去恩爱，撇富贵，了贪心，则可免死",
        "beat_summary": "道士指明免死之路：弃恩爱、撇富贵、了贪心",
        "description": "金殿上道士双手合十恳切陈词，殿外云影与宫墙富贵气象对照，成年定大王凝神静听、若有所悟。",
        "layers": ("前景：道士合十的双手与垂落拂尘", "中景：道士慈悲而坚定的正面", "背景：定大王凝神、群臣静默、殿外云天"),
        "shot_size": "中景", "viewpoint": "正面平视", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "乞师明以教我。”",
        "visual_anchor": "如得此路，恩莫大焉。乞师明以教我",
        "beat_summary": "国王求师明教，道士令离殿宇拜师",
        "description": "成年定大王倾身求教，道士抬手示意离殿拜师；金殿柱廊与阶下青砖形成「离殿出家」的空间暗示。",
        "layers": ("前景：定大王按案起身、龙袍垂摆", "中景：道士抬手示意、神色庄严", "背景：群臣惊愕、殿门洞开透出天光"),
        "shot_size": "中景", "viewpoint": "侧面纵深", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "国王闻言，当即走下金阶，倒身下拜。",
        "visual_anchor": "国王降阶下拜，道士端坐不动，我先往勿得食言",
        "beat_summary": "国王降阶拜师，道士端坐令其速来并出朝",
        "description": "金殿丹墀，成年红袍金冠的定大王走下金阶倒身下拜；道士端坐石阶之上不为礼，拂尘轻搭，神情肃穆。",
        "layers": ("前景：国王俯身下拜的朱红龙袍与玉冠", "中景：端坐不动的青灰道袍道士", "背景：丹墀金阶、群臣震愕与洞开的殿门"),
        "shot_size": "中广景", "viewpoint": "略俯视丹墀", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "国王起身上前相送。",
        "visual_anchor": "言罢起身出朝，国王起身上前相送",
        "beat_summary": "道士嘱勿食言先行出朝，国王起身相送",
        "description": "道士起身背向走出金殿，衣袂飘然；成年定大王自金阶起身相送至殿门，两班文武夹道肃立。",
        "layers": ("前景：殿门石槛与道士将去的背影下摆", "中景：道士缓步出朝、国王起身目送", "背景：长长殿廊与两班静默的文武群臣"),
        "shot_size": "全景纵深", "viewpoint": "殿内望向殿门", "characters": ["daoshi", "xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "半句也不肯听。",
        "visual_anchor": "文武伏金阶劝谏，幽冥之事难以准信，王如风过耳",
        "beat_summary": "文武伏阶力谏勿弃万乘之国，国王半言不听",
        "description": "回到殿上，文武众臣一齐伏于金阶叩首力谏；龙椅上成年定大王目视前方、神色决然，如风过耳。",
        "layers": ("前景：伏地叩首的文臣笏板与武将头盔", "中景：班列众臣伏金阶恳奏", "背景：龙椅上定大王端坐不动、面色沉静坚决"),
        "shot_size": "大广景对称", "viewpoint": "由群臣背后望向龙座", "characters": ["xuanming_adult", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "国王一概不听。",
        "visual_anchor": "传旨宣太子入朝即位，太子阻父大哭，满宫解劝不听",
        "beat_summary": "国王传旨宣太子即位，太子阻父大哭满宫劝解",
        "description": "金殿内成年定大王传旨宣太子，七岁明黄童袍的太子思音扑向父王衣袖大哭，宫娥与近侍含泪相劝，国王不为所动。",
        "layers": ("前景：太子思音紧攥父王龙袍袖口、泪眼朦胧", "中景：太子阻父大哭、宫娥上前解劝", "背景：龙椅前定大王立意已定、群臣垂首"),
        "shot_size": "中景", "viewpoint": "平视略近", "characters": ["xuanming_adult", "taizi", "queen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "宫娥各散，国王与皇后、太子，哪里忍得分别？",
        "visual_anchor": "宫娥各散，国王与皇后太子不忍分别",
        "beat_summary": "国王立意出家，宫娥散去，与皇后太子不忍分别",
        "description": "宫殿内宫娥捧妆奁退散，成年定大王立于廊下，皇后携太子思音趋前牵衣，三人相望难舍，烛影凄清。",
        "layers": ("前景：皇后凤冠珠帘与太子思音牵住父王的手", "中景：成年定大王与妻儿相对默然、神情决然", "背景：退散的宫娥背影与空寂宫廊"),
        "shot_size": "中景纵深", "viewpoint": "由宫廊侧望三人", "characters": ["xuanming_adult", "queen", "taizi"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "犹恐稍迟无常到，割脱凡尘免着迷。",
        "visual_anchor": "国王提笔作诗一首云：绣锦江山焉舍别",
        "beat_summary": "国王题诗明志：割脱凡尘免着迷",
        "description": "宫殿内案几上铺开诗笺，成年定大王执笔题诗，皇后携太子思音立于一侧含泪凝望，满室烛影凄清。",
        "layers": ("前景：案上墨迹未干的诗笺与玉笔", "中景：定大王执笔题诗、神色坚定", "背景：皇后与太子思音相倚垂泪、散去的宫娥背影"),
        "shot_size": "中景", "viewpoint": "由案侧望向三人", "characters": ["xuanming_adult", "queen", "taizi"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "一心只要出家。",
        "visual_anchor": "皇后太子徘徊眷恋，国王心如铁石无半点泪下",
        "beat_summary": "皇后太子眷恋不舍，国王心如铁石无泪",
        "description": "殿前台阶，皇后与太子思音徘徊牵衣、泪眼依依；成年定大王负手伫立，双目干涸、心如铁石，无可回转。",
        "layers": ("前景：皇后凤冠珠帘与太子牵住的手", "中景：皇后太子徘徊眷恋、宫娥掩泣", "背景：石阶上定大王挺拔而无半点泪色的背影"),
        "shot_size": "中景纵深", "viewpoint": "由妻儿背后望向国王", "characters": ["xuanming_adult", "queen", "taizi"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "思音太子放声大哭。",
        "visual_anchor": "众文武同太子送出朝门，直送到三十里外，太子大哭",
        "beat_summary": "众文武与太子送国王至三十里外，太子放声大哭",
        "description": "三十里长亭官道，成年定大王已换素净道袍行将远去，太子思音在文武簇拥下放声大哭，皇后车驾停于道旁，远山苍茫。",
        "layers": ("前景：太子思音跌坐道旁掩面大哭", "中景：文武百官拱手送别、皇后车驾", "背景：官道尽头国王渐远的背影与灰青山峦"),
        "shot_size": "全景分层", "viewpoint": "长亭侧望官道", "characters": ["xuanming_adult", "taizi", "queen", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "言罢，与太子分别而去。",
        "visual_anchor": "吾儿不必下泪，惟以社稷为本，孝道为先",
        "beat_summary": "国王叮嘱太子以社稷孝道为先，分别而去",
        "description": "官道尽头，成年定大王回身向太子思音抬手温言嘱托，眼神慈爱而坚定；太子含泪仰听，文武垂首，云水远去。",
        "layers": ("前景：太子思音仰面含泪的童脸与攥紧的衣袖", "中景：国王回身抬手叮嘱、太子跪听", "背景：送别群臣、长亭与远去的山道流云"),
        "shot_size": "中景", "viewpoint": "三分之二侧面", "characters": ["xuanming_adult", "taizi", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "改国号为开明元年。",
        "visual_anchor": "太子闷绝于地，众文武扶太子上马回朝即位，改国号开明元年",
        "beat_summary": "太子苏醒回朝即位，改元开明元年",
        "description": "哥阁国金殿新朝：明黄童袍小金冠的太子思音坐上龙椅，文武百官朝拜，殿外新旗展开，改元开明元年。",
        "layers": ("前景：百官执笏跪拜的朝服衣冠", "中景：太子思音端坐龙椅、神情由稚嫩转庄重", "背景：金殿重檐与新竖的「开明」旌旗、晴空"),
        "shot_size": "大广景对称", "viewpoint": "由殿门望向龙座", "characters": ["taizi", "officials"], "refs": ["xuanming", "king"],
    },
    {
        "cut": "不知后来如何，且听下回分解。",
        "visual_anchor": "太子大赦天下，众臣拜贺。不知后来如何",
        "beat_summary": "新王大赦天下众臣拜贺，留悬念收尾",
        "description": "开明元年金殿庆贺全景：新君太子思音受百官拜贺，殿外赦令榜文高悬、百姓欢呼，云端一缕白云与远山烘托下回悬念。",
        "layers": ("前景：百官拜贺与殿外仰望赦令的百姓", "中景：新君思音于殿前受贺、黄绫赦令榜文", "背景：晴空流云、远山与隐约的终南山峰影"),
        "shot_size": "大广景", "viewpoint": "由殿前望向全景", "characters": ["taizi", "officials"], "refs": ["xuanming", "king"],
    },
]


def build_prompt(s: dict, locks_text: str) -> str:
    desc = s["description"].replace("phù 托", "烘托")
    layers = "；".join(s["layers"])
    return (
        "架空上古仙侠世界，哥阁国、西蕃国与天宫。\n"
        + desc
        + "\n三层叙事构图："
        + layers
        + "。一图承载完整叙事层次，不堆单一特写。\n"
        + "人物固定设定（本镜出场者务必严格一致，不变色不换装）：\n"
        + locks_text
        + "\n"
        + STYLE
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
        refs = [ANCHORS[k] for k in s["refs"]]
        sid = f"S{i+1:03d}"
        shots.append({
            "id": sid,
            "image_filename": f"images7/{sid}.jpg",
            "source_start": start,
            "source_end": end,
            "narration": text,
            "start_anchor": s["visual_anchor"],
            "anchor_occurrence": 1,
            "visual_anchor": s["visual_anchor"],
            "visual_onset_anchor": s["visual_anchor"],
            "beat_summary": s["beat_summary"],
            "description": s["description"],
            "composition_layers": {
                "foreground": s["layers"][0].split("：", 1)[1],
                "midground": s["layers"][1].split("：", 1)[1],
                "background": s["layers"][2].split("：", 1)[1],
            },
            "shot_size": s["shot_size"],
            "viewpoint": s["viewpoint"],
            "character_ids": s["characters"],
            "reference_images": refs,
            "reference_roles": s["refs"],
            "prompt": build_prompt(s, locks_text),
            "audio_start": None,
            "audio_end": None,
            "estimated_duration": round(han / 3.8, 1),
            "effective_chars": han,
            "timing_status": "unavailable",
            "generation_status": "pending",
            "image_semantic_status": "pending",
            "_cut": s["cut"],
            "_roles": s["refs"],
            "_layers": s["layers"],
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
        "episode_label": "第四集·天尊点化玉帝",
        "manuscript_file": "manuscript7.txt",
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
        "density_note": "延续第6集分层减密：每镜约10秒，以前景-中景-远景分层承载完整叙事段；配音与Coli逐字转录已先行完成，时间轴按实测token锚定。",
        "characters": LOCKS,
        "anchor_urls": ANCHORS,
        "shots": shots,
    }
    (ROOT / "STORYBOARD7.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "character_bible.json").write_text(
        json.dumps({
            "episode": 7,
            "style": STYLE,
            "note": "承接第6集：十三岁少年定大王玄明（红袍金冠）→ 十年后二十三岁成年定大王（同款红袍金冠）；妙乐天尊化身青灰道袍白发道士，前后两次下凡同一形象；新太子思音为明黄童袍小金冠。",
            "characters": LOCKS,
            "anchor_urls": ANCHORS,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "image_prompts_v7.json").write_text(
        json.dumps({
            "model": "agnes-image-2.5-flash",
            "size": "2K",
            "ratio": "9:16",
            "n": 1,
            "style": STYLE,
            "character_locks": LOCKS,
            "shots": [
                {
                    "id": s["id"], "roles": s["character_ids"], "refs": s["_roles"],
                    "layers": s["_layers"], "prompt": s["prompt"],
                }
                for s in shots
            ],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"OK: {len(shots)} shots, {len(manuscript)} chars, contiguous=True")
    print("chars/shot", [s["effective_chars"] for s in shots])


if __name__ == "__main__":
    main()
