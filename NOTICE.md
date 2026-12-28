# NOTICE — 上游与署名

这个仓库由本人整理、改编并脱敏。其中包含的上游素材与原作者如下；若二次分发，请保留这些署名。

## distill-rig

- 定档系统 + Adler 分步 + 5 提取器 + 三重验证 + 文档模板 + 质量红线：**cangjie-distill**，改编自 **kangarooking/cangjie-skill** 的 RIA-TV++ 方法论（MIT）。原仓库地址：https://github.com/kangarooking/cangjie-skill

## knowledge-comic

- 风格编号、名称与参考图来自 **yang0/handraw-style**（作者 yang0，https://github.com/yang0/handraw-style）。该库允许商用，要求保留作者署名。公开时保留此出处。
- 参考图 `refs/FA-002.webp`、样例成品、样例长图、候选风格对比图均随该风格库/作者本人产出。

## daily-hot

- 数据来自各公开 RSS / JSON 源（见 `scripts/sources.json` 文件名清单）；热榜 feed 来自公开仓库 `adsorgcn/WorkBuddy` 提供的公开 hot feed。不搬运、不洗稿，数字原样报。

## gongzhonghao-publish

- 本仓库只打包编排层（先后顺序与六条实战坑）。它调用的写作 / 配图 / 推送类技能（`wechat-article`、`human-writing`、`wechat-draft-push`、`muse-image`、`baoyu-social-images` 等）属于 iLang 生态或各自作者，未随本仓库分发。若需要，请从各自来源获取并遵守其许可。

## x-write / workbuddy-health-check / credential-exposure-remediation

- 原始思路与实作来自本人与日常使用中的试错记录；`workbuddy-health-check` 为本机工具 WorkBuddy 的体检脚本，与 WorkBuddy 官方无隶属关系。
- `credential-exposure-remediation` 的 TOTP 参考只保留 RFC 6238 的标准测试向量（公开标准示例），不含任何真实种子。

本仓库的文件以 MIT 许可发布（见 `LICENSE`），但以上上游素材仍受其原作者许可约束。
