#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
chapter_meta.py — 章节稿尾（字数 / 质检结论 / QC 明细）

工作稿章末（发布导出时整段剥离）：
  【稿尾】3126字 · 质检：PASS
  【QC明细】2026-12-24 11:30 · 硬伤无 · WARN 3（F33,F12,幕）

未质检：质检：未检
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Any

CN_CHAR = re.compile(r"[\u4e00-\u9fff]")
META_LINE_RE = re.compile(r"^\s*【(稿尾|QC明细|QC)】")
CHAPTER_FOOTER_RE = re.compile(
    r"^\s*【稿尾】\s*(\d+|\?)字\s*·\s*(?:QC：|质检：)\s*(.+?)\s*$"
)


def parse_chapter_file(text: str) -> tuple[list[str], str, list[str]]:
    """返回 (标题行列表, 纯正文, 稿尾元数据行列表，自上而下)。"""
    lines = text.splitlines()
    title_lines: list[str] = []
    i = 0
    while i < len(lines) and lines[i].strip().startswith("#"):
        title_lines.append(lines[i])
        i += 1
    tail = lines[i:]
    meta_lines: list[str] = []
    while tail:
        if not tail[-1].strip():
            tail.pop()
            continue
        if META_LINE_RE.match(tail[-1]):
            meta_lines.insert(0, tail.pop())
        else:
            break
    body = "\n".join(tail)
    return title_lines, body, meta_lines


def count_body_words(body: str) -> int:
    return len(CN_CHAR.findall(body))


def _warn_code_tokens(warns: list[str]) -> str:
    codes: list[str] = []
    for w in warns:
        m = re.match(r"(F\d+|幕|WARN)", w.strip())
        key = m.group(1) if m else w[:12].strip()
        if key == "WARN":
            continue
        if key not in codes:
            codes.append(key)
    return ",".join(codes[:8]) if codes else "无"


def _short_fail(item: str) -> str:
    m = re.match(r"(F\d+)\s*(.*)", item)
    if not m:
        return item[:48]
    rest = m.group(2).strip()
    if len(rest) > 36:
        rest = rest[:36] + "…"
    return "%s %s" % (m.group(1), rest) if rest else m.group(1)


def build_qc_meta(words: int, fails: list[str] | None, warns: list[str] | None) -> list[str]:
    """根据 qc_one 结果生成稿尾两行。"""
    if fails is None and warns is None:
        return [
            "【稿尾】%d字 · 质检：未检" % words,
            "【QC明细】待检 · 对本章执行 engine/qc_check.py 后生成本行（硬伤 / WARN 码摘要）",
        ]
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    warn_list = warns or []
    if fails:
        verdict = "FAIL"
        hard = "；".join(_short_fail(f) for f in fails[:4])
        if len(fails) > 4:
            hard += "…"
    else:
        verdict = "PASS"
        hard = "无"
    head = "【稿尾】%d字 · 质检：%s" % (words, verdict)
    detail = "【QC明细】%s · 硬伤 %s · WARN %d（%s）" % (
        ts,
        hard,
        len(warn_list),
        _warn_code_tokens(warn_list),
    )
    return [head, detail]


def assemble_chapter(title_lines: list[str], body: str, meta_lines: list[str] | None = None) -> str:
    parts: list[str] = []
    if title_lines:
        parts.extend(title_lines)
        parts.append("")
    if body.strip():
        parts.append(body.rstrip())
    if meta_lines:
        parts.append("")
        parts.extend(meta_lines)
    return "\n".join(parts).rstrip() + "\n"


def stamp_chapter_file(path: str, qc_result: Any = None) -> dict:
    """
    重写稿尾元数据。
    qc_result:
      - None：仅重算字数；保留原「质检」结论；无则「未检」
      - dict：须含 fails / warns（qc_one 返回值片段）
      - str：兼容旧版单字段 PASS/FAIL/? 
    """
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    title_lines, body, old_meta = parse_chapter_file(raw)
    words = count_body_words(body)

    if isinstance(qc_result, dict):
        meta = build_qc_meta(words, qc_result.get("fails") or [], qc_result.get("warns") or [])
    elif isinstance(qc_result, str):
        if qc_result in ("?", "未检"):
            meta = ["【稿尾】%d字 · 质检：未检" % words]
        elif qc_result == "PASS":
            meta = build_qc_meta(words, [], [])
        elif qc_result == "FAIL":
            meta = build_qc_meta(words, ["FAIL"], [])
        else:
            meta = ["【稿尾】%d字 · 质检：%s" % (words, qc_result)]
    else:
        verdict = "未检"
        for ln in old_meta:
            m = CHAPTER_FOOTER_RE.match(ln.strip())
            if m:
                v = m.group(2).strip()
                if v not in ("?", "未检") and not v.startswith("未检"):
                    verdict = v.split("·")[0].strip()
                break
        if verdict in ("PASS", "FAIL"):
            detail_old = [ln for ln in old_meta if ln.strip().startswith("【QC明细】")]
            meta = ["【稿尾】%d字 · 质检：%s" % (words, verdict)]
            if detail_old:
                meta.append(detail_old[0])
            else:
                meta.append(
                    "【QC明细】（仅刷新字数） · 硬伤 — · WARN —（请重新 qc_check 更新明细）"
                )
        else:
            meta = build_qc_meta(words, None, None)

    text = assemble_chapter(title_lines, body, meta)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    verdict_out = "FAIL" if (isinstance(qc_result, dict) and qc_result.get("fails")) else (
        "PASS" if isinstance(qc_result, dict) else (qc_result or "未检")
    )
    return {
        "path": path,
        "words": words,
        "qc": verdict_out,
        "meta_lines": meta,
    }


def strip_for_publish(text: str) -> str:
    """纯正文（无 # 标题行、无稿尾元数据），供发布导出。"""
    title_lines, body, _ = parse_chapter_file(text)
    return body.strip()


def format_qc_console_suffix(qc_result: dict) -> str:
    """qc_check 终端一行摘要。"""
    fails = qc_result.get("fails") or []
    warns = qc_result.get("warns") or []
    if fails:
        return "质检 FAIL | 硬伤 %d：%s | WARN %d" % (
            len(fails),
            "、".join(re.match(r"(F\d+)", f).group(1) for f in fails[:5] if re.match(r"(F\d+)", f)),
            len(warns),
        )
    return "质检 PASS | 硬伤无 | WARN %d（%s）" % (len(warns), _warn_code_tokens(warns))