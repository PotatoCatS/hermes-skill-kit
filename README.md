# hermes-skill-kit

Hermes Agent 的本地技能管理套件：一个只监听 `127.0.0.1` 的 Web 看板，加一套「扫描 → 审计 → 提案 → 批准 → 执行 → 验证 → 回滚」的技能生命周期管线。

目标是让「我装了哪些技能、它们是谁产出的、质量与安全如何、要不要改」这些问题有一个可查、可审、可回滚的答案，而不是靠记忆维护一堆 `SKILL.md`。

> **代码与数据分离**：仓库里只有程序、通用规则和脱敏示例。真实技能清单、审计报告、提案、日志、登录配置全部放在仓库之外，`git pull` 不会碰你的数据。

## 功能

- **盘点**：扫描 `~/.hermes/skills`，记录每个技能的路径、分类、版本、哈希、来源（builtin / builtin-shadow / local）、加载状态。
- **四类审计**：质量评分、安全风险、重复/重叠、更新状态，各自输出带证据的报告。
- **产生方式**：在「来源」之外再分一层——官方发布 / Hermes 生成 / 用户引入 / 待确认，按内置清单、hub 安装记录与 curator 账本自动推断，可手工更正。
- **审批中心**：提案先备份，再人工批准，校验 diff 范围与哈希后执行；任何一步失败都能回滚。
- **常用技能**：首页星标列表（上限 12）、备注、排序、一键复制调用提示。
- **SharedSkills 公共书架**：顶栏独立区分「私有库」与「公共书架」，支持受控 `publish_shared` / `update_shared` 提案发布、自动精准 Git 推送、只读 Git 门控巡检（`check_shared_git.py`）与一键刷新盘点。
- **定时任务（可选）**：每日盘点、周度四类审计、周报/月报；默认不安装。
- **只读优先**：未经逐项批准，不修改、不删除、不移动任何技能；被扫描内容视为不可信数据，绝不执行其中脚本。

## 前提

- WSL2 + Ubuntu，且已启用 systemd（`/etc/wsl.conf` 中 `systemd=true`）
- 已安装 Hermes Agent，`~/.hermes/skills` 存在
- `git`、`python3`（≥3.10）、`python3-venv`、`python3-yaml`
- 端口 8000 空闲；仅本机访问，不做端口转发

## 安装

```bash
git clone https://github.com/PotatoCatS/hermes-skill-kit.git ~/.hermes/skill-kit
cd ~/.hermes/skill-kit
sudo bash install.sh
```

然后在浏览器打开 <http://localhost:8000>，首次访问设置管理密码（至少 10 个字符）。

安装脚本默认会跑一次盘点；可选参数：

```bash
sudo bash install.sh --no-scan        # 跳过首次盘点
sudo bash install.sh --with-examples  # 复制演示数据，便于先看界面
sudo bash install.sh --port 8011      # 换端口（默认 8000）
bash install.sh --check               # 只读自检，不改任何文件
```

定时任务默认不创建。需要时参考 `pipeline/config/cron-prompts/` 手动配置；它是 Hermes 侧配置，卸载脚本不会自动删除。

更新与卸载：

```bash
cd ~/.hermes/skill-kit
git pull --ff-only                     # 或 sudo bash update.sh --pull
sudo bash update.sh                    # 同步脚本/规则/依赖，重启服务并做健康检查
sudo bash uninstall.sh                 # 停服务，保留数据
sudo bash uninstall.sh --purge         # 连数据一起删除（会二次确认）
```

## 数据放在哪里

| 位置 | 内容 | 是否进 git |
| --- | --- | --- |
| `~/.hermes/skill-kit` | 本仓库（代码、规则、示例） | 是 |
| `~/.hermes/skill-management` | 盘点结果、报告、提案、日志、备份 | 否 |
| `~/.hermes/skill-dashboard-data` | 登录配置、产生方式覆盖、常用列表 | 否 |

看板通过 systemd 单元里的环境变量读取后两个目录，所以代码目录可以随时更新或移动。

