# 变更记录

## v0.3.0 — 2026-11-30

### 新增

- **SharedSkills 公共书架支持**：`scan_skills.py`（v1.3.0）开启对 `config.yaml` 中 `external_dirs` 的只读扫描，区分 `scope`（`private` / `shared`），并将跨范围正常共存单独归入 `shared_mirrors`，仅同范围重名计入 `name_collisions`。
- **受控发布与回滚管线**：`proposal_lint.py`、`apply_proposal.py`、`verify_changes.py`、`rollback_change.py` 新增 `publish_shared`（支持 `absent` 新建基线）与 `update_shared` 动作；审批执行校验通过后默认精准提交推送到共享 Git 仓并自动刷新花名册，回滚后同样自动刷新花名册。
- **通用化翻译规范与只读 Git 门控**：新增 `pipeline/config/shared-translation-rules.md` 与只读巡检脚本 `pipeline/scripts/check_shared_git.py`（静态安全扫描 + 未提交变更拦截，绝不自动 commit/push）。
- **看板升级**：顶栏「技能清单」拆分为 **「私有库」** 与 **「公共书架」** 两个独立模块；仪表盘拆分私有/公共与双库共存计数；新增只读 `GET /api/shared/git-status`（公共书架 Git 状态徽章）与受控 `POST /api/scan/refresh`（「刷新盘点」按钮）。
- **多设备与多 Agent 复用手册**：新增 [多设备与多 Agent 复用手册（SharedSkills）](docs/SHARED-SKILLS.md)，内置 6 份前置的按步骤 Agent 操作提示词（含写给 Hermes 的大管家规范与新装 Agent 接入提示词）。

### 修复

- 修复 `skill_summary` 漏传 `scope` 字段导致公共书架列表为空的问题。
- 修复私有库与公共书架存在同名技能时，在看板点击星标、排序或修改产生方式触发 `409 Conflict` 的问题；公共书架的 `favorites` / `origins` 存储键统一加 `shared:` 前缀防碰撞，详情抽屉支持 `?scope=` 精准区分。
- 修复 `skm_bridge.py` 校验 `publish_shared` 提案时未识别 `shared/` 前缀与 `absent` 基线导致前端误报校验失败的问题。

## v0.2.0 — 2026-11-16

### 新增

- 控制台改用 OVERWORLD 视觉主题：墨黑/骨白/羊皮纸/钴蓝配色、硬边阴影与裁切面板，替换此前的默认样式。
- 字体改为仓库内自托管（Inter、Pixelify Sans、VT323，共 8 个 woff2，随仓库分发 OFL 许可证），页面不再请求 Google Fonts，离线也能正确显示。
- [新机部署操作手册](docs/DEPLOYMENT.md) 新增第 14 节「从旧版内联实例迁移（遗留部署）」：识别旧布局、备份、切换单元与端口、搬状态文件、root 运行 Hermes 的特例与回退步骤。

### 修复

- 切换视图时整页横向抖动：视图高度不足一屏时纵向滚动条反复出现/消失，导致内容区宽度在 1430–1440px 间跳动。现在 `html` 始终预留滚动条槽位（`overflow-y: scroll` + `scrollbar-gutter: stable`），并更新静态资源缓存版本号。

## v0.1.1 — 2026-11-11

### 修复

- `sudo bash install.sh` 创建的数据目录与 `.venv` 原属 root，服务以普通用户运行时会读不到 registry、写不了日志。现在安装末尾把数据目录、看板状态目录与仓库内 venv 的属主改为运行用户（`SUDO_USER`）。
- 看板状态目录改为一并显式创建为 `0700`（此前由子目录隐式创建，权限是 `0755`）。
- `update.sh` 同步脚本、盘点后同样修正属主，避免 `sudo` 更新把文件变回 root 所有。

### 新增

- [新机部署操作手册](docs/DEPLOYMENT.md)：Windows/WSL 准备、依赖、自检、安装、验收、日常维护、定时任务前置条件、升级回退、卸载与排障。

## v0.1.0 — 2026-11-11

首个可部署版本：Web 看板 + 技能生命周期管线，面向 WSL2 Ubuntu 的单用户本地部署。

### 新增

- **看板**：FastAPI + 原生 JS 单页，只监听 `127.0.0.1`；技能盘点、质量/安全/重复/更新四类审计、提案审批与执行、回滚、操作审计日志。
- **管线**：7 个脚本（扫描、对比、lint、执行、验证、回滚、清理备份）与三份通用规则。
- **安装**：`install.sh` 支持 `--check` 只读自检、幂等安装、可选示例数据、自定义端口；systemd 单元由模板渲染。
- **更新**：`update.sh` 从现有单元读回用户/端口/路径，覆盖前备份脚本与单元，重启后做健康检查；`--pull` 先 `git pull --ff-only`。
- **卸载**：`uninstall.sh` 默认保留数据；`--purge` 校验目录并在删除前要求确认。
- **文档**：`docs/INSTALL.md`、`docs/OPERATIONS.md`、`docs/SECURITY.md`，以及脱敏示例数据。

### 已知限制

- 定时任务不随安装创建：六份提示词在 `pipeline/config/cron-prompts/`，需在 Hermes 侧手动配置。
- 仅支持单用户、回环访问；没有多用户与 TLS，不应暴露到局域网或公网。
- 审计与盘点依赖 `~/.hermes/skills` 下的 `SKILL.md`；Hermes 目录结构变化时需要相应调整路径。
