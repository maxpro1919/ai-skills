#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WorkBuddy 运行缓存清理
================================================
安全边界：只清三类纯运行缓存 —— logs(按日期目录) / traces / clipboard-images。
绝不触碰：changes-detail / changes-index / file-tree-manifests / file-history /
          projects / audit-log / blobs / security / storage

用法:
    python clean.py                 # dry-run，只列清单（默认）
    python clean.py --apply         # 实际删除
    python clean.py --days 14       # 改保留天数（默认 7）

修复记录:
    v1 曾把 TODAY 硬编码成某个日期 → 第二次运行保留期算错。现改为动态取当天。
"""
import os, sys, glob, time, shutil, datetime

HOME = os.path.expanduser("~")
ROOT = os.path.join(HOME, ".workbuddy")
GUARDED = ["changes-detail", "changes-index", "file-tree-manifests",
           "file-history", "projects", "audit-log", "blobs", "security", "storage"]

KEEP_DAYS = 7
if "--days" in sys.argv:
    try:
        KEEP_DAYS = int(sys.argv[sys.argv.index("--days") + 1])
    except (IndexError, ValueError):
        print("--days 参数无效，用默认 7"); KEEP_DAYS = 7

TODAY = datetime.date.today()
CUT = time.mktime((TODAY - datetime.timedelta(days=KEEP_DAYS)).timetuple())
apply = "--apply" in sys.argv

targets = []
# 1) logs/YYYY-MM-DD/ 目录（按目录名判日期；sandbox/Crash-Log/update 等自动跳过）
for d in glob.glob(os.path.join(ROOT, "logs", "*")):
    if not os.path.isdir(d):
        continue
    try:
        dt = datetime.datetime.strptime(os.path.basename(d), "%Y-%m-%d").date()
    except ValueError:
        continue
    if dt <= TODAY - datetime.timedelta(days=KEEP_DAYS):
        # 用 <= 而非 <：CUT 当天是第 8 天，属于该清的
        # 踩过的坑：写成 < 时，10-13 在 10-20 这天永远删不掉（差一天，实测卡住 96 MB）
        targets.append(d)
# 2) traces/<pid>/ 目录（按 mtime）
for d in glob.glob(os.path.join(ROOT, "traces", "*")):
    if os.path.isdir(d) and os.path.getmtime(d) < CUT:
        targets.append(d)
# 3) clipboard-images/* （按 mtime）
for f in glob.glob(os.path.join(ROOT, "clipboard-images", "*")):
    if os.path.isfile(f) and os.path.getmtime(f) < CUT:
        targets.append(f)
# 4) logs 根目录下的单个大文件（如 network-failover.jsonl）—— 它们不在日期目录里，
#    前三类永远扫不到。实测曾长到 1 GB / 314 万行。
#    边界：≥200 MB 才列，避免误伤正在用的小日志。
BIG_LOG_MB = 200
for f in glob.glob(os.path.join(ROOT, "logs", "*")):
    if os.path.isfile(f) and os.path.getsize(f) >= BIG_LOG_MB * 1024 * 1024:
        targets.append(f)


def size_of(p):
    if os.path.isfile(p):
        return os.path.getsize(p)
    return sum(os.path.getsize(os.path.join(r, f))
               for r, _, fs in os.walk(p) for f in fs)


def guard_snapshot():
    """记录不可碰目录的体积，用于前后对比核查"""
    snap = {}
    for g in GUARDED:
        p = os.path.join(ROOT, g)
        snap[g] = size_of(p) if os.path.exists(p) else 0
    return snap


before = guard_snapshot()

print(f"{'模式':<14} {'删除' if apply else '干跑(dry-run)'}  |  保留最近 {KEEP_DAYS} 天  |  {TODAY}")
print("-" * 74)
total = 0
for p in sorted(targets):
    s = size_of(p)
    total += s
    rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
    print(f"  {s/1048576:9.2f} MB  {rel}")
print("-" * 74)
print(f"  合计 {len(targets)} 项，{total/1048576:.1f} MB")

if not apply:
    print("\n[干跑] 未删除任何文件。确认清单无误后加 --apply 执行。")
    sys.exit(0)

failed = []
for p in targets:
    try:
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    except Exception as e:
        failed.append((p, str(e)))

print(f"\n[已执行] 成功 {len(targets)-len(failed)} 项，失败 {len(failed)} 项")
for p, e in failed:
    print(f"  失败: {p} -> {e}")

# 事后核查：不可碰目录必须一字不差
print("\n[核查] 不可碰目录（必须与清理前完全一致）")
after = guard_snapshot()
bad = 0
for g in GUARDED:
    b, a = before[g], after[g]
    flag = "OK" if b == a else "!!! 变了"
    if b != a:
        bad += 1
    print(f"  {flag:8s} {a/1048576:9.1f} MB  {g}")
print("\n结论:", "全部原样，安全" if bad == 0 else f"警告：{bad} 个目录发生变化，立即人工复核")
sys.exit(1 if bad else 0)
