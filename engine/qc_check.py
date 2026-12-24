#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
qc_check.py — 章节自动化质检（2026-12-24 防硬伤宽容版）
================================================================
用法：
  python engine/qc_check.py                     # 质检 02_正文/ 下全部章节
  python engine/qc_check.py 001 015             # 质检指定章号区间
  python engine/qc_check.py --file 第003章_x.md # 质检单个文件
  python engine/qc_check.py --fix ...           # 先自动清洗格式再质检
  python engine/qc_check.py --relax ...         # 放开字数上限（仅修复改写；硬伤仍 <2200 FAIL）
  python engine/qc_check.py --book <书目> ...   # 指定 books/ 下书目
  python engine/qc_check.py --book <书目> --regress  # 回归（全卷前15章不误伤）
  python engine/qc_check.py --book <书目> --variant v0 001 015  # 指定正文变体（见 book_config variants）
  python engine/qc_check.py --book <书目> --footer-only 001 015   # 仅刷新章末【稿尾】字数（QC 保持 ?）
  # 质检后自动写章末两行：【稿尾】N字·质检：PASS|FAIL + 【QC明细】时间·硬伤·WARN（--no-stamp 关闭）

【仅 4 类硬伤 FAIL，其余一律 WARN 不阻断】
  ① F12 整段完全重复 + 短句相似度>0.90（相邻段首尾雷同仅 WARN）
  ② 字数 < word_hard_min（默认 2200）
  ③ F05/F14/F31/F33/F34 AI 毒点词（命中即 FAIL）
  ③b F2 台词报年份（命中即 FAIL）
  ④ F07/F35/F38 时代穿帮 / 底牌泄露 / 设定冲突

以下原硬性门禁已降级为 WARN（不阻断）：
  [F1]  大纲腔破折号：整章 "——" > 1 次（唯一合法：对话被打断）
  [F2]  台词报年份：对话引号内出现 "200X年" 上帝视角年份台词
  [F3]  台词硬科普：台词内技术名词密度过高（>=3个技术词且超40字）
  [F4]  AI机械排比：同章出现 >=2 组"A跑通，B跑通，C跑通"式三连排比
  [F5]  黑名单AI口癖：单章累计 > 2 次（与此同时/总而言之/不仅如此/眼神中闪过一丝/嘴角微微上扬/未来可期/拉开了序幕/才刚刚开始 等）
  [F6]  跨章开头雷同：区间模式下相邻3章开头前30字句式雷同
  [F7]  2006跨时代禁词：微信/扫码/二维码/网约车/外卖平台/智能手机/云盘 等
  [F8]  超长段落：单一段落 > 120 字（手机端呼吸感）
  [F9]  违禁词：偷电/窃电/私接电线/妈的/傻逼 等平台和谐词
  [F10] Markdown残留：正文出现 ** # * - 等格式符号（标题行除外）
  [F11] 英文引号：正文出现英文半角引号
  [F12] 段落复读：相邻段落开头/结尾25字相同 + 全章任意两段整段重复（防复制粘贴残留）
  [F13] 字数：硬伤 < word_hard_min(2200) FAIL；低于 word_min(2500) WARN=质检仍合格；
        执笔阶段 AG 自测应 ≥ word_draft_min(3200)，<3000 禁止宣称完稿（见 AGENTS/chapter-writer）
  [F14] 口水词零容忍：经验炸开/瞬间炸开/惊为天人/降维打击/名场面/金手指升级引擎启动（出现即FAIL）
  [F15] 设定口径零容忍：物理闭锁/一级UPS/二级UPS/三级UPS/三级充电/充电铁律/毒舌/宿主，（电力四档三回路口径与Zero机器质感，出现即FAIL）
  [F16] 报幕腔（AI味客观指标）：连续>=5句流水账（主语开头+12~30字+无引号）或 全章句长标准差<=5且句数>=30（句子高度均匀=机器味）
  [F17] 五感密度：感官词命中 < 1.0 次/千字 且对话占比<50%（这章几乎没有感官细节=说明文体）
  [F18] 生活场景密度：生活词（泡面/烧烤/大排档/夜宵/逛街等）< 1.0 次/千字（每章至少一个吃饭喝酒娱乐的生活beat）
  [F19] 章末钩子：末100字出现泄气模式（看着窗外/阳光洒下/心里踏实）或无正面钩子词（无悬念/危机/突发）
  [F20] 涉敏公司名：NVIDIA/中芯国际/台积电/海思/华为等真实公司全称须代称，出现即FAIL
  [F21] Zero人格化：Zero+情绪动词（笑/叹/挑眉等）组合出现即FAIL（前期纯机器质感）
  [F22] 三章开头滑窗：与前两章开头前30字雷同即FAIL（原F6升级）
  [F23] 错字'缀学'（应为辍学）零容忍
  [F24] 言情套路词（仅扫旁白，剔除双引号内台词）：脸红/心跳/烫手/耳根发烫等出现即FAIL
  [F25] 标题层油腻称呼：# 标题行出现岳父/老婆/媳妇即FAIL（八字没一撇禁称）
  [F26] 生活名词防刷词：单章同一计数区生活名词>=3 FAIL；近3章同词累计>=4 WARN（剧情锚点豁免）
  [F27] 切入随手机房物理掩护：切入动作前150字内无反锁/拉帘/确认无人等掩护词 FAIL（铁律1硬化）
  [F28] 旁白破折号：含——的段落必须含全角引号且——落在引号内（对话打断），纯旁白用—— FAIL
  [F29] 正文日期单调性：跨章正文日期须单调递增/持平（回溯词豁免，无日期章继承上一章）
  F1~F11、F13 字数偏短(>=2200 且 <word_min)、F15~F32、F36~F39、起手词复读等 → 仅 WARN

  python engine/qc_check.py --style ...    # 文风体检（不判 FAIL）
  python engine/qc_check.py --regress      # 回归测试