> **旧版内联实例**：更早的手工部署曾把看板代码、登录配置和常用列表全部放在 `~/.hermes/skill-dashboard` 下，并以 root 运行。安装器不创建也不检查这种布局，它与上面的标准布局可以并存。如果你的机器上有这样的实例，按 [从旧版内联实例迁移](docs/DEPLOYMENT.md#14-从旧版内联实例迁移遗留部署) 迁到标准布局；新机器不需要关心这一节。

## 安全边界

这是一个**单用户、仅回环**的本地工具：没有多用户、没有 TLS，也不打算暴露到局域网或公网。请只在本机浏览器访问 `127.0.0.1:8000`。细节见 [SECURITY.md](docs/SECURITY.md)。

## 多设备与多 Agent 复用手册（SharedSkills）

本手册说明如何在**其他电脑 / 新设备**上复用你的共享技能库（`SharedSkills`）与 `hermes-skill-kit` 管理体系。

> **双仓库职责分工（务必遵守）**
> - **`hermes-skill-kit`（公开工具仓）**：只放看板与管线程序源码、通用规则与文档，不放真实技能和个人数据。
> - **`SharedSkills`（你的私有技能仓）**：只放经通用化翻译、审核通过的共享技能（扁平结构 `<skill-name>/SKILL.md`），不放密钥或 Hermes 私有技能。

---

### 快速选择你的复用场景

| 场景 | 适用设备 | 需要做什么 |
|---|---|---|
| **场景 A：轻量只读接入** | 仅运行 Codex / OpenCode / Claude Code 等工具的新电脑（不装 Hermes） | 克隆私有 `SharedSkills` + 建链接，平时 `git pull` 同步即可 |
| **场景 B：完整管理节点** | 同时运行 Hermes + 多个本地 AI 工具的主力机 / 新 WSL 环境 | 安装 `hermes-skill-kit` + 克隆 `SharedSkills` + 配置挂载与巡检门控 |

---

### 给 Agent 看的按步骤执行提示词（可直接复制使用）

下面 6 份提示词专门写给 AI Agent（Codex、Claude Code、OpenCode、Antigravity、Hermes 等）直接执行。使用时把 `<尖括号>` 里的占位符替换成你自己的信息即可。

#### 提示词 1：写给 Hermes 看——按规范接管并维护 `SharedSkills`

适用于首次把 `SharedSkills` 交由 Hermes 管理，或需要提醒 Hermes 严格遵守“阶段闸门制”而不抄近道时（可直接发给 Hermes 并让它记住）：

````markdown
你现在负责以“技能大管家”身份管理本机的 `SharedSkills` 公共书架，请严格遵守以下目录边界与操作规矩（并可沉淀到你的长期记忆中）：

1. 【三处目录与边界】
   - 私有技能库：`~/.hermes/skills/`（Hermes 专属原件，默认只读；未经我逐项批准，绝不修改、移动、删除）。
   - 公共书架：`<例如 /mnt/e/AI/SharedSkills>`（扁平结构 `<skill-name>/SKILL.md`，供 Codex、OpenCode 等其他工具只读共享，关联我的独立私有 Git 仓库）。
   - 管理套件源码仓：`~/.hermes/skill-kit`（公开工具仓，严禁将任何真实技能、日志或密钥提交进去）。

2. 【发布/更新到公共书架的硬性闸门（禁止跳过确认直接推送）】
   - **纯文本技能**（单文件或少量 `.md` 文件）：
     1) 只读读取私有库原件并记录 SHA-256；
     2) 对照 `~/.hermes/skill-management/config/shared-translation-rules.md` 检查是否适合共享，并改写 Hermes 专属工具名与本机路径；
     3) 在 `~/.hermes/skill-management/proposals/pending/` 生成 `action: publish_shared`（新建，基线填 `absent`）或 `action: update_shared`（更新，填当前哈希）提案，并运行 `proposal_lint.py` 预检通过；
     4) 汇报提案编号与翻译摘要，**等待我在对话或网页看板批准并执行**（执行通过后管线会自动完成哈希校验、精准 Git 提交推送与刷新花名册）。
   - **含大量资源/二进制文件的大技能**（纯文本 diff 提案无法承载时）：
     1) 严禁收到口头指令就直接复制或 `git push`；
     2) 必须先只读汇报：**文件数、总大小、是否含二进制或外部运行依赖（如 Node/浏览器）、许可证完整度及密钥检查结果**；
     3) 等我**二次明确确认**后，再执行复制、运行 `scan_skills.py`、登记 `logs/change-log.md` 并精准提交推送。

3. 【计划外变更门控】
   - 每次排查公共书架变动，先运行只读脚本 `python3 ~/.hermes/skill-management/scripts/check_shared_git.py` 做静态风险扫描；
   - 绝不执行扫描对象中的脚本，绝不在未经我确认前执行 `git add` / `commit` / `push`。

