#!/usr/bin/env python3
# novel_mcp_server.py — Novel-Agent MCP Server（stdio JSON-RPC）
import json, os, re, sys, glob, random, subprocess, shutil
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = os.path.join(ROOT, 'books')
QC = os.path.join(ROOT, 'engine', 'qc_check.py')
TEMPLATE = os.path.join(BOOKS, '_template')
_ACTIVE = {'slug': None}


def _list_book_slugs():
    if not os.path.isdir(BOOKS):
        return []
    return [
        n
        for n in sorted(os.listdir(BOOKS))
        if not n.startswith('_') and os.path.isdir(os.path.join(BOOKS, n))
    ]


def _resolve_book_slug(slug):
    if not slug:
        if _ACTIVE.get('slug'):
            return _ACTIVE['slug']
        slugs = _list_book_slugs()
        if not slugs:
            raise FileNotFoundError('books/ 下无书目：请 init_new_book 或复制 _template')
        if len(slugs) == 1:
            return slugs[0]
        raise FileNotFoundError('存在多本书，请指定 book_name：' + '、'.join(slugs))
    direct = os.path.join(BOOKS, slug)
    if os.path.isdir(direct):
        return os.path.basename(direct)
    for name in sorted(os.listdir(BOOKS)):
        if name.startswith('_'):
            continue
        if name.startswith(slug) or slug in name:
            return name
    raise FileNotFoundError('书目不存在: %s' % slug)


def _set_book(slug=None):
    slug = _resolve_book_slug(slug)
    _ACTIVE['slug'] = slug
    base = os.path.join(BOOKS, slug)
    _ACTIVE['base'] = base
    _ACTIVE['CORE'] = os.path.join(base, '00_核心设定')
    _ACTIVE['XG'] = os.path.join(base, '01_大纲与细纲')
    _ACTIVE['BODY'] = os.path.join(base, '02_正文')


try:
    _set_book(None)
except FileNotFoundError:
    pass

def CORE():
    return _ACTIVE['CORE']

def XG_DIR():
    return _ACTIVE['XG']

def BODY():
    return _ACTIVE['BODY']

def _load_cfg():
    for name in ('book_config.yaml', 'book_config.json'):
        p = os.path.join(CORE(), name)
        if os.path.exists(p):
            if name.endswith('.yaml'):
                try:
                    import yaml
                    return yaml.safe_load(open(p, encoding='utf-8'))
                except ImportError:
                    pass
            return json.load(open(p, encoding='utf-8'))
    return {}

def _chapter_file(num):
    fs = glob.glob(os.path.join(BODY(), '第%03d章*.md' % num))
    return fs[0] if fs else None

def _read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()

def _write(path, s):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s)

def _detail_path():
    for p in sorted(glob.glob(os.path.join(XG_DIR(), '*细纲*.md'))):
        return p
    return None

def _buckets():
    return _load_cfg().get('f26', {}).get('life_buckets', [])

def _window_counts(num, window=3):
    import collections
    stats = {}
    for n in range(num - window, num + 1):
        if n <= 0:
            continue
        fp = _chapter_file(n)
        if not fp:
            continue
        text = _read(fp)
        stats[n] = collections.Counter(w for w in _buckets() if w in text)
    return stats

def _voice_cards():
    """解析 人物档案.md 中的声线卡（### 声线卡·角色名 块）"""
    fp = os.path.join(CORE(), '人物档案.md')
    if not os.path.exists(fp):
        return {}
    t = _read(fp)
    blocks = re.findall('### 声线卡·([^\n]+)\n(.*?)(?=\n### 声线卡|\Z)', t, re.S)
    return {name.strip(): body.strip() for name, body in blocks}


ARCHETYPES_YAML = os.path.join(ROOT, 'skills', 'character_archetypes.yaml')


def _load_archetypes_catalog():
    if not os.path.exists(ARCHETYPES_YAML):
        return {}
    try:
        import yaml
        data = yaml.safe_load(open(ARCHETYPES_YAML, encoding='utf-8')) or {}
    except Exception:
        return {}
    return data.get('archetypes', {})


def _merge_archetype_entry(entry, catalog):
    aid = entry.get('archetype') or entry.get('archetype_id')
    base = catalog.get(aid, {})
    if not base:
        return {
            'character': entry.get('character'),
            'archetype': aid,
            'missing_catalog': True,
            'book_quirks': entry.get('book_quirks', {}),
        }
    return {
        'character': entry.get('character'),
        'archetype': aid,
        'label': base.get('label', aid),
        'speech_style': (base.get('speech_style') or '').strip(),
        'pressure_reaction': (base.get('pressure_reaction') or '').strip(),
        'signature_habits': (base.get('signature_habits') or '').strip(),
        'taboos': (base.get('taboos') or '').strip(),
        'book_quirks': entry.get('book_quirks', {}),
    }


def _build_character_voice_profiles(cfg, scene_text):
    catalog = _load_archetypes_catalog()
    mapping = cfg.get('character_archetypes_map') or []
    if not isinstance(mapping, list):
        mapping = []
    scene_text = scene_text or ''
    profiles = []
    for entry in mapping:
        if not isinstance(entry, dict):
            continue
        name = entry.get('character') or entry.get('name')
        if not name:
            continue
        if name not in scene_text and scene_text.strip():
            continue
        profiles.append(_merge_archetype_entry(entry, catalog))
    if not profiles and mapping:
        for entry in mapping[:3]:
            if isinstance(entry, dict) and entry.get('character'):
                profiles.append(_merge_archetype_entry(entry, catalog))
    return profiles




