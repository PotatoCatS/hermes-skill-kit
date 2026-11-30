# 多设备与多 Agent 复用手册（SharedSkills）

本手册说明如何在**其他电脑 / 新设备**上复用你的共享技能库（`SharedSkills`）与 `hermes-skill-kit` 管理体系。

> **双仓库职责分工（务必遵守）**
> - **`hermes-skill-kit`（公开工具仓）**：只放看板与管线程序源码、通用规则与文档，不放真实技能和个人数据。
> - **`SharedSkills`（你的私有技能仓）**：只放经通用化翻译、审核通过的共享技能（扁平结构 `<skill-name>/SKILL.md`），不放密钥或 Hermes 私有技能。

---

## 快速选择你的复用场景

| 场景 | 适用设备 | 需要做什么 |
|---|---|---|
| **场景 A：轻量只读接入** | 仅运行 Codex / OpenCode / Claude Code 等工具的新电脑（不装 Hermes） | 克隆私有 `SharedSkills` + 建链接，平时 `git pull` 同步即可 |
| **场景 B：完整管理节点** | 同时运行 Hermes + 多个本地 AI 工具的主力机 / 新 WSL 环境 | 安装 `hermes-skill-kit` + 克隆 `SharedSkills` + 配置挂载与巡检门控 |

---

## 场景 A：新设备轻量只读接入（不装 Hermes）

### 1. 克隆你的私有 `SharedSkills` 仓库

- **Windows（PowerShell）**：
  ```powershell
  git clone https://github.com/<your-user>/SharedSkills.git E:\AI\SharedSkills
  ```
- **macOS / Linux / WSL**：
  ```bash
  git clone https://github.com/<your-user>/SharedSkills.git ~/SharedSkills
  ```

### 2. 建立跨工具链接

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

### 3. 日常同步（只读使用）

在新设备上平时只读使用共享技能，需要拉取最新更新时执行：

```bash
git -C <SharedSkills路径> pull --ff-only
```

---

## 场景 B：新设备完整复用 Hermes + `hermes-skill-kit` + `SharedSkills`

适用于 Windows + WSL2（Ubuntu + systemd）主力机或全新 Linux 环境。

### 1. 部署 `hermes-skill-kit` 标准布局

按 [新机部署操作手册](DEPLOYMENT.md) 完成基础安装：

```bash
git clone https://github.com/PotatoCatS/hermes-skill-kit.git ~/.hermes/skill-kit
cd ~/.hermes/skill-kit
sudo bash install.sh --port 8000
```

浏览器打开 <http://localhost:8000> 设置管理密码，确认 `/api/health` 正常。

### 2. 克隆私有 `SharedSkills` 并打通 WSL Git 推送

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

### 3. 配置跨工具挂载与 Hermes `external_dirs`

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

### 4. 在 `manager-config.yaml` 中登记公共书架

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
- 刷新网页看板 <http://localhost:8000>，技能清单的“范围 → 公共书架”筛选可正常列出共享技能。

### 5. 开启计划外变更的只读 Git 门控巡检

手动检测命令：

```bash
python3 ~/.hermes/skill-management/scripts/check_shared_git.py
```

- 退出码 `0`：工作区干净。
- 退出码 `2`：检测到未追踪或未提交变更，自动执行静态安全扫描（不运行任何脚本）并输出告警摘要，**绝不自动 commit/push**，等待人工确认安全后再入库。

建议将上述检测挂入你的每日盘点定时脚本（例如 `SKM-01`），当返回退出码 `2` 时将告警正文随主通知通道发给你确认。

---

## 日常操作速查

| 操作 | 做法 |
|---|---|
| **把 Hermes 私有技能分享出去** | 按 `config/shared-translation-rules.md` 翻译成通用版 → 生成 `action: publish_shared` 提案放进 `proposals/pending/` → 在看板审批并执行 → 自动校验、精准 `git commit & push` 并刷新花名册 |
| **更新已发布的共享技能** | 生成 `action: update_shared` 提案 → 看板审批执行 → 自动备份旧版、校验、提交推送并刷新花名册 |
| **改坏了回滚** | 看板点击回滚或执行 `python3 ~/.hermes/skill-management/scripts/rollback_change.py <CHANGE_ID>`（`publish_shared` 自动删除新建文件，`update_shared` 按哈希精确还原旧版） |
| **升级 `hermes-skill-kit` 工具本身** | `cd ~/.hermes/skill-kit && sudo bash update.sh --pull`（保留你的配置与数据） |
| **从另一台设备同步最新共享技能** | `git -C <SharedSkills路径> pull --ff-only`（若有新机已推送更新） |

---

## 常见避坑清单

1. **目录必须扁平**：`SharedSkills/<skill-name>/SKILL.md`，不要多套一层 `skills/` 子目录。
2. **多机同时写入冲突**：建议仅指定 1 台主力机作为发布节点，其余设备保持只读 `git pull`；如多机都需要发布，发布前先执行 `git pull --ff-only`。
3. **重名提示属正常现象**：同一技能同时存在于私有库与公共书架时，盘点会记录 `name_collisions`；Hermes 优先加载私有版，其他工具使用通用公共版。
4. **切勿混淆公开仓与私有仓**：绝对不要把真实技能或 `.env` 推到 `hermes-skill-kit` 公开仓。