【纪律】qc 只兜底硬伤与部分 WARN；采访体/口号对白/脑内PPT/分镜链须在写前八栏规划卡锁死（skills/prewrite_plan_card.md），禁止指望 qc 洗成人味。
"""
import copy
import os
import re
import sys
import difflib

from chapter_meta import format_qc_console_suffix, parse_chapter_file, stamp_chapter_file

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS_DIR = os.path.join(ROOT, "books")
BOOK_SLUG = None
TEXT_DIR = ""
CORE_DIR = ""


def list_book_slugs():
    if not os.path.isdir(BOOKS_DIR):
        return []
    return [
        n
        for n in sorted(os.listdir(BOOKS_DIR))
        if not n.startswith("_") and os.path.isdir(os.path.join(BOOKS_DIR, n))
    ]


def resolve_book_slug(slug):
    if not slug:
        slugs = list_book_slugs()
        if not slugs:
            raise FileNotFoundError("books/ 下无书目：请复制 books/_template 或 init_new_book")
        if len(slugs) == 1:
            return slugs[0]
        raise FileNotFoundError("存在多本书，请用 --book 指定其一：" + "、".join(slugs))
    direct = os.path.join(BOOKS_DIR, slug)
    if os.path.isdir(direct):
        return os.path.basename(direct)
    for name in sorted(os.listdir(BOOKS_DIR)):
        if name.startswith("_"):
            continue
        if name.startswith(slug) or slug in name:
            return name
    raise FileNotFoundError("未找到书目: %s" % slug)


def set_book(slug=None, variant=None):
    global BOOK_SLUG, TEXT_DIR, CORE_DIR, CFG
    global DASH_LIMIT, YEAR_PAT, PROP_WORDS, AI_BLACKLIST, ANACHRONISM
    global BANNED, DIALOGUE_ANACHRONISM, CRUTCH, SETTING_VIOLATION, SENSE_WORDS, LIFE_WORDS
    global LIFE_BUCKETS, EXEMPT_WORDS, PHYS_COVER_WORDS, ENTRY_PAT, FLASHBACK_WORDS
    global DATE_PAT, ACT_ACTION_WORDS, ACT_SYS_WORDS, ENDING_NEG, ENDING_HOOK
    global SENSITIVE_COMPANY, ROMANCE_TIRSE, PARA_LIMIT, WORD_MIN, WORD_MAX, WORD_HARD_MIN
    global LIFE_FLOOD_FAIL, LIFE_FLOOD_WARN, LIFE_WINDOW, ACT_ACT_RATIO, AI_TELLS
    global SANDWICH_MIN, SANDWICH_WARN, SANDWICH_MAXLEN, SANDWICH_ACTIONS, DRAMA_BLACKLIST, AGENDA_PARALLEL_PAT
    global NEGOTIATION_MENU_PAT, STAGE_BIZ_PAT
    global SPEECH_LIST_PAT, SHORT_ASSERT_PAT, REPEAT_RHET_PAT, META_LEAK, SECRET_TERMS, UNAWARE
    global ACT_SYS_RATIO, HUMANIZER_SLOP_PATS
    BOOK_SLUG = resolve_book_slug(slug)
    base = os.path.join(BOOKS_DIR, BOOK_SLUG)
    TEXT_DIR = os.path.join(base, "02_正文")
    CORE_DIR = os.path.join(base, "00_核心设定")
    CFG = load_book_config()
    if variant:
        sub = (CFG.get("variants") or {}).get(variant, {}).get("body_subdir")
        if sub:
            TEXT_DIR = os.path.join(base, sub)
    _bind_cfg_globals()



DEFAULT_BOOK_CONFIG = {
    "thresholds": {"word_min": 2500, "word_max": 999999, "word_hard_min": 2200, "dash_limit": 1, "para_limit": 99999},
    "f05": {"ai_blacklist": []},
    "f07": {"anachronism": [], "dialogue_anachronism": []},
    "f09": {"banned": []},
    "f14": {"crutch": []},
    "f15": {"setting_violation": []},
    "f17": {"sense_words": {"视": [], "听": [], "嗅": [], "触": [], "味": []}},
    "f18": {"life_words": []},
    "f19": {"ending_neg": [], "ending_hook": []},
    "f20": {"sensitive_company": []},
    "f24": {"romance_tirse": []},
    "f26": {"life_buckets": [], "exempt_words": [], "single_chapter_fail": 8, "window_chapters": 3, "window_warn": 4},
    "f27": {"entry_pattern": "切入机房|踏入机房", "phys_cover_words": ["反锁", "拉帘", "确认无人"]},
    "f29": {"flashback_words": ["回忆", "当年"]},
    "f30": {"action_words": [], "sys_words": [], "act_ratio": 1.5, "sys_ratio": 0.8},
    "f31": {"ai_tells": []},
    "f32": {"min_run": 4, "warn_run": 3, "max_para_len": 80, "action_fragments": ["按", "走"]},
    "f33": {
        "blacklist": [],
        "speech_list_pattern": "第[一二三四五六七八九十]+",
        "short_assert_pattern": "$^",
        "repeat_rhetoric_pattern": "$^",
    },
    "f34": {"meta_leak_blacklist": []},
    "f35": {"secret_terms": [], "unaware_characters": []},
    "f36": {"max_short": 2, "exempt_quotes": ["喂", "嗯", "对", "行", "好"]},
    "f37": {"gap": 2, "anchor_pattern": "^(凌晨|上午|下午|傍晚|晚上|夜里|深夜)?[零一二三四五六七八九十0-9]{1,3}[点时]"},
    "f38": {"fact_conflict_patterns": []},
    "f39": {
        "enabled": False,
        "anchor_pattern": "天亮前",
        "night_prefix": ["深夜", "凌晨"],
        "day_prefix": ["上午", "下午", "傍晚"],
        "day_rollover_word": "天亮前",
        "day_rollover_hour": 6,
        "cross_night_skip_hours": 2,
    },
    "voice_repeat": {"enabled": False, "max_repeat": 1},
    "voice_openers": {},
    "split_chapter": {},
    "accounting_stage": {"current_stage": "grassroots"},
}


def _fill_config_defaults(cfg):
    if not isinstance(cfg, dict):
        cfg = {}
    out = copy.deepcopy(cfg)
    def fill(dst, defaults):
        for k, v in defaults.items():
            if k not in dst:
                dst[k] = copy.deepcopy(v)
            elif isinstance(v, dict) and isinstance(dst.get(k), dict):
                fill(dst[k], v)
    fill(out, DEFAULT_BOOK_CONFIG)
    return out

# ── 单书配置加载（books/*/00_核心设定/book_config.yaml）──
def load_book_config():
    import json
    raw = None
    cfg_path = os.path.join(CORE_DIR, "book_config.yaml")
    if os.path.exists(cfg_path):
        try:
            import yaml
            with open(cfg_path, encoding="utf-8") as f:
                raw = yaml.safe_load(f)
        except ImportError:
            pass
    if raw is None:
        cfg_json = os.path.join(CORE_DIR, "book_config.json")
        if os.path.exists(cfg_json):
            with open(cfg_json, encoding="utf-8") as f:
                raw = json.load(f)
    if raw is None:
        raise FileNotFoundError("book_config.yaml/.json 未找到: " + CORE_DIR)
    return _fill_config_defaults(raw)


def _bind_cfg_globals():
    global DASH_LIMIT, YEAR_PAT, PROP_WORDS, AI_BLACKLIST, ANACHRONISM
    global BANNED, DIALOGUE_ANACHRONISM, CRUTCH, SETTING_VIOLATION, SENSE_WORDS, LIFE_WORDS
    global LIFE_BUCKETS, EXEMPT_WORDS, PHYS_COVER_WORDS, ENTRY_PAT, FLASHBACK_WORDS
    global DATE_PAT, ACT_ACTION_WORDS, ACT_SYS_WORDS, ENDING_NEG, ENDING_HOOK
    global SENSITIVE_COMPANY, ROMANCE_TIRSE, PARA_LIMIT, WORD_MIN, WORD_MAX, WORD_HARD_MIN
    global LIFE_FLOOD_FAIL, LIFE_FLOOD_WARN, LIFE_WINDOW, ACT_ACT_RATIO, AI_TELLS
    global SANDWICH_MIN, SANDWICH_WARN, SANDWICH_MAXLEN, SANDWICH_ACTIONS, DRAMA_BLACKLIST, AGENDA_PARALLEL_PAT
    global NEGOTIATION_MENU_PAT, STAGE_BIZ_PAT
    global SPEECH_LIST_PAT, SHORT_ASSERT_PAT, REPEAT_RHET_PAT, META_LEAK, SECRET_TERMS, UNAWARE
    global ACT_SYS_RATIO, HUMANIZER_SLOP_PATS
    th = CFG.get("thresholds", {})
    f05 = CFG.get("f05", {})
    f07 = CFG.get("f07", {})
    f09 = CFG.get("f09", {})
    f14 = CFG.get("f14", {})
    f15 = CFG.get("f15", {})
    f17 = CFG.get("f17", {})
    f18 = CFG.get("f18", {})
    f19 = CFG.get("f19", {})
    f20 = CFG.get("f20", {})
    f24 = CFG.get("f24", {})
    f26 = CFG.get("f26", {})
    f27 = CFG.get("f27", {})
    f29 = CFG.get("f29", {})
    f30 = CFG.get("f30", {})
    f31 = CFG.get("f31", {})
    f32 = CFG.get("f32", {})
    f33 = CFG.get("f33", {})
    f34 = CFG.get("f34", {})
    f35 = CFG.get("f35", {})
    DASH_LIMIT = th.get("dash_limit", 1)
    YEAR_PAT = re.compile(r"(19|20)\d{2}\s*年")
    PROP_WORDS = ["拉链", "名片", "领子", "扣子", "文件袋", "老花镜", "巡检表"]
    AI_BLACKLIST = f05.get("ai_blacklist", [])
    ANACHRONISM = f07.get("anachronism", [])
    DIALOGUE_ANACHRONISM = f07.get("dialogue_anachronism", [])
    BANNED = f09.get("banned", [])
    CRUTCH = f14.get("crutch", [])
    SETTING_VIOLATION = f15.get("setting_violation", [])
    SENSE_WORDS = f17.get("sense_words", {})
    LIFE_WORDS = f18.get("life_words", [])
    LIFE_BUCKETS = f26.get("life_buckets", [])
    EXEMPT_WORDS = f26.get("exempt_words", [])
    PHYS_COVER_WORDS = f27.get("phys_cover_words", [])
    ENTRY_PAT = re.compile(f27.get("entry_pattern", "切入机房"))
    FLASHBACK_WORDS = f29.get("flashback_words", [])
    DATE_PAT = re.compile(r"(?<!\d)(19|20)\d{2}年\d{1,2}月\d{1,2}日")
    ACT_ACTION_WORDS = f30.get("action_words", [])
    ACT_SYS_WORDS = f30.get("sys_words", [])
    ENDING_NEG = f19.get("ending_neg", [])
    ENDING_HOOK = f19.get("ending_hook", [])
    SENSITIVE_COMPANY = f20.get("sensitive_company", [])
    ROMANCE_TIRSE = f24.get("romance_tirse", [])
    PARA_LIMIT = th.get("para_limit", 99999)
    WORD_MIN = th.get("word_min", 2500)
    WORD_MAX = th.get("word_max", 999999)
    WORD_HARD_MIN = th.get("word_hard_min", 2200)
    LIFE_FLOOD_FAIL = f26.get("single_chapter_fail", 8)
    LIFE_FLOOD_WARN = f26.get("window_warn", 4)
    LIFE_WINDOW = f26.get("window_chapters", 3)
    ACT_ACT_RATIO = f30.get("act_ratio", 1.5)
    AI_TELLS = f31.get("ai_tells", [])
    SANDWICH_MIN = f32.get("min_run", 4)
    SANDWICH_WARN = f32.get("warn_run", 3)
    SANDWICH_MAXLEN = f32.get("max_para_len", 80)
    SANDWICH_ACTIONS = f32.get("action_fragments", [])
    DRAMA_BLACKLIST = f33.get("blacklist", [])
    SPEECH_LIST_PAT = re.compile(f33.get("speech_list_pattern") or "$^")
    SHORT_ASSERT_PAT = re.compile(f33.get("short_assert_pattern") or "$^")
    REPEAT_RHET_PAT = re.compile(f33.get("repeat_rhetoric_pattern") or "$^")
    AGENDA_PARALLEL_PAT = re.compile(f33.get("agenda_parallel_pattern") or "$^")
    NEGOTIATION_MENU_PAT = re.compile(f33.get("negotiation_menu_pattern") or "$^")
    STAGE_BIZ_PAT = re.compile(f33.get("stage_biz_pattern") or "$^")
    META_LEAK = f34.get("meta_leak_blacklist", [])
    SECRET_TERMS = f35.get("secret_terms", [])
    UNAWARE = f35.get("unaware_characters", [])
    ACT_SYS_RATIO = f30.get("sys_ratio", 0.8)
    HUMANIZER_SLOP_PATS = [
        ("闪过一丝", re.compile("闪过一丝")),
        ("微不可察", re.compile("微不可察")),
        ("涌起一阵", re.compile("涌起一阵")),
        ("仿佛凝固", re.compile("仿佛凝固")),
        ("序幕腔", re.compile("拉开了.*序幕")),
        ("不仅而且", re.compile("不仅.*而且")),
        ("这个年轻人", re.compile("这个年轻人")),
        ("眼前的青年", re.compile("眼前的青年")),
        ("戏精引号", re.compile(r"所谓的[\u201c\u0022]")),
        ("空防·炫技", re.compile("不是炫技")),
        ("空防·显摆", re.compile("不是(在秀|卖弄|显摆|装腔)")),
        ("空防·旁白", re.compile("不是[\u4e00-\u9fff]{2,10}[，,]\s*是怕")),
        ("仪式·不谈价", re.compile("不上菜不谈价")),
    ]

CFG = None
try:
    set_book(None)
except FileNotFoundError:
    pass  # 仅 engine 仓、尚未开书时允许导入；运行 qc 须 --book 或先建书目

CN_CHAR = re.compile(r"[\u4e00-\u9fff]")
PARA_SPLIT = re.compile(r"\n\s*\n")


def strip_title_lines(text):
    """纯正文：去掉 # 标题行与【稿尾】行。"""
    _, body, _ = parse_chapter_file(text)
    return body