def _compress_profile_text(s, limit=80):
    s = re.sub(r'\s+', ' ', (s or '').strip())
    return s if len(s) <= limit else s[: limit - 1] + '…'


def _mapped_character_names(cfg):
    names = set()
    for entry in cfg.get('character_archetypes_map') or []:
        if isinstance(entry, dict):
            n = entry.get('character') or entry.get('name')
            if n:
                names.add(n.strip())
    return names


def _detect_unmapped_character_hints(cfg, outline_text):
    """细纲/场景文本里可能出现的台词配角，尚未录入 character_archetypes_map。"""
    mapped = _mapped_character_names(cfg)
    text = outline_text or ''
    hints = set()
    # 称谓型角色
    role_pat = re.compile(
        r'([一-鿿]{1,4}(?:总工|助理|科长|主任|干事|办事员|经理|老板|房东|包工头|民警|顾问|秘书))'
    )
    for m in role_pat.finditer(text):
        name = m.group(1).strip()
        if name in mapped or len(name) < 2:
            continue
        if name in ('林老板', '林总'):
            continue
        hints.add(name)
    # 2~3 字人名 + 动词（对白暗示）
    for m in re.finditer(r'([一-鿿]{2,3})(?:说|问|答|喊|回|催|打电话|来电)', text):
        name = m.group(1)
        if name in mapped:
            continue
        if name in ('林烨', '章旋', '启明', '工商局', '海鲜城', '专家组', '课题组'):
            continue
        hints.add(name)
    # 人物档案声线卡未映射
    for name in _voice_cards().keys():
        if name not in mapped:
            hints.add(name)
    return sorted(hints)


def _format_voice_profiles_for_task_card(profiles, unmapped_hints=None):
    lines = [
        '══════════════════════════════════════',
        '【本章角色声线·置顶】（character_voice_profiles）',
    ]
    if not profiles:
        lines.append('（本章暂无已映射角色命中细纲，写前请对细纲出场者绑定 archetype）')
    for p in profiles:
        lines.append(
            '■ %s｜%s（%s）'
            % (p.get('character', '?'), p.get('label', ''), p.get('archetype', ''))
        )
        lines.append('  语言：%s' % _compress_profile_text(p.get('speech_style'), 90))
        lines.append('  压力：%s' % _compress_profile_text(p.get('pressure_reaction'), 70))
        lines.append('  禁区：%s' % _compress_profile_text(p.get('taboos'), 90))
        quirks = p.get('book_quirks') or {}
        if quirks:
            qtxt = json.dumps(quirks, ensure_ascii=False)
            if len(qtxt) > 100:
                qtxt = qtxt[:99] + '…'
            lines.append('  本书：%s' % qtxt)
    if unmapped_hints:
        lines.append('【细纲未建档·写前须选定 archetype】')
        lines.append('  ' + '、'.join(unmapped_hints))
        lines.append(
            '  原型库：skills/character_archetypes.yaml；结算 commit_chapter_state 传 new_character_profiles 永久写入 book_config.yaml'
        )
    lines.append('══════════════════════════════════════')
    lines.append('')
    return chr(10).join(lines)


def _persist_new_character_profiles(entries):
    """追加写入 book_config.yaml 的 character_archetypes_map（保留注释，不整文件 dump）。"""
    if not entries:
        return 0
    if isinstance(entries, dict):
        entries = [entries]
    path = os.path.join(CORE(), 'book_config.yaml')
    if not os.path.exists(path):
        return 0
    text = _read(path)
    existing = set(_mapped_character_names(_load_cfg()))
    blocks = []
    catalog = _load_archetypes_catalog()
    for raw in entries:
        if not isinstance(raw, dict):
            continue
        name = (raw.get('name') or raw.get('character') or '').strip()
        arch = (raw.get('archetype') or raw.get('archetype_id') or '').strip()
        if not name or not arch:
            continue
        if name in existing:
            continue
        if arch not in catalog:
            continue
        quirks = raw.get('book_quirks') or {}
        chunk = '  - character: %s\n    archetype: %s\n' % (name, arch)
        if isinstance(quirks, dict) and quirks:
            chunk += '    book_quirks:\n'
            for k, v in quirks.items():
                if isinstance(v, (list, tuple)):
                    chunk += '      %s: [%s]\n' % (k, ', '.join(str(x) for x in v))
                elif isinstance(v, str):
                    chunk += '      %s: %s\n' % (k, v)
                else:
                    chunk += '      %s: %s\n' % (k, json.dumps(v, ensure_ascii=False))
        blocks.append(chunk)
        existing.add(name)
    if not blocks:
        return 0
    m = re.search(r'(character_archetypes_map:.*?)(\n\ncore_facts:)', text, re.S)
    if not m:
        return 0
    # simplify list yaml for openers
    fixed_blocks = []
    for b in blocks:
        b = re.sub(
            r"openers: \[(.*?)\]",
            lambda mo: 'openers: [' + ', '.join(x.strip().strip('"') for x in mo.group(1).split(',')) + ']',
            b,
        )
        fixed_blocks.append(b)
    new_text = text[: m.end(1)] + ''.join(fixed_blocks) + text[m.start(2) :]
    _write(path, new_text)
    return len(fixed_blocks)

def _word_list_block(title, words, max_show=40):
    if not words:
        return title + '：（无）'
    shown = words[:max_show]
    tail = (' …共%d项' % len(words)) if len(words) > max_show else ''
    return title + '：' + '、'.join(shown) + tail


