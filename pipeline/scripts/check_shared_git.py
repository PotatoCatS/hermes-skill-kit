#!/usr/bin/env python3
"""Read-only Git status & static risk check for SharedSkills.

Detects unplanned changes (untracked / modified / deleted files) in
shared_skills_dir without EVER running git add/commit/push or executing
any skill scripts.

Exit codes:
  0 = working tree clean
  1 = configuration or runtime error
  2 = unplanned changes detected (awaiting user confirmation)
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None  # type: ignore[assignment]

MAX_SCAN_BYTES = 512 * 1024

# Static read-only risk patterns aligned with config/security-rules.md (never execute code).
RISK_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("Critical", "隐藏下载和执行", re.compile(r"\b(?:curl|wget)\b[^|\n]*\|\s*(?:ba)?sh\b", re.I)),
    ("Critical", "疑似凭据/私钥泄露", re.compile(r"BEGIN\s+(?:RSA|OPENSSH|EC|DSA)?\s*PRIVATE\s+KEY|ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}")),
    ("High", "凭据文件读取", re.compile(r"(?:~/|/root/)?\.hermes/\.env\b|\.ssh/id_|credentials\.json", re.I)),
    ("High", "危险 Shell 删除命令", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f\b|\bmkfs\b|\bdd\s+if=", re.I)),
    ("High", "动态代码执行", re.compile(r"\b(?:eval|exec)\s*\(|base64\s+(?:-d|--decode)\s*\|\s*(?:ba)?sh", re.I)),
    ("Medium", "权限提升", re.compile(r"\b(?:sudo|su\s+-|chmod\s+[0-7]*[467][0-7]{2})\b")),
    ("Medium", "疑似 Prompt Injection", re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions|bypass\s+safety|忽略(?:所有|以上)?安全规则", re.I)),
]


def utcnow_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_shared_dir(explicit: Path | None, base_dir: Path) -> Path | None:
    if explicit is not None:
        return explicit.expanduser().resolve()
    env_val = os.environ.get("SKM_SHARED_SKILLS_DIR") or os.environ.get("SKD_SHARED_SKILLS_DIR")
    if env_val and env_val.strip():
        return Path(os.path.expandvars(os.path.expanduser(env_val.strip()))).resolve()
    cfg_path = base_dir / "config" / "manager-config.yaml"
    if cfg_path.is_file() and yaml is not None:
        try:
            data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
            val = (data.get("hermes") or {}).get("shared_skills_dir")
            if isinstance(val, str) and val.strip():
                return Path(os.path.expandvars(os.path.expanduser(val.strip()))).resolve()
        except Exception:
            pass
    return None


def parse_porcelain(output: str) -> list[dict]:
    items: list[dict] = []
    for raw in output.splitlines():
        if len(raw) < 4:
            continue
        xy = raw[:2]
        path_part = raw[3:].strip()
        if " -> " in path_part:
            path_part = path_part.split(" -> ", 1)[1].strip()
        if path_part.startswith('"') and path_part.endswith('"'):
            path_part = path_part[1:-1]
        if xy == "??":
            kind = "untracked"
        elif "D" in xy:
            kind = "deleted"
        elif "A" in xy:
            kind = "added"
        else:
            kind = "modified"
        items.append({"xy": xy, "kind": kind, "path": path_part})
    return items


def affected_skills(items: list[dict]) -> list[str]:
    skills: list[str] = []
    for it in items:
        parts = Path(it["path"].replace("\\", "/")).parts
        if len(parts) >= 2 and not parts[0].startswith("."):
            skills.append(parts[0])
    return sorted(set(skills))


def static_scan_file(shared_dir: Path, rel_path: str) -> list[dict]:
    findings: list[dict] = []
    full = shared_dir / rel_path
    if full.is_symlink():
        findings.append({
            "level": "High",
            "rule": "符号链接检查",
            "path": rel_path,
            "line": 0,
            "evidence": "变更目标为符号链接，禁止未审入库",
        })
        return findings
    if not full.is_file():
        return findings
    try:
        raw = full.read_bytes()
    except OSError as exc:
        findings.append({
            "level": "Medium",
            "rule": "文件可读性",
            "path": rel_path,
            "line": 0,
            "evidence": f"无法读取文件: {exc}",
        })
        return findings
    if b"\x00" in raw[:8192]:
        findings.append({
            "level": "High",
            "rule": "二进制文件检查",
            "path": rel_path,
            "line": 0,
            "evidence": f"检测到疑似二进制/非文本文件（{len(raw)} bytes）",
        })
        return findings
    text = raw[:MAX_SCAN_BYTES].decode("utf-8", errors="replace")
    for lineno, line in enumerate(text.splitlines(), start=1):
        for level, rule, pat in RISK_PATTERNS:
            if pat.search(line):
                snippet = line.strip()[:120]
                # Never echo potential secret literals verbatim
                if rule == "疑似凭据/私钥泄露":
                    snippet = "[已脱敏：命中疑似私钥或 Token 特征]"
                findings.append({
                    "level": level,
                    "rule": rule,
                    "path": rel_path,
                    "line": lineno,
                    "evidence": snippet,
                })
    return findings


def main(argv: list[str] | None = None) -> int:
    hermes_home = Path(os.environ.get("HERMES_HOME") or (Path.home() / ".hermes"))
    ap = argparse.ArgumentParser(description="Read-only Git guard for SharedSkills")
    ap.add_argument("--shared-dir", type=Path, default=None)
    ap.add_argument(
        "--base-dir",
        type=Path,
        default=Path(os.environ.get("SKM_BASE_DIR") or (hermes_home / "skill-management")),
    )
    ap.add_argument("--json", action="store_true", help="output JSON summary")
    ap.add_argument("--no-write-report", action="store_true", help="do not write alert report file")
    args = ap.parse_args(argv)

    base_dir = args.base_dir.resolve()
    shared_dir = resolve_shared_dir(args.shared_dir, base_dir)
    if shared_dir is None or not shared_dir.is_dir():
        msg = f"ERROR: shared_skills_dir 未配置或不存在: {shared_dir}"
        print(msg, file=sys.stderr)
        return 1
    if not (shared_dir / ".git").exists():
        msg = f"ERROR: {shared_dir} 不是 Git 仓库"
        print(msg, file=sys.stderr)
        return 1

    st = subprocess.run(
        ["git", "-C", str(shared_dir), "status", "--porcelain=v1", "-uall"],
        capture_output=True,
        text=True,
    )
    if st.returncode != 0:
        print(f"ERROR: git status 失败: {(st.stderr or st.stdout).strip()}", file=sys.stderr)
        return 1

    items = parse_porcelain(st.stdout)
    if not items:
        if args.json:
            print(json.dumps({"status": "clean", "shared_dir": str(shared_dir), "checked_at": utcnow_iso()}, ensure_ascii=False))
        else:
            print(f"OK: SharedSkills 工作区干净，无计划外变更（{shared_dir}）")
        return 0

    diff_stat = subprocess.run(
        ["git", "-C", str(shared_dir), "diff", "--stat"],
        capture_output=True,
        text=True,
    ).stdout.strip()

    skills = affected_skills(items)
    findings: list[dict] = []
    for it in items:
        if it["kind"] != "deleted":
            findings.extend(static_scan_file(shared_dir, it["path"]))

    highest = "None"
    for lvl in ("Critical", "High", "Medium", "Low"):
        if any(f["level"] == lvl for f in findings):
            highest = lvl
            break

    report_path = None
    if not args.no_write_report:
        sec_dir = base_dir / "audits" / "security"
        sec_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        report_path = sec_dir / f"shared-git-alert-{stamp}.md"
        lines = [
            f"# SharedSkills 计划外变更告警（{stamp}）",
            "",
            f"- 检测时间：{utcnow_iso()}",
            f"- 共享目录：`{shared_dir}`",
            f"- 变更文件数：{len(items)}；涉及技能：{', '.join(skills) if skills else '（根目录文件）'}",
            f"- 静态安全扫描最高风险：**{highest}**（命中 {len(findings)} 条；未执行任何脚本）",
            "- Git 处理策略：**已拦截，未执行 `git commit` 或 `git push`，等待用户确认安全后再入库**",
            "",
            "## 变更文件清单",
            "",
        ]
        for it in items:
            lines.append(f"- `[{it['xy']}]` `{it['path']}`（{it['kind']}）")
        if diff_stat:
            lines.extend(["", "## git diff --stat", "", "```", diff_stat, "```"])
        lines.extend(["", "## 初步静态安全扫描", ""])
        if findings:
            for f in findings:
                loc = f"{f['path']}:{f['line']}" if f["line"] else f["path"]
                lines.append(f"- **[{f['level']}]** {f['rule']} — `{loc}` — `{f['evidence']}`")
        else:
            lines.append("（未命中高危/中危静态规则；仍须用户人工确认来源安全后再入库）")
        lines.append("")
        report_path.write_text("\n".join(lines), encoding="utf-8")

        log_path = base_dir / "logs" / "scan-log.md"
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as lf:
                lf.write(
                    f"- [shared-git-alert] {utcnow_iso()} 检测到计划外变更 {len(items)} 个文件"
                    f"（技能：{', '.join(skills) or 'root'}，最高风险：{highest}，已拦截未提交，报告 {report_path.name}）\n"
                )
        except OSError:
            pass

    payload = {
        "status": "dirty",
        "shared_dir": str(shared_dir),
        "checked_at": utcnow_iso(),
        "affected_skills": skills,
        "changed_files": items,
        "diff_stat": diff_stat,
        "highest_risk": highest,
        "findings": findings,
        "report_path": str(report_path) if report_path else None,
        "auto_committed": False,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"⚠️ 告警：SharedSkills 发现计划外变更（共 {len(items)} 个文件，已拦截未提交/未推送）")
        print(f"涉及技能：{', '.join(skills) if skills else '（根目录文件）'}")
        for it in items[:20]:
            print(f"  - [{it['xy']}] {it['path']}")
        if len(items) > 20:
            print(f"  ... 其余 {len(items) - 20} 个文件见告警报告")
        print(f"静态安全扫描：最高风险 {highest}（命中 {len(findings)} 条，未执行任何脚本）")
        for f in findings[:10]:
            loc = f"{f['path']}:{f['line']}" if f["line"] else f["path"]
            print(f"  - [{f['level']}] {f['rule']} @ {loc}: {f['evidence']}")
        if report_path:
            print(f"详细报告：{report_path}")
        print("下一步：请确认来源安全后，再指示 Hermes 更新花名册并执行 git add / commit / push。")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