def split_dialogues(body):
    return re.findall(r"“([^”]{4,})”", body)


def check_dashes(body):
    cnt = body.count("——")
    hits = []
    for i, ln in enumerate(body.splitlines(), 1):
        n = ln.count("——")
        if n:
            hits.append((i, n, ln.strip()[:40]))
    return cnt, hits


def check_year_in_dialogue(dialogues):
    hits = []
    for d in dialogues:
        for m in YEAR_PAT.finditer(d):
            hits.append(d[max(0, m.start() - 12):m.end() + 12])
    return hits


def check_tech_dense_dialogue(dialogues):
    hits = []
    for d in dialogues:
        if len(d) > 40 and d.count("，") >= 4 and d.count("。") <= 1:
            hits.append(d[:50])
    return hits


def check_parallel(body):
    """F4: 机械排比——检测同章 >=2 组三连排比（X、Y、Z 同构短句）"""
    hits = []
    paras = [p.strip() for p in PARA_SPLIT.split(body) if len(p.strip()) > 15]
    for p in paras:
        # 找 "……，……，……" 三个以上同构分句（每句8~14字、以相同动词/名词收尾）
        parts = re.split(r"[，,；;]", p)
        if len(parts) >= 4:
            for trio in zip(parts, parts[1:], parts[2:]):
                lens = [len(t.strip()) for t in trio]
                if all(8 <= l <= 14 for l in lens) and len(set(lens)) <= 1:
                    hits.append(p[:40])
                    break
    return hits


def check_ai_blacklist(body):
    hits = []
    for t in AI_BLACKLIST:
        c = body.count(t)
        if c:
            hits.append((t, c))
    return hits


def check_anachronism(body):
    return [(w, body.count(w)) for w in ANACHRONISM if w in body]


def check_dialogue_anachronism(body):
    dlg = "".join(split_dialogues(body))
    return [(w, dlg.count(w)) for w in (DIALOGUE_ANACHRONISM or []) if w in dlg]


def check_long_paragraphs(body):
    hits = []
    for i, p in enumerate(PARA_SPLIT.split(body), 1):
        p = p.strip()
        if len(CN_CHAR.findall(p)) > PARA_LIMIT:
            hits.append((i, len(CN_CHAR.findall(p)), p[:30]))
    return hits



def check_full_dup_paragraphs(body):
    """F12 硬伤：全章任意两段整段完全相同"""
    paras = [p.strip() for p in PARA_SPLIT.split(body) if len(p.strip()) > 20]
    dup = []
    seen = {}
    for i, p in enumerate(paras):
        if p in seen:
            dup.append((f"第{seen[p]+1}段↔第{i+1}段整段重复", p[:30]))
        else:
            seen[p] = i
    return dup


def check_adjacent_dup_paragraphs(body):
    """相邻段首尾25字雷同 → WARN"""
    paras = [p.strip() for p in PARA_SPLIT.split(body) if len(p.strip()) > 20]
    dup = []
    for a, b in zip(paras, paras[1:]):
        if len(a) > 15 and (a[:25] == b[:25] or a[-25:] == b[-25:]):
            dup.append((a[:30], b[:30]))
    return dup


def check_short_sentence_similarity(body):
    """F12增强：短句相似度检测——跨段任意两句>=15字相似度>0.75即判重复（同段内跳过）"""
    import re as _re
    paras = [p.strip() for p in PARA_SPLIT.split(body) if p.strip()]
    sents = []
    for pi, p in enumerate(paras):
        for s in _re.split(r"[。！？]", p):
            s = s.strip()
            if len(_re.findall(r"[\u4e00-\u9fff]", s)) >= 15:
                sents.append((pi, s))
    dups = []
    for i in range(len(sents)):
        for j in range(i+1, len(sents)):
            if sents[i][0] == sents[j][0]:
                continue
            if sents[i][1] == sents[j][1]:
                continue
            if abs(sents[i][0] - sents[j][0]) < 2:
                continue
            ratio = difflib.SequenceMatcher(None, sents[i][1], sents[j][1]).ratio()
            if ratio > 0.75:
                if ratio > 0.99:
                    dups.append((sents[i][1][:40], sents[j][1][:40], round(ratio, 2), "FAIL"))
                else:
                    dups.append((sents[i][1][:40], sents[j][1][:40], round(ratio, 2), "WARN"))
    return dups


def check_prop_repetition(body):
    """F40: 高频道具词复读检测——单个道具/微动作词出现>=4次即WARN"""
    hits = []
    for w in PROP_WORDS:
        c = body.count(w)
        if c >= 4:
            hits.append((w, c))
    return hits



def check_humanizer_slop(body):
    """H01_humanizer_slop：Humanizer-zh 去 AI 腔软扫描（WARN）"""
    hits = []
    for label, pat in HUMANIZER_SLOP_PATS:
        if pat.search(body):
            hits.append(label)
    return hits


def check_crutch(body):
    """F14: 口水词零容忍（出现即FAIL）"""
    return [(w, body.count(w)) for w in CRUTCH if w in body]


def check_setting_violation(body):
    """F15: 设定口径零容忍（电力四档三回路口径 + Zero机器质感，出现即FAIL）"""
    return [(w, body.count(w)) for w in SETTING_VIOLATION if w in body]


def check_bulletin(body):
    """F16: 报幕腔客观检测——S1任一段落内连续流水句链>=5 或 S2全章句长标准差<=5（机器味标志）"""
    import statistics
    # S1: 段落内连续流水句链（主语开头+12~30字+无引号）——跨段有对话穿插不算
    chain = best = 0
    for para in PARA_SPLIT.split(body):
        sents = [s.strip() for s in re.split(r"[。！？…]+", para) if len(s.strip()) >= 6]
        chain = 0
        for s in sents:
            if re.match(r"^(他|她|林烨|王大龙|周总工|Zero|系统)", s) and 12 <= len(s) <= 30 and "“" not in s:
                chain += 1
                best = max(best, chain)
            else:
                chain = 0
    # S2: 句长均匀度（句子高度一样长=机器味的客观标志）
    sents_all = [s.strip() for s in re.split(r"[。！？…]+", body) if len(s.strip()) >= 6]
    lens = [len(s) for s in sents_all]
    std = statistics.pstdev(lens) if len(lens) >= 2 else 0
    uniform = len(lens) >= 30 and std <= 5
    return (best >= 5, uniform, best, round(std, 1))