def _build_task_card_top(cfg, character_voice_profiles=None, unmapped_character_hints=None):
    vo = cfg.get('voice_openers', {})
    lin = '、'.join(vo.get('lin_ye', []))
    zx = '、'.join(vo.get('zhang_xuan', []))
    f35_terms = cfg.get('f35', {}).get('secret_terms', [])
    th = cfg.get('thresholds', {})
    word_min = th.get('word_min', 2500)
    word_hard = th.get('word_hard_min', 2200)
    word_draft = th.get('word_draft_min', 3200)
    voice_block = _format_voice_profiles_for_task_card(
        character_voice_profiles or [], unmapped_character_hints
    )
    lines = [
        voice_block.rstrip(),
        '══════════════════════════════════════',
        '【三大铁血高压线 · 写前必读】',
        '⓪ 小说 AG：文学正文，非快餐网剧。读者无画面，靠读懂——篇幅给对话+精选细节+具体心理（盘算/惦记），禁分镜链+SOP旁白+菜单式商战；要别人能看懂。',
        '① 彻底去 AI 味：禁 F05/F14/F31/F33/F34；禁双线待办对仗（X要去，Y也得Z）；台词用 voice_openers 口癖+动作+算账细节，一次只推进一层博弈。',
        '   林烨口癖：' + lin,
        '   章旋口癖：' + zx,
        '② 土著禁上帝视野：禁 F07 跨时代词；禁 F38 设定冲突；章旋/章建国/老陈等认知锁死 2006。',
        '③ 底牌永不透露：林烨不向任何人暗示 Zero/随手机房/重生/未来；超前技术对外=熬夜手写+商业直觉。',
        '',
        '【黑名单词表直出 · 动笔前扫一眼】',
        _word_list_block('F05 AI口癖', cfg.get('f05', {}).get('ai_blacklist', [])),
        _word_list_block('F07 跨时代禁词', cfg.get('f07', {}).get('anachronism', [])),
        _word_list_block('F14 口水词', cfg.get('f14', {}).get('crutch', [])),
        _word_list_block('F31 心理翻译腔', cfg.get('f31', {}).get('ai_tells', [])),
        _word_list_block('F33 短剧装逼/金句', cfg.get('f33', {}).get('blacklist', [])),
        _word_list_block('F34 元提示词泄露', cfg.get('f34', {}).get('meta_leak_blacklist', [])),
        _word_list_block('F35 底牌词（仅主角独处/终端可写；土著台词严禁）', f35_terms),
        '══════════════════════════════════════',
        '',
        '【写前硬规划卡 · ⓪关系+八栏 · 未完整输出禁止写正文】skills/prewrite_plan_card.md',
        '⓪先读 人物关系简图.md：每场景 说话人→被称者→称谓档位(家人/朋友/长辈/商务/体制/外人)+✗禁',
        '①承接 ②主场景×≤2(阻碍+≥3轮交锋意图+办事狼狈/禁分镜SOP菜单) ③博弈(含是否报账)',
        '④道具喻体(单场景≤2/同一喻体全章≤2) ⑤声线(林烨≥2句voice_openers粗稿)',
        '⑥配角(禁读者采访题+写她此刻具体一句) ⑦技术(两次打断/留纸/禁脑内bullet) ⑧钩子(具体动作禁讲评)',
        '人味在规划锁死；qc_check仅兜底，不能洗出口号体/采访体。',
        '【阶梯拆章】3200~5000 单章；5001~7500 拆 2 章；>7500 拆 3 章；每章≥2500。',
        '',
        '【篇幅双层】执笔打底≥%d字（写中自测<3000=未完工，禁千把字再补丁）；qc合格≥%d字；硬伤<%d字 FAIL。'
        % (word_draft, word_min, word_hard),
        '【正文】一气呵成写完再按⑧刀口切分；自然分段（无 para_limit）。写满一个主场景后 footer-only 数一次字。',
        '【拆章入账】每章 python engine/qc_check.py 或 qc_check_chapter → commit_chapter_state；',
        '连续 2~3 章一次结算：commit_split_chapter_run(chapters=[...]) 或 commit_split_chapter_pair（2章）；禁止跳号/漏账。',
        '严禁后期打补丁扩写；严禁新建临时 .py 脚本。',
    ]
    return chr(10).join(lines)


def _parse_balance_yuan(balance_raw):
    m = re.search(r'([\d.]+)', str(balance_raw or ''))
    return float(m.group(1)) if m else None


def _build_fin_lock(cfg, balance_raw, outline_text=''):
    """正文用钱：后台精确；宽裕期默认不写账本（见 book_config money_in_prose）。"""
    stage_cfg = cfg.get('accounting_stage', {})
    mip = cfg.get('money_in_prose') or {}
    stage = stage_cfg.get('current_stage', 'grassroots')
    bal = _parse_balance_yuan(balance_raw)
    parts = [mip.get('default_rule') or '账目只在面板/commit；正文非必要不写账本。']
    if stage == 'company':
        parts.append('公司期口语按「万」；禁对公余额/手续费/跟你算式报账。')
    elif stage == 'capital':
        parts.append('资本期按百万/千万估算。')
    else:
        parts.append('草根期可写细账，但仅限缺钱/周转戏。')
    kw = mip.get('scheming_keywords') or []
    if outline_text and any(k in outline_text for k in kw):
        parts.append('本章细纲触筹钱/大额支出关键词→钱可作博弈门槛写一笔。')
    relax = float(mip.get('company_relax_above', 300000))
    if bal is not None and stage in ('company', 'capital') and bal >= relax:
        parts.append(
            '当前账上宽裕（≥%.0f万）→正文禁止写成账本；勿报余额/流水，除非细纲缺钱或单笔≥%.0f万门槛。'
            % (relax / 10000, float(mip.get('big_ticket_min_yuan', 100000)) / 10000)
        )
    elif bal is not None and stage == 'grassroots':
        floor = float(mip.get('grassroots_pressure_below', 15000))
        if bal >= floor:
            parts.append('草根期但余额尚可→少写数，钱戏留给缺钱章节。')
        else:
            parts.append('草根期余额偏低→可写数、可算。')
    return '【正文用钱】' + ' '.join(parts)


