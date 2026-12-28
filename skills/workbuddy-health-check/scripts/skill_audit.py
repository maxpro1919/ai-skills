#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WorkBuddy skill 域体检 · 只读扫描器
================================================
用法:
    python skill_audit.py            # 出 markdown 报告
    python skill_audit.py --json     # 出 JSON
    python skill_audit.py --no-usage # 跳过会话转录统计（快）

只读。不删、不改、不移动任何文件。

设计约束（全是实测踩出来的，别改）:
  1. 编码判定读字节，不看终端显示 —— Git Bash 显示 GBK 乱码 ≠ 文件坏了
  2. 路径提取【必须保留括号】—— 曾因正则排除 "(" 把
     "...作业3-Type(A B).doc" 截断成 "...作业3-Type(A"，
     导致真实存在的文件被误报 DEAD
  3. 体积口径要标清楚：文件字节 ≠ 磁盘块占用(du)
  4. mtime 会被批量编辑污染，不能判闲置
  5. "引用了不存在的 skill" 比 "谁引用了谁" 更值得查
"""
import os, re, sys, json, glob, datetime, collections

HOME = os.path.expanduser("~")
ROOT = os.path.join(HOME, ".workbuddy")
SK = os.path.join(ROOT, "skills")
AS_JSON = "--json" in sys.argv
NO_USAGE = "--no-usage" in sys.argv

# 明显不是 skill 名的反引号标识符（误报过滤器）
NOISE = {
    "kebab-case", "utf-8", "read-only", "front-matter", "agent-created", "dry-run",
    "test-output", "package-lock", "package-json", "no-go",
    "ai-model-web", "well-known", "non-goal", "filter-repo", "xxx-old",
}

# 插件 / 内置 skill：不在用户 skills 目录，但确实存在 —— 不算失效引用。
# 别因为查不到就报"引用了不存在的东西"，那是把探针的盲区当结论。
KNOWN_PLUGIN = {
    "tencent-local-office-edit", "tencent-docs-routing", "tencent-docx", "tencent-pptx",
    "tencent-docs-sheet-generation", "tencent-docs-sheetagent", "tencent-docs",
    "tencent-saas-docs", "lark-im", "lark-doc", "lark-sheets", "lark-drive",
    "lark-wiki", "lark-base", "lark-calendar", "lark-task", "lark-mail",
    "lark-approval", "lark-meeting", "lark-contact", "lark-okr", "lark-slides",
    "lark-markdown", "lark-whiteboard", "lark-minutes", "lark-vc", "lark-event",
    "cloud-service", "cloudbase", "agent-browser", "playwright-cli", "library",
    "sites", "find-skills", "expert-manager", "pdf", "pdfkit-py", "skill-creator",
    "marketplace-skill-installer", "geo-map-compliance-guard", "ui-design",
    "miniprogram-development", "web-development", "github", "zsxq-skill",
}

out = {}
skills = sorted(n for n in os.listdir(SK)
                if os.path.isfile(os.path.join(SK, n, "SKILL.md")))
out["skill总数"] = len(skills)

# ---------- 1. frontmatter / 编码 / 换行 / 体积 ----------
rows, bad_enc, crlf, no_agent, no_desc = [], [], [], [], []
for n in skills:
    d = os.path.join(SK, n)
    p = os.path.join(d, "SKILL.md")
    raw = open(p, "rb").read()
    enc = "utf-8 ok"
    try:
        t = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        t = raw.decode("utf-8", "replace")
        enc = "BAD: " + str(e)[:30]
        bad_enc.append(n)
    if raw[:3] == b"\xef\xbb\xbf":
        enc = "UTF-8 BOM"
        bad_enc.append(n)
    if b"\r" in raw:
        crlf.append(n)
    fm = ""
    if t.startswith("---"):
        e = t.find("\n---", 3)
        if e > 0:
            fm = t[:e]

    def g(k):
        m = re.search(r"^%s:\s*(.*)$" % k, fm, re.M)
        return m.group(1).strip().strip('"').strip("'") if m else ""
    if "agent_created: true" not in fm:
        no_agent.append(n)
    # description 可能写成多行块 (description: |) —— 只要字段存在就算有
    if not re.search(r"^description:", fm, re.M):
        no_desc.append(n)
    fbytes = sum(os.path.getsize(f) for f in
                 glob.glob(os.path.join(d, "**", "*"), recursive=True) if os.path.isfile(f))
    rows.append({
        "name": n,
        "fm_name": g("name"),
        "desc": re.sub(r"\s+", " ", g("description"))[:60],
        "agent_created": g("agent_created"),
        "lines": len(t.splitlines()),
        "md_bytes": len(raw),
        "dir_bytes": fbytes,
        "files": len([f for f in glob.glob(os.path.join(d, "**", "*"), recursive=True)
                      if os.path.isfile(f)]),
        "enc": enc,
        "crlf": b"\r" in raw,
        "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d"),
    })
out["明细"] = rows
out["编码异常"] = bad_enc
out["CRLF换行"] = crlf
out["缺agent_created"] = no_agent
out["缺description字段"] = no_desc
out["name与目录名不一致"] = [(r["name"], r["fm_name"]) for r in rows
                             if r["fm_name"] and r["fm_name"] != r["name"]]

# ---------- 1.5 frontmatter 严格 YAML 校验 ----------
# 为什么单列：上面的正则只查「字段在不在」，查不出「写坏了」。
# 实测 description: [第一性原理] ... 这种方括号开头会被 YAML 当成 flow sequence，
# 整个 frontmatter 解析失败 → 该 skill 可能永远匹配不到触发词（表现为「从没被加载过」）。
yaml_bad = []
try:
    import yaml as _yaml
except ImportError:
    _yaml = None
for n in skills:
    p = os.path.join(SK, n, "SKILL.md")
    t = open(p, encoding="utf-8", errors="replace").read()
    if not t.startswith("---"):
        yaml_bad.append((n, "文件不以 --- 开头，无 frontmatter"))
        continue
    e = t.find("\n---", 3)
    fm = t[3:e] if e > 0 else ""
    if _yaml is None:
        # 无 pyyaml 时的降级判据：标量开头是这些字符就会坏
        m = re.search(r"^description:\s*(\S.*)$", fm, re.M)
        if m and m.group(1)[:1] in "[{&*!|>%@`":
            yaml_bad.append((n, f"description 以 {m.group(1)[0]} 开头，需加引号"))
        continue
    try:
        d = _yaml.safe_load(fm)
        if not isinstance(d, dict):
            yaml_bad.append((n, "frontmatter 不是键值对"))
        elif not isinstance(d.get("description"), str) or not d.get("description"):
            yaml_bad.append((n, f"description 解析后为 {type(d.get('description')).__name__}，需加引号包起来"))
    except Exception as ex:
        yaml_bad.append((n, str(ex).splitlines()[-1][:60] or "YAML 语法错误"))
out["YAML解析失败"] = [{"skill": a, "原因": b} for a, b in yaml_bad]
out["yaml校验方式"] = "pyyaml 严格解析" if _yaml else "降级：正则启发（建议 pip install pyyaml）"

# ---------- 2. mtime 污染检测（同秒或同分钟被批量改的簇） ----------
mt = collections.Counter((r["mtime"],) for r in rows)
out["mtime同日簇"] = {d: c for (d,), c in mt.items() if c >= 3}

# ---------- 3. 硬编码绝对路径 ----------
# 坑：只按"非空白字符"提取，会把含空格的路径截断 ——
#   "...作业3-Type(A B).doc" 被抓成 "...作业3-Type(A"（真实文件存在却报 DEAD）
#   "C:\Program Files\..." 被抓成 "C:\Program"
# 对策：截断后向右吃字符，再回缩找"最长且真实存在"的前缀。
PAT = re.compile(r"[A-Za-z]:\\[^\s`'\"|，。；）】\n]{2,}")
STOP = set("`'\"|，。；：）】\n\r\t")


def resolve(line, q):
    """把被空格截断的路径补全：返回 (路径, 是否补全过)"""
    i = line.find(q)
    if i < 0:
        return q, False
    j = i + len(q)
    while j < len(line) and line[j] not in STOP:
        j += 1
    cand = line[i:j].rstrip("。，,;:．")
    if cand == q:
        return q, False
    # 从最长往回缩，取最长且真实存在的
    for k in range(len(cand), len(q) - 1, -1):
        if os.path.exists(cand[:k]):
            return cand[:k], True
    return cand, True          # 都不存在也返回完整形态，别给截断的误导值


path_hits = {}
for n in skills:
    for p in glob.glob(os.path.join(SK, n, "**", "*.md"), recursive=True):
        t = open(p, encoding="utf-8", errors="replace").read()
        for line_no, line in enumerate(t.splitlines(), 1):
            for m in PAT.findall(line):
                q = m.rstrip("。，,;:．")
                q, fixed = resolve(line, q)
                e = path_hits.setdefault(q, {"skills": set(), "exists": None,
                                             "where": [], "fixed": fixed})
                e["skills"].add(n)
                e["where"].append(f"{n}#L{line_no}")
for q in path_hits:
    path_hits[q]["exists"] = os.path.exists(q)
out["路径"] = {
    "总唯一": len(path_hits),
    "不存在": sorted([q for q, v in path_hits.items() if not v["exists"]]),
    "明细": {q: {"exists": v["exists"], "skills": sorted(v["skills"]),
                 "where": v["where"][:3]} for q, v in path_hits.items()},
}

# ---------- 4. 反向引用：引用了不存在的 skill ----------
TOK = re.compile(r"`([a-z][a-z0-9]+(?:-[a-z0-9]+){1,4})`")
# 上下文豁免：这些行里的标识符是「对比说明 / 元数据字段 / 技术举例」，不是调用指令
#   - 与 X 的区别: A 是…，B 是…        （蒸馏件常见的 related_skills 说明）
#   - contrasts-with: X / composes-with: X   （元数据）
#   - 「替换必须先长后短」这类改名脚本举例
EXEMPT = re.compile(r"(contrasts-with|composes-with|与\s*`?[a-z-]+`?\s*的区别|是\s*`?[a-z-]+`?\s*的前缀)")
dangling, plugin_ref = {}, {}
for n in skills:
    for p in glob.glob(os.path.join(SK, n, "**", "*.md"), recursive=True):
        t = open(p, encoding="utf-8", errors="replace").read()
        for line in t.splitlines():
            if EXEMPT.search(line):
                continue
            for m in TOK.findall(line):
                if m in skills or m in NOISE:
                    continue
                tgt = plugin_ref if m in KNOWN_PLUGIN else dangling
                tgt.setdefault(m, set()).add(n)
out["失效引用"] = {k: sorted(v) for k, v in sorted(dangling.items())}
out["插件内置引用"] = {k: sorted(v) for k, v in sorted(plugin_ref.items())}

# ---------- 5. 真实调用统计（转录，转义正则） ----------
if not NO_USAGE:
    files = glob.glob(os.path.join(ROOT, "projects", "*", "*.jsonl"))
    sre = re.compile(r'\\"skill\\":\s*\\"([^\\"]+)\\"')
    calls = collections.Counter()
    sess = collections.defaultdict(set)
    fsess = re.compile(r'"sessionId"\s*:\s*"([^"]+)"')
    for f in files:
        for line in open(f, encoding="utf-8", errors="replace"):
            ms = sre.findall(line)
            if not ms:
                continue
            s = fsess.search(line)
            for m in ms:
                calls[m] += 1
                if s:
                    sess[m].add(s.group(1))
    out["调用统计"] = {
        "样本_转录文件数": len(files),
        "样本_MB": round(sum(os.path.getsize(f) for f in files) / 1048576, 1),
        "说明": "样本只覆盖本地留档的会话，零调用≠没用，只能当辅助信号",
        "被调用": {k: {"次数": v, "会话数": len(sess[k])} for k, v in calls.most_common()
                   if k in skills},
        "零调用": [n for n in skills if n not in calls],
    }

# ---------- 输出 ----------
if AS_JSON:
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    sys.exit(0)

def h(t):
    print("\n" + "=" * 64 + f"\n{t}\n" + "=" * 64)

print(f"WorkBuddy skill 域体检  |  {datetime.date.today()}  |  只读")
print(f"目录 {SK}")

h("1. 总览")
print(f"skill 总数 {out['skill总数']}")
print(f"编码异常 {len(bad_enc)}: {bad_enc or '无'}")
print(f"CRLF 换行 {len(crlf)}: {crlf or '无'}")
print(f"缺 agent_created {len(no_agent)}: {no_agent or '无'}")
print(f"缺 description {len(no_desc)}: {no_desc or '无'}")
print(f"name 与目录名不一致 {len(out['name与目录名不一致'])}: {out['name与目录名不一致'] or '无'}")
print(f"frontmatter YAML 解析失败 {len(out['YAML解析失败'])}: "
      f"{[x['skill'] for x in out['YAML解析失败']] or '无'}   （校验方式：{out['yaml校验方式']}）")
print("\n提示：mtime 同期成簇 = 大概率被批量编辑过，不能据此判闲置：")
for d, c in sorted(out["mtime同日簇"].items()):
    print(f"  {c} 个 skill 的 mtime 都是 {d}")

h("2. 明细（体积按【文件字节】，与 du 的磁盘块占用口径不同）")
print(f"{'skill':<36}{'行':>5}{'SKILL.md':>10}{'整目录':>10}{'CRLF':>6}  {'mtime':<12}")
for r in rows:
    print(f"{r['name']:<36}{r['lines']:>5}{r['md_bytes']:>10}{r['dir_bytes']:>10}"
          f"{'  Y' if r['crlf'] else '  .':>6}  {r['mtime']:<12}")

h("2.5 frontmatter 严格 YAML 校验（坏一个，这个 skill 就永远匹配不到触发词）")
if out["YAML解析失败"]:
    for x in out["YAML解析失败"]:
        print(f"  ✗ {x['skill']}: {x['原因']}")
    print("  修法：给 description 的值整体加单引号 —— description: '[标签] 正文…'")
    print("  判据：以 [ { & * ! | > % @ ` 开头的标量，在 YAML 里会被当成语法，必须引号包起来")
else:
    print("  无（全部可被严格 YAML 解析）")

h("3. 硬编码绝对路径")
print(f"唯一路径 {out['路径']['总唯一']}，其中不存在 {len(out['路径']['不存在'])}")
for q in out["路径"]["不存在"]:
    v = out["路径"]["明细"][q]
    print(f"  ✗ {q}   {'(含空格，已尝试补全)' if v.get('fixed') else ''}")
    print(f"      出现于 {', '.join(v['where'])}")
    print(f"      → 别急着判断链：先看那行是不是『操作步骤的工作路径』或『<占位符>』")

h("4. 失效 skill 引用（引用了本机没装的 skill）")
if out["失效引用"]:
    for k, v in out["失效引用"].items():
        print(f"  `{k}`  <- 出现在: {', '.join(v)}")
    print("  提示：先排除误报（git 工具名 / 目录名举例）再定性 —— 一条真失效就会让 AI 去调用不存在的东西")
else:
    print("  无")
if out.get("插件内置引用"):
    print("\n  （以下命中但属插件内置件，确实存在，已排除）")
    print("   " + ", ".join(f"`{k}`" for k in out["插件内置引用"]))

if not NO_USAGE:
    h("5. 真实调用统计（转义正则，正文提及不算）")
    u = out["调用统计"]
    print(f"样本：{u['样本_转录文件数']} 个转录 / {u['样本_MB']} MB")
    print(f"⚠️  {u['说明']}")
    for k, v in u["被调用"].items():
        print(f"  {v['次数']:>4} 次 / {v['会话数']} 会话   {k}")
    print(f"\n零调用（不能单独作为删除依据）：{u['零调用']}")

h("判读要点")
print("""- 编码：只读字节判，别信终端显示
- 体积：文件字节 vs 磁盘块(du) 是两个口径，报告里必须标是哪个
- mtime：成簇 = 被批量改过，判闲置要另找证据（会话转录）
- 路径 DEAD：先看上下文，工作路径/占位符/被括号截断的抓取错误都不是断链
- 失效引用：一条就会让 AI 去调用不存在的东西，优先修
- 零调用：样本不足时不能当删除依据，删留由用户判""")