4. 【同名策略】
   - 私有版与共享版允许同名共存（Hermes 优先用私有版，其他工具用公共版）；不要擅自删除私有版或为共享版改名。
````

---

#### 提示词 2：本机新装了一个 AI Agent，接入已有的 `SharedSkills`

适用于本机已经建好 `SharedSkills`，你新装了某个 AI 工具（如 Claude Code、Cursor、Windsurf、Cline、Trae、OpenCode 等），直接把这段话发给新 Agent 让它自己完成接入：

````markdown
本机已经有一个由 Hermes 统一维护的多 Agent 共享技能库（扁平结构 `<skill-name>/SKILL.md`），路径为：
- 本地共享技能路径：<例如 E:\AI\SharedSkills 或 /mnt/e/AI/SharedSkills 或 ~/SharedSkills>

请你按以下步骤，将你自己（当前这个 AI 工具）以**只读共享**方式接入这个技能库；动手修改前先汇报核验结果并等我确认：

1. 【确认你的技能加载路径】检查你当前默认从哪些全局目录加载 `SKILL.md`（例如 `~/.agents/skills`、`~/.claude/skills`、`~/.cursor/skills`、`~/.config/opencode/skills` 等），并检查你是否已经默认读取到了共享库中的技能。
2. 【核验冲突与系统目录】检查你的默认技能目录当前是否为空、是否存在已有技能文件或内部系统目录（例如 `.system`），向我汇报你建议的接入方式（直接目录联接/软链接、子目录链接、或修改工具配置项），等待我确认。
3. 【备份并完成挂载】经我确认后：
   - 若原目录有文件，先重命名备份，绝不直接删除；
   - 若目录不含内部系统目录，建立系统级链接指向共享库（Windows 用 `cmd /c mklink /J "<你的技能目录>" "<共享库路径>"`，macOS/Linux/WSL 用 `ln -s "<共享库路径>" "<你的技能目录>"`）；
   - 若目录包含内部系统目录（如 `.system`），不得整目录替换，请改用配置项或子目录链接接入。
4. 【验收与只读约定】列出你当前已识别到的共享技能名称，确认接入生效。以后你对该共享技能库**仅只读使用**，不要直接修改、删除或写入文件（共享库的增删改与 Git 同步由 Hermes 大管家统一负责）。
````

---

#### 提示词 3：新设备轻量只读接入（不装 Hermes）

适用于你想在新电脑上让 Codex / OpenCode / 其他工具直接读取你的私有 `SharedSkills`：

````markdown
请按以下步骤，为本机配置我的 SharedSkills 多 Agent 共享技能库（仅只读接入，不安装 Hermes）。
执行任何修改或建链接操作前，请先向我汇报核验结果并等待我确认。

目标信息：
- 私有共享技能仓库：<https://github.com/<你的用户名>/SharedSkills.git>
- 计划存放目录：<例如 E:\AI\SharedSkills 或 ~/SharedSkills>

请严格按以下 4 个阶段推进：
1. 【只读核验】检查本机操作系统、Git 与 GitHub 访问凭证、目标存放目录是否已有冲突，以及当前 `.agents/skills`、`.codex/skills`、`~/.config/opencode/skills` 的状态（特别确认 `.codex/skills` 是否含 `.system` 等内部目录），向我汇报。
2. 【克隆仓库】经我确认后，将私有仓库克隆到目标存放目录（确保扁平结构 `<skill-name>/SKILL.md`；若在 Windows/WSL NTFS 下请设置 `git config core.fileMode false`）。
3. 【跨工具挂载】先重命名备份原有技能目录（不直接删除），再建立系统级链接指向目标目录（Windows 用 `mklink /J`，macOS/Linux 用 `ln -s`；严禁整目录替换非空的 `.codex/skills`）。
4. 【验收与边界】验证各工具目录能直接看到共享技能列表，并确认 `git status` 干净。以后本机对共享目录只读使用，更新仅执行 `git pull --ff-only`。
````

---

#### 提示词 4：新设备完整部署（Hermes + `hermes-skill-kit` + `SharedSkills`）

适用于在新主力机或新 WSL2 环境中完整复用整套管理体系：