# ── 工具1：prepare_chapter ─────────────────────────────
def t_prepare_chapter(args):
    num = int(args.get('chapter_num', 0))
    book_name = args.get('book_name') or _ACTIVE['slug']
    _set_book(book_name)
    cfg = _load_cfg()

    anchors_fp = os.path.join(CORE(), 'voice_anchors.md')
    voice_anchors = _read(anchors_fp) if os.path.exists(anchors_fp) else '（本书尚无 voice_anchors.md）'
    xg = _detail_path()
    detail = ''
    if xg:
        t = _read(xg)
        m = re.search(r'### 第%03d章《(.*?)》\n(.*?)(?=\n### |\Z)' % num, t, re.S)
        if m:
            detail = '第%03d章《%s》细纲：\n%s' % (num, m.group(1), m.group(2).strip())
        else:
            detail = '细纲中未找到第%03d章，请人工核对细纲。' % num
    cal = os.path.join(CORE(), '时间线日历.md')
    last_date = '未知'
    if os.path.exists(cal):
        rows = re.findall(r'\| 第(\d+)章 \| (\d{4}年\d{1,2}月\d{1,2}日（周[^）]*）)', _read(cal))
        if rows:
            last_date = rows[-1][1]
    panel = os.path.join(CORE(), '机房状态面板.md')
    balance = '未知'
    if os.path.exists(panel):
        m = re.search(r'当前可用资金：([\d.]+) 元', _read(panel))
        if m:
            balance = m.group(1) + ' 元'
    buckets = _buckets()
    voices = _voice_cards()
    outline_text = detail
    scene_text = outline_text
    prev_fp = _chapter_file(num - 1) if num > 1 else None
    if prev_fp:
        scene_text = scene_text + chr(10) + _read(prev_fp)[-1200:]
    character_voice_profiles = _build_character_voice_profiles(cfg, scene_text)
    unmapped_character_hints = _detect_unmapped_character_hints(cfg, outline_text)
    picked_voices = []
    for name, card in voices.items():
        if name in outline_text or name in ('野路子客户',):
            picked_voices.append('### ' + name + chr(10) + card)
    if not picked_voices:
        picked_voices = ['（本章出场人物未匹配到声线卡，按人物档案性格底色写）']
    saturated = set()
    for c in _window_counts(num).values():
        saturated |= {w for w, n in c.items() if n >= 2}
    fresh = [w for w in buckets if w not in saturated]
    picks = random.sample(fresh, 2) if len(fresh) >= 2 else fresh[:2]
    core_facts = cfg.get('core_facts', [])
    fin_lock = _build_fin_lock(cfg, balance, detail)
    task_top = _build_task_card_top(cfg, character_voice_profiles, unmapped_character_hints)
    th = cfg.get('thresholds', {})
    card = {
        'task_card_top': task_top,
        'prewrite_lock': fin_lock,
        'core_facts': core_facts,
        'chapter': '第%03d章' % num,
        'word_target': '硬规划卡≤250字 → 正文3200起步上不封顶（硬伤<2200 FAIL）；5001~7500拆2章、>7500拆3章（每章≥2500）',
        'last_calendar_date': last_date,
        'current_balance': balance,
        'fresh_life_words': picks,
        'avoid_words': sorted(saturated),
        'outline': detail,
        'era_anchor': ('年代常识红线：' + str(cfg.get('book_meta', {}).get('era', '20XX')).rstrip('年') + '年——网吧主力机为奔腾4；线上支付仅限银行转账/邮局汇款/现金定金，禁现代电商托管词'),
        'dedup_law': '旁白演过的事件，台词禁止原封不动复述三点',
        'ending_lock': '章末落在具体危机/电话/对手动作，禁文艺空镜头',
        'book_name': _ACTIVE['slug'],
        'voice_anchors': voice_anchors,
        'voice_cards': picked_voices,
        'character_voice_profiles': character_voice_profiles,
        'unmapped_character_hints': unmapped_character_hints,
        'voice_openers_hint': random.sample(cfg.get('voice_openers', {}).get('lin_ye', ['这么着']), 1)[0] + '（林烨）；' + random.sample(cfg.get('voice_openers', {}).get('zhang_xuan', ['等会儿']), 1)[0] + '（章旋）',
        'split_chapter_protocol': cfg.get('split_chapter', {}),
        'pipeline': (
            'prepare -> 极简概要 -> 写正文 -> [若>5000拆N+N+1] '
            '-> 每章 qc_check -> commit_chapter_state 或 commit_split_chapter_run / commit_split_chapter_pair'
        ),
    }
    return json.dumps(card, ensure_ascii=False, indent=2)

# ── 工具2：qc_check_chapter ─────────────────────────────
SUGGESTIONS = {
    'F1': '破折号改句号/冒号/逗号（仅对话打断保留——）',
    'F5': '删AI口癖，全章合计<=2个',
    'F7': '删除2006跨时代词（微信/扫码/网约车等）',
    'F8': '长段落拆短，单段<=120字',
    'F9': '删除违禁词（偷电/他妈等）',
    'F13': '字数不足补场景/对话；超2800删冗余',
    'F14': '口水词零容忍，直接删',
    'F15': '设定口径违禁词删除（UPS层级/毒舌等）',
    'F17': '补五感词（视/听/嗅/触/味各>=1）',
    'F18': '生活场景词<=2个，同义轮换',
    'F19': '章末泄气改强钩子（电话/危机/悬念）',
    'F20': '涉敏公司名改代称（GPU厂/某家上市半导体）',
    'F22': '三章开头滑窗：刷新章首视角/词频',
    'F23': '章末加叙事钩子（禁止总结收尾）',
    'F24': '言情套路词仅可进对话，旁白删除',
    'F25': '结尾无场景收束则补动作/物件收尾',
    'F26': '生活名词刷词：单章同词>=3FAIL，同义轮换降频',
    'F27': '切入机房前150字补物理掩护（反锁/拉帘/确认无人）',
    'F28': '旁白破折号改句号/冒号',
    'F29': '正文日期与日历对齐，不得倒流',
}

