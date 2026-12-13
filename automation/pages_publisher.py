"""CloudDeployX GitHub Pages Multi-Environment Publisher.

Publishes an environment bundle into its dedicated subpath (/dev/, /staging/,
or /prod/) on the 'gh-pages' branch while preserving the other environments
and generating a root environment selector portal.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Optional

from release_manager import DeploymentError, PROJECT_ROOT, run_cmd, validate_environment

PORTAL_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>CloudDeployX | Multi-Environment Portal</title>
  <style>
    :root { color-scheme: dark; }
    body {
      margin: 0; font-family: "Segoe UI", system-ui, sans-serif;
      background: #060b16; color: #f1f5f9; min-height: 100vh;
      display: flex; align-items: center; justify-content: center; padding: 2rem;
    }
    .wrap { max-width: 880px; width: 100%; }
    .badge {
      display: inline-block; padding: 0.35rem 0.85rem; border-radius: 999px;
      background: rgba(56,189,248,0.12); border: 1px solid rgba(56,189,248,0.45);
      color: #38bdf8; font-size: 0.82rem; font-family: monospace; margin-bottom: 1rem;
    }
    h1 { margin: 0 0 0.75rem; font-size: clamp(1.8rem, 4vw, 2.7rem); }
    p { color: #94a3b8; line-height: 1.65; }
    .grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 1.1rem; margin: 1.8rem 0;
    }
    .card {
      display: block; text-decoration: none; color: inherit;
      background: #111c33; border: 1px solid rgba(148,163,184,0.2);
      border-radius: 12px; padding: 1.4rem; transition: transform 0.2s, border-color 0.2s;
    }
    .card:hover { transform: translateY(-3px); border-color: #38bdf8; }
    .env { font-family: monospace; font-weight: 700; font-size: 0.9rem; margin-bottom: 0.4rem; }
    .dev { color: #38bdf8; }
    .staging { color: #f59e0b; }
    .prod { color: #10b981; }
    .note {
      font-size: 0.88rem; padding: 1rem 1.2rem; border-radius: 10px;
      background: #0c1425; border: 1px solid rgba(245,158,11,0.35); color: #cbd5e1;
    }
  </style>
</head>
<body>
  <main class="wrap">
    <div class="badge">CloudDeployX &bull; Multi-Environment Delivery Portal</div>
    <h1>Select Target Deployment Environment</h1>
    <p>
      Each environment below is backed by an isolated private AWS S3 bucket (versioned, encrypted,
      public-access-blocked) with immutable release snapshots, GitHub OIDC CI/CD, and automated rollback.
    </p>
    <div class="grid">
      <a class="card" href="./dev/">
        <div class="env dev">DEV ENVIRONMENT</div>
        <strong>Development</strong>
        <p style="margin:0.4rem 0 0; font-size:0.9rem;">Active integration &amp; controlled failure/rollback sandbox.</p>
      </a>
      <a class="card" href="./staging/">
        <div class="env staging">STAGING ENVIRONMENT</div>
        <strong>Pre-Production</strong>
        <p style="margin:0.4rem 0 0; font-size:0.9rem;">Release candidate validation gate before production.</p>
      </a>
      <a class="card" href="./prod/">
        <div class="env prod">PROD ENVIRONMENT</div>
        <strong>Production</strong>
        <p style="margin:0.4rem 0 0; font-size:0.9rem;">Approval-gated live production deployment path.</p>
      </a>
    </div>
    <div class="note">
      <strong>Fallback Hosting Notice:</strong> GitHub Pages is serving as a temporary public CDN substitute
      because AWS CloudFront distribution creation is pending AWS account verification (HTTP 403).
      All S3 release storage, versioning, private bucket policies, IAM OIDC, and Terraform state remain active on AWS.
    </div>
  </main>
</body>
</html>
"""


def has_git_origin(repo_root: Path = PROJECT_ROOT) -> bool:
    """Return True if repo_root is a git repository with an 'origin' remote configured."""
    res = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=str(repo_root),
        text=True,
        capture_output=True,
        check=False,
    )
    return res.returncode == 0 and bool(res.stdout.strip())


