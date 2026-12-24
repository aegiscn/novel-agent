#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ag_evolution.py — Novel-Agent 进化闭环
  distill     人工改稿反向蒸馏（git diff / 前后文件）→ 写入本书 AG进化台账.md
  promote     黄金样本晋升（qc PASS + 门槛）→ tests/golden/ + registry
  pain-scan   长痛点聚类（全章 qc WARN + 挂机日志关键词）

用法：
  python engine/ag_evolution.py distill --book <书目> --file <章文件> [--from-git]
  python engine/ag_evolution.py promote --book <书目> --file <章文件> [--force]
  python engine/ag_evolution.py pain-scan --book <书目> [--variant v0]
  python engine/ag_evolution.py compare --book <书目> [--from 1] [--to 99]
  python engine/ag_evolution.py contribute-nudge --book <书目> [--action check|mark|dismiss|packet]
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOKS = os.path.join(ROOT, "books")
REGISTRY_YAML = os.path.join(ROOT, "skills", "ag_evolution.yaml")
GOLDEN_DIR = os.path.join(ROOT, "tests", "golden")
PROMOTION_REGISTRY = os.path.join(GOLDEN_DIR, "promotion_registry.json")

sys.path.insert(0, os.path.join(ROOT, "engine"))
import qc_check  # noqa: E402


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _load_evolution_cfg():
    try:
        import yaml
        if os.path.exists(REGISTRY_YAML):
            return yaml.safe_load(open(REGISTRY_YAML, encoding="utf-8")) or {}
    except Exception:
        pass
    return {}


def resolve_book_slug(slug):
    if not slug:
        slugs = [
            n
            for n in sorted(os.listdir(BOOKS))
            if not n.startswith("_") and os.path.isdir(os.path.join(BOOKS, n))
        ]
        if not slugs:
            raise FileNotFoundError("books/ 下无书目")
        if len(slugs) == 1:
            return slugs[0]
        raise FileNotFoundError("请用 --book 指定：" + "、".join(slugs))
    direct = os.path.join(BOOKS, slug)
    if os.path.isdir(direct):
        return os.path.basename(direct)
    for name in sorted(os.listdir(BOOKS)):
        if name.startswith("_"):
            continue
        if name.startswith(slug) or slug in name:
            return name
    raise FileNotFoundError("未找到书目: %s" % slug)


def book_core(slug):
    return os.path.join(BOOKS, slug, "00_核心设定")


def _load_book_variants(slug):
    try:
        import yaml
        p = os.path.join(book_core(slug), "book_config.yaml")
        if os.path.exists(p):
            raw = yaml.safe_load(open(p, encoding="utf-8")) or {}
            return raw.get("variants") or {}
    except Exception:
        pass
    return {}


def book_body(slug, variant=None):
    base = os.path.join(BOOKS, slug)
    if variant:
        sub = (_load_book_variants(slug).get(variant) or {}).get("body_subdir")
        if sub:
            return os.path.join(base, sub)
    return os.path.join(base, "02_正文")


def compare_report_dir(slug):
    return os.path.join(book_core(slug), "版本对比")


def ledger_path(slug):
    return os.path.join(book_core(slug), "AG进化台账.md")


