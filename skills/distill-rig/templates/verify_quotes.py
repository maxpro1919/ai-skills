#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
引文溯源校验 —— 逐条把产物里"标为原文引用"的话，拿回原文匹配。

用法：
    python verify_quotes.py --source <原文本目录或单文件> --doc <产物.md>
    python verify_quotes.py --source ./_source --doc ./final/手册.md

退出码：
    0 = 全部命中，可以交付
    1 = 有未命中，必须修完重跑，不许交

为什么需要它（不要跳过的理由）：
    人工肉眼校对引文必漏。真实事故：一份手册 83 条引文里，
    有 4 条是"作者概括混进原文引号"——肉眼逐条看过三遍没发现，
    脚本一次跑出来。这不是能力问题，是**人的注意力不适合做逐字比对**。

设计要点：
    1. 只查**中文引号（U+201C/U+201D）**内的内容；「」视为作者概括，不查
       ——前提是产物遵守了引用体例，见 references/05-引文校验.md
    2. 归一化：去空白 + 中英标点 + markdown 标记后做**子串匹配**
       ——容忍排版/标点差异，不容忍换字。改一个字就报出来。
    3. 含省略号（……）的**拼接引用**按省略号拆段，逐段独立验证
       ——每个片段都必须能在原文找到，拼接才算合法
    4. **零 token 成本**：匹配在本地跑，不需要 AI 读原文，不占上下文
"""

import argparse
import os
import re
import sys

# 中文左右双引号（用码点构造，避免源码里出现同名弯引号导致的正则混乱）
LQ = chr(0x201C)
RQ = chr(0x201D)
ELLIPSIS = chr(0x2026)  # …

# 归一化时要剔除的字符类：空白另处理，其余为中文标点/全角/ASCII 标点（含 markdown 的 * # ` ~ 等）
_PUNCT = (
    r"\u3000-\u303F"                        # 中文标点（、。「」等）
    r"\uFF00-\uFFEF"                        # 全角字符
    r"!-/:-@\[-`{-~"                        # ASCII 标点（含 * # ` _ ~ | < > 等）
    r"\u2018\u2019\u201c\u201d"             # 弯引号
    r"\u2014\u2026\u00b7"                   # 破折号、省略号、间隔号
)


def norm(s):
    """归一化：去所有空白 + 标点，只留汉字/字母/数字。用于子串匹配。"""
    s = re.sub(r"\s+", "", s)
    return re.sub("[" + _PUNCT + "]", "", s)


def load_source(path):
    """载入原文。path 可以是目录（递归读所有 .txt/.md）或单个文件。"""
    chunks = []
    if os.path.isdir(path):
        for root, _dirs, files in os.walk(path):
            for fn in sorted(files):
                if fn.lower().endswith((".txt", ".md", ".markdown")):
                    fp = os.path.join(root, fn)
                    with open(fp, encoding="utf-8", errors="ignore") as f:
                        chunks.append(f.read())
    else:
        with open(path, encoding="utf-8", errors="ignore") as f:
            chunks.append(f.read())
    return "\n".join(chunks)


def extract_quotes(doc):
    """抓中文双引号内的内容，长度 >= 6（太短的当成词组，不校验）。"""
    pattern = LQ + r"([^" + LQ + RQ + r"]{6,})" + RQ
    return re.findall(pattern, doc)


def check(quotes, source_norm):
    """返回 (通过列表, 未通过列表)。未通过项为 (整句, 找不到的片段列表)。"""
    passed, failed = [], []
    for q in quotes:
        # 拼接引用：按省略号拆段，逐段验证
        parts = [p for p in q.split(ELLIPSIS) if norm(p)]
        bad = [p for p in parts if norm(p) not in source_norm]
        if bad:
            failed.append((q, bad))
        else:
            passed.append(q)
    return passed, failed


def main():
    ap = argparse.ArgumentParser(description="引文溯源校验：产物里的原文引用是否逐字来自原文")
    ap.add_argument("--source", required=True, help="原文本目录或文件（书的分章文本等）")
    ap.add_argument("--doc", required=True, help="产物 markdown 文件")
    ap.add_argument("--min-len", type=int, default=6, help="引文最小长度，默认 6")
    args = ap.parse_args()

    if not os.path.exists(args.source):
        print(f"[错误] 原文本不存在: {args.source}", file=sys.stderr)
        return 2
    if not os.path.exists(args.doc):
        print(f"[错误] 产物不存在: {args.doc}", file=sys.stderr)
        return 2

    source_norm = norm(load_source(args.source))
    with open(args.doc, encoding="utf-8") as f:
        doc = f.read()

    # 引号配对自检（奇数个引号 = 有未闭合，体例已被破坏）
    n_lq, n_rq = doc.count(LQ), doc.count(RQ)
    n_lb, n_rb = doc.count(chr(0x300C)), doc.count(chr(0x300D))  # 「」
    print(f"原文归一化长度: {len(source_norm):,}")
    print(f"引号配对: {LQ}={n_lq} {RQ}={n_rq}  |  「={n_lb} 」={n_rb}")
    if n_lq != n_rq:
        print(f"  [警告] 中文双引号不配对，差 {abs(n_lq - n_rq)} 个 —— 引文体例已被破坏")
    if n_lb != n_rb:
        print(f"  [警告] 「」不配对，差 {abs(n_lb - n_rb)} 个")

    quotes = extract_quotes(doc)
    passed, failed = check(quotes, source_norm)

    print(f"\n引文总数: {len(quotes)}  通过: {len(passed)}  未通过: {len(failed)}")
    if failed:
        print("=" * 62)
        for i, (q, bad) in enumerate(failed, 1):
            print(f"[{i}] 整句: {q}")
            for b in bad:
                print(f"    -> 原文中找不到: {b}")
        print("=" * 62)
        print("未通过项必须逐条处理：")
        print("  a) 确实是原文 -> 改回原字（常见病因：漏字、换同义词、标点被改）")
        print("  b) 是作者的概括 -> 把 “” 改成 「」")
        print("  c) 拼接引用的片段 -> 确认省略号两侧各自都能独立溯源")
        return 1

    print("\n[OK] 全部引文逐段可溯源，无自造引用")
    return 0


if __name__ == "__main__":
    sys.exit(main())
