#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
publish_export.py — 从 02_正文 导出纯净 .txt 至 03_发布导出（不含稿尾）

用法：
  python engine/publish_export.py --book <书目> --file 第001章_标题.md
  python engine/publish_export.py --book <书目> --from 1 --to 99
"""
from __future__ import annotations

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))

from chapter_meta import CN_CHAR, parse_chapter_file, strip_for_publish  # noqa: E402
import qc_check  # noqa: E402


def _purify_line(line: str) -> str:
    s = line.strip()
    if not s:
        return ""
    if re.match(r"^-{3,}$", s):
        return ""
    if s.startswith("#"):
        s = re.sub(r"^#+\s*", "", s)
    s = s.replace("**", "").replace("__", "")
    s = re.sub(r"(?<!\*)\*(?!\*)", "", s)
    s = re.sub(r"^>\s*", "", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    if "|" in s and s.count("|") >= 2:
        cells = [c.strip() for c in s.split("|") if c.strip()]
        if cells and not all(re.match(r"^[-:]+$", c) for c in cells):
            s = " ".join(cells)
        else:
            return ""
    return s.strip()


def markdown_to_plain(text: str) -> str:
    title_lines, body, _ = parse_chapter_file(text)
    chunks: list[str] = []
    for ln in title_lines:
        t = _purify_line(ln)
        if t:
            chunks.append(t)
    for ln in body.splitlines():
        t = _purify_line(ln)
        if t:
            chunks.append(t)
    return "\n\n".join(chunks) + ("\n" if chunks else "")


def export_file(book_slug: str, md_path: str) -> dict:
    qc_check.set_book(book_slug)
    base = os.path.join(ROOT, "books", qc_check.BOOK_SLUG)
    out_dir = os.path.join(base, "03_发布导出")
    os.makedirs(out_dir, exist_ok=True)
    with open(md_path, encoding="utf-8") as f:
        raw = f.read()
    plain = markdown_to_plain(raw)
    words = len(CN_CHAR.findall(strip_for_publish(raw)))
    name = os.path.basename(md_path)
    if name.lower().endswith(".md"):
        name = name[:-3] + ".txt"
    dest = os.path.join(out_dir, name)
    with open(dest, "w", encoding="utf-8", newline="\n") as f:
        f.write(plain)
    return {"source": md_path, "export": dest, "words": words}


def main():
    ap = argparse.ArgumentParser(description="导出发布用纯净 txt（剥离稿尾与 Markdown）")
    ap.add_argument("--book", required=True)
    ap.add_argument("--file", help="章节文件名或绝对路径")
    ap.add_argument("--from", dest="ch_from", type=int, default=1)
    ap.add_argument("--to", dest="ch_to", type=int, default=999)
    ap.add_argument("--variant", help="正文变体，如 v0")
    args = ap.parse_args()

    qc_check.set_book(args.book, variant=args.variant)
    body_dir = qc_check.TEXT_DIR
    paths: list[str] = []
    if args.file:
        fp = args.file if os.path.isabs(args.file) else os.path.join(body_dir, args.file)
        paths = [fp]
    else:
        for fn in sorted(os.listdir(body_dir)):
            m = re.match(r"第(\d+)章", fn)
            if m and args.ch_from <= int(m.group(1)) <= args.ch_to:
                paths.append(os.path.join(body_dir, fn))

    results = []
    for p in paths:
        if not os.path.isfile(p):
            continue
        results.append(export_file(qc_check.BOOK_SLUG, p))
    for r in results:
        print("✅ %s → %s（%d 字，无稿尾）" % (os.path.basename(r["source"]), r["export"], r["words"]))
    if not results:
        print("未找到可导出章节")
        sys.exit(1)


if __name__ == "__main__":
    main()