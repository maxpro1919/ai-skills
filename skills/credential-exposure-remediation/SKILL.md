---
name: credential-exposure-remediation
description: 处置凭据外溢（API key / 云 SecretKey / 密码 / TOTP 种子被提交进 git 或散落在工具配置里）。当用户问「我是不是泄露了」「这个 key 要不要换」「密钥到处都是」「哪些密钥要轮换」，或需要扫描 git 全历史、盘点 .claude/.cos.conf 等工具残留、产出最小轮换清单、给仓库加拦截钩子时使用。
agent_created: true
---

# 凭据外溢处置（最小动作原则）

## 铁律

1. **先证伪，再派活。** 判断一把密钥要不要轮换 → 先查它**真的**上过远端吗
   （`git rev-list --all` 逐 commit `git grep <密钥值>`），**不是**「它在不在敏感文件里」。
   - 坑：搜**文件名**或路径会命中自己写的文档（文档里提到过该路径）。**只搜密钥值本身。**
   - 坑：`git log -S <串>` 会漏；用逐 commit `git grep <串> $c`。
2. **迁出文件 ≠ 迁出历史。** 已推送的旧串改不掉，只能**作废（轮换）** —— 这是唯一必须由账号主本人做的动作。
3. **先量远端暴露面**：`gh repo view <owner/repo> --json visibility`。PRIVATE 是唯一缓冲。
4. **不重写 git 历史**（`filter-repo` + force push 会重排全部 commit hash，风险 > 收益），除非用户明确要开源。
5. **待办必须一次列全**，且每条过两遍筛子：①**脚本/AI 能做的绝不派给人**；②**没泄露过的不算待办**。
   把 7 项收敛到 1 项，比列 7 项有价值 —— **多给一条错的待办，代价是信任。**

## 扫描五处（同一个 key 往往散在多处，只看密钥本会漏）

| 查哪里 | 怎么查 |
|---|---|
| 工作区 | `grep -rInE "sk-[A-Za-z0-9]{20,}|AKID[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----" --exclude-dir=.git .`（打码后展示） |
| git 全历史 | 逐 commit：`for c in $(git rev-list --all); do git grep -lE "<模式>" $c; done` |
| 工具配置残留 | `~/.cos.conf`、`~/.cc-switch/backups/`、`~/.claude/`（`history.jsonl`、`projects/**/*.jsonl` 会话逐字稿、`file-history/*@v1\|v2` 快照） |
| 云同步边界 | 密钥所在目录是否落在 OneDrive / 坚果云 / Dropbox 里（`ls -d ~/OneDrive`）；注意 Windows 的`桌面/文档`可能被重定向进 OneDrive |
| 家目录其它仓库 | `find ~ -maxdepth 3 -name .git -type d` |

## 交付顺序

1. **只读扫描** → 出**分级**报告：🔴 已泄露的凭据（计入待办）／🟡 个人信息、未泄露的凭据（只提示，不派活）。
2. **修「以后不再犯」**（AI 直接做，不问）：`.gitignore` 拦截 + `.githooks/pre-commit` + 体检脚本加敏感模式。
   钩子启用：`git config core.hooksPath .githooks`；钩子文件必须 `chmod +x`；用 `.gitattributes` 强制 LF。
   自测：造一个含 `sk-` 的文件 `git commit` 应被拦下，测完把测试文件**移出**仓库而不是删除。
3. **出最小轮换清单** → 交给用户，附「改完把新值写回哪里」。
4. **验证**：`git ls-remote origin <branch>` 比对 SHA。**不要信 `git status` 的 ahead/behind**（本地 `origin/*` 引用可能不落盘）；推送回执报 `cannot lock ref` 也可能其实已成功。

## 2FA / TOTP 特别说明

- 用户手上那份通常写着「恢复码」，实际多是 **TOTP 种子**：**永久有效**，没有「修改」入口，唯一作废路径 = **移除验证器 → 重新绑定**（系统发新种子，旧的立即失效）。恢复码才是一次性的。
- **不要假设用户有可用手机。** TOTP 是纯算法，有种子就能在电脑上算码 → 交付桌面端工具，见 `references/desktop-totp.md`。
- 绑定页的「扫码」几乎都有「**无法扫描？**」出口给**文字种子** → 全程可纯桌面完成。
- 换绑流程：旧验证码（用桌面工具算）→ 重新绑定 → 扫码页点「无法扫描？」拿**新文字种子** → 把新种子填进桌面工具 → 用新码过验证 → **保存 10 个备用码（离线）**。