def check_sense_density(body, words):
    """F17: 五感密度 = 感官词命中 / 千字，< 2.5 次/千字 FAIL"""
    hits = 0
    for group in SENSE_WORDS.values():
        for w in group:
            hits += body.count(w)
    per_k = hits / (words / 1000) if words else 0
    return round(per_k, 2), hits


def style_report(body, words):
    """--style 文风体检报告（不判FAIL，供人工参考）"""
    import statistics
    sents = [s.strip() for s in re.split(r"[。！？…]+", body) if len(s.strip()) >= 6]
    lens = [len(s) for s in sents]
    short = sum(1 for l in lens if l < 15)
    long_ = sum(1 for l in lens if l > 30)
    dlg_text = "".join(re.findall(r"“([^”]+)”", body))
    dialog_chars = len(CN_CHAR.findall(dlg_text))
    per_k, hits = check_sense_density(body, words)
    _, _, chain, std = check_bulletin(body)
    return {
        "句数": len(sents),
        "平均句长": round(sum(lens) / len(lens), 1) if lens else 0,
        "句长标准差": std,
        "短句(<15字)占比": f"{short / len(lens) * 100:.0f}%" if lens else "-",
        "长句(>30字)占比": f"{long_ / len(lens) * 100:.0f}%" if lens else "-",
        "对话字数占比": f"{dialog_chars / words * 100:.0f}%" if words else "-",
        "五感密度(次/千字)": per_k,
        "报幕链最长": chain,
    }


def check_zero_persona(body):
    """F21: Zero 人格化（前期纯机器质感，检测 Zero+情绪动词组合）"""
    hits = []
    for m in re.finditer(r"Zero[^，。！？]{0,8}(?:笑|叹|挑|眨|歪|哼|撇|眯|委屈|得意|开心|难过|生气|撅)", body):
        hits.append(m.group(0)[:20])
    return hits


def check_life_density(body, words):
    """F18: 生活场景密度 = 生活词命中 / 千字，< 2.0 次/千字 FAIL（无烟火气）"""
    hits = sum(body.count(w) for w in LIFE_WORDS)
    per_k = hits / (words / 1000) if words else 0
    return round(per_k, 2), hits


def check_life_word_flood(body, words, chapters=None):
    """F26: 生活名词防刷词——单章同一计数区词>=3 FAIL；近3章同词累计>=4 WARN（豁免区不计数）"""
    hot = {w: body.count(w) for w in LIFE_BUCKETS if body.count(w) >= 3}
    warns = []
    if chapters:
        for w in LIFE_BUCKETS:
            tot = body.count(w) + sum(chapters[c].count(w) for c in chapters)
            if tot >= 4:
                warns.append(f"{w} 近3章累计{tot}次")
    return hot, warns


def check_room_entry_cover(body):
    """F27: 切入随手机房前后150字内须有物理掩护动作（绝密铁律1硬化）"""
    hits = []
    for m in ENTRY_PAT.finditer(body):
        win = body[max(0, m.start() - 150):m.end()]
        if not any(c in win for c in PHYS_COVER_WORDS):
            hits.append(body[max(0, m.start() - 30):m.end() + 10].replace(chr(10), " ")[:40])
    return hits


def check_dash_dialogue(body):
    """F28: 含——的段落必须含全角引号且——落在引号内（对话打断）；纯旁白用—— FAIL"""
    hits = []
    for para in PARA_SPLIT.split(body):
        if "——" not in para:
            continue
        if not re.search(r"“[^”]*——|——[^”]*”", para):
            hits.append(para.strip()[:40])
    return hits


def check_date_monotonic(chapters):
    """F29: 正文日期单调递增（同日推进合法，回溯词豁免；无日期章继承上一章）"""
    import datetime
    prev = None
    issues = []
    for no, body_text in chapters:
        dates = []
        for m in DATE_PAT.finditer(body_text):
            ctx = body_text[max(0, m.start() - 20):m.end() + 20]
            if not any(f in ctx for f in FLASHBACK_WORDS):
                dates.append(m.group(0))
        if not dates:
            continue
        cur = datetime.datetime.strptime(dates[0], "%Y年%m月%d日").date()
        if prev is not None and cur < prev:
            issues.append(f"第{no}章日期 {cur} 早于上一章 {prev}（日期倒流）")
        prev = cur
    return issues


def check_ai_tell(body):
    """F31: AI心理翻译腔黑名单——命中即FAIL"""
    return [w for w in AI_TELLS if w in body]

def check_sandwich(body):
    """F32: 机械三明治动作切片——连续N段呈“短台词+碎片动作+短台词”模板"""
    paras = [p.strip() for p in body.split(chr(10)) if p.strip()]
    runs, cur = [], 0
    for p in paras:
        quotes = re.findall(r"\u201c[^\u201d]*\u201d", p)
        outside = re.sub(r"\u201c[^\u201d]*\u201d", "", p)
        is_sand = (len(quotes) >= 2 and len(p) <= SANDWICH_MAXLEN
                   and any(a in outside for a in SANDWICH_ACTIONS))
        cur = cur + 1 if is_sand else 0
        if cur >= SANDWICH_MIN:
            runs.append(cur)
    return runs

def check_drama_tell(body):
    """F33: 短剧装逼排比黑名单 + 台词清单式演讲三连 + 双线待办对仗"""
    hits = [w for w in DRAMA_BLACKLIST if w in body]
    speech_hits = []
    for m in re.finditer(r"\u201c([^\u201d]{20,})\u201d", body):
        if SPEECH_LIST_PAT.search(m.group(1)):
            speech_hits.append(m.group(1)[:18])
    dlg_text = "".join(re.findall(r"\u201c([^\u201d]+)\u201d", body))
    assert_hits = [m.group(0) for m in SHORT_ASSERT_PAT.finditer(dlg_text)]
    repeat_hits = [m.group(0) for m in REPEAT_RHET_PAT.finditer(body)]
    agenda_hits = []
    negotiation_hits = []
    stage_biz_hits = []
    for m in re.finditer(r"\u201c([^\u201d]+)\u201d", body):
        q = m.group(1)
        am = AGENDA_PARALLEL_PAT.search(q)
        if am:
            agenda_hits.append(am.group(0)[:32])
        nm = NEGOTIATION_MENU_PAT.search(q)
        if nm:
            negotiation_hits.append(nm.group(0)[:36])
    narration = re.sub(r"\u201c[^\u201d]*\u201d", "", body)
    for sm in STAGE_BIZ_PAT.finditer(narration):
        stage_biz_hits.append(sm.group(0)[:24])
    return hits, speech_hits, assert_hits, repeat_hits, agenda_hits, negotiation_hits, stage_biz_hits

def _panel_balance_yuan():
    try:
        path = os.path.join(CORE_DIR, "机房状态面板.md")
        if not os.path.exists(path):
            return None
        m = re.search(r"当前可用资金：([\d.]+)\s*元", open(path, encoding="utf-8").read())
        return float(m.group(1)) if m else None
    except Exception:
        return None


def check_money_chatter_density(body):
    """F41 补充：账上宽裕时全文「账词句」过密 WARN"""
    mip = (CFG or {}).get("money_in_prose") or {}
    if not mip.get("enabled", True):
        return []
    acct = (CFG or {}).get("accounting_stage") or {}
    stage = acct.get("current_stage", "")
    bal = _panel_balance_yuan()
    relax = float(mip.get("company_relax_above", 300000))
    if stage not in ("company", "capital") or bal is None or bal < relax:
        return []
    pat = re.compile(r"对公|余额|手续费|跟你算|记账|流水|划账|万.{0,6}千|差.{0,6}千|个位|小数")
    hits = [ln.strip()[:48] for ln in body.splitlines() if pat.search(ln) and not ln.strip().startswith("#")]
    limit = int(mip.get("relaxed_chapter_money_hits_warn", 6))
    if len(hits) >= limit:
        return ["宽裕期账词句%d处(≥%d)" % (len(hits), limit)] + hits[:2]
    return []


def check_ledger_spreadsheet_dialogue(body):
    """F41: 公司期台词 spreadsheet 报账（WARN；结算以面板/commit 为准）"""
    acct = (CFG or {}).get("accounting_stage") or {}
    f41 = (CFG or {}).get("f41") or {}
    if not f41.get("enabled", True):
        return []
    stage = acct.get("current_stage", "grassroots")
    allowed = f41.get("stages") or ["company", "capital"]
    if stage not in allowed:
        return []
    raw = f41.get("dialogue_patterns") or []
    pats = [re.compile(p) for p in raw]
    hits = []
    for m in re.finditer(r"\u201c([^\u201d]{6,})\u201d", body):
        q = m.group(1)
        for p in pats:
            if p.search(q):
                hits.append(q[:36])
                break
    return hits