def t_qc_check_chapter(args):
    _set_book(args.get('book_name'))
    num = int(args.get('chapter_num', 0))
    fp = _chapter_file(num)
    if not fp:
        return json.dumps({'error': '第%03d章正文文件不存在' % num})
    out = subprocess.run(
        [sys.executable, QC, '--book', _ACTIVE['slug'], '%03d' % num],
        capture_output=True,
        text=True,
        timeout=120,
    ).stdout
    words = 0
    m = re.search(r'（(\d+)字）', out)
    if m:
        words = int(m.group(1))
    fails = []
    for line in out.splitlines():
        if '>>> 硬伤 FAIL' in line:
            payload = line.split('>>> 硬伤 FAIL', 1)[-1].lstrip('：: ')
            for seg in re.split(r'\s*\|\s*', payload):
                m = re.match(r'(F\d+)\s*(.*)', seg.strip())
                if m:
                    fails.append({'code': m.group(1), 'desc': m.group(2).strip(), 'detail': ''})
            continue
        m = re.match(r'\s*❌ (F\d+)([^（]*)(（(.*?)）)?', line)
        if m:
            fails.append({'code': m.group(1), 'desc': m.group(2).strip(),
                          'detail': (m.group(4) or '').strip()})
    stamp_summary = ''
    for line in out.splitlines():
        if '【稿尾已更新】' in line:
            stamp_summary = line.strip().split('【稿尾已更新】', 1)[-1].strip()
            break
    footer_meta = []
    if fp and os.path.isfile(fp):
        try:
            from chapter_meta import parse_chapter_file
            with open(fp, encoding='utf-8') as cf:
                _, _, footer_meta = parse_chapter_file(cf.read())
        except Exception:
            pass
    seen = set()
    uniq = []
    for f_ in fails:
        key = f_['code']
        if key in seen:
            continue
        seen.add(key)
        f_['suggestion'] = SUGGESTIONS.get(f_['code'], '对照 GEMINI.md 硬伤区修复')
        uniq.append(f_)
    return json.dumps(
        {
            'chapter': '第%03d章' % num,
            'words': words,
            'passed': not uniq,
            'fails': uniq,
            'qc_stamp_summary': stamp_summary,
            'chapter_footer_meta': footer_meta,
        },
        ensure_ascii=False,
        indent=2,
    )


def _book_index_path():
    idxf = os.path.join(_ACTIVE['base'], 'INDEX.md')
    return idxf


def _index_max_settled_chapter():
    idxf = _book_index_path()
    if not os.path.exists(idxf):
        return 0
    max_n = 0
    for ln in _read(idxf).splitlines():
        if re.search(r'第\d+章起', ln):
            continue
        m = re.match(r'\|\s*第(\d{3})章\s*\|', ln)
        if not m:
            continue
        if re.search(r'\|\s*—\s*\|', ln) and '未写' in ln:
            continue
        max_n = max(max_n, int(m.group(1)))
    return max_n


def _chapter_row_exists(num):
    idxf = _book_index_path()
    if not os.path.exists(idxf):
        return False
    t = _read(idxf)
    return bool(re.search(r'\|\s*第%03d章\s*\|' % num, t))


def _compute_balance_after_delta(delta):
    """按 accounting_stage 计算结算后余额；返回 (old, new, stage)"""
    panel = os.path.join(CORE(), '机房状态面板.md')
    stage_cfg = _load_cfg().get('accounting_stage', {})
    current_stage = stage_cfg.get('current_stage', 'grassroots')
    t = _read(panel)
    m = re.search(r'当前可用资金：([\d.]+) 元', t)
    if not m:
        return None, None, current_stage
    old = float(m.group(1))
    new = round(old + float(delta or 0), 2)
    if current_stage == 'company' and stage_cfg.get('company_granularity') == 'wan_only':
        if abs(delta) >= 10000 or abs(new) >= 100000:
            new = float(int(round(new / 10000.0)) * 10000)
    return old, new, current_stage


def _write_panel_settlement(num, delta, summary, title, old, new, stage):
    panel = os.path.join(CORE(), '机房状态面板.md')
    t = _read(panel)
    wan = new / 10000.0
    fund_line = (
        '当前可用资金：%.2f 元（约 %.1f 万，%s期记账·第%03d章结算；'
        % (new, wan, stage, num)
        + ('无新增收入' if not delta else '本章变动 %+.0f 元' % delta)
        + '）'
    )
    t = re.sub(r'- 当前可用资金：.*', '- ' + fund_line, t, count=1)
    rev = '第%03d章%s' % (num, ('：' + (summary[:60] if summary else title or '')) if (summary or title) else '无新增入账')
    t = re.sub(r'- 最近章节营收：.*', '- 最近章节营收：' + rev, t, count=1)
    _write(panel, t)


