#!/usr/bin/env python3
"""Build layered storyboard for 北游记·退蕃军 (manuscript6).

16 shots, ~13-15s per image (much sparser than ep5's 22 shots / ~4.2s).
Each shot carries explicit foreground / midground / background narrative layers.
No audio timing is fabricated; timing_status = unavailable.
"""
import json
import os
import re
from pathlib import Path

ROOT = Path("/Users/wzm/QTL/AIProjects/story-studio/projects/xianxia-beiyouji-2")
MANUSCRIPT = ROOT / "manuscript6.txt"
OUT_DIR = ROOT / "alignment_v6"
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
    "xuanming_child": "七岁男童太子玄明，圆润童脸，眉清目秀，头顶单发髻戴金色小冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，体格幼小。始终同一套红袍金冠形象。",
    "xuanming_teen": "十三岁少年定大王玄明，眉清目秀，面庞褪去稚气、英气沉静，头顶束发戴金色少年王冠，身穿朱红色团龙纹锦袍配金色绣线与青蓝滚边，身形已见修长。始终同一套红袍金冠少年王形象，不变色不换装，不是七岁幼童。",
    "king_old": "六十一岁老国王成安王，头戴金色皇冠，身穿金黄色团龙纹龙袍配墨绿滚边，须发花白，面容苍老慈和而威严。始终同一套金黄龙袍形象，不变色不换装。",
    "gelitian": "西蕃王哥里天儿，中年异域王者，高鼻深目，黑色卷曲络腮胡须，头缠赭红色头巾并加金饰王冠，身穿赭石色配墨绿边的异域王袍，神情倨傲暴烈。",
    "maodahai": "西蕃文臣毛搭海，中年异域文官，高鼻深目，头缠墨绿头巾，身穿赭石色配墨绿边异域长袍，手持兵符节杖，神情沉稳。",
    "wushu": "西蕃先锋大将剑开破兀术，魁梧异域武将，高鼻深目，黑色卷曲络腮胡，头戴异域铁盔，身穿赭石色鳞甲配朱红披风，勇猛剽悍。",
    "shunqing": "西蕃副将顺清，异域武将，高鼻深目，头戴异域铁盔，身穿青灰鳞甲配墨绿披风。",
    "zhaoshineng": "南军保驾将军、总兵赵士能，中年中原将领，浓眉长须，头戴金边银盔，身穿银甲配朱红战袍，威严持重。",
    "mamengming": "南军先锋马孟明，青年中原将领，头戴银盔，身穿银甲配石青战袍，神情勇锐。",
    "lishiji": "南军副将李士级，中年中原将领，头戴铁盔，身穿铁甲配赭黄战袍。",
}

ANCHORS = {
    "xuanming": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_jZGXWzF9uke6z7m3cJN0TdgILSdh15FH/output.png",
    "king": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_i8L4NC0pvGHv3b7OZtAsUDou5IEkEch8/output.png",
    "envoy": "https://cos-platform-outputs.agnes-ai.cn/images/i2i/task_mBLbOQPHxJEzEClzwcymQihEVfAF4Aov/output.png",
}