````markdown
请参考仓库文档 https://github.com/PotatoCatS/hermes-skill-kit/blob/main/docs/SHARED-SKILLS.md ，
按阶段为本机部署 Hermes + hermes-skill-kit + SharedSkills 完整管理体系。
安全铁律：每阶段修改文件前必须先备份并征得我同意；严禁修改 `~/.hermes/skills/` 下的私有技能原件；严禁泄露或提交任何密钥/环境变量。

目标信息：
- 公开工具仓：https://github.com/PotatoCatS/hermes-skill-kit.git
- 私有技能仓：<https://github.com/<你的用户名>/SharedSkills.git>
- 共享目录路径：<例如 /mnt/e/AI/SharedSkills 或 ~/SharedSkills>
- 看板端口：8000

请按以下 5 步推进（每步完成后汇报验收结果，经我批准再进入下一步）：
1. 【环境只读核验】检查系统/WSL2、systemd、Python3(≥3.10)/venv/PyYAML、Hermes 目录、端口 8000、Git 凭据（及代理）与各 AI 工具技能路径。
2. 【安装管理套件】克隆 `hermes-skill-kit` 到 `~/.hermes/skill-kit`，运行 `sudo bash install.sh --port 8000`，验收 `http://127.0.0.1:8000/api/health` 返回 ok。
3. 【接入私有技能仓】克隆私有 `SharedSkills` 到指定共享目录，配置 Git 身份、凭据助手（WSL 可复用 Windows GCM）与 `core.fileMode false`，验收 `git ls-remote origin` 可通。
4. 【跨工具挂载与配置】备份后完成 `.agents/skills` / OpenCode 链接；备份 `~/.hermes/config.yaml`，在 `skills.external_dirs` 加入共享目录并重启 `hermes gateway`。
5. 【接管盘点与门控】在 `~/.hermes/skill-management/config/manager-config.yaml` 的 `hermes:` 段登记 `shared_skills_dir`，运行 `scan_skills.py` 确认共享技能标记为 `scope: shared`，再运行 `check_shared_git.py` 验证工作区干净。
````

---

#### 提示词 5：日常分享 — 把 Hermes 私有技能翻译并发布到 `SharedSkills`

适用于日常想把某个好用的 Hermes 私有技能分享给 Codex / OpenCode 等工具时（直接发给 Hermes 或编程 Agent）：

````markdown
请帮我把 Hermes 私有技能 `<技能名>` 通用化翻译并准备发布到 SharedSkills 公共书架。
请严格遵守阶段闸门制与只读安全原则：

1. 【只读读取】定位并只读读取 `~/.hermes/skills/` 下 `<技能名>` 的 `SKILL.md` 及附带文件，记录原件 SHA-256（全程绝不修改、移动或删除私有库原件）。
2. 【适用性评估与翻译】对照 `~/.hermes/skill-management/config/shared-translation-rules.md`：
   - 若该技能强依赖 Hermes 专属守护进程/私有脚本/敏感路径，请直接标明“不建议共享”并停止；
   - 否则将其中的 Hermes 专属工具名（如 `clarify`、`terminal`、`delegate_task` 等）改写为跨工具通用的自然语言指令，去除本机绝对路径与密钥，补齐标准 frontmatter（`name`、`description` ≤ 60 字、`version`）。
3. 【生成并预检提案】在 `~/.hermes/skill-management/proposals/pending/` 生成标准提案 YAML（首次发布用 `action: publish_shared` 且 `baseline_sha256` 填 `absent`；更新已有共享技能用 `action: update_shared` 并填当前哈希），运行 `proposal_lint.py` 确保预检 `PASS`。
4. 【等待审批】向我汇报提案编号、翻译改动摘要与风险评估，暂停等待我在对话中回复批准或在 `http://localhost:8000` 审批中心点击批准并执行（执行通过后系统会自动完成哈希校验、精准 Git 提交推送与刷新花名册）。
````

---

#### 提示词 6：日常巡检 — 处理 `SharedSkills` 计划外变更告警

当定时巡检（如 `SKM-01`）通过 Telegram 提醒你“SharedSkills 发现计划外变更”时，把这段话发给 Agent：

````markdown
SharedSkills 公共书架触发了计划外变更告警，请按以下步骤只读排查并等我决策（在我明确回复确认前，严禁执行 `git add` / `git commit` / `git push` 或运行变更中的任何脚本）：