def check_meta_leak(body):
    """F34: 元提示词泄露——正文出现规则词即FAIL"""
    return [w for w in META_LEAK if w in body]

def check_secret_leak(body):
    """F35: 绝密底牌隔离——非知情角色的段落/对话窗口严禁出现 secret_terms"""
    hits = []
    # 注：段落级旁白检查已按校准移除（旁白为主角视角内知内觉，泄露只查台词级）
    for m in re.finditer(r"\u201c([^\u201d]{4,})\u201d", body):
        quote = m.group(1)
        for t in SECRET_TERMS:
            for um in re.finditer(re.escape(t), quote):
                for u in UNAWARE:
                    pos_u = quote.find(u)
                    if pos_u >= 0 and um.start() > pos_u:
                        hits.append(quote[:16])
                        break
    return list(dict.fromkeys(hits))

def check_dup_timestamps(body):
    """F37: 双胞胎时间戳——相邻段（或间隔1段）相同时间锚点开头即FAIL（防自愈堆叠重复段）"""
    cfg = CFG.get("f37", {})
    gap = cfg["gap"]
    pat = re.compile(cfg["anchor_pattern"])
    anchors = []
    for p in body.split(chr(10)):
        p = p.strip()
        m = pat.match(p)
        anchors.append(m.group(0) if m else None)
    hits = []
    for i, a in enumerate(anchors):
        if not a:
            continue
        for j in range(i + 1, min(i + gap + 1, len(anchors))):
            if anchors[j] == a:
                hits.append(a)
                break
    return list(dict.fromkeys(hits))

def check_fact_conflict(body):
    """F38: 核心设定冲突——命中配置的冲突模式即FAIL（配置化可扩展）"""
    return [m.group(0) for pat in CFG.get("f38", {}).get("fact_conflict_patterns", [])
            for m in re.finditer(pat, body)]


