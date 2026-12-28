# X Article 爆文结构（11 节）

来源：作者自己的 X 写作笔记（2026-12-16 整理）与 X 账号人格内核笔记。只保留跟英文账号直接相关的部分。

## 什么时候用

- 用户要做 **X Article**（长文卡片）时用这套。
- 普通单条 / 串推不用，照 `SKILL.md` 第二段 + `references/format.md`。
- 主帖不挂外链（外链放 Reply 1 或文内），封面和插图先出图。

## 11 节结构（参考帖：miguelrodrov 的 X Article，11 节，29.5 万浏览 / 3873 收藏；结构可学，结论和观点必须是用户自己的）

1. **标题**：具体成果 + 时间跨度 + 工具 / 方法，不要空口号。
2. **封面图**：纯黑底 `#000000`，左侧大号白色结果句，下面灰色小字写工具名，右侧放极简图标或产品图；手机信息流里 1 秒能读。
3. **分享帖**：严格 3 行。第 1 行结果 + 钩子；第 2 行逐日或拆解承诺；第 3 行引到下面的 Article 卡片。主帖 0 个第三方链接。
4. **开场**：2–3 行，前后对比，带准确日期和准确数字，读者一眼看懂全过程。
5. **诚实说明**：开头先说没做什么（没抽奖、没自动发帖、没伪造截图）；中间加一行「一句实话」，承认手动部分、真实坑或付费加速。
6. **起点**：具体的失败、低曝光的帖子或坏掉的工作流，用真实数字做反差。
7. **转折点**：工具或 Bot 第一次介入的准确时刻、给它的第一句指令、第一个可量化的结果。
8. **分步 / 逐日日志**：时间顺序，塞满核实过的数字，结尾一句锋利判断。
9. **今天的日常**：现在每天实际怎么跑，大白话，不吹。
10. **可复制清单**：9–11 条，读者马上能照做，最后一条是「把生硬的句子改成你自己的话」。
11. **结尾**：最多 1 个参考链接 + 恰好 1 个请读者在评论区回答的问题。

## 配图与视频

- 至少 1 张封面（16:9，关键内容在 5:2 安全区内）+ 2–3 张内文图（数据图、对比、流程），写好版式和文字放 `media_brief.json`。
- 官方 X Articles API **不支持视频上传**；要动图就让用户自己贴视频，或放引用帖 / thread。
- 有作图工具就生成 PNG/JPG 并检查文字可读、数字跟数据一致；没有就在 `article.md` 里留锚点 `[IMAGE_1:COVER]`、`[IMAGE_2:DATA_CHART]`、`[IMAGE_3:WORKFLOW]`、`[IMAGE_4:CHECKLIST_CARD]`。

## 交稿前检查（内部跑，不交给用户）

- 0 个 em-dash（—）和 en-dash（–），只用逗号、句号、冒号。
- 0 个 AI 套话：英文 furthermore / moreover / delve / leverage / seamless / robust / cutting-edge / game-changer / paradigm shift / in conclusion / tapestry / testament / elevate / unlock；中文同理去「综上所述、值得注意的是、不仅…而且」这类腔。
- 段落 ≤ 3 行（桌面），长短句交替，不要整齐排比，2–3 个自然提问。
- 每个数字回证据文件核一遍；用户私有数字缺了就标 `[待核实:要什么数字]`，不许猜。
- 任何一项不过，只改出问题的行，重跑到过。

## 只到草稿

- 官方 X API v2 建草稿：`POST https://api.x.com/2/articles/draft`，把 `article.md` 转成 DraftJS content_state（header-two / unstyled / blockquote / unordered-list-item / code-block / 加粗 inline_style_ranges）。
- API 没有「列草稿」的接口，返回的 `draft_id`、标题、时间、文件路径存进 `draft_ledger.csv`。
- 没接写权限就把整套稿子（`article.md`、`share_post.txt`、`reply_1.txt`、`media_brief.json`、`images/`、`gate_report.txt`）放 `library/x/articles/YYYY-MM-DD-<slug>/`，用户自己贴进 `x.com/compose/articles`。
- **永不**调 `POST /2/articles/{id}/publish`，永不自动点发布；只在用户一句「发」之后由他本人发布（或按 `references/publish.md` 的规矩另说）。
- 不用浏览器脚本定时跑 x.com；不编粉丝数、收入、截图、案例；不抄原文；不往主帖塞推销、价格表、外链。

## 工作目录（本仓库）

- 草稿：`library/x/articles/YYYY-MM-DD-<slug>/article.md`、`share_post.txt`、`reply_1.txt`、`media_brief.json`、`gate_report.txt`。
- 证据：同目录 `evidence.json` 存原始链接、时间、作者、原帖数字。
- 台账：`library/x/draft_ledger.csv`。
- 每天交给用户的卡片只写：标题、来源、用到的关键数字、`[待核实]` 数量、图备好没、draft_id，加一句「手动发布 / 改 / 丢」。