1. 【只读扫描】运行 `python3 ~/.hermes/skill-management/scripts/check_shared_git.py`，完整汇报受影响的技能名、变更文件清单、`git diff --stat` 与静态安全扫描结果。
2. 【内容核查】只读查看变更文件的核心内容（不执行代码、不打印真实密钥），用大白话告诉我这些改动是什么、是否安全可信。
3. 【等待裁定】列出两个选项等我回复：
   - 若我回复“确认安全，入库推送”：再执行 `git add`、`git commit`、`git push` 并运行 `scan_skills.py` 刷新花名册；
   - 若我回复“不安全，清理还原”：仅清理未追踪文件或还原未提交修改，并复测 `check_shared_git.py` 确认工作区恢复干净。
````

---

### 场景 A：新设备轻量只读接入（不装 Hermes）

#### 1. 克隆你的私有 `SharedSkills` 仓库

- **Windows（PowerShell）**：
  ```powershell
  git clone https://github.com/<your-user>/SharedSkills.git E:\AI\SharedSkills
  ```
- **macOS / Linux / WSL**：
  ```bash
  git clone https://github.com/<your-user>/SharedSkills.git ~/SharedSkills
  ```

#### 2. 建立跨工具链接

- **Windows 通用 `.agents\skills`（无需管理员权限）**：
  ```powershell
  # 若原目录存在，先重命名备份
  if (Test-Path "$env:USERPROFILE\.agents\skills") {
      Rename-Item "$env:USERPROFILE\.agents\skills" "skills.bak"
  }
  cmd /c mklink /J "$env:USERPROFILE\.agents\skills" "E:\AI\SharedSkills"
  ```
  > **注意 Codex**：不要直接替换整个 `%USERPROFILE%\.codex\skills`（其中可能包含 `.system` 等内部目录）。Codex 默认读取 `.agents\skills`；如确需挂载到 `.codex\skills` 下，仅建立子目录联接（如 `.codex\skills\shared`）。

- **macOS / Linux / WSL（OpenCode 或通用 `.agents/skills`）**：
  ```bash
  # OpenCode
  mkdir -p ~/.config/opencode
  ln -s ~/SharedSkills ~/.config/opencode/skills

  # 若使用通用 ~/.agents/skills
  mkdir -p ~/.agents
  ln -s ~/SharedSkills ~/.agents/skills
  ```

#### 3. 日常同步（只读使用）

在新设备上平时只读使用共享技能，需要拉取最新更新时执行：

```bash
git -C <SharedSkills路径> pull --ff-only
```

---

### 场景 B：新设备完整复用 Hermes + `hermes-skill-kit` + `SharedSkills`

适用于 Windows + WSL2（Ubuntu + systemd）主力机或全新 Linux 环境。

#### 1. 部署 `hermes-skill-kit` 标准布局

按 [新机部署操作手册](docs/DEPLOYMENT.md) 完成基础安装：

```bash
git clone https://github.com/PotatoCatS/hermes-skill-kit.git ~/.hermes/skill-kit
cd ~/.hermes/skill-kit
sudo bash install.sh --port 8000
```

浏览器打开 <http://localhost:8000> 设置管理密码，确认 `/api/health` 正常。

#### 2. 克隆私有 `SharedSkills` 并打通 WSL Git 推送

```bash
# 示例：放在 Windows 盘符供双侧共享（WSL 路径 /mnt/e/AI/SharedSkills）
git clone https://github.com/<your-user>/SharedSkills.git /mnt/e/AI/SharedSkills

# 避免 NTFS 与 WSL 权限位冲突
git -C /mnt/e/AI/SharedSkills config core.fileMode false
```

**WSL 推送凭证建议（免另配 SSH Key）**：
若 Windows 侧已登录 Git Credential Manager，WSL 可直接复用：

```bash
git config --global user.name "<your-name>"
git config --global user.email "<your-email>"
git config --global credential.helper "/mnt/<盘符>/<Git安装路径>/mingw64/bin/git-credential-manager.exe"
git config --global --add safe.directory /mnt/e/AI/SharedSkills
# 若本地有 HTTP 代理（按实际端口调整）：
# git config --global http.proxy http://127.0.0.1:7890
# git config --global https.proxy http://127.0.0.1:7890
```

#### 3. 配置跨工具挂载与 Hermes `external_dirs`

1. 按场景 A 第 2 步完成 Windows `.agents\skills` 目录联接与 WSL OpenCode 软链接。
2. 备份并编辑 `~/.hermes/config.yaml`，在 `skills:` 段启用 `external_dirs`：
   ```yaml
   skills:
     external_dirs:
       - /mnt/e/AI/SharedSkills
   ```
