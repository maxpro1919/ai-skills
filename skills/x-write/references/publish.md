# 发布（只进草稿、手动发布）

**只进草稿、手动发布；账号安全优先；不改主页资料**。

## 规矩

- 不发。稿子只放 `library/x/drafts/`，用户自己手动贴；不用网页自动化，不做定时脚本。
- 没有用户真实输入的帖子不发。
- 用户说「发」才发；发前把最终英文正文、形态（单条 / 串推，几条）和配图（如有）摆给他确认一次。
- 发出去以后：把推文链接写回 `library/x/drafts/` 对应稿件的「已发」一行，并在 `log/YYYY-MM-DD.md` 记一行。
- 不假装发了。

## 现在的状态（2026-12-19）

- 保号：用户说已 OK。
- 置顶帖：待用实验者身份微调（加入「阅读+构建」表述），用户点头后手动发，发后启动 30 天试点。
- 官方 API 凭据：未接。下面的官方 API 接口事实保留备查，当前不用。

## 代码放哪

发布脚本可放 `tools/x_publish.py`（本仓库未附，可自写）。写之前先问用户；写时密钥从环境变量读，不落盘明文。

## 官方 X Articles 接口（2026-12-16 合入）

从作者自己的笔记中提取，仅保留接口事实：

- 建草稿：`POST https://api.x.com/2/articles/draft`，正文要转成 DraftJS content_state（header-two / unstyled / blockquote / unordered-list-item / code-block / 加粗 inline_style_ranges）。
- 媒体上传：`POST https://api.x.com/2/media/upload`；视频不支持上传。
- 接口**没有**「列出草稿」的读取端点，返回的 `draft_id` 要自己记进 `library/x/draft_ledger.csv`（标题、时间、文件路径、draft_id）。
- 需要 OAuth 权限：`tweet.read tweet.write users.read`，上传图片再加 media.write。
- **只到草稿**：永不调 `POST /2/articles/{id}/publish`，永不自动点发布；用户一句「发」之后才进下一步。
- 不做无人值守浏览器定时脚本跑 x.com（违反平台自动化规则）。
- 没接写权限时：整套稿放 `library/x/articles/YYYY-MM-DD-<slug>/`（`article.md`、`share_post.txt`、`reply_1.txt`、`media_brief.json`、`images/`、`gate_report.txt`），用户自己贴进 `x.com/compose/articles`。
- 11 节结构见 `references/article-11.md`。