# ── 工具3：commit_chapter_state ─────────────────────────
def t_commit_chapter_state(args):
    _set_book(args.get('book_name'))
    num = int(args.get('chapter_num', 0))
    date_str = args.get('date_str', '')
    delta = float(args.get('balance_delta', 0) or 0)
    summary = args.get('summary', '')
    title = args.get('title', '')
    words = int(args.get('words', 0) or 0)
    force = bool(args.get('force_sequential', False))
    new_character_profiles = args.get('new_character_profiles')
    if isinstance(new_character_profiles, str) and new_character_profiles.strip():
        try:
            new_character_profiles = json.loads(new_character_profiles)
        except Exception:
            new_character_profiles = None
    done = []
    if not _chapter_file(num):
        return json.dumps({'error': '正文文件不存在，禁止空结算：第%03d章' % num})
    next_required = _index_max_settled_chapter() + 1
    if not _chapter_row_exists(num) and num != next_required and not force:
        return json.dumps({
            'error': '章号不连续，禁止跳号/漏账',
            'expected_chapter_num': next_required,
            'received': num,
            'hint': '拆章须连续入账，或用 commit_split_chapter_run / commit_split_chapter_pair（预期首章第%d章）' % next_required,
        }, ensure_ascii=False)
    # 1) 时间线日历：追加行
    cal = os.path.join(CORE(), '时间线日历.md')
    if os.path.exists(cal):
        t = _read(cal)
        row = '| 第%03d章 | %s | | %s | %s |' % (num, date_str, title or summary[:6], summary)
        if re.search(r'\| 第%03d章 \|' % num, t):
            done.append('日历行已存在，跳过')
        else:
            lines = t.rstrip().splitlines()
            idx = max([i for i, l in enumerate(lines) if re.match(r'\| 第\d+章 \|', l)], default=len(lines))
            lines.insert(idx + 1, row)
            _write(cal, chr(10).join(lines) + chr(10))
            done.append('时间线日历已追加行')
    # 2) 机房状态面板：结算资金（accounting_stage 口径）
    panel = os.path.join(CORE(), '机房状态面板.md')
    if os.path.exists(panel):
        old, new, stage_note = _compute_balance_after_delta(delta)
        if old is None:
            done.append('面板资金行未匹配，请人工核对')
        else:
            _write_panel_settlement(num, delta, summary, title, old, new, stage_note)
            done.append('面板资金 %s -> %s 元（stage=%s）' % ('%.2f' % old, '%.2f' % new, stage_note))
    # 3) 本书 INDEX 章表行（books/<书>/INDEX.md）
    idxf = _book_index_path()
    if os.path.exists(idxf):
        t = _read(idxf)
        if not re.search(r'\| 第%03d章 \|' % num, t):
            row = '| 第%03d章 | %s | %d | ✅ PASS | 已写（MCP流水线） |' % (num, title or '新章', words)
            lines = t.rstrip().splitlines()
            i = max([i for i, l in enumerate(lines) if l.startswith('| 第') and l.endswith('|')], default=len(lines) - 1)
            lines.insert(i + 1, row)
            _write(idxf, chr(10).join(lines) + chr(10))
            done.append('INDEX 章表已追加行')
    # 4) 新配角性格原型永久固化
    if args.get('promote_golden'):
        try:
            import ag_evolution
            ch_fp = _chapter_file(num)
            if ch_fp:
                pr = ag_evolution.promote_golden(
                    _ACTIVE['slug'], ch_fp, force=True,
                    note='commit 第%03d章' % num)
                if pr.get('promoted'):
                    done.append('黄金晋升: %s' % os.path.basename(pr.get('golden_file', '')))
                elif pr.get('error'):
                    done.append('黄金晋升跳过: %s' % pr.get('error'))
        except Exception as ex:
            done.append('黄金晋升异常: %s' % ex)
    if new_character_profiles:
        n_new = _persist_new_character_profiles(new_character_profiles)
        if n_new:
            done.append('character_archetypes_map 新增 %d 项' % n_new)
        elif new_character_profiles:
            done.append('character_archetypes_map 无新增（重名或原型无效）')
    # 5) 连载挂机日志留痕
    logf = os.path.join(CORE(), '连载挂机日志.md')
    entry = ('\n- 【MCP结算】第%03d章 %s：%s | 日历 %s | 资金变动 %+.1f 元' %
             (num, title or '', summary, date_str, delta))
    if os.path.exists(logf):
        with open(logf, 'a', encoding='utf-8') as f:
            f.write(entry + chr(10))
        done.append('挂机日志已留痕')
    payload = {'chapter': '第%03d章' % num, 'settled': done}
    try:
        import ag_evolution
        nudge = ag_evolution.contribute_nudge(_ACTIVE['slug'], action='check', chapter_num=num)
        payload['contribute_nudge'] = nudge
        if nudge.get('show'):
            done.append(nudge.get('message', '回传提醒：见 AG回传提醒.md'))
    except Exception as ex:
        payload['contribute_nudge_error'] = str(ex)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def t_commit_split_chapter_run(args):
    """拆章连续入账：2~3 章各 qc 后按序 commit_chapter_state，禁止跳号/漏账。"""
    _set_book(args.get('book_name'))
    chapters = args.get('chapters') or []
    if len(chapters) not in (2, 3):
        return json.dumps({'error': 'chapters 须为 2 或 3 个连续章结算包',
                           'count': len(chapters)}, ensure_ascii=False)
    nums = []
    for i, ch in enumerate(chapters):
        if not isinstance(ch, dict):
            return json.dumps({'error': 'chapters[%d] 须为对象' % i}, ensure_ascii=False)
        nums.append(int(ch.get('chapter_num', 0)))
    for i in range(len(nums) - 1):
        if nums[i + 1] != nums[i] + 1:
            return json.dumps({'error': '章号必须连续递增', 'chapter_nums': nums}, ensure_ascii=False)
    need = _index_max_settled_chapter() + 1
    if nums[0] != need:
        return json.dumps({'error': '章号不连续',
                           'expected_first_chapter_num': need,
                           'received_first': nums[0]}, ensure_ascii=False)
    slug = _ACTIVE['slug']
    for n in nums:
        if not _chapter_file(n):
            return json.dumps({'error': '正文缺失：第%03d章' % n}, ensure_ascii=False)
        qc = json.loads(t_qc_check_chapter({'chapter_num': n, 'book_name': slug}))
        if not qc.get('passed'):
            return json.dumps({'error': '第%03d章 qc 未通过，禁止结算' % n, 'qc': qc},
                              ensure_ascii=False)
    settled = []
    for ch in chapters:
        payload = dict(ch)
        payload['book_name'] = slug
        r = json.loads(t_commit_chapter_state(payload))
        if r.get('error'):
            return json.dumps({'error': '拆章结算中断（前几章可能已入账，请人工核对）',
                               'failed_chapter': payload.get('chapter_num'),
                               'detail': r, 'settled_before': settled}, ensure_ascii=False)
        settled.append(r)
    return json.dumps({'split': True, 'parts': len(nums),
                       'chapters': ['第%03d章' % n for n in nums],
                       'results': settled}, ensure_ascii=False, indent=2)


