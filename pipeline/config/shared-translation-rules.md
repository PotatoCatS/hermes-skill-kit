# SharedSkills 通用化翻译与发布规范

本规范用于将 Hermes 私有技能（`~/.hermes/skills/`）安全改写为跨工具通用的 `SKILL.md` 并发布至 `SharedSkills` 公共书架（供 Codex、OpenCode、`.agents/skills` 等工具只读共享）。

## 1. 铁律（不可违反）

1. **原件只读**：翻译过程只读取 `~/.hermes/skills/<skill>/`，绝不修改、移动或删除原版私有技能。
2. **必须走提案审批**：任何发布（`publish_shared`）或更新（`update_shared`）必须生成标准 SKM 提案，经用户明确批准后再执行写入与 Git 推送。
3. **密钥与隐私零泄露**：严禁将 `.env`、API Key、Token、内网地址、个人账号或本机绝对路径（如 `/root/.hermes/...`、`C:\Users\...`）带入共享技能。
4. **扁平目录结构**：目标路径固定为 `shared/<skill-name>/SKILL.md`（及必要的只读参考文档 `references/`），禁止多套 `skills/` 子目录。

## 2. Hermes 专属工具名 → 通用指令映射

翻译时将正文中的 Hermes 专属工具名改写为所有 AI Agent 都能理解的通用动作描述：

| Hermes 专属工具 / 概念 | 通用改写描述 |
|---|---|
| `clarify` | 向用户提问并等待确认 |
| `read_file` | 读取指定文件内容 |
| `write_file` / `patch` | 创建或编辑指定文件 |
| `search_files` / `grep` | 在工作区中搜索文件或文本内容 |
| `terminal` | 在终端中执行命令 |
| `delegate_task` | 将独立子任务委派给子代理（若当前工具不支持子代理则按步骤顺序自行完成） |
| `memory` / `session_search` | 查阅项目上下文或历史记录（若无持久化记忆工具则向用户确认） |
| `web_search` / `web_extract` | 检索网页或读取公开文档链接 |
| `cron` / `schedule` | 提示用户配置定时任务或计划提醒 |
| `send_message`（Telegram/飞书等通道） | 直接在当前对话中向用户汇报结果 |

## 3. 路径与环境去绑定规则

1. 移除对 `~/.hermes/`、`HERMES_HOME`、`hermes gateway` 等 Hermes 运行时目录的硬编码依赖。
2. 若原技能引用了仅在 Hermes 内生效的本地脚本或数据库，改为说明“前置条件”或通用等效命令。
3. **Frontmatter 规范**：
   - 保留标准 `name`（必须与目录名完全一致）、简洁清晰的 `description`（≤ 60 字符）、`version`。
   - 移除仅 Hermes 专属的 `metadata.hermes.requires_toolsets` 等字段（除非明确作为纯说明保留）。
   - 不包含 NUL 字节与 Tab 缩进。

## 4. “不建议共享”判定红线

符合以下任一条件的技能，**必须在提案中标明“不建议共享”**，禁止强行发布：
1. 强依赖 Hermes 专属守护进程、内部 SQLite/账本、Telegram/IM 网关或 `skill-lifecycle-manager` 管理脚本。
2. 包含个人敏感信息、私有服务器地址、特定本机路径且剥离后失去可用性。
3. 附带未经审计的可执行二进制或存在高危安全审计结论（`High`）。