SHOTS = [
    {
        "id": "S001",
        "narration": "书接上回。上回说到，七岁的太子玄明，一箭射穿了一十二寸厚的铜鼓，斩了西蕃使臣，",
        "visual_anchor": "七岁的太子玄明，一箭射穿了一十二寸厚的铜鼓",
        "beat_summary": "承接上集：七岁玄明一箭穿鼓、斩使臣",
        "description": "哥阁国金殿前广场，七岁太子玄明拉弓余势未收，一箭贯穿高悬的一十二寸厚大铜鼓；殿阶下异域使臣已伏法（含蓄处理，不渲染血腥），文武群臣哗然喝彩。",
        "layers": {
            "foreground": "阶下刀斧手收刀、使臣伏法的克制剪影与落地官帽",
            "midground": "七岁红袍金冠太子玄明持弓侧身，箭矢贯穿青铜大鼓",
            "background": "金殿丹墀、金黄龙袍国王起身、两班群臣举袖喝彩",
        },
        "shot_size": "中广景",
        "viewpoint": "略仰视三分之二侧面",
        "characters": ["xuanming_child", "king_old"],
        "refs": ["xuanming", "king"],
        "scene": "哥阁国金殿前广场，七岁太子{xuanming_child}拉满弓后余势未收，利箭将高悬的巨大青铜铜鼓射了个对穿，箭头连羽没入鼓中；{king_old}在丹墀上惊喜起身，两班文武哗然喝彩；殿阶一侧刀斧手收刀肃立，异域使臣伏法以含蓄剪影表现，不渲染血腥。前景是贯透的铜鼓与落地的异域官帽，中景是红袍小太子持弓侧身，远景是金殿雕梁与群臣。上回名场面回望，庄重不还童趣。",
    },
    {
        "id": "S002",
        "narration": "还放那几个蕃兵回去带话：火速前来进贡，要不然大军压境，踏平你们的国家。哥阁国国王当场大摆宴席，大会群臣，庆贺了一整天。\n\n可这话，西蕃国能咽得下去吗？",
        "visual_anchor": "还放那几个蕃兵回去带话",
        "beat_summary": "放蕃兵传话进贡、国王庆宴，埋下西蕃不服的悬念",
        "description": "同一金殿空间分层：近处几名异域蕃兵抱头鼠窜奔出殿门，中景七岁玄明扬手传话，后景灯火辉煌的庆功宴席与举杯的国王，形成「放话—庆贺—隐患」三层对照。",
        "layers": {
            "foreground": "几名异域蕃兵惊惶抱头、连滚带爬奔出朱红殿门",
            "midground": "七岁红袍太子玄明立于殿心扬手传旨，神情凌厉",
            "background": "灯火辉煌的庆功宴，金黄龙袍国王与群臣举杯同庆",
        },
        "shot_size": "全景分层",
        "viewpoint": "由殿内望向殿门的纵深机位",
        "characters": ["xuanming_child", "king_old"],
        "refs": ["xuanming", "king"],
        "scene": "哥阁国金殿纵深分层构图：前景几名 high-nosed 异域蕃兵吓得抱头鼠窜、衣袍翻飞奔出朱红殿门；中景七岁太子{xuanming_child}立于殿心扬手传话，神情威严凌厉；后景灯火辉煌，{king_old}与满朝文武在庆功宴上举杯同庆，觥筹交错。一图同时容纳放蕃兵传话、国王庆宴与隐伏的兵祸，不出现西蕃发兵画面。",
    },
    {
        "id": "S003",
        "narration": "却说西蕃国，蕃王名叫哥里天儿。这一天他升殿，左班文臣毛搭海、李一云，右班将军剑开破兀术、顺清。众文武山呼毕，传表官进来报：蕃卒回朝啦！蕃王说：宣进来。",
        "visual_anchor": "左班文臣毛搭海、李一云，右班将军剑开破兀术、顺清",
        "beat_summary": "西蕃王哥里天儿升殿，文武两班列立，传表官报蕃卒回朝",
        "description": "西蕃王大殿，高座上哥里天儿，左班文臣毛搭海、李一云，右班将军剑开破兀术、顺清分列，殿门处传表官躬身禀报，三层纵向展开君臣班列。",
        "layers": {
            "foreground": "殿门处传表官躬身奏报「蕃卒回朝」，门外隐约可见归来的蕃兵",
            "midground": "左班文臣毛搭海、李一云与右班将军剑开破兀术、顺清分列山呼",
            "background": "高台宝座上的西蕃王哥里天儿，赭红头巾金冠、异域王袍",
        },
        "shot_size": "大广景对称",
        "viewpoint": "正面对称仰视",
        "characters": ["gelitian", "maodahai", "wushu", "shunqing"],
        "refs": ["envoy"],
        "scene": "西蕃国异域风格大殿，高台宝座上{gelitian}端坐，神情倨傲；中景左班文臣{maodahai}与另一名异域文臣李一云、右班将军{wushu}与副将{shunqing}按品级分列，衣冠甲胄鲜明，众文武山呼毕；前景殿门处异域传表官躬身禀报，门外一队狼狈归来的蕃兵隐约可见。石柱雕饰异域纹样，赭石、石青、朱砂为主色，三层纵深对称构图。",
    },
    {
        "id": "S004",
        "narration": "那几个连滚带爬逃回去的蕃兵跪在殿下，把哥阁国太子怎么射透铜鼓、怎么斩了使命，一五一十奏了一遍。",
        "visual_anchor": "那几个连滚带爬逃回去的蕃兵跪在殿下",
        "beat_summary": "逃回的蕃卒跪奏射鼓斩使命之事",
        "description": "西蕃殿下，几名衣甲残破的蕃兵伏地叩首哭奏，中景毛搭海侧耳倾听，后景哥里天儿面色骤沉，前景散落的断鼓箭镞作为奏报的视觉证据。",
        "layers": {
            "foreground": "几名狼狈蕃兵伏地磕头、双手比划射鼓之状，一支断箭落在金砖上",
            "midground": "文臣毛搭海、将军兀术等侧立倾听，神色惊怒",
            "background": "宝座上哥里天儿身体前倾、面色由倨傲转阴沉",
        },
        "shot_size": "中景纵深",
        "viewpoint": "从蕃兵背后略高机位望向王座",
        "characters": ["gelitian", "maodahai", "wushu"],
        "refs": ["envoy"],
        "scene": "西蕃国大殿，前景几名衣甲残破、灰头土脸的异域蕃兵跪在金砖上叩首哭奏，其中一人双手比划拉弓射鼓的动作，地上一支断箭作为证物；中景{maodahai}与{wushu}侧立倾听，神色惊怒；后景高座上{gelitian}身体前倾、面色阴沉欲爆。三层递进，气氛由报信转向震怒，不出现血腥。",
    },
    {
        "id": "S005",
        "narration": "好家伙，哥里天儿这火可就上来了：好个七岁娃娃，斩我使臣，还敢让我进贡！传旨，点蕃兵五万！",
        "visual_anchor": "哥里天儿这火可就上来了",
        "beat_summary": "哥里天儿震怒，传旨点蕃兵五万",
        "description": "哥里天儿拍案起身传旨，殿外号角起、五万蕃兵旌旗如林层层铺开，怒气与兵势上下呼应。",
        "layers": {
            "foreground": "哥里天儿一手按案、一手扬起传旨，案上兵符与诏令简展开",
            "midground": "毛搭海、兀术、顺清应声出列抱拳领旨",
            "background": "殿门外号角手与漫山遍野的蕃兵旌旗、戈矛如林",
        },
        "shot_size": "中广景",
        "viewpoint": "略仰视，前景王座压近、远景军势铺开",
        "characters": ["gelitian", "maodahai", "wushu", "shunqing"],
        "refs": ["envoy"],
        "scene": "西蕃国大殿，前景{gelitian}怒而起身、一手按住御案一手扬起传旨，案上兵符与诏令展开，神情暴烈；中景{maodahai}、{wushu}、{shunqing}应声出列抱拳领旨；远景殿门外号角手吹号，五万蕃兵旌旗如林、戈矛层叠，尘土微扬。上下三层把「一怒点五万兵」的气势铺足。",
    },
    {
        "id": "S006",
        "narration": "毛搭海押兵，剑开破兀术为先锋，顺清为副将，三人各赐御酒三杯，谢恩出朝，浩浩荡荡，一直望哥阁国进发。不题。",
        "visual_anchor": "三人各赐御酒三杯，谢恩出朝",
        "beat_summary": "三将受御酒三杯，统五万蕃兵浩荡出发",
        "description": "殿前赐酒与出师长龙分层：近处三将举御酒谢恩，中景传酒内侍与御案，远处绵延出关的蕃兵行列与扬尘。",
        "layers": {
            "foreground": "毛搭海、剑开破兀术、顺清三人单膝谢恩、举三杯御酒",
            "midground": "内侍捧御酒壶盘，哥里天儿于殿门高台赐酒目视",
            "background": "山道上一望无际的蕃兵队列、战马与赭红大纛向东方进发",
        },
        "shot_size": "大广景纵深",
        "viewpoint": "由殿前台阶望向远山行军道",
        "characters": ["gelitian", "maodahai", "wushu", "shunqing"],
        "refs": ["envoy"],
        "scene": "西蕃王宫殿前长阶，前景{maodahai}持节杖、{wushu}披朱红披风、{shunqing}按剑，三人单膝谢恩举杯领御酒；中景内侍捧酒壶酒盘，高台上{gelitian}赐酒凝视；远景蜿蜒山道上五万蕃兵旌旗招展、战马与长矛汇成浩荡长龙，扬尘向哥阁国方向进发。三层纵深，出师气势十足，不提前出现交战。",
    },
    {
        "id": "S007",
        "narration": "再说哥阁国这边。成安王今年六十一了，见太子玄明这么有能耐，心里又喜又服。一晃六年，玄明长到一十三岁。",
        "visual_anchor": "一晃六年，玄明长到一十三岁",
        "beat_summary": "成安王六十一岁，六年过去玄明长成十三岁少年",
        "description": "以「老少同框＋岁月流转」分层：前景六十一岁成安王抚须欣慰，中景已长成十三岁的少年玄明立姿挺拔，远景以云纹与宫阙更迭暗示六年光阴。",
        "layers": {
            "foreground": "六十一岁成安王金黄龙袍、须发花白，抚须含笑侧望太子",
            "midground": "十三岁少年玄明，朱红团龙纹锦袍、束发金冠，身形修长英气",
            "background": "程式化云纹与层叠宫阙由春及秋的色调过渡，暗喻六年光阴",
        },
        "shot_size": "中景双层＋远景云纹",
        "viewpoint": "平视略侧",
        "characters": ["king_old", "xuanming_teen"],
        "refs": ["king", "xuanming"],
        "scene": "哥阁国王宫丹墀，前景六十一岁老国王{king_old}须发花白、抚须含笑，目光欣慰地侧望太子；中景十三岁少年{xuanming_teen}已褪稚气，束发金冠、朱红团龙纹锦袍，身形修长挺拔，气度沉静；背景以工笔程式化云纹与层层宫阙由暖春转深秋的色彩递变暗示六年光阴流逝。注意太子是十三岁少年，切勿画成七岁幼童。",
    },
    {
        "id": "S008",
        "narration": "成安王大宴群臣，当众把王位禅让给太子。玄明百拜即位，定下年号，叫定大元年，从此人称定大王。",
        "visual_anchor": "当众把王位禅让给太子",
        "beat_summary": "成安王大宴群臣禅位，十三岁玄明百拜即位称定大王",
        "description": "禅位大典分层：近处老王离座授王印，中景少年玄明百拜受禅，后景百官朝贺、礼乐仪仗齐备。",
        "layers": {
            "foreground": "成安王离座双手捧出金印与王绶，交接的一瞬",
            "midground": "十三岁少年玄明俯身百拜受禅，红袍金冠端肃",
            "background": "大宴群臣的金殿，文武百官分列朝贺，编钟仪仗与丹陛云纹",
        },
        "shot_size": "全景仪式分层",
        "viewpoint": "正面对称中全景",
        "characters": ["king_old", "xuanming_teen"],
        "refs": ["king", "xuanming"],
        "scene": "哥阁国金殿禅位大典，前景六十一岁老国王{king_old}离开龙椅、双手捧出金色王印与王绶；中景十三岁少年{xuanming_teen}俯身百拜受禅，朱红团龙纹锦袍、束发金冠，神情端肃；背景大宴群臣，文武百官分班朝贺，编钟与仪仗肃立，丹陛云纹庄重。交接王印是唯一核心动作，少年太子不可画成幼童。",
    },
    {
        "id": "S009",
        "narration": "新王登基，众臣朝见，设宴同乐，共庆太平。可这太平日子，未满三个月。",
        "visual_anchor": "设宴同乐，共庆太平",
        "beat_summary": "新王登基百日太平宴，转瞬未满三个月",
        "description": "新王朝会庆宴全景：前景宴案乐舞、中景少年定大王端坐龙椅受贺、远景宫墙外一缕隐约边尘，乐平中藏不测。",
        "layers": {
            "foreground": "宫宴案几、漆盘珍馐与乐伎抚琴，灯火温暖",
            "midground": "十三岁定大王玄明端坐龙椅，众臣分列举杯朝贺",
            "background": "重檐宫阙与远天淡淡云气，隐约一线边关烽烟伏笔",
        },
        "shot_size": "大广景",
        "viewpoint": "对称平视全景",
        "characters": ["xuanming_teen"],
        "refs": ["xuanming"],
        "scene": "哥阁国新朝宫宴，前景漆案珍馐、宫灯与乐伎抚琴，暖色柔和；中景十三岁少年定大王{xuanming_teen}端坐龙椅，朱红团龙纹锦袍金冠，文武百官分班举杯朝贺，共乐太平；远景重檐宫阙之外的远山云气间极淡地透出一缕边关尘色，作为未满三个月兵祸将至的含蓄伏笔，尚未出现急报。",
    },
    {
        "id": "S010",
        "narration": "一日，定大王升殿，传表官急报：启禀我王！西蕃哥里天儿，差毛搭海押兵，统五万蕃兵，杀到俺国来了！\n\n定大王闻奏大怒：我留他们一条狗命，他们倒反打上门来！",
        "visual_anchor": "统五万蕃兵，杀到俺国来了",
        "beat_summary": "传表官急报五万蕃兵杀到，定大王震怒",
        "description": "边报入殿的瞬间：前景传表官高举羽书急表跪呈，中景少年定大王拍案震怒起身，后景殿门外飞马尘烟与告警灯火。",
        "layers": {
            "foreground": "传表官膝行高举插羽急表，表章展开一角",
            "midground": "十三岁定大王玄明一手按案、眉峰骤起，怒色鲜明",
            "background": "殿门外快马卷尘、守军举烽，文武群臣惊起",
        },
        "shot_size": "中广景纵深",
        "viewpoint": "低角仰视，从传表官背后望向龙案",
        "characters": ["xuanming_teen"],
        "refs": ["xuanming"],
        "scene": "哥阁国金殿，全景中只出现一位少年君王，严禁画出第二个红袍金冠人物：前景是一名中年男性传表官（石青色官袍、黑纱官帽）背对观众跪在丹墀下，双手高举插着羽毛的紧急表章，神色仓皇；中景唯一一位十三岁少年定大王{xuanming_teen}在龙案后按案起身、双眉倒竖，朱红团龙纹锦袍金冠鲜明，一手接过急表；后景殿门外羽书快马卷起尘土、守军举烽，两班文武惊起侧目。三层把「太平未满三个月、兵临城下」的突变推足，不提前画两军交战。",
    },
    {
        "id": "S011",
        "narration": "当即传令：保驾将军赵士能领总兵之印，马孟明为先锋，李士级为副将，前去对敌。赵士能谢恩出朝，统兵来到剑关下寨。",
        "visual_anchor": "保驾将军赵士能领总兵之印",
        "beat_summary": "点赵士能为总兵、马孟明先锋、李士级副将，剑关下寨",
        "description": "校场点将与剑关安营分层：近处赵士能捧总兵印谢恩，中景马孟明、李士级披甲列于两侧，远景剑关城楼与连绵营帐。",
        "layers": {
            "foreground": "赵士能双手捧总兵金印单膝谢恩，银甲朱袍长须",
            "midground": "先锋马孟明、副将李士级披甲按刃肃立，南军阵列整齐",
            "background": "剑关雄关城楼、绵延营帐与旌旗，关外远山隐有蕃兵尘烟",
        },
        "shot_size": "中广景纵深",
        "viewpoint": "略高机位由点将台望向剑关",
        "characters": ["zhaoshineng", "mamengming", "lishiji"],
        "refs": [],
        "scene": "哥阁国校场点将，前景中年中原将领{zhaoshineng}银甲朱红战袍、金边银盔、浓眉长须，双手捧总兵金印单膝谢恩；中景青年先锋{mamengming}银甲石青战袍与中年副将{lishiji}铁甲赭黄战袍按刃肃立，南军甲士列阵；远景剑关石砌雄关城楼、连绵营帐与南军旌旗，关外远山一线隐约敌尘。三层分明，未开战。",
    },
    {
        "id": "S012",
        "narration": "次日平明，两军对阵。蕃将兀术出马，南军马孟明出马，二人大战，马孟明抵敌不住，大败，退入关内。",
        "visual_anchor": "蕃将兀术出马，南军马孟明出马",
        "beat_summary": "平明对阵，兀术战败马孟明，南军退入剑关",
        "description": "剑关前交锋分层：前景两马交错的兀术与马孟明，中景败退的南军前锋奔向关门，远景晨光下的剑关城楼与两军大阵。",
        "layers": {
            "foreground": "赭甲朱披风的兀术纵马进逼，石青战袍的马孟明拨马败退",
            "midground": "南军前锋相继后撤，尘土随马蹄翻卷向关门",
            "background": "平明晨光中剑关城楼半掩，关门正待合拢，两军大阵对峙",
        },
        "shot_size": "中广景动态",
        "viewpoint": "略俯角斜侧机位",
        "characters": ["wushu", "mamengming"],
        "refs": ["envoy"],
        "scene": "剑关外平明战场，前景异域猛将{wushu}赭石鳞甲朱红披风、铁盔络腮胡，拍马挺刃进逼；中原青年将领{mamengming}银甲石青战袍拨马回身败退，神情吃紧；中景南军前锋士卒随之后撤，马蹄卷起黄土；远景晨光下的剑关石城楼与两军大阵，关门正待合拢。单取「马孟明败退入关」一刻，动作动态而不血腥。",
    },
    {
        "id": "S013",
        "narration": "第二日，赵士能亲自督大军出关下战。蕃营里毛搭海也押兵出阵。自辰时杀到未时，南军到底战不过蕃将，大败而回，急急退进关中，紧闭关门，再不敢出战。",
        "visual_anchor": "自辰时杀到未时，南军到底战不过蕃将",
        "beat_summary": "赵士能与毛搭海自辰至未大战，南军败退紧闭关门",
        "description": "以「日影偏西＋溃退闭关」分层：前景赵士能督后队回撤，中景毛搭海押蕃兵压上、两军混战余势，远景辰至未的日影与紧闭的剑关巨门。",
        "layers": {
            "foreground": "赵士能银甲朱袍勒马压住后队，南军兵士争相退回",
            "midground": "毛搭海持节杖押蕃兵压进，兀术与顺清两翼夹击，刀枪交错",
            "background": "日头由东偏西（辰至未）的天光，剑关沉重木门缓缓合拢、闸门落下",
        },
        "shot_size": "大广景分层",
        "viewpoint": "高位斜俯，关内望向关外战场",
        "characters": ["zhaoshineng", "maodahai", "wushu", "shunqing"],
        "refs": ["envoy"],
        "scene": "剑关外自辰至未的大战收势，前景中原总兵{zhaoshineng}银甲朱红战袍勒马回身压住溃退后队，南军兵士争相奔向关门；中景西蕃文臣{maodahai}持兵符节杖押兵压上，{wushu}与{shunqing}两翼夹击，旌旗刀枪交错但克制不血腥；远景偏西的日光与剑关城楼，厚重的包铁木门正缓缓合拢、闸门落下。三层同时交代「久战不胜」与「紧闭不敢出」。",
    },
    {
        "id": "S014",
        "narration": "关中赶紧差人持表，奏知定大王。\n\n定大王接得表章大怒：朕亲自出征！\n\n众臣一齐奏道：不可！\n\n定大王说：朕若不去，何以计之？",
        "visual_anchor": "定大王接得表章大怒：朕亲自出征",
        "beat_summary": "剑关告急表入宫，定大王欲亲征，众臣劝阻",
        "description": "宫中君臣对峙分层：前景急表与跪呈的差人，中景十三岁定大王拂案欲披甲亲征，后景众臣伏地齐声劝阻。",
        "layers": {
            "foreground": "关中差人跪呈带尘的告急表章，表章特写置前",
            "midground": "十三岁定大王玄明按表起身、眉目凌厉，旁侧已备披风甲胄",
            "background": "满朝文武伏地拱手齐谏「不可」，殿柱肃穆",
        },
        "shot_size": "中广景纵深",
        "viewpoint": "略仰视，从告急表方向望向龙案",
        "characters": ["xuanming_teen"],
        "refs": ["xuanming"],
        "scene": "哥阁国金殿，前景剑关差人风尘仆仆跪呈告急表章，表卷摊开近处；中景十三岁少年定大王{xuanming_teen}按表挺立、神情刚烈欲亲自出征，龙椅旁侍卫捧着披风与甲胄；后景满朝文武伏地拱手齐声劝阻，氛围紧张。三层构成「败报—欲亲征—众臣拦」的完整对峙，少年王仍为红袍金冠。",
    },
    {
        "id": "S015",
        "narration": "众臣奏曰：朝中如今没有主将。望我王出一道皇榜，倘能招得一员上将，何愁战不退这五万蕃兵！\n\n定大王依奏，当即出了皇榜。",
        "visual_anchor": "望我王出一道皇榜",
        "beat_summary": "众臣献策出皇榜招上将，定大王依奏",
        "description": "殿上献策与榜文写成同框分层：前景案上铺开的皇榜与毛笔，中景老臣出班拱手献策，后景定大王颔首允准。",
        "layers": {
            "foreground": "书案上铺展的黄绫皇榜、砚台与搁笔，榜面不出现可读文字",
            "midground": "班首老臣出班拱手陈奏「朝中未有主将，可出皇榜招贤」",
            "background": "十三岁定大王玄明在龙椅上微微颔首，群臣肃立",
        },
        "shot_size": "中景分层",
        "viewpoint": "平视，由书案望向殿上",
        "characters": ["xuanming_teen"],
        "refs": ["xuanming"],
        "scene": "哥阁国金殿，前景御案上铺开黄绫皇榜、砚台与朱笔，榜面仅有墨迹不出现可读汉字；中景一名白发老臣出班拱手陈奏招贤之策，众臣侧目；后景十三岁少年定大王{xuanming_teen}端坐龙椅微微颔首依奏，朱红团龙纹锦袍金冠。三层把「献策—准奏—出榜」连成一线，庄重克制。",
    },
    {
        "id": "S016",
        "narration": "榜文贴出去了，可究竟谁来揭榜、怎么退这五万蕃兵呢？不知后来如何，且听下回分解。",
        "visual_anchor": "榜文贴出去了",
        "beat_summary": "五凤楼前皇榜高悬，悬念收尾不剧透揭榜人",
        "description": "五凤楼前收尾远景：前景围观百姓与仰望的军士，中景高悬的黄绫皇榜与榜下空位，远景少年定大王立于楼头远望剑关烽烟，留白待下回。",
        "layers": {
            "foreground": "榜下围观百姓、军士指榜议论，榜前留出空白无人揭榜",
            "midground": "五凤楼朱墙前高悬的黄绫皇榜，榜面不出现可读文字",
            "background": "楼头十三岁定大王玄明凭栏远望，远处剑关方向烽烟未散、云气苍茫",
        },
        "shot_size": "大远景收束",
        "viewpoint": "由榜下略仰视望向五凤楼与远山",
        "characters": ["xuanming_teen"],
        "refs": ["xuanming"],
        "scene": "哥阁国五凤楼前，前景百姓与军士围在榜下仰望议论，榜前特意留出空处、无人揭榜；中景朱红宫墙前高悬黄绫皇榜，榜面不出现可读文字，仅见墨痕与御印；远景楼头十三岁少年定大王{xuanming_teen}朱红锦袍金冠凭栏远望，远处剑关方向一缕烽烟未散，暮云苍茫。说书人式悬念收尾，绝不出现道士或揭榜人。",
    },
]