def ensure_ledger(slug):
    p = ledger_path(slug)
    if os.path.exists(p):
        return p
    tpl = """# AG 进化台账

> 人工改稿反向蒸馏提案、黄金样本晋升记录、周期性痛点聚类报告。**只记结论与落点，不复制正文。**

## 一、反向蒸馏待办（人审后改 qc/skills/原型库）

（暂无）

## 二、黄金样本晋升记录

（暂无）

## 三、长痛点聚类扫描

（暂无）
"""
    _write(p, tpl)
    return p


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _git_diff_file(path):
    try:
        r = subprocess.run(
            ["git", "diff", "--", path],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout
        r2 = subprocess.run(
            ["git", "diff", "HEAD", "--", path],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return r2.stdout or ""
    except Exception:
        return ""


def _diff_from_pair(before_path, after_path):
    a = _read(before_path).splitlines()
    b = _read(after_path).splitlines()
    return "\n".join(
        difflib.unified_diff(a, b, fromfile=before_path, tofile=after_path, lineterm="")
    )


def _analyze_diff(diff_text):
    """启发式归类人工改稿，输出蒸馏提案列表。"""
    if not diff_text or not diff_text.strip():
        return []
    removed, added = [], []
    for ln in diff_text.splitlines():
        if ln.startswith("---") or ln.startswith("+++"):
            continue
        if ln.startswith("-") and not ln.startswith("---"):
            removed.append(ln[1:])
        elif ln.startswith("+") and not ln.startswith("+++"):
            added.append(ln[1:])
    rem_join = "\n".join(removed)
    add_join = "\n".join(added)
    proposals = []

    ai_phrases = ["与此同时", "总而言之", "不仅如此", "闪过一丝", "深吸一口气", "拉开了序幕"]
    for w in ai_phrases:
        if w in rem_join and w not in add_join:
            proposals.append({
                "layer": "qc_blacklist",
                "signal": "删除 AI 口癖「%s」" % w,
                "action": "复核 book_config f05/f31；若模式复发则加入黑名单或加强 chapter-writer 三不写",
            })

    if rem_join.count("——") > add_join.count("——") + 1:
        proposals.append({
            "layer": "writer_skill",
            "signal": "削减旁白破折号",
            "action": "强化 F28/F1 与场景集中铁律；对话打断外改逗号/句号",
        })

    loc_words = ["工商局", "公交", "海鲜城", "刻章", "支行", "出租车", "展厅"]
    loc_removed = sum(1 for w in loc_words if w in rem_join and w not in add_join)
    if loc_removed >= 2:
        proposals.append({
            "layer": "writer_skill",
            "signal": "压缩多地点跑腿（疑似一日打卡）",
            "action": "写前规划卡锁定≤2主场景；转场改 1~2 句旁白",
        })

    if re.search(r"20\d{2}年", add_join) and not re.search(r"20\d{2}年", rem_join):
        proposals.append({
            "layer": "qc_blacklist",
            "signal": "新增台词报年份",
            "action": "保持 F2 零容忍；改稿改为「今年/眼下」",
        })

    if len(removed) > len(added) * 1.4 and len(removed) > 30:
        proposals.append({
            "layer": "writer_skill",
            "signal": "大段删繁（篇幅精简 %d→%d 行量级）" % (len(removed), len(added)),
            "action": "将删掉的重复博弈/复述模式写入挂机日志「模式性错误」供 pain-scan 聚类",
        })

    dlg_rem = len(re.findall(r"“[^”]+”", rem_join))
    dlg_add = len(re.findall(r"“[^”]+”", add_join))
    if dlg_add > dlg_rem + 4:
        proposals.append({
            "layer": "archetype_taboos",
            "signal": "对白增量明显",
            "action": "对照 character_voice_profiles 复核每人 taboos/口癖，避免同质说明文",
        })

    if not proposals:
        proposals.append({
            "layer": "writer_skill",
            "signal": "人工改动已发生（未命中自动分类）",
            "action": "人审 diff：将可复现模式手动记入本章挂机日志 + 对应 skill 一条铁律",
        })
    return proposals


def distill_human_edit(book_slug, chapter_file, from_git=False, before_path=None):
    slug = resolve_book_slug(book_slug)
    body = book_body(slug)
    if not os.path.isabs(chapter_file):
        fp = os.path.join(body, chapter_file)
    else:
        fp = chapter_file
    if not os.path.exists(fp):
        return {"error": "文件不存在", "path": fp}

    if before_path:
        diff = _diff_from_pair(before_path, fp)
        source = "pair:%s" % before_path
    elif from_git:
        diff = _git_diff_file(fp)
        source = "git diff"
    else:
        diff = _git_diff_file(fp)
        source = "git diff (default)"

    proposals = _analyze_diff(diff)
    ledger = ensure_ledger(slug)
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    block = [
        "",
        "### 蒸馏提案 %s · %s" % (ts, os.path.basename(fp)),
        "- **来源**：%s" % source,
        "- **指纹**：%s" % _sha256_file(fp),
    ]
    for i, p in enumerate(proposals, 1):
        block.append("- **%d. [%s]** %s" % (i, p["layer"], p["signal"]))
        block.append("  - 建议落点：%s" % p["action"])
    block.append("- **状态**：待人工批准（批准后改对应权威文件并跑 regress）")
    block.append("")

    text = _read(ledger)
    marker = "## 一、反向蒸馏待办"
    if marker in text and "（暂无）" in text.split(marker, 1)[1].split("##", 1)[0]:
        text = text.replace(
            "## 一、反向蒸馏待办（人审后改 qc/skills/原型库）\n\n（暂无）",
            "## 一、反向蒸馏待办（人审后改 qc/skills/原型库）\n",
            1,
        )
    text = text.rstrip() + "\n" + "\n".join(block)
    _write(ledger, text + "\n")

    return {
        "book": slug,
        "file": fp,
        "source": source,
        "proposals": proposals,
        "ledger": ledger,
        "diff_lines": len(diff.splitlines()) if diff else 0,
    }


def _load_promotion_registry():
    if os.path.exists(PROMOTION_REGISTRY):
        return json.loads(_read(PROMOTION_REGISTRY))
    return {"version": 1, "promotions": []}


def _save_promotion_registry(doc):
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    _write(PROMOTION_REGISTRY, json.dumps(doc, ensure_ascii=False, indent=2) + "\n")


def promote_golden(book_slug, chapter_file, force=False, note=""):
    cfg = _load_evolution_cfg().get("golden_promote", {})
    min_words = int(cfg.get("min_words", 2500))
    max_warn = int(cfg.get("max_warn", 10))
    require_flag = cfg.get("require_explicit_flag", True)
    if require_flag and not force:
        return {
            "error": "晋升需显式确认",
            "hint": "CLI 加 --force 或 commit_chapter_state promote_golden:true",
        }

    slug = resolve_book_slug(book_slug)
    body = book_body(slug)
    fp = chapter_file if os.path.isabs(chapter_file) else os.path.join(body, chapter_file)
    if not os.path.exists(fp):
        return {"error": "文件不存在", "path": fp}

    qc_check.set_book(slug)
    r = qc_check.qc_one(fp)
    if r.get("fails"):
        return {"error": "qc FAIL 禁止晋升", "fails": r["fails"]}
    words = int(r.get("words") or 0)
    warns = r.get("warns") or []
    if words < min_words:
        return {"error": "字数低于门槛", "words": words, "min_words": min_words}
    if len(warns) > max_warn:
        return {"error": "WARN 过多", "warn_count": len(warns), "max_warn": max_warn}

    digest = _sha256_file(fp)
    reg = _load_promotion_registry()
    base = os.path.basename(fp)
    for item in reg.get("promotions", []):
        if item.get("sha256") == digest:
            return {"promoted": False, "reason": "同内容已晋升", "golden": item.get("golden_file")}

    os.makedirs(GOLDEN_DIR, exist_ok=True)
    dest = os.path.join(GOLDEN_DIR, base)
    shutil.copy2(fp, dest)
    entry = {
        "book": slug,
        "source": fp,
        "golden_file": dest,
        "sha256": digest,
        "words": words,
        "warn_count": len(warns),
        "promoted_at": dt.datetime.now().isoformat(timespec="seconds"),
        "note": note or "",
    }
    reg.setdefault("promotions", []).append(entry)
    _save_promotion_registry(reg)

    ledger = ensure_ledger(slug)
    line = (
        "\n- **%s** 晋升 `tests/golden/%s`（%d 字，WARN %d）%s\n"
        % (entry["promoted_at"][:10], base, words, len(warns), ("· " + note) if note else "")
    )
    text = _read(ledger)
    if "## 二、黄金样本晋升记录" in text and "（暂无）" in text.split("## 二、黄金样本晋升记录", 1)[1].split("##", 1)[0]:
        text = text.replace(
            "## 二、黄金样本晋升记录\n\n（暂无）",
            "## 二、黄金样本晋升记录\n",
            1,
        )
    _write(ledger, text.rstrip() + line)

    return {"promoted": True, "golden_file": dest, "entry": entry}


def pain_cluster_scan(book_slug, variant=None):
    slug = resolve_book_slug(book_slug)
    cfg = _load_evolution_cfg().get("pain_scan", {})
    log_kw = cfg.get("log_keywords") or []
    warn_top_k = int(cfg.get("warn_top_k", 12))

    qc_check.set_book(slug, variant=variant)
    body = book_body(slug, variant=variant)
    warn_codes = Counter()
    warn_snippets = defaultdict(list)
    chapter_warn_counts = []

    for fn in sorted(os.listdir(body)):
        if not re.match(r"第\d+章", fn):
            continue
        fp = os.path.join(body, fn)
        r = qc_check.qc_one(fp)
        wlist = r.get("warns") or []
        chapter_warn_counts.append((fn, len(wlist), int(r.get("words") or 0)))
        for w in wlist:
            code = w.split()[0] if w else "WARN"
            if code.startswith("⚠️"):
                code = "WARN"
            m = re.match(r"(F\d+|WARN|幕)", w)
            key = m.group(1) if m else w[:24]
            warn_codes[key] += 1
            if len(warn_snippets[key]) < 3:
                warn_snippets[key].append("%s: %s" % (fn, w[:80]))

    log_path = os.path.join(book_core(slug), "连载挂机日志.md")
    log_hits = Counter()
    if os.path.exists(log_path):
        for ln in _read(log_path).splitlines():
            for kw in log_kw:
                if kw in ln:
                    log_hits[kw] += 1

    heavy = sorted(chapter_warn_counts, key=lambda x: -x[1])[:8]
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    variant_label = (" · 变体 `%s`" % variant) if variant else ""
    lines = [
        "",
        "## 长痛点聚类扫描 · %s%s" % (ts, variant_label),
        "",
        "### QC WARN 码频度（正文目录 `%s`）" % os.path.basename(body),
    ]
    for code, n in warn_codes.most_common(warn_top_k):
        lines.append("- **%s**：%d 次" % (code, n))
        for sn in warn_snippets.get(code, [])[:2]:
            lines.append("  - %s" % sn)

    lines.append("")
    lines.append("### WARN 偏高章节")
    for fn, wc, words in heavy:
        if wc > 0:
            lines.append("- %s：WARN %d（%d 字）" % (fn, wc, words))

    if log_hits:
        lines.append("")
        lines.append("### 挂机日志关键词命中")
        for kw, n in log_hits.most_common():
            lines.append("- 「%s」：%d 行" % (kw, n))

    lines.append("")
    lines.append("### 聚类解读（启发式）")
    clusters = []
    nch = max(len(chapter_warn_counts), 1)
    if warn_codes.get("F33", 0) + warn_codes.get("F18", 0) >= nch * 2:
        clusters.append("**说明文/短断言/生活密度**：多场戏偏解释与摘要，需场景集中+博弈回合拉长。")
    if warn_codes.get("F1", 0) + warn_codes.get("F28", 0) >= 3:
        clusters.append("**标点与破折号**：旁白破折号或 dash 超标，改口语句号节奏。")
    if log_hits.get("模式性", 0) + log_hits.get("人工", 0) > 0:
        clusters.append("**模式性反复**：优先走 distill 反向蒸馏固化，而非只改正文。")
    if not clusters:
        clusters.append("暂无明显长痛点簇；保持 regress + 抽检黄金章。")
    for c in clusters:
        lines.append("- %s" % c)
    lines.append("")

    ledger = ensure_ledger(slug)
    text = _read(ledger)
    if "## 三、长痛点聚类扫描" in text and "（暂无）" in text.split("## 三、长痛点聚类扫描", 1)[1][:80]:
        text = text.replace(
            "## 三、长痛点聚类扫描\n\n（暂无）",
            "## 三、长痛点聚类扫描\n",
            1,
        )
    # 只保留最近 3 次扫描块（简易裁剪）
    parts = text.split("## 长痛点聚类扫描 ·")
    if len(parts) > 4:
        head = parts[0]
        tail_blocks = parts[-3:]
        text = head + "## 长痛点聚类扫描 ·" + "## 长痛点聚类扫描 ·".join(tail_blocks)
    _write(ledger, text.rstrip() + "\n" + "\n".join(lines))

    return {
        "book": slug,
        "variant": variant,
        "body_dir": body,
        "warn_top": warn_codes.most_common(warn_top_k),
        "heavy_chapters": heavy[:5],
        "log_hits": dict(log_hits),
        "ledger": ledger,
        "report_md": "\n".join(lines),
    }


def _chapter_files(body_dir):
    out = {}
    if not os.path.isdir(body_dir):
        return out
    for fn in sorted(os.listdir(body_dir)):
        m = re.match(r"第(\d+)章", fn)
        if m:
            out[int(m.group(1))] = os.path.join(body_dir, fn)
    return out


def compare_variants(book_slug, chapter_from=1, chapter_to=99):
    """同名章号 v0 vs v1：字数、FAIL、WARN 并排，写入本书 版本对比/章级对比_最新.md"""
    slug = resolve_book_slug(book_slug)
    variants = _load_book_variants(slug)
    left_key = "v0" if "v0" in variants else None
    right_key = variants.get("active_line") or "v1"
    if left_key is None:
        return {"error": "book_config.yaml 未配置 variants.v0", "book": slug}

    dir_v0 = book_body(slug, left_key)
    dir_v1 = book_body(slug, right_key)
    files_v0 = _chapter_files(dir_v0)
    files_v1 = _chapter_files(dir_v1)
    common = sorted(set(files_v0) & set(files_v1))
    common = [c for c in common if chapter_from <= c <= chapter_to]

    qc_check.set_book(slug)
    rows = []
    for ch in common:
        r0 = qc_check.qc_one(files_v0[ch])
        r1 = qc_check.qc_one(files_v1[ch])
        rows.append(
            {
                "chapter": ch,
                "file_v0": os.path.basename(files_v0[ch]),
                "file_v1": os.path.basename(files_v1[ch]),
                "words_v0": r0.get("words"),
                "words_v1": r1.get("words"),
                "fails_v0": r0.get("fails") or [],
                "fails_v1": r1.get("fails") or [],
                "warns_v0": len(r0.get("warns") or []),
                "warns_v1": len(r1.get("warns") or []),
            }
        )

    only_v0 = sorted(set(files_v0) - set(files_v1))
    only_v1 = sorted(set(files_v1) - set(files_v0))
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    md = [
        "# 章级对比（v0 试稿 vs %s 主轨）" % right_key,
        "",
        "> 生成时间：%s · 引擎：`python engine/ag_evolution.py compare --book %s`" % (ts, slug),
        "",
        "| 章 | v0 字 | v1 字 | Δ字 | v0 FAIL | v1 FAIL | v0 WARN | v1 WARN |",
        "|---|---:|---:|---:|---|---|---:|---:|",
    ]
    for row in rows:
        d_words = (row["words_v1"] or 0) - (row["words_v0"] or 0)
        f0 = "·".join(row["fails_v0"][:2]) or "—"
        f1 = "·".join(row["fails_v1"][:2]) or "—"
        md.append(
            "| %03d | %d | %d | %+d | %s | %s | %d | %d |"
            % (
                row["chapter"],
                row["words_v0"],
                row["words_v1"],
                d_words,
                f0.replace("|", "/"),
                f1.replace("|", "/"),
                row["warns_v0"],
                row["warns_v1"],
            )
        )
    if not rows:
        md.append("| （尚无同章对照） | — | — | — | — | — | — | — |")
    md.append("")
    md.append("## 仅一侧存在的章")
    md.append("- **仅 v0**：%s" % ("、".join("%03d" % c for c in only_v0) or "无"))
    md.append("- **仅 v1**：%s" % ("、".join("%03d" % c for c in only_v1) or "无"))
    md.append("")
    md.append("## 快捷命令")
    md.append("```bash")
    md.append("python3 engine/qc_check.py --book %s --variant v0 001 015" % slug)
    md.append("python3 engine/qc_check.py --book %s 001 015")
    md.append("python3 engine/ag_evolution.py pain-scan --book %s --variant v0" % slug)
    md.append("python3 engine/ag_evolution.py pain-scan --book %s" % slug)
    md.append("```")

    out_dir = compare_report_dir(slug)
    os.makedirs(out_dir, exist_ok=True)
    latest = os.path.join(out_dir, "章级对比_最新.md")
    dated = os.path.join(out_dir, "章级对比_%s.md" % dt.datetime.now().strftime("%Y%m%d_%H%M"))
    text = "\n".join(md) + "\n"
    _write(latest, text)
    _write(dated, text)

    return {
        "book": slug,
        "paired": len(rows),
        "only_v0": only_v0,
        "only_v1": only_v1,
        "report": latest,
        "dated_report": dated,
        "rows": rows,
    }


def _max_chapter_num(slug):
    body = book_body(slug)
    if not os.path.isdir(body):
        return 0
    mx = 0
    for fn in os.listdir(body):
        m = re.match(r"第(\d+)章", fn)
        if m:
            mx = max(mx, int(m.group(1)))
    return mx


def _nudge_state_path(slug):
    return os.path.join(book_core(slug), "ag_contribute_nudge.json")


def _load_nudge_state(slug):
    p = _nudge_state_path(slug)
    if os.path.exists(p):
        try:
            return json.loads(_read(p))
        except Exception:
            pass
    return {"last_nudged_chapter": 0, "dismissed_until_chapter": 0}


def _save_nudge_state(slug, state):
    _write(_nudge_state_path(slug), json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def _nudge_cfg():
    return (_load_evolution_cfg().get("contribute_nudge") or {})


def contribute_nudge(book_slug, action="check", chapter_num=None, write_packet=True):
    """写完每 N 章提示主动回传引擎（不自动上传）。action: check|mark|dismiss|packet"""
    slug = resolve_book_slug(book_slug)
    cfg = _nudge_cfg()
    every_n = int(cfg.get("every_n_chapters", 5))
    dismiss_span = int(cfg.get("dismiss_chapters", every_n))
    packet_name = cfg.get("packet_basename") or "AG回传提醒.md"
    ch = int(chapter_num) if chapter_num is not None else _max_chapter_num(slug)
    state = _load_nudge_state(slug)
    last = int(state.get("last_nudged_chapter") or 0)
    dismissed_until = int(state.get("dismissed_until_chapter") or 0)

    if action == "mark":
        state["last_nudged_chapter"] = ch
        _save_nudge_state(slug, state)
        return {"book": slug, "marked": ch}

    if action == "dismiss":
        state["dismissed_until_chapter"] = ch + dismiss_span
        _save_nudge_state(slug, state)
        return {"book": slug, "dismissed_until_chapter": state["dismissed_until_chapter"]}

    milestone = ch > 0 and ch % every_n == 0
    already = ch <= last
    suppressed = ch <= dismissed_until
    show = bool(milestone and not already and not suppressed)

    packet_path = os.path.join(book_core(slug), packet_name)
    body = ""
    if show or action == "packet":
        body = [
            "# AG 回传提醒（需你主动操作，不会自动上传）",
            "",
            (
                "> 你已写到 **第 %03d 章**（每 **%d** 章提醒一次）。请把**可复用的写作模式**回灌引擎仓，勿上传未脱敏正文。"
                "详见仓库根 [CONTRIBUTING.md](../../CONTRIBUTING.md)。" % (ch, every_n)
            ),
            "## ① 本地蒸馏（有 git 改稿时）",
            "",
            "```bash",
            "PYTHONUTF8=1 python3 engine/ag_evolution.py distill --book \"%s\" --file \"第%03d章 …….md\" --from-git" % (slug, ch),
            "```",
            "",
            "## ② 可选：痛点扫描（贴进 PR 说明）",
            "",
            "```bash",
            "PYTHONUTF8=1 python3 engine/ag_evolution.py pain-scan --book \"%s\"" % slug,
            "```",
            "",
            "## ③ 向上游提 PR（或让维护者 merge）",
            "",
            "- 只改：`engine/`、`skills/`、`tests/`",
            "- PR 用 CONTRIBUTING.md 里的模板",
            "- 合并前维护者跑：`python3 engine/qc_check.py --book %s --regress`" % slug,
            "",
            "## ④ 做完后在本机执行（消除本条提醒）",
            "",
            "```bash",
            "PYTHONUTF8=1 python3 engine/ag_evolution.py contribute-nudge --book \"%s\" --action mark --chapter %d" % (slug, ch),
            "```",
            "",
            "暂不回传、少提示几章：",
            "",
            "```bash",
            "PYTHONUTF8=1 python3 engine/ag_evolution.py contribute-nudge --book \"%s\" --action dismiss --chapter %d" % (slug, ch),
            "```",
            "",
        ]
        if write_packet and (show or action == "packet"):
            _write(packet_path, "\n".join(body))
        if action == "packet" and not show:
            return {"book": slug, "show": False, "chapter": ch, "hint": "未到里程碑，未写提醒文件"}

    out = {
        "book": slug,
        "show": show,
        "chapter": ch,
        "every_n_chapters": every_n,
        "milestone": milestone,
        "packet_file": packet_path if (show or action == "packet") and write_packet else None,
        "user_action_required": True,
        "message": (
            "【回传提醒】第 %03d 章已达成 %d 章里程碑——请打开 `%s` 按步骤主动 PR；不会自动上传。"
            % (ch, every_n, packet_name)
            if show
            else "暂无回传提醒"
        ),
        "cli_mark": "python3 engine/ag_evolution.py contribute-nudge --book %s --action mark --chapter %d" % (slug, ch),
        "cli_dismiss": "python3 engine/ag_evolution.py contribute-nudge --book %s --action dismiss --chapter %d" % (slug, ch),
    }
    return out


def main():
    ap = argparse.ArgumentParser(description="Novel-Agent AG evolution loop")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("distill", help="人工改稿反向蒸馏")
    p1.add_argument("--book", required=True)
    p1.add_argument("--file", required=True)
    p1.add_argument("--from-git", action="store_true")
    p1.add_argument("--before", help="改稿前文件路径（与当前文件 diff）")

    p2 = sub.add_parser("promote", help="黄金样本晋升")
    p2.add_argument("--book", required=True)
    p2.add_argument("--file", required=True)
    p2.add_argument("--force", action="store_true")
    p2.add_argument("--note", default="")

    p3 = sub.add_parser("pain-scan", help="长痛点聚类扫描")
    p3.add_argument("--book", required=True)
    p3.add_argument("--variant", help="正文变体键，如 v0（见 book_config variants）")

    p4 = sub.add_parser("compare", help="v0 vs 主轨同章 qc 并排对比")
    p4.add_argument("--book", required=True)
    p4.add_argument("--from", dest="ch_from", type=int, default=1)
    p4.add_argument("--to", dest="ch_to", type=int, default=99)

    p5 = sub.add_parser("contribute-nudge", help="写完 N 章回传提醒（不自动上传）")
    p5.add_argument("--book", required=True)
    p5.add_argument("--action", default="check", choices=["check", "mark", "dismiss", "packet"])
    p5.add_argument("--chapter", type=int, help="章号，默认取该书正文最大章号")
    p5.add_argument("--no-write", action="store_true", help="不写 AG回传提醒.md")

    args = ap.parse_args()
    if args.cmd == "distill":
        out = distill_human_edit(args.book, args.file, from_git=args.from_git, before_path=args.before)
    elif args.cmd == "promote":
        out = promote_golden(args.book, args.file, force=args.force, note=args.note)
    elif args.cmd == "compare":
        out = compare_variants(args.book, chapter_from=args.ch_from, chapter_to=args.ch_to)
    elif args.cmd == "contribute-nudge":
        out = contribute_nudge(
            args.book,
            action=args.action,
            chapter_num=args.chapter,
            write_packet=not args.no_write,
        )
    else:
        out = pain_cluster_scan(args.book, variant=getattr(args, "variant", None))
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if out.get("error") and args.cmd == "promote":
        sys.exit(1)


if __name__ == "__main__":
    main()