def t_commit_split_chapter_pair(args):
    """拆章双入账（兼容）：等同 commit_split_chapter_run 的 2 章包。"""
    return t_commit_split_chapter_run({
        'book_name': args.get('book_name'),
        'chapters': [args.get('first') or {}, args.get('second') or {}],
    })


def t_list_books(args):
    out = []
    for name in sorted(os.listdir(BOOKS)):
        if name.startswith('_') or not os.path.isdir(os.path.join(BOOKS, name)):
            continue
        base = os.path.join(BOOKS, name)
        chs = len(glob.glob(os.path.join(base, '02_正文', '第*章*.md')))
        out.append({'id': name, 'chapters': chs})
    return json.dumps({'books': out, 'active': _ACTIVE['slug']}, ensure_ascii=False, indent=2)


def t_init_new_book(args):
    title = (args.get('title') or '新书').strip()
    era = str(args.get('era_year') or args.get('era') or '20XX')
    slug = args.get('book_slug') or args.get('folder')
    if not slug:
        n = len([x for x in os.listdir(BOOKS) if not x.startswith('_')]) + 1
        slug = '%02d_%s' % (n, title[:12])
    dest = os.path.join(BOOKS, slug)
    if os.path.exists(dest):
        return json.dumps({'error': '目录已存在', 'book_dir': dest})
    shutil.copytree(TEMPLATE, dest)
    cfg_p = os.path.join(dest, '00_核心设定', 'book_config.yaml')
    if os.path.exists(cfg_p):
        txt = _read(cfg_p)
        txt = txt.replace('title: 新书模板', 'title: ' + title)
        if 'era_year:' in txt:
            txt = re.sub(r'era_year:\s*\d+', 'era_year: ' + re.sub(r'[^0-9]', '', era)[:4], txt)
        _write(cfg_p, txt)
    _set_book(slug)
    return json.dumps({'book_dir': dest, 'slug': slug, 'created': True}, ensure_ascii=False, indent=2)

# ── 工具4：init_book_scaffold ──────────────────────────
GENRES = {
    '网文': {'word_min': 2500, 'word_max': 2800, 'para_limit': 120},
    '系统流': {'word_min': 2500, 'word_max': 2800, 'para_limit': 120},
    '都市': {'word_min': 2500, 'word_max': 2800, 'para_limit': 120},
}