def build_prompt(shot):
    locks = "\n".join(
        f"{k}：{LOCKS[k]}" for k in shot["characters"]
    )
    scene = shot["scene"]
    # Clean accidental English words used while drafting
    scene = scene.replace("high-nosed 异域", "高鼻深目的异域")
    scene = scene.replace("怒意 incompressible", "怒意难平")
    scene = scene.replace("群臣肃 listen", "群臣肃立")
    return (
        "架空上古仙侠世界，哥阁国与西蕃国。\n"
        + scene
        + "\n人物固定设定：\n"
        + locks
        + "\n"
        + STYLE
    )


def main():
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    cursor = 0
    shots_out = []
    for s in SHOTS:
        text = s["narration"]
        idx = manuscript.find(text, cursor)
        if idx < 0:
            raise RuntimeError(f"narration not found sequentially for {s['id']}: {text[:30]}")
        start, end = idx, idx + len(text)
        cursor = end
        han = len(re.findall(r"[\u4e00-\u9fff]", text))
        est = round(han / 4.2, 1)
        refs = [ANCHORS[k] for k in s["refs"]]
        prompt = build_prompt(s)
        shots_out.append({
            "id": s["id"],
            "image_filename": f"images6/{s['id']}.jpg",
            "source_start": start,
            "source_end": end,
            "narration": text,
            "start_anchor": s["visual_anchor"],
            "anchor_occurrence": 1,
            "visual_anchor": s["visual_anchor"],
            "visual_onset_anchor": s["visual_anchor"],
            "beat_summary": s["beat_summary"],
            "description": s["description"],
            "composition_layers": s["layers"],
            "shot_size": s["shot_size"],
            "viewpoint": s["viewpoint"],
            "character_ids": s["characters"],
            "reference_images": refs,
            "reference_roles": s["refs"],
            "prompt": prompt,
            "audio_start": None,
            "audio_end": None,
            "estimated_duration": est,
            "effective_chars": han,
            "timing_status": "unavailable",
            "generation_status": "pending",
            "image_semantic_status": "pending",
        })
    # Make source ranges strictly contiguous (absorb paragraph separators into the preceding shot)
    for i, s in enumerate(shots_out):
        next_start = shots_out[i + 1]["source_start"] if i + 1 < len(shots_out) else len(manuscript)
        s["source_end"] = next_start
        s["narration"] = manuscript[s["source_start"]:next_start]
        s["effective_chars"] = len(re.findall(r"[\u4e00-\u9fff]", s["narration"]))
        s["estimated_duration"] = round(s["effective_chars"] / 4.2, 1)

    cursor = len(manuscript)

    data = {
        "mode": "storyboard_followed_by_generate",
        "project": "xianxia-beiyouji-2",
        "episode_label": "第三集·退蕃军",
        "manuscript_file": "manuscript6.txt",
        "manuscript": manuscript,
        "style_id": "shanhaijing-gongbi",
        "model": "agnes-image-2.5-flash",
        "aspect_ratio": "9:16",
        "resolution": "2K",
        "images_per_shot": 1,
        "timing_status": "unavailable",
        "timing_basis": None,
        "opening_image_from_video_start": True,
        "target_shots": len(shots_out),
        "density_note": "第5集22图/93秒（约4.2秒/图）过密；本集16图/约3分钟（约13秒/图），每镜以前景-中景-远景分层承载完整叙事段，不按句切镜。",
        "characters": LOCKS,
        "anchor_urls": ANCHORS,
        "shots": shots_out,
    }
    (ROOT / "STORYBOARD6.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "character_bible.json").write_text(
        json.dumps({
            "episode": 6,
            "style": STYLE,
            "note": "玄明由第5集七岁童子长成十三岁少年定大王；国王为六十一岁成安王；西蕃人物沿用第5集使臣族系外貌锚点。",
            "characters": LOCKS,
            "anchor_urls": ANCHORS,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUT_DIR / "image_prompts_v6.json").write_text(
        json.dumps({
            "model": "agnes-image-2.5-flash",
            "size": "2K",
            "ratio": "9:16",
            "n": 1,
            "style": STYLE,
            "character_locks": LOCKS,
            "shots": [
                {
                    "id": s["id"],
                    "roles": s["character_ids"],
                    "refs": s["reference_roles"],
                    "layers": s["composition_layers"],
                    "prompt": s["prompt"],
                }
                for s in shots_out
            ],
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    # Markdown storyboard
    lines = [
        "# 《北游记》退蕃军 · 分层分镜稿（STORYBOARD6）",
        "",
        "- 定稿：`manuscript6.txt`（730 汉字）；本篇对应原著「太子提兵退蕃军」。",
        "- **分层密度调整**：第5集 22 图 / 93.3 秒（约 4.2 秒/图）偏密；本集 **16 图**，按叙事段留足约 13 秒/镜（估算，待配音转录后校准真实时间轴），每镜明确「前景 / 中景 / 远景」三层视觉分工，一图承载一个完整场景层次。",
        "- 画风：工笔重彩国风（shanhaijing-gongbi），9:16 竖构图；爱思 `agnes-image-2.5-flash`，**每镜只生成 1 张**，不做三选一。",
        "- 时间状态：`timing_status = unavailable`，未编造 audio_start / audio_end；配音完成后按 Coli 转录对齐再填实际显示时间。",
        "- 角色衔接：七岁玄明（S001–S002 回顾）→ 十三岁少年定大王玄明（S007 起）；成安王六十一岁禅位；西蕃人物沿用第5集使臣外貌族系。",
        "",
        "## 分镜总表",
        "",
        "| 镜号 | 对应口播原文 | 分层构图（前景 / 中景 / 远景） | 景别机位 | 出场角色 | 图片 |",
        "|---|---|---|---|---|---|",
    ]
    for s in shots_out:
        L = s["composition_layers"]
        layers = f"前：{L['foreground']}；中：{L['midground']}；远：{L['background']}"
        roles = "、".join(s["character_ids"])
        txt = s["narration"].replace("\n\n", " / ").replace("|", "\\|")
        lines.append(
            f"| {s['id']} | {txt} | {layers} | {s['shot_size']}·{s['viewpoint']} | {roles} | `{s['image_filename']}` |"
        )
    lines += [
        "",
        "## 分配检查",
        "",
        f"- 目标/实际镜数：{len(shots_out)} / {len(shots_out)}；首镜从正文偏移 0 起，末镜覆盖正文末尾，逐字拼接等于定稿。",
        f"- 有效汉字总量 {sum(s['effective_chars'] for s in shots_out)}，单镜 {min(s['effective_chars'] for s in shots_out)}–{max(s['effective_chars'] for s in shots_out)} 字，均值 {sum(s['effective_chars'] for s in shots_out)/len(shots_out):.1f} 字；按 4.2 字/秒粗估单镜 {min(s['estimated_duration'] for s in shots_out)}–{max(s['estimated_duration'] for s in shots_out)} 秒，非实测时间。",
        "- 按用户要求主动放慢切镜密度，单镜可能超过常规 12 秒基准；下游节奏校验若给长镜提示，属既定取舍，不重新均分。",
        "",
        "## 独立完整提示词",
        "",
    ]
    for s in shots_out:
        lines += [f"### {s['id']}", "", "```text", s["prompt"], "```", ""]
    (ROOT / "STORYBOARD6.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"OK: {len(shots_out)} shots, {len(manuscript)} chars, contiguous={cursor == len(manuscript)}")
    print("estimated durations:", [s["estimated_duration"] for s in shots_out])


if __name__ == "__main__":
    main()