def _cn_num(txt):
    """中文数字时间转float：十一点半→11.5，凌晨两点→2"""
    units = {'零':0,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
    core = txt.split('点')[0]
    if core.isdigit():
        h = int(core)
    elif core == '十':
        h = 10
    elif core.startswith('十'):
        h = 10 + units.get(core[1], 0)
    elif core.endswith('十'):
        h = units.get(core[0], 0) * 10
    elif '十' in core:
        a, b = core.split('十')
        h = units.get(a, 0) * 10 + units.get(b, 0)
    else:
        h = units.get(core, 0)
    m = 0.0
    if '半' in txt:
        m = 0.5
    else:
        frac = txt.split('点')[1] if '点' in txt else ''
        if frac.isdigit():
            m = int(frac) / 60.0
        elif frac and frac in units:
            m = units[frac] / 60.0
    return h + m

def check_intra_time_reverse(body):
    """F39: 章内时间轴单调递增——时间锚点换算为单章连续时间轴（跨午夜自动+24），倒流即FAIL"""
    cfg = CFG.get("f39", {})
    if not cfg.get("enabled", True):
        return []
    pat = re.compile(cfg.get("anchor_pattern", "天亮前"))
    night_pfx = cfg["night_prefix"]
    day_pfx = cfg["day_prefix"]
    roll_word = cfg["day_rollover_word"]
    roll_hour = cfg["day_rollover_hour"]
    seq = []
    for p in body.split(chr(10)):
        p = p.strip()
        if not p:
            continue
        m = pat.search(p)
        if not m:
            continue
        raw = m.group(0)
        if raw != roll_word and not re.match(r'(上午|下午|傍晚|深夜|凌晨)', raw):
            continue          # 裸时间词（十一点半/五点半）歧义，不参与校验
        if raw == roll_word:
            val = roll_hour
            band = 24 if (seq and seq[-1][1] >= 24) else 0
        else:
            pfx_m = re.match(r'(上午|下午|傍晚|深夜|凌晨)', raw)
            pfx = pfx_m.group(1) if pfx_m else ''
            htxt = re.sub(r'(上午|下午|傍晚|深夜|凌晨)', '', raw)
            val = _cn_num(htxt)
            if pfx in night_pfx:
                band = 24
            elif pfx in day_pfx:
                band = 0
            else:
                band = 24 if (seq and seq[-1][1] >= 24) else 0
            if pfx in day_pfx and seq and val + band < seq[-1][1]:
                band = 24
        seq.append((raw, val + band))
    skip_hours = cfg["cross_night_skip_hours"]
    hits = []
    for i in range(1, len(seq)):
        if seq[i][1] < seq[i-1][1] - skip_hours:
            hits.append(f"{seq[i-1][0]}({seq[i-1][1]:g})→{seq[i][0]}({seq[i][1]:g})")
    return hits

def check_voice_repeat(body):
    """起手词防复读：voice_openers 词表单章出现≥2次即FAIL（逼迫对话自然变化）"""
    cfg = CFG.get("voice_repeat", {"enabled": False, "max_repeat": 1})
    if not cfg.get("enabled", True):
        return []
    openers = []
    for _role, words in CFG.get("voice_openers", {}).items():
        if isinstance(words, list):
            openers.extend(words)
    thresh = cfg["max_repeat"] + 1
    hits = []
    for w in openers:
        n = body.count(w)
        if n >= thresh:
            hits.append(f"{w}×{n}")
    return hits

def check_telegraph(body):
    """F36: 电报体装逼——连续≥2个独立成段的≤5字装逼短句段即FAIL（封杀“那就接。/明天，端他。”式连续收尾）；
    单发短接话（坐/你呢/导师）属正常对话节奏不计数；日常应答词（喂/嗯/对/没错/好吧/行/可以等）与称呼起手（章工，式）豁免"""
    cfg = CFG.get("f36", {"max_short": 2, "exempt_quotes": []})
    exempt = set(cfg["exempt_quotes"])
    thresh = cfg["max_short"]
    hits = []
    run = []
    def flush():
        if len(run) >= thresh:
            hits.extend(run)
        run.clear()
    addr_pat = re.compile(r'^[一-鿿]{1,4}[，,！]$')
    for p in body.split(chr(10)):
        p = p.strip()
        if not p:
            flush()
            continue
        quotes = re.findall(r"“([^”]+)”", p)
        if not quotes:
            flush()
            continue
        rest = re.sub(r"“[^”]+”", "", p)
        rest = re.sub(r"[：:，,。！？、…\s]", "", rest)
        if len(rest) > 8:
            flush()
            continue
        shorts = []
        tele_pure = True
        for q in quotes:
            q_clean = re.sub(r"[，。！？、…\s～]", "", q)
            if not q_clean or addr_pat.match(q_clean) or q_clean in exempt:
                tele_pure = False
                break
            if len(q_clean) <= 5:
                shorts.append(q)
            else:
                tele_pure = False
        if tele_pure and shorts:
            run.extend(shorts)
        else:
            flush()
    flush()
    return hits

def check_act_distribution(body, words):
    """F30: 四幕(25/30/30/15)分布体检——幕1动作词>幕2+3均值x1.5 或 幕2+3系统词<幕4x0.8 → WARN（报告型，不判FAIL）"""
    cn_all = "".join(CN_CHAR.findall(body))
    n = len(cn_all)
    if n < 400:
        return None
    c1, c2, c3 = int(n * 0.25), int(n * 0.55), int(n * 0.85)
    acts = [cn_all[:c1], cn_all[c1:c2], cn_all[c2:c3], cn_all[c3:]]
    dens = []
    for a in acts:
        la = max(len(a), 1)
        ad = sum(a.count(w) for w in ACT_ACTION_WORDS) / la
        sd = sum(a.count(w) for w in ACT_SYS_WORDS) / la
        dens.append((ad, sd))
    a123 = sum(d[0] for d in dens[:3]) / 3
    a4 = dens[3][0]
    s123 = sum(d[1] for d in dens[:3]) / 3
    s4 = dens[3][1]
    warns = []
    if a123 > a4 * 1.5:
        warns.append(f"幕1动作词{a123 * 100:.1f}% 高于幕2+3均值{a4 * 100:.1f}%（头重脚轻）")
    if s123 < s4 * 0.8:
        warns.append(f"幕2+3系统词{s123 * 100:.1f}% 低于幕4 {s4 * 100:.1f}%（技术词后置倒挂）")
    return warns


def check_ending_hook(body):
    """F19: 章末钩子——末100字出现泄气模式 FAIL；无正面钩子词也 FAIL"""
    cn_tail = "".join(CN_CHAR.findall(body))[-100:]
    neg = [w for w in ENDING_NEG if w in cn_tail]
    hook = [w for w in ENDING_HOOK if w in cn_tail]
    if neg:
        return f"末100字泄气收尾：{neg}"
    if not hook:
        return "末100字无强钩子词（无悬念/危机/突发）"
    return None


def check_sensitive_company(body):
    """F20: 涉敏公司名（真实公司全称须代称，出现即FAIL）"""
    return [(w, body.count(w)) for w in SENSITIVE_COMPANY if w in body]


def check_title_dirty(fp):
    """F25: 标题层油腻称呼（# 标题行出现 岳父/老婆/媳妇 即FAIL；正文内合法使用不拦）"""
    for ln in open(fp, encoding="utf-8").read().splitlines():
        if ln.strip().startswith("#") and re.search(r"岳父|老婆|媳妇", ln):
            return ln.strip()[:40]
    return None


def check_banned(body):
    return [(w, body.count(w)) for w in BANNED if w in body]


def check_md(body):
    hits = []
    for i, ln in enumerate(body.splitlines(), 1):
        if re.search(r"\*\*|^#{1,6}\s|^\s*[-*+]\s", ln):
            hits.append((i, ln.strip()[:40]))
    return hits


def check_ascii_quotes(body):
    return len(re.findall(r'["\']', body))


def chapter_no(path):
    m = re.match(r"第(\d+)章", os.path.basename(path))
    return int(m.group(1)) if m else 0


def first_30_chars(path):
    """取正文开头前30个中文字符（跳过标题行）"""
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    body = strip_title_lines(raw)
    cn = "".join(CN_CHAR.findall(body))
    return cn[:30]


def qc_one(path, prev_openings=None, relax=False, chapters=None):
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    body = strip_title_lines(raw)

    dlg = split_dialogues(body)
    dash_cnt, dash_hits = check_dashes(body)
    year_hits = check_year_in_dialogue(dlg)
    tech_hits = check_tech_dense_dialogue(dlg)
    parallel_hits = check_parallel(body)
    blacklist_hits = check_ai_blacklist(body)
    anach_hits = check_anachronism(body)
    dlg_anach_hits = check_dialogue_anachronism(body)
    long_paras = check_long_paragraphs(body)
    full_dup_hits = check_full_dup_paragraphs(body)
    adj_dup_hits = check_adjacent_dup_paragraphs(body)
    banned_hits = check_banned(body)
    crutch_hits = check_crutch(body)
    setting_hits = check_setting_violation(body)
    bulletin_bad, bulletin_uniform, chain, std = check_bulletin(body)
    md_hits = check_md(body)
    ascii_q = check_ascii_quotes(body)
    words = len(CN_CHAR.findall(body))
    sense_per_k, sense_hits = check_sense_density(body, words)
    dlg_text = "".join(re.findall(r"“([^”]+)”", body))
    dialog_ratio = len(CN_CHAR.findall(dlg_text)) / words if words else 0
    life_per_k, life_hits = check_life_density(body, words)
    ending_bad = check_ending_hook(body)
    sens_hits = check_sensitive_company(body)
    zero_hits = check_zero_persona(body)
    title_dirty = check_title_dirty(path)
    narration = re.sub(r"“[^”]*”", "", body)
    romance_hits = [(w, narration.count(w)) for w in ROMANCE_TIRSE if w in narration]
    life_flood, life_warns = check_life_word_flood(body, words, chapters)
    entry_hits = check_room_entry_cover(body)
    dash_narration_hits = check_dash_dialogue(body)
    act_warns = check_act_distribution(body, words)
    ai_tell_hits = check_ai_tell(body)
    sandwich_runs = check_sandwich(body)
    drama_hits, speech_hits, assert_hits, repeat_hits, agenda_hits, negotiation_hits, stage_biz_hits = check_drama_tell(body)
    ledger_dialogue_hits = check_ledger_spreadsheet_dialogue(body)
    money_density_hits = check_money_chatter_density(body)
    meta_hits = check_meta_leak(body)
    secret_hits = check_secret_leak(body)
    telegraph_hits = check_telegraph(body)
    dup_ts_hits = check_dup_timestamps(body)
    short_sim_hits = check_short_sentence_similarity(body)
    prop_rep_hits = check_prop_repetition(body)
    humanizer_hits = check_humanizer_slop(body)
    fact_conf_hits = check_fact_conflict(body)
    time_rev_hits = check_intra_time_reverse(body)
    voice_rep_hits = check_voice_repeat(body)

    black_total = sum(c for _, c in blacklist_hits)
    fails = []
    warns = []

    # ── 4 类硬伤 FAIL ──
    if full_dup_hits:
        fails.append(f"F12 整段完全重复 {len(full_dup_hits)} 处")
    short_fail = [h for h in short_sim_hits if len(h) > 3 and h[3] == "FAIL"]
    short_warn = [h for h in short_sim_hits if len(h) <= 3 or h[3] == "WARN"]
    if short_fail:
        fails.append(f"F12 短句高相似硬重复 {len(short_fail)} 处（>0.99）：{short_fail[:2]}")
    if short_warn:
        warns.append(f"F12 短句相似度预警 {len(short_warn)} 处（>0.75）：{short_warn[:2]}")
    if words < WORD_HARD_MIN:
        fails.append(f"F13 字数 {words} 低于硬伤下限 {WORD_HARD_MIN}")
    if blacklist_hits:
        fails.append(f"F5 黑名单AI口癖 {blacklist_hits}")
    if crutch_hits:
        fails.append(f"F14 口水词 {crutch_hits}")
    if ai_tell_hits:
        fails.append(f"F31 AI心理翻译腔 {ai_tell_hits}")
    f33_parts = []
    if drama_hits:
        f33_parts.append("黑名单" + str(drama_hits))
    if speech_hits:
        f33_parts.append("清单演讲" + str(speech_hits))
    if repeat_hits:
        f33_parts.append("机械复读" + str(repeat_hits))
    if f33_parts:
        fails.append("F33 短剧装逼排比 " + " / ".join(f33_parts))
    if assert_hits:
        warns.append(f"F33 短断言台词疑似 {assert_hits[:3]}")
    if agenda_hits:
        warns.append(f"F33 双线待办对仗（禁念任务卡）{agenda_hits[:3]}")
    if negotiation_hits:
        warns.append(f"F33 谈判三选一菜单 {negotiation_hits[:3]}")
    if stage_biz_hits:
        warns.append(f"F33 谈判舞台调度腔 {stage_biz_hits[:3]}")
    if humanizer_hits:
        warns.append(f"H01 人味/空防疑似 {humanizer_hits}")
    if ledger_dialogue_hits:
        warns.append(f"F41 台词报账/spreadsheet {ledger_dialogue_hits[:2]}")
    if money_density_hits:
        warns.append(f"F41 宽裕期账戏过密 {money_density_hits[:3]}")
    if meta_hits:
        fails.append(f"F34 元提示词泄露 {meta_hits}")
    dlg_anach = dlg_anach_hits
    if anach_hits or dlg_anach:
        fails.append(f"F7 跨时代禁词 {anach_hits + dlg_anach}")
    if secret_hits:
        fails.append(f"F35 绝密底牌泄露 {secret_hits}")
    if fact_conf_hits:
        fails.append(f"F38 核心设定冲突 {fact_conf_hits}")
    if year_hits:
        fails.append(f"F2 台词报年份 {len(year_hits)} 处：{year_hits[:3]}")

    # ── 其余仅 WARN ──
    if dash_cnt > DASH_LIMIT:
        warns.append(f"F1 破折号 {dash_cnt} 次 > {DASH_LIMIT}")
    if tech_hits:
        warns.append(f"F3 台词硬科普 {len(tech_hits)} 处")
    if len(parallel_hits) >= 2:
        warns.append(f"F4 机械排比 {len(parallel_hits)} 组")
    if prev_openings and first_30_chars(path) in prev_openings:
        warns.append("F22 与前两章开头前30字雷同")
    if body.count("缀学"):
        warns.append(f"F23 错字'缀学' {body.count('缀学')} 处")
    if ending_bad:
        warns.append(f"F19 章末泄气/弱钩子：{ending_bad}")
    if sens_hits:
        warns.append(f"F20 涉敏公司名 {sens_hits}")
    if zero_hits:
        warns.append(f"F21 Zero人格化 {zero_hits}")
    if title_dirty:
        warns.append(f"F25 标题层油腻称呼：{title_dirty}")
    if sandwich_runs and max(sandwich_runs) >= SANDWICH_WARN:
        warns.append(f"F32 机械三明治 连续{max(sandwich_runs)}段")
    if len(telegraph_hits) >= CFG.get("f36", {}).get("max_short", 2):
        warns.append(f"F36 电报体装逼台词 {telegraph_hits}")
    if dup_ts_hits:
        warns.append(f"F37 双胞胎时间戳 {dup_ts_hits}")
    if time_rev_hits:
        warns.append(f"F39 章内时间轴倒流 {time_rev_hits}")
    if voice_rep_hits:
        warns.append(f"起手词复读 {voice_rep_hits}")
    if life_flood:
        warns.append(f"F26 单章生活名词刷词 {life_flood}")
    if entry_hits:
        warns.append(f"F27 切入机房缺物理掩护 {entry_hits}")
    if dash_narration_hits:
        warns.append(f"F28 旁白破折号 {dash_narration_hits}")
    if life_per_k < 1.0 and words >= 500:
        warns.append(f"F18 生活场景密度 {life_per_k} 次/千字")
    if romance_hits:
        warns.append(f"F24 言情套路词（旁白）{romance_hits}")
    if long_paras and PARA_LIMIT < 9000:
        warns.append(f"F8 超长段落 {len(long_paras)} 处（>{PARA_LIMIT}字）")
    if banned_hits:
        warns.append(f"F9 违禁词 {banned_hits}")
    if setting_hits:
        warns.append(f"F15 设定口径违例 {setting_hits}")
    if bulletin_bad:
        warns.append(f"F16 报幕腔流水句链 {chain} 句")
    elif bulletin_uniform:
        warns.append(f"F16 报幕腔句长标准差 {std}")
    if sense_per_k < 1.0 and words >= 500 and dialog_ratio < 0.5:
        warns.append(f"F17 五感密度 {sense_per_k} 次/千字（对话 {dialog_ratio * 100:.0f}%）")
    if md_hits:
        warns.append(f"F10 Markdown残留 {len(md_hits)} 行")
    if ascii_q:
        warns.append(f"F11 英文引号 {ascii_q} 个")
    if adj_dup_hits:
        warns.append(f"F12 相邻段首尾雷同 {len(adj_dup_hits)} 处（非硬伤）")
    if WORD_HARD_MIN <= words < WORD_MIN:
        warns.append(f"F13 字数 {words} 低于目标 {WORD_MIN}（已达硬伤线）")
    elif not relax and words > WORD_MAX:
        warns.append(f"F13 字数 {words} 超过目标 {WORD_MAX}")
    if act_warns:
        warns.extend(act_warns)
    if prop_rep_hits:
        warns.append(f"F40 道具词复读 {prop_rep_hits}")

    return {
        "file": os.path.basename(path), "words": words,
        "dash_cnt": dash_cnt, "dash_hits": dash_hits,
        "year_hits": year_hits, "tech_hits": tech_hits,
        "parallel_hits": parallel_hits, "blacklist_hits": blacklist_hits,
        "anach_hits": anach_hits, "long_paras": long_paras,
        "full_dup_hits": full_dup_hits, "adj_dup_hits": adj_dup_hits,
        "banned_hits": banned_hits,
        "crutch_hits": crutch_hits, "setting_hits": setting_hits,
        "md_hits": md_hits, "ascii_q": ascii_q, "fails": fails, "warns": warns,
        "life_flood": life_flood, "life_warns": life_warns, "entry_hits": entry_hits,
        "dash_narration_hits": dash_narration_hits, "act_warns": act_warns,
    }


def fix_file(path):
    """安全清洗非标题行的格式问题：英文引号转全角、去除**加粗/列表符、合并多余空行"""
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()

    out_lines = []
    dq_open = True
    sq_open = True
    for ln in raw.splitlines():
        if ln.strip().startswith("#"):
            out_lines.append(ln)
            continue
        # 去除行内 **加粗** 与行首无序列表标记
        ln = re.sub(r"\*\*(.+?)\*\*", r"\1", ln)
        ln = re.sub(r"^\s*[-*+]\s+", "", ln)
        # 英文引号成对转中文全角引号
        buf = []
        for ch in ln:
            if ch == '"':
                buf.append("“" if dq_open else "”")
                dq_open = not dq_open
            elif ch == "'":
                buf.append("‘" if sq_open else "’")
                sq_open = not sq_open
            else:
                buf.append(ch)
        out_lines.append("".join(buf))

    fixed = "\n".join(out_lines)
    fixed = re.sub(r"\n{3,}", "\n\n", fixed).rstrip() + "\n"
    if fixed != raw:
        with open(path, "w", encoding="utf-8") as f:
            f.write(fixed)
        return True
    return False


HARD_FAIL_PREFIXES = frozenset(
    {"F2", "F5", "F7", "F12", "F13", "F14", "F31", "F33", "F34", "F35", "F38"}
)
SOFT_ONLY_SAMPLES = frozenset(
    {"F01", "F02", "F03", "F04", "F06", "F08", "F09", "F10", "F11",
     "F15", "F16", "F17", "F18", "F19", "F20", "F21", "F22", "F23",
     "F24", "F25", "F26", "F27", "F28", "F29", "F30", "F32", "F36", "F37", "F39"}
)


def _use_template_book_config():
    """无自建书目时，用 _template 的 book_config 跑样本 qc。"""
    global BOOK_SLUG, TEXT_DIR, CORE_DIR, CFG
    BOOK_SLUG = None
    base = os.path.join(BOOKS_DIR, "_template")
    CORE_DIR = os.path.join(base, "00_核心设定")
    TEXT_DIR = os.path.join(base, "02_正文")
    CFG = load_book_config()
    _bind_cfg_globals()


def regress():
    """--regress：硬伤负向样本拦截 + 正向基准/全卷不误伤（宽容模式下软门禁样本跳过）"""
    book_arg = _argv_book()
    try:
        if book_arg or list_book_slugs():
            set_book(book_arg)
        else:
            _use_template_book_config()
    except FileNotFoundError as ex:
        if book_arg:
            print(ex)
            sys.exit(1)
        _use_template_book_config()
    tests_dir = os.path.join(ROOT, "tests")
    samples_dir = os.path.join(tests_dir, "samples")
    golden_dir = os.path.join(tests_dir, "golden")

    print("=" * 56)
    print("【回归·硬伤负向样本】应 FAIL")
    print("=" * 56)
    neg_total = neg_pass = 0
    for fn in sorted(os.listdir(samples_dir)):
        if not fn.endswith(".txt"):
            continue
        prefix = fn.split("_")[0]
        if prefix in SOFT_ONLY_SAMPLES:
            continue
        expected = "F" + prefix[1:].lstrip("0")
        fp = os.path.join(samples_dir, fn)
        r = qc_one(fp)
        neg_total += 1
        if r["fails"] and any(expected in f for f in r["fails"]):
            neg_pass += 1
            hit = next(f for f in r["fails"] if expected in f)
            print(f"  ✅ {fn} → {hit}")
        else:
            print(f"  ❌ {fn} → 未 FAIL（fails={r['fails']} warns={len(r.get('warns', []))}）")

    print()
    print("=" * 56)
    print("【回归·正向基准章】应全部 PASS 不误伤")
    print("=" * 56)
    pos_total = pos_pass = 0
    if os.path.isdir(golden_dir):
        for fn in sorted(os.listdir(golden_dir)):
            if not fn.endswith(".md"):
                continue
            fp = os.path.join(golden_dir, fn)
            r = qc_one(fp)
            pos_total += 1
            if not r["fails"]:
                pos_pass += 1
                print(f"  ✅ {fn}（{r['words']}字）")
            else:
                print(f"  ❌ {fn} → 误伤：{r['fails']}")

    print()
    print("=" * 56)
    print("【回归·全卷正文】应全部 PASS 不误伤")
    print("=" * 56)
    vol_total = vol_pass = 0
    if not BOOK_SLUG or not os.path.isdir(TEXT_DIR):
        print("  （跳过：无 --book 且 books/ 下无自建书目；引擎仓仅 _template 时正常）")
    else:
        print(f"书目：{BOOK_SLUG}  正文目录：{TEXT_DIR}")
    for fn in ([] if not os.path.isdir(TEXT_DIR) else sorted(os.listdir(TEXT_DIR))):
        mch = re.match(r"第(\d+)章", fn)
        if not mch:
            continue
        if int(mch.group(1)) > 15:
            continue
        fp = os.path.join(TEXT_DIR, fn)
        chs = {chapter_no(os.path.join(TEXT_DIR, g)): strip_title_lines(open(os.path.join(TEXT_DIR, g), encoding="utf-8").read())
               for g in sorted(os.listdir(TEXT_DIR)) if re.match(r"第(\d+)章", g)}
        r = qc_one(fp, chapters=chs)
        vol_total += 1
        if not r["fails"]:
            vol_pass += 1
        else:
            print(f"  ❌ {fn} → {r['fails']}")

    print()
    print("=" * 56)
    vol_ok = (vol_total == 0 and vol_pass == 0) or (vol_pass == vol_total)
    ok = (neg_pass == neg_total) and (pos_pass == pos_total) and vol_ok
    vol_label = "跳过" if vol_total == 0 else f"{vol_pass}/{vol_total}"
    print(f"回归汇总：负向 {neg_pass}/{neg_total} 拦截 | 正向 {pos_pass}/{pos_total} 不误伤 | 全卷 {vol_label} 不误伤")
    print("✅ 回归全部通过" if ok else "❌ 回归存在失败项")
    sys.exit(0 if ok else 1)


def parse_calendar():
    """解析时间线日历，返回 [(章号, datetime.date)]"""
    import datetime
    path = os.path.join(CORE_DIR, "时间线日历.md")
    rows = []
    for ln in open(path, encoding="utf-8").read().splitlines():
        m = re.match(r"\|\s*第(\d+)章.*?\| (\d{4})年(\d{1,2})月(\d{1,2})日", ln)
        if m:
            d = datetime.date(int(m.group(2)), int(m.group(3)), int(m.group(4)))
            rows.append((int(m.group(1)), d))
    return rows


def check_cross(lo, hi):
    """--cross：跨章一致性校验（日历日期连续 + 设定文件结算进度同步）"""
    issues = []
    rows = parse_calendar()
    # 1. 日历日期单调递增（禁止日期倒退/跳跃穿帮）
    for (c1, d1), (c2, d2) in zip(rows, rows[1:]):
        if d2 < d1:
            issues.append(f"日历日期倒退：第{c1}章 {d1} → 第{c2}章 {d2}")
    # 2. 日历覆盖 vs 正文实际章节数（state-updater 结算滞后检测）
    real = [chapter_no(os.path.join(TEXT_DIR, f))
            for f in os.listdir(TEXT_DIR) if re.match(r"第(\d+)章", f)]
    max_real = max(real) if real else 0
    max_cal = max((c for c, _ in rows), default=0)
    if max_real > 0 and max_cal < max_real:
        issues.append(f"时间线日历滞后：日历只推进到第{max_cal}章，正文已写到第{max_real}章（state-updater 结算未同步）")
    # 3. 面板资金行 vs 正文进度（结算滞后检测）
    panel = open(os.path.join(CORE_DIR, "机房状态面板.md"), encoding="utf-8").read()
    m1 = re.search(r"当前可用资金：([\d.]+) 元", panel)
    m2 = re.search(r"最近章节营收：(.+)", panel)
    if (m1 or m2) and max_real > 0:
        fund = m1.group(1) if m1 else "?"
        rev = m2.group(1).strip() if m2 else "?"
        issues.append(f"机房状态面板结算疑似滞后：面板『当前可用资金 {fund} 元 / 最近章节营收：{rev}』，而正文已写到第{max_real}章")
    return issues, max_real, max_cal


def _argv_book():
    if "--book" in sys.argv:
        i = sys.argv.index("--book")
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def _argv_variant():
    if "--variant" in sys.argv:
        i = sys.argv.index("--variant")
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    if "--regress" in sys.argv:
        regress()
        return
    book_arg = _argv_book()
    variant_arg = _argv_variant()
    set_book(book_arg, variant=variant_arg)
    do_fix = "--fix" in sys.argv
    relax = "--relax" in sys.argv
    skip = {"--book", "--variant"}
    if book_arg:
        skip.add(book_arg)
    if variant_arg:
        skip.add(variant_arg)
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a not in skip]
    files = []
    range_mode = False
    if "--file" in sys.argv:
        i = sys.argv.index("--file")
        target = " ".join(sys.argv[i + 1:])   # 文件名含空格时拼接完整路径
        files = [os.path.join(TEXT_DIR, target)]
    else:
        range_mode = True
        lo, hi = (int(args[0]), int(args[1])) if len(args) >= 2 else (1, 999)
        for fn in sorted(os.listdir(TEXT_DIR)):
            m = re.match(r"第(\d+)章", fn)
            if m and lo <= int(m.group(1)) <= hi:
                files.append(os.path.join(TEXT_DIR, fn))

    if not files:
        print("未找到章节文件")
        return

    if "--footer-only" in sys.argv:
        for fp in files:
            info = stamp_chapter_file(fp, None)
            print("稿尾 %s → %d字 · %s" % (os.path.basename(fp), info["words"], info["meta_lines"][0]))
        return

    if "--style" in sys.argv:
        for fp in files:
            body = strip_title_lines(open(fp, "r", encoding="utf-8").read())
            words = len(CN_CHAR.findall(body))
            rep = style_report(body, words)
            print(f"\n【文风体检】{os.path.basename(fp)}")
            for k, v in rep.items():
                print(f"  {k}: {v}")
        return

    if do_fix:
        for fp in files:
            if fix_file(fp):
                print(f"[FIXED] {os.path.basename(fp)}")

    if "--cross" in sys.argv and range_mode:
        issues, max_real, max_cal = check_cross(lo, hi)
        print("=" * 56)
        print(f"【跨章一致性】正文第{lo}~{hi}章（实际最大章号 {max_real}）")
        print("=" * 56)
        if issues:
            for it in issues:
                print(f"  ⚠️ {it}")
        else:
            print("  ✅ 日历/面板结算与正文进度一致，日期连续")
        print()

    total_fail = 0
    prev_openings = []
    chapters = []
    for fp in files:
        chapters.append((chapter_no(fp), strip_title_lines(open(fp, encoding="utf-8").read())))
    if range_mode and len(chapters) >= 2:
        f29_issues = check_date_monotonic(chapters)
        print("=" * 56)
        print("【F29 正文日期单调性】跨章日期须单调递增/持平（回溯词豁免）")
        print("=" * 56)
        if f29_issues:
            for it in f29_issues:
                print(f"  ⚠️ {it}")
        else:
            print("  ✅ 正文日期单调递增，无倒流")
    for fp in files:
        chs = {c: b for c, b in chapters[-3:]}
        r = qc_one(fp, prev_openings, relax, chapters=chs)
        if range_mode:
            prev_openings.append(first_30_chars(fp))
            prev_openings = prev_openings[-2:]
        status = "✅ PASS" if not r["fails"] else "❌ FAIL"
        if r["fails"]:
            total_fail += 1
        print(f"\n{'=' * 56}")
        print(f"{status}  {r['file']}  （{r['words']}字）")
        if r["dash_cnt"]:
            print(f"  破折号：{r['dash_cnt']} 处")
            if r["dash_cnt"] > DASH_LIMIT:
                print("".join(f"\n    L{i} x{n}: {t}" for i, n, t in r["dash_hits"]))
        if r["year_hits"]:
            print("  台词报年份：" + "；".join(r["year_hits"][:3]))
        if r["tech_hits"]:
            print("  台词硬科普：" + "；".join(r["tech_hits"][:3]))
        if r["parallel_hits"]:
            print(f"  机械排比 {len(r['parallel_hits'])} 组：" + "；".join(r["parallel_hits"][:2]))
        if r["blacklist_hits"]:
            print("  AI口癖：" + "、".join(f"{t}x{c}" for t, c in r["blacklist_hits"]))
        if r["anach_hits"]:
            print("  跨时代禁词：" + "、".join(f"{w}x{c}" for w, c in r["anach_hits"]))
        if r["long_paras"]:
            print(f"  超长段落 {len(r['long_paras'])} 处：" + "；".join(f"#{i} {n}字 {t}…" for i, n, t in r["long_paras"][:3]))
        if r.get("full_dup_hits"):
            print(f"  整段重复 {len(r['full_dup_hits'])} 处")
        if r.get("adj_dup_hits"):
            print(f"  相邻雷同 {len(r['adj_dup_hits'])} 处")
        if r["banned_hits"]:
            print("  违禁词：" + "、".join(f"{w}x{c}" for w, c in r["banned_hits"]))
        if r["crutch_hits"]:
            print("  口水词：" + "、".join(f"{w}x{c}" for w, c in r["crutch_hits"]))
        if r["setting_hits"]:
            print("  设定口径违例：" + "、".join(f"{w}x{c}" for w, c in r["setting_hits"]))
        if r["md_hits"]:
            print(f"  Markdown残留 {len(r['md_hits'])} 行：" + "；".join(f"L{i}:{t}" for i, t in r["md_hits"][:3]))
        if r["ascii_q"]:
            print(f"  英文引号 {r['ascii_q']} 个")
        if r["fails"]:
            print("  >>> 硬伤 FAIL：" + " | ".join(r["fails"]))
        if r.get("warns"):
            print("  ⚠️ WARN（不阻断）：" + " | ".join(r["warns"][:8]))
            if len(r["warns"]) > 8:
                print(f"  ⚠️ …另有 {len(r['warns']) - 8} 条 WARN")
        if r["life_warns"]:
            print("  ⚠️ F26跨章滑窗：" + "；".join(r["life_warns"]))
        if "--no-stamp" not in sys.argv:
            stamp_chapter_file(fp, {"fails": r["fails"], "warns": r.get("warns") or []})
            print("  【稿尾已更新】%s" % format_qc_console_suffix(r))

    print(f"\n{'=' * 56}")
    print(f"质检汇总：{len(files) - total_fail}/{len(files)} 章通过")
    sys.exit(1 if total_fail else 0)


if __name__ == "__main__":
    main()


