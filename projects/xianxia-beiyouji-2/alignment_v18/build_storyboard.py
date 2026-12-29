#!/usr/bin/env python3
"""Build single-focus storyboard for episode 18 (no layered composition).

Slices manuscript18.txt at exact phrase boundaries; audio timing is anchored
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
    "xuanyuan": "十四岁少年玄元太子（祖师投胎），在武当山修行期间头梳阴阳角髻：头顶左右两侧各梳一个对称上翘的小发髻，形如双角，两髻清晰分明（绝非单个居中发髻，不戴金冠），身穿明黄色团龙纹锦袍配石青滚边，身形清瘦挺拔，眉目沉静而带忧思，绝非幼童、绝非成年男子。",
    "jingluo_wang": "净洛国国王，四十五岁中年君王，面庞敦厚、略微发福、留短须，头戴金色帝王冠，身穿赭红色团龙纹锦袍配玄青滚边，与朱红袍成年玄晃不同。",
    "wuchen": "净洛国文武群臣（赵全、孙越、冯元、王龙、王荣等），文臣青蓝绯袍执笏，武将银甲披袍。",
    "tangbo": "净洛国指挥汤伯，中年武将，银甲罩青蓝战袍，腰悬腰刀，神态忠直刚毅。",
    "huangzhong": "净洛国校尉黄钟，中年武将，银甲罩赭色战袍，执环首刀，短须端肃，与汤伯同袍而不混同。",
    "jinjia": "净洛国金甲将及御林军，金盔金甲罩青蓝战袍，执长戟，队列整肃，古装军容，无现代装备。",
    "chenchun": "樵夫陈春，四十余岁朴实山民，粗褐短衣、束布巾、草鞋，肩挑柴担，面容敦厚。",
    "chuanzou": "净洛国金殿传奏官，青蓝朝服执笏，躬身禀报，恭谨肃立。",
}

ANCHORS = {}

UNIQUENESS = (
    "【角色唯一性硬约束】每幅画面中同一角色只出现一次，严禁出现两位国王、两位太子、两位陈春或两位道士；"
    "明黄袍阴阳角髻十四岁玄元太子、朱红袍成年玄晃、黑龙袍荡魔天尊不得同框；"
    "严禁混入金黄龙袍老国王、七岁太子思音、十二岁太子继昌或藕荷襦裙卖桃女子；"
    "严禁骷髅、白骨、鬼怪形象；严禁画面中出现任何文字、牌匾、榜文、字幕或水印；"
    "山石只画天然青石岩壁，严禁碑石、墓碑、竖立石牌。"
)

INFO = {
    18: ("武当山接太子（第十八集）", "manuscript18.txt", "images18", "image_prompts_v18.json", "character_bible_v18.json"),
}

# 每项：切点短语、视觉锚点、情节摘要、单焦点画面描述、景别、出场角色、参考锚点
SHOTS = {
18: [
    {"cut": "樵夫陈春揭榜要来奏知国王。",
     "visual_anchor": "承接上回：太子随元君往武当山修行，郑才被斩出榜，陈春揭榜欲奏",
     "beat_summary": "承接上回：陈春揭榜，欲奏知国王太子下落",
     "description": "净洛国城门榜牌前，粗褐短衣束布巾、肩挑柴担的中年樵夫陈春回望远处武当青峰，神情笃定，榜牌上不出现任何可读文字。",
     "focus": "揭榜回望武当山的樵夫陈春", "shot_size": "中景", "characters": ["chenchun"], "refs": []},
    {"cut": "揭榜来见我主。",
     "visual_anchor": "国王升殿，传奏说武当山樵夫陈春揭榜来见",
     "beat_summary": "早朝传奏陈春揭榜求见国王",
     "description": "净洛国金殿丹墀下，青蓝朝服执笏的传奏官躬身禀报，赭红团龙锦袍金冠的净洛国王端坐御座凝听。",
     "focus": "丹墀下躬身禀报的传奏官", "shot_size": "中景", "characters": ["chuanzou", "jingluo_wang"], "refs": []},
    {"cut": "曾见太子否？",
     "visual_anchor": "王命宣进，山呼毕，王问陈春曾见太子否",
     "beat_summary": "陈春山呼毕，国王问曾见太子否",
     "description": "净洛国金殿御座前，赭红团龙锦袍金冠的净洛国王抬手发问，粗褐短衣束布巾的樵夫陈春俯首立于丹墀下。",
     "focus": "御座上发问的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "chenchun"], "refs": []},
    {"cut": "特来奏王。",
     "visual_anchor": "陈春奏日前见一人同一道士入武当山去，料是太子，特来奏王",
     "beat_summary": "陈春奏日前见一人同道士入武当山",
     "description": "净洛国金殿丹墀下，粗褐短衣束布巾的樵夫陈春拱手仰奏，神态朴实笃定，身后柴担倚立，御座上国王静听。",
     "focus": "拱手奏报的樵夫陈春", "shot_size": "中近景", "characters": ["chenchun", "jingluo_wang"], "refs": []},
    {"cut": "回来重赏。",
     "visual_anchor": "王命陈春引路，着指挥汤伯、校尉黄钟同五百金甲寻太子，回来重赏",
     "beat_summary": "国王命汤伯黄钟领五百金甲，陈春引路寻太子",
     "description": "净洛国金殿阶前，赭红袍金冠的净洛国王端坐颁旨，银甲青蓝战袍的指挥汤伯与银甲赭袍的校尉黄钟躬身领命，樵夫陈春侍立引路。",
     "focus": "御座上颁旨的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "tangbo", "huangzhong", "chenchun"], "refs": []},
    {"cut": "直往武当山进发。",
     "visual_anchor": "陈春谢恩出朝，同指挥等直往武当山进发",
     "beat_summary": "陈春谢恩，随汤伯等向武当山进发",
     "description": "净洛国通往武当山的山道上，粗褐短衣的樵夫陈春挑柴在前引路，银甲青蓝战袍的汤伯与金甲军紧随其后，山色苍翠。",
     "focus": "挑柴引路径奔武当的陈春", "shot_size": "中广景", "characters": ["chenchun", "tangbo", "jinjia"], "refs": []},
    {"cut": "端然坐在石壁之下。",
     "visual_anchor": "入山见太子头梳阴阳角髻，端然坐于天然石壁之下",
     "beat_summary": "众军入武当山，见阴阳角髻太子端坐天然石壁下",
     "description": "武当山天然青石岩壁下（非石碑），十四岁明黄团龙锦袍的玄元太子头梳阴阳角髻，端然盘坐石上，神色澄静，山气清幽。",
     "focus": "阴阳角髻端坐石壁下的玄元太子", "shot_size": "中景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "默默而坐。",
     "visual_anchor": "众军向前山呼，太子并不发一言，默默而坐",
     "beat_summary": "众军山呼，太子默然不发一言",
     "description": "武当山天然青石岩壁前，十四岁明黄锦袍阴阳角髻的玄元太子闭目默默端坐，银甲青蓝战袍的汤伯与众军躬身山呼于前。",
     "focus": "默然端坐不语的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "tangbo", "jinjia"], "refs": []},
    {"cut": "沙石乱纷纷撒将下来。",
     "visual_anchor": "汤伯命金甲将上前扯太子回朝，霎时天昏地暗狂风大作飞沙走石自北方来",
     "beat_summary": "金甲将上前欲扯太子，骤起狂风飞沙走石",
     "description": "武当山天然石壁前，天色骤然昏暗、狂风卷起漫天黄沙碎石自北方扑来，银甲青蓝战袍的汤伯挥臂急止，金甲将仓皇后退，尘埃蔽目。",
     "focus": "狂风飞沙中挥臂急止的汤伯", "shot_size": "中广景", "characters": ["tangbo", "jinjia"], "refs": []},
    {"cut": "走回朝中。",
     "visual_anchor": "金甲将大惊，同汤伯等抱头掩耳走回朝中",
     "beat_summary": "金甲将汤伯抱头掩耳败退回朝",
     "description": "武当山风沙漫漫的山道上，银甲青蓝战袍的汤伯与金甲将抱头掩耳仓皇退走，黄沙卷石扑面，远处山影昏沉。",
     "focus": "抱头掩耳退走的汤伯", "shot_size": "中景", "characters": ["tangbo", "jinjia"], "refs": []},
    {"cut": "被戏下武当子否？",
     "visual_anchor": "次日国王升殿，汤伯同陈春黄钟入见，王问曾见太子被戏下武当子否",
     "beat_summary": "次日早朝，汤伯陈春黄钟入见，国王问寻太子结果",
     "description": "净洛国金殿御座前，赭红袍金冠的净洛国王端坐发问，银甲青蓝战袍的汤伯、银甲赭袍的黄钟与粗褐短衣的陈春并立丹墀下回禀。",
     "focus": "御座上问话的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "tangbo", "huangzhong", "chenchun"], "refs": []},
    {"cut": "果见太子坐于岩壁之下。",
     "visual_anchor": "汤伯奏臣到武当果见太子坐于岩壁之下",
     "beat_summary": "汤伯奏明确见太子端坐岩壁之下",
     "description": "净洛国金殿丹墀下，银甲青蓝战袍的指挥汤伯躬身拱手禀奏，神色恭谨，赭红袍净洛国王坐听。",
     "focus": "躬身奏报的指挥汤伯", "shot_size": "中近景", "characters": ["tangbo", "jingluo_wang"], "refs": []},
    {"cut": "太子半言不答。",
     "visual_anchor": "汤伯奏金甲将请太子回朝，太子半言不答",
     "beat_summary": "汤伯奏金甲将请太子回朝，太子半言不答",
     "description": "净洛国金殿上，银甲青蓝战袍的汤伯俯首续奏，双手微摊，面露无奈，身侧银甲赭袍的黄钟肃立。",
     "focus": "无奈续奏的指挥汤伯", "shot_size": "中近景", "characters": ["tangbo", "huangzhong"], "refs": []},
    {"cut": "奏知我主。",
     "visual_anchor": "汤伯奏一霎时飞沙走石对面不能见人，臣等只得走回奏知我主",
     "beat_summary": "汤伯奏飞沙走石对面不见人，只得走回",
     "description": "净洛国金殿丹墀前，银甲青蓝战袍的汤伯躬身禀奏风沙骤起之异，身后银甲赭袍黄钟与樵夫陈春静立，殿内肃然。",
     "focus": "丹墀前禀奏风沙之异的汤伯", "shot_size": "中景", "characters": ["tangbo", "huangzhong", "chenchun"], "refs": []},
    {"cut": "排驾接太子回朝。",
     "visual_anchor": "国王命再着陈春引道，同文武群臣带御林军三千排驾接太子回朝",
     "beat_summary": "国王亲命陈春引道，率群臣御林军三千排驾接太子",
     "description": "净洛国金殿御座上，赭红团龙锦袍金冠的净洛国王抬手降旨，决心排驾亲接，殿下文武群臣执笏肃立、金甲御林军列仗。",
     "focus": "抬手降旨排驾的净洛国王", "shot_size": "中景", "characters": ["jingluo_wang", "wuchen", "jinjia"], "refs": []},
    {"cut": "直抵武当山进发。",
     "visual_anchor": "众臣谢恩出朝，次日会齐僚友，陈春为引道官一路直抵武当山",
     "beat_summary": "次日群臣会齐，陈春引道直抵武当山",
     "description": "通往武当山的山道上，粗褐短衣束布巾的樵夫陈春挑柴引路在前，青蓝绯袍文臣与金甲御林军浩荡随行，远峰云起。",
     "focus": "挑柴引道前行的陈春", "shot_size": "中广景", "characters": ["chenchun", "wuchen", "jinjia"], "refs": []},
    {"cut": "有何话说？",
     "visual_anchor": "来到武当山入见太子，山呼毕，太子问劳动众卿远来有何话说",
     "beat_summary": "众臣山呼毕，太子问众卿远来有何话说",
     "description": "武当山天然青石岩壁下，十四岁明黄锦袍阴阳角髻的玄元太子端坐发问，神色平静清明，青蓝绯袍众臣躬身山呼于前。",
     "focus": "端坐发问的阴阳角髻玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "wuchen"], "refs": []},
    {"cut": "特来接千岁车驾回朝。",
     "visual_anchor": "众臣奏领国王旨意，特来接千岁车驾回朝",
     "beat_summary": "众臣奏明奉国王旨意来接千岁车驾回朝",
     "description": "武当山天然岩壁前，青蓝绯袍执笏的文臣赵全出列躬身奏请，十四岁明黄锦袍阴阳角髻的玄元太子端坐静听。",
     "focus": "出列躬身奏请回朝的文臣", "shot_size": "中景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "可不自取其罪乎？",
     "visual_anchor": "太子答未离国则可，今慕道忘佛法归俗，一念不静自取其罪",
     "beat_summary": "太子言既已慕道，归俗恐自取其罪",
     "description": "武当山天然青石岩壁下，十四岁明黄团龙锦袍阴阳角髻的玄元太子端坐正色开言，神色澄澈坚定，云气澹荡。",
     "focus": "正色明志的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "先蒙不孝。",
     "visual_anchor": "众臣奏人子出家学道先蒙不孝",
     "beat_summary": "众臣以人子出家先蒙不孝相劝",
     "description": "武当山岩壁前，青蓝绯袍执笏的文臣俯身恳切进言，十四岁明黄锦袍阴阳角髻的玄元太子静坐于一侧。",
     "focus": "俯身进言的青袍文臣", "shot_size": "中近景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "昼夜忧心。",
     "visual_anchor": "众臣奏国主老矣又无再裔即位，昼夜忧心",
     "beat_summary": "众臣痛陈国主年老无嗣、昼夜忧心",
     "description": "武当山岩壁下，青蓝绯袍文臣双手执笏、眉宇忧切地陈情，十四岁明黄锦袍阴阳角髻的玄元太子垂目端坐倾听。",
     "focus": "忧切陈情的青袍文臣", "shot_size": "中景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "又何人可为嗣位之主乎？",
     "visual_anchor": "众臣奏倘有危时何人披麻执杖、何人可为嗣位之主",
     "beat_summary": "众臣问危时谁披麻执杖、谁承嗣位",
     "description": "武当山天然岩壁前，青蓝绯袍执笏的文臣昂首恳切发问，神色沉痛，十四岁明黄锦袍阴阳角髻的玄元太子静坐不语。",
     "focus": "沉痛发问的青袍文臣", "shot_size": "中近景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "众口之公谈乎？",
     "visual_anchor": "众臣虑太子受卿啄之议论、众口之公谈，学道未成不幸名先成",
     "beat_summary": "众臣忧太子受物议，不幸之名先成",
     "description": "武当山岩壁下，青蓝绯袍文臣执笏垂首恳劝，语重心长，十四岁明黄锦袍阴阳角髻的玄元太子默然端坐。",
     "focus": "执笏恳劝的青袍文臣", "shot_size": "中景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "乞千岁参详参详。",
     "visual_anchor": "众臣自称千岁赤子，不敢匿过，乞千岁参详参详",
     "beat_summary": "众臣自称赤子不敢匿过，乞太子参详",
     "description": "武当山天然青石岩壁前，青蓝绯袍众臣齐齐躬身执笏恳请，十四岁明黄锦袍阴阳角髻的玄元太子端坐凝思。",
     "focus": "躬身恳请的文武群臣", "shot_size": "中景", "characters": ["wuchen", "xuanyuan"], "refs": []},
    {"cut": "父王无子即位我亦知此久矣。",
     "visual_anchor": "太子闻言忍不住腮边下泪，言父王无子即位我已知之久矣",
     "beat_summary": "太子闻言落泪，言久知父王无子之痛",
     "description": "武当山天然青石岩壁下，十四岁明黄团龙锦袍阴阳角髻的玄元太子腮边垂泪、目光柔和而坚定，双手轻合，山风微拂衣袖。",
     "focus": "腮边下泪的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "卿等请回朝罢。",
     "visual_anchor": "太子引师言父王今岁当生一子即位，令众卿回奏勿忧请回朝",
     "beat_summary": "太子述师父预言今岁当生一子，请众卿回奏勿忧",
     "description": "武当山岩壁前，十四岁明黄锦袍阴阳角髻的玄元太子抬手温言劝慰，神情安定，身侧青烟澹荡，众臣俯首静听。",
     "focus": "温言劝慰的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "wuchen"], "refs": []},
    {"cut": "不能顾父母之劬劳乎？",
     "visual_anchor": "太子言既出家安有再入朝之理，为臣为子尽忠尚不能尽孝",
     "beat_summary": "太子明志既出家不再入朝，尽忠难兼尽孝",
     "description": "武当山天然青石岩壁下，十四岁明黄锦袍阴阳角髻的玄元太子端坐正色，神志决然，单焦点突出清净道心。",
     "focus": "端坐明志不再入朝的玄元太子", "shot_size": "中近景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "亦不能保其议论也。",
     "visual_anchor": "太子言倘得天从人愿他日入道父母皆为佛，事由天定难保议论",
     "beat_summary": "太子言他日入道父母皆佛，否则事由天定",
     "description": "武当山岩壁前，十四岁明黄锦袍阴阳角髻的玄元太子双手合掌仰望云天，神色虔诚澄明，山色清宁。",
     "focus": "合掌仰愿的玄元太子", "shot_size": "中景", "characters": ["xuanyuan"], "refs": []},
    {"cut": "亦赖卿等辅政。",
     "visual_anchor": "太子嘱众卿作速回朝尽忠辅主，他日母弟长成嗣位亦赖辅政",
     "beat_summary": "太子嘱众臣回朝尽忠辅主，他日辅佐嗣位幼弟",
     "description": "武当山青石岩壁下，十四岁明黄锦袍阴阳角髻的玄元太子抬手嘱托，语气温厚郑重，青蓝绯袍众臣躬身领训。",
     "focus": "抬手嘱托的玄元太子", "shot_size": "中景", "characters": ["xuanyuan", "wuchen"], "refs": []},
    {"cut": "且听下回分解。",
     "visual_anchor": "众臣见太子立意出家，只得拜辞回朝，不知后来如何留悬念",
     "beat_summary": "众臣拜辞回朝，太子立志出家留悬念",
     "description": "武当山山道上，青蓝绯袍文武群臣与金甲御林军回身拜辞、缓缓下山，远处天然岩壁下明黄锦袍阴阳角髻的玄元太子静坐如初，云气缭绕留悬念。",
     "focus": "拜辞下山的文武群臣", "shot_size": "中广景", "characters": ["wuchen", "jinjia", "xuanyuan"], "refs": []},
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
    ap.add_argument("--ep", type=int, required=True, choices=[18])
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
            "note": "承接第17集：太子由斗母元君携往武当山拜师修行，头梳阴阳角髻、明黄团龙锦袍；陈春揭榜引汤伯黄钟五百金甲寻太子，狂风飞沙退回；国王再率文武群臣御林军三千排驾来接，太子落泪明志不肯归俗，众臣拜辞回朝。单主体一焦点，不分层。",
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