3. 重启 Hermes 网关使配置生效：
   ```bash
   hermes gateway restart
   ```
   > 外部目录对 Hermes 为**只读**，新建私有技能仍默认写入 `~/.hermes/skills/`，不会污染公共书架。

#### 4. 在 `manager-config.yaml` 中登记公共书架

编辑 `~/.hermes/skill-management/config/manager-config.yaml`，在 `hermes:` 段填入 `shared_skills_dir`：

```yaml
hermes:
  home: /root/.hermes
  skills_dir: /root/.hermes/skills
  shared_skills_dir: /mnt/e/AI/SharedSkills
```

运行盘点验证：

```bash
python3 ~/.hermes/skill-management/scripts/scan_skills.py
```

验收：
- `registry/skills.json` 中 `scan_meta.roots.external_dirs.status` 为 `"scanned"`；
- 共享技能条目带有 `"scope": "shared"` 与 `"source_type": "external"`；
- 刷新网页看板 <http://localhost:8000>，顶栏切换至 **「公共书架」** 模块可列出共享技能，工具栏右侧会显示只读的 **Git 工作区状态徽章**，并支持一键点击 **「刷新盘点」**。

#### 5. 开启计划外变更的只读 Git 门控巡检

手动检测命令：

```bash
python3 ~/.hermes/skill-management/scripts/check_shared_git.py
```

- 退出码 `0`：工作区干净。
- 退出码 `2`：检测到未追踪或未提交变更，自动执行静态安全扫描（不运行任何脚本）并输出告警摘要，**绝不自动 commit/push**，等待人工确认安全后再入库。

建议将上述检测挂入你的每日盘点定时脚本（例如 `SKM-01`），当返回退出码 `2` 时将告警正文随主通知通道发给你确认。

---

### 日常操作速查

| 操作 | 做法 |
|---|---|
| **把 Hermes 私有技能分享出去** | 按 `config/shared-translation-rules.md` 翻译成通用版 → 生成 `action: publish_shared` 提案放进 `proposals/pending/` → 在看板审批并执行 → 自动校验、精准 `git commit & push` 并刷新花名册 |
| **更新已发布的共享技能** | 生成 `action: update_shared` 提案 → 看板审批执行 → 自动备份旧版、校验、提交推送并刷新花名册 |
| **改坏了回滚** | 看板点击回滚或执行 `python3 ~/.hermes/skill-management/scripts/rollback_change.py <CHANGE_ID>`（`publish_shared` 自动删除新建文件，`update_shared` 按哈希精确还原旧版） |
| **升级 `hermes-skill-kit` 工具本身** | `cd ~/.hermes/skill-kit && sudo bash update.sh --pull`（保留你的配置与数据） |
| **从另一台设备同步最新共享技能** | `git -C <SharedSkills路径> pull --ff-only`（若有新机已推送更新） |

---

### 常见避坑清单

1. **目录必须扁平**：`SharedSkills/<skill-name>/SKILL.md`，不要多套一层 `skills/` 子目录。
2. **多机同时写入冲突**：建议仅指定 1 台主力机作为发布节点，其余设备保持只读 `git pull`；如多机都需要发布，发布前先执行 `git pull --ff-only`。
3. **重名提示属正常现象**：同一技能同时存在于私有库与公共书架时，盘点会记录 `name_collisions`；Hermes 优先加载私有版，其他工具使用通用公共版。
4. **切勿混淆公开仓与私有仓**：绝对不要把真实技能或 `.env` 推到 `hermes-skill-kit` 公开仓。

## 文档

- [新机部署操作手册](docs/DEPLOYMENT.md)
- [多设备与多 Agent 复用手册（SharedSkills）](docs/SHARED-SKILLS.md)
- [安装与首次配置](docs/INSTALL.md)
- [日常操作：扫描、审计、提案、回滚](docs/OPERATIONS.md)
- [安全边界与数据卫生](docs/SECURITY.md)
- [管线脚本说明](pipeline/README.md)
- [变更记录](CHANGELOG.md)

## 目录

```
dashboard/        Web 看板（FastAPI + 原生 JS 单页）
pipeline/         扫描、审计、提案、执行、回滚脚本与规则
examples/         脱敏示例数据（仅用于演示）
docs/             安装、操作、安全文档
```

## 许可证

[MIT](LICENSE)
