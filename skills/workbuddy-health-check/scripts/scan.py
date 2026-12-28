#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WorkBuddy 本机体检 · 只读扫描器
================================================
用法:
    python scan.py            # 输出 markdown 摘要
    python scan.py --json     # 输出 JSON（给后续处理用）

只读。不删、不改、不移动任何文件。
覆盖七域: 体积 / skill / 产物断链 / 记忆碎片 / 会话 / 崩溃 / 可清理量。

设计约束（踩过的坑，别改）:
  1. 中文路径必须走 .py 文件，不能内联 python -c（编码问题会静默读不到）
  2. artifact-index 真实字段是 'uri'，不是 path/filePath/absPath/localPath
  3. 崩溃报告只统计，不定性 —— 子进程正常退出也会记一笔，定性要问用户
  4. 编码判定读字节，不看终端显示
"""
import os, sys, json, glob, time, datetime, collections
from urllib.parse import unquote, urlparse

HOME = os.path.expanduser("~")
ROOT = os.path.join(HOME, ".workbuddy")          # 程序侧
WS_ROOT = os.path.join(HOME, "WorkBuddy")        # 工作区侧
KEEP_DAYS = 7
TODAY = datetime.date.today()                    # 动态取当天，绝不硬编码

AS_JSON = "--json" in sys.argv
out = {}

# 不可碰目录（回滚依据）
GUARDED = ["changes-detail", "changes-index", "file-tree-manifests",
           "file-history", "projects", "audit-log", "blobs", "security", "storage"]


def du(path):
    """返回 (字节, 文件数)。文件不存在返回 (0,0)。"""
    if os.path.isfile(path):
        try:
            return os.path.getsize(path), 1
        except OSError:
            return 0, 0
    tot = n = 0
    for r, _, fs in os.walk(path):
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(r, f)); n += 1
            except OSError:
                pass
    return tot, n


def mb(b):
    return round(b / 1048576, 1)


# ---------- 1. 体积 ----------
sizes = []
if os.path.isdir(ROOT):
    for d in glob.glob(os.path.join(ROOT, "*")):
        b, n = du(d)
        sizes.append((mb(b), os.path.basename(d), n))
sizes.sort(reverse=True)
out["体积_top"] = sizes[:15]
out["程序侧总计_MB"] = mb(du(ROOT)[0])

ws_sizes = []
if os.path.isdir(WS_ROOT):
    for d in glob.glob(os.path.join(WS_ROOT, "*")):
        if os.path.isdir(d):
            b, n = du(d)
            ws_sizes.append((mb(b), os.path.basename(d), n))
ws_sizes.sort(reverse=True)
out["工作区数"] = len(ws_sizes)
out["工作区_top"] = ws_sizes[:10]

# ---------- 2. skill 体检 ----------
skills_dir = os.path.join(ROOT, "skills")
skill_info = {"总数": 0, "缺agent_created": [], "编码异常": [], "CRLF": []}
if os.path.isdir(skills_dir):
    for n in sorted(os.listdir(skills_dir)):
        p = os.path.join(skills_dir, n, "SKILL.md")
        if not os.path.isfile(p):
            continue
        skill_info["总数"] += 1
        raw = open(p, "rb").read()
        # 编码：读字节判定，不看终端
        try:
            t = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            skill_info["编码异常"].append((n, str(e)[:40]))
            t = raw.decode("utf-8", "replace")
        if raw[:3] == b"\xef\xbb\xbf":
            skill_info["编码异常"].append((n, "UTF-8 BOM"))
        if b"\r\n" in raw:
            skill_info["CRLF"].append(n)
        # agent_created 必须在 frontmatter 内
        fm = t
        if t.startswith("---"):
            e = t.find("\n---", 3)
            if e > 0:
                fm = t[:e]
        if "agent_created: true" not in fm:
            skill_info["缺agent_created"].append(n)
out["skill"] = skill_info

# ---------- 3. 产物断链（字段: uri） ----------
dead, alive_cnt = [], 0
idx = os.path.join(ROOT, "artifact-index")
if os.path.isdir(idx):
    for f in glob.glob(os.path.join(idx, "*.json")):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for a in d.get("artifacts", []):
            u = a.get("uri", "")
            if not u.startswith("file://"):
                continue
            p = unquote(urlparse(u).path)
            if p.startswith("/") and len(p) > 2 and p[2] == ":":
                p = p[1:]
            p = p.replace("/", os.sep)
            if os.path.exists(p):
                alive_cnt += 1
            else:
                dead.append((a.get("name", "?"), p, a.get("createdAt", 0)))
by_dir = collections.Counter(os.path.dirname(p) for _, p, _ in dead)
out["产物"] = {"总数": alive_cnt + len(dead), "断链": len(dead),
               "断链按目录": by_dir.most_common(10)}

# ---------- 4. 记忆碎片 ----------
frag = collections.Counter()
frag_files = glob.glob(os.path.join(WS_ROOT, "*", ".workbuddy", "memory", "*.md"))
for f in frag_files:
    frag[os.path.basename(f)] += 1
dup = {k: v for k, v in frag.items() if v > 1}
# 用户级 MEMORY.md —— 注意：WorkBuddy 已改为 per-user 目录，老路径 ~/.workbuddy/MEMORY.md 是废弃残留
# 探针指错文件 = 体检结果全废（实测老文件停在 2026-10-01，内容已被新文件取代）
um = {"存在": False, "路径": ""}
_um_cands = glob.glob(os.path.join(ROOT, "user-*", "MEMORY.md"))
if not _um_cands:
    _um_cands = [os.path.join(ROOT, "MEMORY.md")]
for _c in _um_cands:
    if os.path.isfile(_c):
        um["存在"] = True
        um["路径"] = _c
        t = open(_c, encoding="utf-8", errors="replace").read()
        um["行数"] = len(t.splitlines())
        um["字符数"] = len(t)
        um["超限"] = (um["行数"] > 100) or (um["字符数"] > 10000)
out["记忆"] = {"工作区记忆文件数": len(frag_files), "重复日期": dup, "用户级MEMORY": um}

# ---------- 5. 会话 ----------
pj = glob.glob(os.path.join(ROOT, "projects", "*", "*.jsonl"))
out["会话转录"] = {"文件数": len(pj), "总MB": mb(sum(os.path.getsize(f) for f in pj))}
out["sessions_json数"] = len(glob.glob(os.path.join(ROOT, "sessions", "*.json")))
out["sessions_说明"] = "进程心跳文件，不是会话数"

# ---------- 6. 崩溃报告 ----------
cl = sorted(glob.glob(os.path.join(ROOT, "logs", "Crash-Log", "*.json")))
days = collections.Counter()
for f in cl:
    try:
        d = json.load(open(f, encoding="utf-8"))
        la = d.get("launchedAt", "")
        if la:
            days[la[:10]] += 1
    except Exception:
        pass
out["崩溃"] = {"报告数": len(cl), "覆盖天数": len(days), "按日": sorted(days.items()),
              "说明": "只统计不定性：子进程正常退出也可能记录，需问用户体感"}

# ---------- 7. 可清理量 ----------
cut = time.mktime((TODAY - datetime.timedelta(days=KEEP_DAYS)).timetuple())
cleanable = []
for d in glob.glob(os.path.join(ROOT, "logs", "*")):
    if not os.path.isdir(d):
        continue
    try:
        dt = datetime.datetime.strptime(os.path.basename(d), "%Y-%m-%d").date()
    except ValueError:
        continue                      # sandbox / Crash-Log / update 跳过
    if dt < TODAY - datetime.timedelta(days=KEEP_DAYS):
        cleanable.append(d)
for d in glob.glob(os.path.join(ROOT, "traces", "*")):
    if os.path.isdir(d) and os.path.getmtime(d) < cut:
        cleanable.append(d)
for f in glob.glob(os.path.join(ROOT, "clipboard-images", "*")):
    if os.path.isfile(f) and os.path.getmtime(f) < cut:
        cleanable.append(f)
tot_c = sum(du(p)[0] for p in cleanable)
out["可清理"] = {"项数": len(cleanable), "MB": mb(tot_c), "保留天数": KEEP_DAYS}

# ---------- 8. 不可碰目录核查 ----------
out["不可碰目录"] = {g: (mb(du(os.path.join(ROOT, g))[0])) for g in GUARDED}

# ---------- 输出 ----------
if AS_JSON:
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    sys.exit(0)

def h(t):
    print("\n" + "=" * 60 + f"\n{t}\n" + "=" * 60)

print(f"WorkBuddy 体检扫描  |  {TODAY}  |  只读")
print(f"程序侧 {ROOT}")
print(f"工作区 {WS_ROOT}")

h("1. 体积")
print(f"程序侧总计 {out['程序侧总计_MB']} MB")
for s, n, c in out["体积_top"]:
    print(f"  {s:9.1f} MB  {c:6d} 文件  {n}")
print(f"\n工作区 {out['工作区数']} 个")
for s, n, c in out["工作区_top"]:
    print(f"  {s:9.1f} MB  {c:6d} 文件  {n}")

h("2. skill")
s = out["skill"]
print(f"总数 {s['总数']}")
print(f"缺 agent_created ({len(s['缺agent_created'])}): {', '.join(s['缺agent_created']) or '无'}")
print(f"编码异常 ({len(s['编码异常'])}): {s['编码异常'] or '无'}")
print(f"CRLF 换行 ({len(s['CRLF'])}): {', '.join(s['CRLF']) or '无'}")

h("3. 产物断链")
a = out["产物"]
print(f"总数 {a['总数']}  断链 {a['断链']}  ({a['断链']*100//max(a['总数'],1)}%)")
for d, c in a["断链按目录"]:
    print(f"  {c:4d}  {d}")

h("4. 记忆")
m = out["记忆"]
print(f"工作区记忆文件 {m['工作区记忆文件数']} 份")
if m["重复日期"]:
    print("重复日期（同一天多份）:")
    for k, v in sorted(m["重复日期"].items()):
        print(f"  {v} 份  {k}")
else:
    print("无重复")
u = m["用户级MEMORY"]
print(f"用户级 MEMORY.md: 存在={u['存在']}" + (f" 行数={u['行数']} 字符数={u['字符数']} 超限={u['超限']}" if u["存在"] else ""))

h("5. 会话")
print(f"转录 .jsonl: {out['会话转录']['文件数']} 个, {out['会话转录']['总MB']} MB")
print(f"sessions/*.json: {out['sessions_json数']} 个  ({out['sessions_说明']})")

h("6. 崩溃")
c = out["崩溃"]
print(f"报告 {c['报告数']} 份, 覆盖 {c['覆盖天数']} 天")
for k, v in c["按日"]:
    print(f"  {k}: {v}")
print(f"  * {c['说明']}")

h("7. 可清理")
cl2 = out["可清理"]
print(f"{cl2['项数']} 项, {cl2['MB']} MB  (保留最近 {cl2['保留天数']} 天)")
print("  * 先跑 clean.py 干跑看清单，用户点头后再 --apply")

h("8. 不可碰目录（必须原样保留）")
for k, v in out["不可碰目录"].items():
    print(f"  {v:9.1f} MB  {k}")