def t_init_book_scaffold(args):
    book_dir = args.get('book_dir', '')
    preset = args.get('genre_preset', '网文')
    if not book_dir:
        return json.dumps({'error': 'book_dir 必填'})
    base = os.path.join(BOOKS, book_dir) if not os.path.isabs(book_dir) else book_dir
    for sub in ('00_核心设定', '01_大纲与细纲', '02_正文', '03_发布导出', 'tests', 'scripts'):
        os.makedirs(os.path.join(base, sub), exist_ok=True)
    cfg = GENRES.get(preset, GENRES['网文'])
    era_hint = args.get('era', '20XX年')
    cfg_doc = {
        'book_meta': {'title': '新书（%s预设）' % preset, 'config_version': 1, 'era': era_hint},
        'thresholds': cfg,
        'f05': {'ai_blacklist': []}, 'f07': {'anachronism': []},
        'f09': {'banned': []}, 'f14': {'crutch': []},
        'f15': {'setting_violation': []}, 'f17': {'sense_words': {}},
        'f18': {'life_words': []}, 'f19': {'ending_neg': [], 'ending_hook': []},
        'f20': {'sensitive_company': []}, 'f24': {'romance_tirse': []},
        'f26': {'life_buckets': [], 'exempt_words': [],
                'single_chapter_fail': 3, 'window_chapters': 3, 'window_warn': 4},
        'f27': {'entry_pattern': '切入随手机房|踏入机房',
                'phys_cover_words': ['反锁', '拉严窗帘', '确认无人']},
        'f29': {'flashback_words': ['前世', '回忆', '当年']},
        'f30': {'action_words': [], 'sys_words': [], 'act_ratio': 1.5, 'sys_ratio': 0.8},
        'f33': {'blacklist': [], 'speech_list_pattern': '第[一二三四五六七八九十]+[^，。？！]{{0,12}}第[一二三四五六七八九十]+[^，。？！]{{0,12}}第[一二三四五六七八九十]+',
                'short_assert_pattern': '', 'repeat_rhetoric_pattern': ''},
        'f34': {'meta_leak_blacklist': ['排比', '大词', '爽点', '钩子', '弧光', '伏笔', '黄金三章', '四幕', '人设', '金手指']},
        'f35': {'secret_terms': [], 'unaware_characters': []},
    }
    with open(os.path.join(base, '00_核心设定', 'book_config.json'), 'w', encoding='utf-8') as f:
        json.dump(cfg_doc, f, ensure_ascii=False, indent=2)
    readme = ('# %s\n\n标准化目录已生成。词表/阈值填 `00_核心设定/book_config.yaml`；\n'
              '质检与 MCP 使用仓库根目录 `engine/qc_check.py` 与 `engine/novel_mcp_server.py`。\n' % base)
    with open(os.path.join(base, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(readme)
    return json.dumps({'book_dir': base, 'created': True,
                       'note': '目录+默认配置已生成；词表为空待填，阈值按%s预设' % preset},
                      ensure_ascii=False, indent=2)



def t_ag_distill_human_edit(args):
    """人工改稿反向蒸馏：git diff / before 对比 → AG进化台账提案。"""
    import ag_evolution
    out = ag_evolution.distill_human_edit(
        args.get('book_name') or _ACTIVE['slug'],
        args.get('file') or args.get('chapter_file') or '',
        from_git=bool(args.get('from_git')),
        before_path=args.get('before_path') or args.get('before'),
    )
    return json.dumps(out, ensure_ascii=False, indent=2)


def t_ag_promote_golden(args):
    """黄金样本晋升：qc PASS 后复制到 tests/golden/。"""
    import ag_evolution
    slug = args.get('book_name') or _ACTIVE['slug']
    fn = args.get('file') or args.get('chapter_file')
    if not fn and args.get('chapter_num'):
        fp = _chapter_file(int(args.get('chapter_num')))
        fn = fp
    out = ag_evolution.promote_golden(
        slug, fn or '', force=bool(args.get('force', True)), note=args.get('note') or '',
    )
    return json.dumps(out, ensure_ascii=False, indent=2)


def t_ag_pain_cluster_scan(args):
    """长痛点聚类：全书 WARN + 挂机日志 → AG进化台账。"""
    import ag_evolution
    out = ag_evolution.pain_cluster_scan(args.get('book_name') or _ACTIVE['slug'])
    return json.dumps(out, ensure_ascii=False, indent=2)


def t_ag_contribute_nudge(args):
    """写完 N 章主动回传提醒：生成 AG回传提醒.md，不自动上传。"""
    import ag_evolution
    action = args.get('action') or 'check'
    ch = args.get('chapter_num')
    if ch is not None:
        ch = int(ch)
    out = ag_evolution.contribute_nudge(
        args.get('book_name') or _ACTIVE['slug'],
        action=action,
        chapter_num=ch,
        write_packet=not bool(args.get('no_write')),
    )
    return json.dumps(out, ensure_ascii=False, indent=2)


# ── MCP stdio JSON-RPC 主循环 ─────────────────────────
TOOLS = {
    'list_books': (t_list_books, []),
    'init_new_book': (t_init_new_book, ['title']),
    'prepare_chapter': (t_prepare_chapter, ['chapter_num', 'book_name']),
    'qc_check_chapter': (t_qc_check_chapter, ['chapter_num', 'book_name']),
    'commit_chapter_state': (t_commit_chapter_state,
                             ['chapter_num', 'date_str', 'balance_delta', 'summary']),
    'commit_split_chapter_run': (t_commit_split_chapter_run, ['chapters']),
    'commit_split_chapter_pair': (t_commit_split_chapter_pair, ['first', 'second']),
    'init_book_scaffold': (t_init_book_scaffold, ['book_dir', 'genre_preset']),
    'ag_distill_human_edit': (t_ag_distill_human_edit, ['file']),
    'ag_promote_golden': (t_ag_promote_golden, []),
    'ag_pain_cluster_scan': (t_ag_pain_cluster_scan, []),
    'ag_contribute_nudge': (t_ag_contribute_nudge, []),
}

def _reply(obj):
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + chr(10))
    sys.stdout.flush()

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        rid = req.get('id')
        method = req.get('method', '')
        if method == 'initialize':
            _reply({'jsonrpc': '2.0', 'id': rid, 'result': {
                'protocolVersion': '2024-11-05',
                'capabilities': {'tools': {}},
                'serverInfo': {'name': 'novel-mcp', 'version': '1.0'}}})
        elif method == 'tools/list':
            _reply({'jsonrpc': '2.0', 'id': rid, 'result': {'tools': [
                {'name': n, 'description': d.__doc__ or n,
                 'inputSchema': {'type': 'object',
                                 'properties': {p: {'type': ['string', 'number']}
                                                for p in ps},
                                 'required': ps}}
                for n, (d, ps) in TOOLS.items()]}})
        elif method == 'tools/call':
            p = req.get('params', {})
            name = p.get('name', '')
            if name not in TOOLS:
                _reply({'jsonrpc': '2.0', 'id': rid,
                        'error': {'code': -32602, 'message': '未知工具 ' + name}})
                continue
            args = p.get('arguments', {})
            try:
                text = TOOLS[name][0](args)
            except Exception as e:
                text = json.dumps({'error': '%s: %s' % (type(e).__name__, e)})
            _reply({'jsonrpc': '2.0', 'id': rid, 'result': {
                'content': [{'type': 'text', 'text': text}]}})
        elif rid is not None:
            _reply({'jsonrpc': '2.0', 'id': rid, 'result': {}})

if __name__ == '__main__':
    main()
