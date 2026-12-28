# 交付说明 · AI skill 审计与公开作品集整理

## 结论

从本机全部自建 / 深度改造的 AI skill（去重后约 40 个个人技能，另有大量第三方插件与内置技能未纳入）中，严格按五项标准各 0–2 分筛选，选出 **7 个** 可公开进 GitHub 作作品集。没有为凑数选平庸的，也没有把上游第三方技能算作原创。

五项标准：原创参与、独特性、实际产出、可脱敏性、展示价值。

## 总表（入选 7 个）

| Skill | 总分（细项） | 一句话理由 | 选/不选 |
|---|---:|---|---|
| gongzhonghao-publish | 10（2/2/2/2/2） | 公众号发布编排层，六个坑来自真实链路，30+ 篇归档可证 | 选 |
| distill-rig | 10（2/2/2/2/2） | 文章 → 可执行技能包的完整蒸馏流水线，有多份真实产出包 | 选 |
| workbuddy-health-check | 9（2/2/2/1/2） | 本机体检；七条防自欺铁律各对应一次真实误判 | 选 |
| knowledge-comic | 9（2/2/2/2/1） | 文章 → 4/8/12 格手绘风漫画；有一整套 12 页成品 | 选 |
| credential-exposure-remediation | 9（2/2/2/2/1） | 凭据外溢的最小动作处置法，先证伪再派活 | 选 |
| daily-hot | 9（2/2/1/2/2） | 每日「AI 用法」选题筛选流程，两阶段产出 | 选 |
| x-write | 8（2/2/1/1/2） | Read+Build 方法与 U/P/R 三关，已发置顶帖 | 选 |

## 未入选（部分及原因）

| Skill | 总分（细项） | 一句话理由 | 选/不选 |
|---|---:|---|---|
| material-intake | 8（2/2/0/2/2） | 设计强，但无入库记录与 digest，实际产出为 0 | 不选 |
| xhs-write | 8（2/2/0/2/2） | X → 小红书改写器，未真正发过 | 不选 |
| wechat-draft-push | 7（0/1/2/2/2） | 推送链路完整但主体是上游技能 | 不选 |
| wechat-topic-hunter | 7（1/1/2/2/1） | 主体是上游，本地补的规矩已并入 daily-hot | 不选 |
| wechat-article | 6（0/1/2/2/1） | 主体是上游 | 不选 |
| muse-image | 6（2/1/1/1/1） | 强依赖本机私有服务，别人拿不走 | 不选 |
| replica-creator | 6（2/1/0/2/1） | 偏通用，缺可指认的成品 | 不选 |
| site-design-engine / human-writing | 6 | 上游原装，非本人方法论 | 不选 |
| 其余 12 个（shouwei、mem-forever、source-book、baoyu-social-images、hotin、rea、agent-browser、remote-dispatch 等） | 2–5 | 上游 / 太内部 / 无产出 / 展示价值低 | 不选 |

未入选说明：总分到 8 的 `material-intake`、`xhs-write` 因「实际产出 = 0」按“没用过的不选”判不选；有产出的推送类技能因「原创 = 0」不选。

## 入选公开说明

每个入选 skill 的完整公开说明见 `skills/<name>/README.md`，包含：一句话定位、触发方式与使用方法、脱敏后的真实产出示例、设计思路与踩过的坑、依赖、边界。总入口见根目录 `README.md`。

## 脱敏清单（每个入选 skill 改了什么）

- **gongzhonghao-publish**：frontmatter 的 `user-invocable` / `disable-model-invocation` 改为 true/false；个人口吻改中性；加一行说明下游写作/配图/推送技能是角色占位、需要自备。
- **daily-hot**：4 处绝对路径改成 `tools/`、`scripts/` 相对路径；10 处个人称呼去掉；个人平台配比改为可配置措辞；去掉凭据相关说明。
- **x-write**：作者与账号 handle 改为匿名/通用；两处私有路径改为 `素材库/海外案例/` 示例；所有个人称呼改中性；去掉日期化的个人策略说明。
- **knowledge-comic**：6 处工具绝对路径改成 `python scripts/render.py` 等通用命令；个人称呼改中性；图像生成工具改成通用表述。
- **workbuddy-health-check**：去掉私有知识库名称、个人常用案例名；`skill_audit.py` 的 NOISE 集合去掉私有目录名一条；去掉带个人信息的作业文件名细节。
- **distill-rig**：索引路径改为 `<your-vault>/distill-rig/00-index.md`；私有知识库目录名改为「知识库」。
- **credential-exposure-remediation**：未改动；仅含 RFC 6238 公开测试向量，无真实种子。

## 验收结果

- 敏感词扫描（个人路径 / 真实姓名 / 个人称呼 / 私有仓库名 / 账号 handle / 个人笔记目录）：**0 命中**
- 真实密钥特征（sk- 密钥、ghp_、AKID、AIza、BEGIN PRIVATE KEY）：**0 命中**（`credential-exposure-remediation` 中的 `sk-` 是检测正则示例文字，不是密钥）
- 8 个 Python 脚本 `py_compile` 全部通过
- 文件数：46（根 3 个 + 7 个 skill 目录及其脚本 / 参考 / 图片）

## 拿不准、需要你定的

1. daily-hot 的真实产出证据：原记录里的两期选题文件这次磁盘上没找到，README 里已写成「多日选题成品与候选（不随库附带）」；若手上有原文件可补。
2. knowledge-comic 的参考图带「预览图来源: yang0/handraw-style」水印，已在 NOTICE 署名；公开时是否保留这几张图。
3. x-write 未放真实账号的曝光 / 涨粉数字；若愿意补一张脱敏后的真实数据表，展示价值更高。
4. gongzhonghao-publish 只有编排层，下游写作 / 推送技能不随仓库分发，读者自备；已在 SKILL.md 与 README 写明。