def export_local_pages_stage(env: str, source_dir: Path, stage_root: Path) -> Path:
    """Write the staged environment files plus portal root into stage_root."""
    env = validate_environment(env)
    stage_root.mkdir(parents=True, exist_ok=True)
    (stage_root / ".nojekyll").write_text("", encoding="utf-8")
    (stage_root / "index.html").write_text(PORTAL_HTML, encoding="utf-8")

    env_dest = stage_root / env
    if env_dest.exists():
        shutil.rmtree(env_dest)
    shutil.copytree(source_dir, env_dest)
    return env_dest


def publish_to_gh_pages(
    env: str,
    source_dir: Path,
    release_id: str,
    repo_root: Path = PROJECT_ROOT,
    branch: str = "gh-pages",
    action_label: str = "Publish",
) -> None:
    """Push source_dir to '<branch>/<env>/' using an isolated git worktree."""
    env = validate_environment(env)
    if not has_git_origin(repo_root):
        raise DeploymentError(
            "Git 'origin' remote is not configured yet; cannot push to GitHub Pages branch. "
            "Push repository to GitHub first (see EMERGENCY_RUN.md)."
        )

    with tempfile.TemporaryDirectory() as tmp_dir:
        worktree_dir = Path(tmp_dir) / "wt"
        remote_check = run_cmd(
            ["git", "ls-remote", "--heads", "origin", branch],
            cwd=repo_root,
            check=True,
        )
        remote_exists = bool(remote_check.stdout.strip())

        try:
            if remote_exists:
                run_cmd(["git", "fetch", "origin", branch], cwd=repo_root, check=True)
                run_cmd(
                    ["git", "worktree", "add", "-f", "--detach", str(worktree_dir), "FETCH_HEAD"],
                    cwd=repo_root,
                    check=True,
                )
            else:
                run_cmd(
                    ["git", "worktree", "add", "-f", "--detach", str(worktree_dir)],
                    cwd=repo_root,
                    check=True,
                )
                run_cmd(["git", "switch", "--orphan", branch], cwd=worktree_dir, check=True)
                # Remove tracked files inherited before orphan switch if any remain
                for item in list(worktree_dir.iterdir()):
                    if item.name == ".git":
                        continue
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()

            (worktree_dir / ".nojekyll").write_text("", encoding="utf-8")
            (worktree_dir / "index.html").write_text(PORTAL_HTML, encoding="utf-8")

            target_dir = worktree_dir / env
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(source_dir, target_dir)

            run_cmd(["git", "add", "-A"], cwd=worktree_dir, check=True)
            status = run_cmd(["git", "status", "--porcelain"], cwd=worktree_dir, check=True)
            if not status.stdout.strip():
                print(f"[pages] No file changes detected for '{env}' on '{branch}'.")
                return

            commit_msg = f"[skip ci] {action_label} {env.upper()} ({release_id})"
            run_cmd(
                [
                    "git",
                    "-c",
                    "user.name=CloudDeployX Automation",
                    "-c",
                    "user.email=actions@users.noreply.github.com",
                    "commit",
                    "-m",
                    commit_msg,
                ],
                cwd=worktree_dir,
                check=True,
            )

            for attempt in range(1, 4):
                push_res = run_cmd(
                    ["git", "push", "origin", f"HEAD:refs/heads/{branch}"],
                    cwd=worktree_dir,
                    check=False,
                )
                if push_res.returncode == 0:
                    print(f"[pages] Published {env.upper()} ({release_id}) to origin/{branch}/{env}/")
                    return
                if attempt < 3 and remote_exists:
                    print(f"[pages] Push retry {attempt}/3 after rebasing {branch}...")
                    run_cmd(["git", "fetch", "origin", branch], cwd=worktree_dir, check=False)
                    run_cmd(["git", "rebase", "FETCH_HEAD"], cwd=worktree_dir, check=False)
                    time.sleep(2)
                else:
                    raise DeploymentError(
                        f"Failed to push {branch} to origin:\n{push_res.stderr.strip()}"
                    )
        finally:
            run_cmd(
                ["git", "worktree", "remove", "--force", str(worktree_dir)],
                cwd=repo_root,
                check=False,
            )
