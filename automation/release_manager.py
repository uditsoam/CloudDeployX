"""CloudDeployX Release Manager.

Shared AWS CLI, Terraform output discovery, release artifact metadata,
deployment locking, and release history ledger utilities.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

VALID_ENVIRONMENTS = ("dev", "staging", "prod")
VALID_HOSTING_MODES = ("github_pages", "cloudfront")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
WEBSITE_DIR = PROJECT_ROOT / "website"
LOGS_DIR = PROJECT_ROOT / "logs"

REQUIRED_WEBSITE_FILES = (
    "index.html",
    "about.html",
    "services.html",
    "contact.html",
    "error.html",
    "css/style.css",
    "js/app.js",
    "assets/logo.svg",
)


class DeploymentError(RuntimeError):
    """Raised when a deployment, validation, or AWS CLI step fails."""


def validate_environment(env: str) -> str:
    """Validate and normalize target environment name."""
    normalized = env.strip().lower()
    if normalized not in VALID_ENVIRONMENTS:
        raise ValueError(
            f"Unsupported environment '{env}'. Must be one of: {', '.join(VALID_ENVIRONMENTS)}"
        )
    return normalized


def validate_hosting_mode(mode: str) -> str:
    """Validate and normalize hosting mode."""
    normalized = mode.strip().lower()
    if normalized not in VALID_HOSTING_MODES:
        raise ValueError(
            f"Unsupported hosting_mode '{mode}'. Must be one of: {', '.join(VALID_HOSTING_MODES)}"
        )
    return normalized


def utc_now_iso() -> str:
    """Return current UTC ISO-8601 timestamp."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_cmd(
    args: List[str],
    cwd: Optional[Path] = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Execute a subprocess command and return stdout/stderr safely."""
    result = subprocess.run(
        args,
        cwd=str(cwd) if cwd else None,
        text=True,
        capture_output=True,
        check=False,
    )
    if check and result.returncode != 0:
        raise DeploymentError(
            f"Command failed ({result.returncode}): {' '.join(args)}\n"
            f"STDOUT: {result.stdout.strip()}\nSTDERR: {result.stderr.strip()}"
        )
    return result


def aws_cli_cmd(aws_args: List[str], profile: Optional[str] = None) -> List[str]:
    """Build an AWS CLI v2 command with optional profile."""
    cmd = ["aws"]
    if profile:
        cmd.extend(["--profile", profile])
    cmd.extend(aws_args)
    return cmd


def get_git_commit(cwd: Path = PROJECT_ROOT) -> str:
    """Return short Git commit SHA if inside a git repository, else 'local'."""
    env_sha = os.environ.get("GITHUB_SHA", "").strip()
    if env_sha:
        return env_sha[:8]
    try:
        res = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=cwd, check=False)
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except OSError:
        pass
    return "local"


def generate_release_id(commit_sha: str) -> str:
    """Generate a unique sortable release identifier."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"rel-{stamp}-{commit_sha}"


def get_terraform_outputs(env: str) -> Dict[str, Any]:
    """Read Terraform outputs for an initialized environment."""
    env_dir = PROJECT_ROOT / "terraform" / "environments" / env
    if not env_dir.exists():
        raise DeploymentError(f"Terraform environment directory not found: {env_dir}")

    res = run_cmd(["terraform", "output", "-json"], cwd=env_dir, check=True)
    raw = json.loads(res.stdout or "{}")
    return {key: val.get("value") for key, val in raw.items()}


def validate_website_source(website_dir: Path = WEBSITE_DIR) -> None:
    """Ensure all required static website files exist and are non-empty."""
    if not website_dir.exists():
        raise DeploymentError(f"Website directory missing: {website_dir}")

    missing = []
    empty = []
    for rel_path in REQUIRED_WEBSITE_FILES:
        file_path = website_dir / rel_path
        if not file_path.is_file():
            missing.append(rel_path)
        elif file_path.stat().st_size == 0:
            empty.append(rel_path)

    if missing or empty:
        raise DeploymentError(
            f"Website validation failed. Missing: {missing or 'none'}, Empty: {empty or 'none'}"
        )


def s3_read_json(
    bucket: str,
    key: str,
    profile: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Fetch a JSON object from S3, returning None if the key does not exist."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        dest = Path(tmp_dir) / "obj.json"
        res = run_cmd(
            aws_cli_cmd(["s3", "cp", f"s3://{bucket}/{key}", str(dest)], profile),
            check=False,
        )
        if res.returncode != 0:
            return None
        try:
            return json.loads(dest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None


def s3_write_json(
    bucket: str,
    key: str,
    payload: Any,
    profile: Optional[str] = None,
) -> None:
    """Upload a JSON document to S3 with no-store cache headers."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        src = Path(tmp_dir) / "obj.json"
        src.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        run_cmd(
            aws_cli_cmd(
                [
                    "s3",
                    "cp",
                    str(src),
                    f"s3://{bucket}/{key}",
                    "--content-type",
                    "application/json",
                    "--cache-control",
                    "no-store, no-cache, must-revalidate",
                ],
                profile,
            ),
            check=True,
        )


def acquire_deploy_lock(
    bucket: str,
    env: str,
    release_id: str,
    profile: Optional[str] = None,
    stale_minutes: int = 20,
) -> None:
    """Prevent simultaneous deployments to the same environment using S3 metadata lock."""
    lock_key = "metadata/.deploy.lock"
    existing = s3_read_json(bucket, lock_key, profile)
    if existing:
        locked_at_str = existing.get("locked_at", "")
        is_stale = False
        if locked_at_str:
            try:
                locked_at = datetime.strptime(locked_at_str, "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=timezone.utc
                )
                age_minutes = (datetime.now(timezone.utc) - locked_at).total_seconds() / 60.0
                is_stale = age_minutes > stale_minutes
            except ValueError:
                is_stale = False

        if not is_stale:
            raise DeploymentError(
                f"Deployment lock active for '{env}' (held by {existing.get('release_id')} "
                f"since {locked_at_str}). Wait for it to finish before deploying again."
            )

    s3_write_json(
        bucket,
        lock_key,
        {
            "environment": env,
            "release_id": release_id,
            "locked_at": utc_now_iso(),
        },
        profile,
    )


def release_deploy_lock(bucket: str, profile: Optional[str] = None) -> None:
    """Remove the environment deployment lock from S3."""
    run_cmd(
        aws_cli_cmd(["s3", "rm", f"s3://{bucket}/metadata/.deploy.lock"], profile),
        check=False,
    )


def append_release_history(
    bucket: str,
    entry: Dict[str, Any],
    profile: Optional[str] = None,
    max_entries: int = 50,
) -> List[Dict[str, Any]]:
    """Append a release event to S3 release-history.json and return the updated list."""
    history_key = "metadata/release-history.json"
    existing = s3_read_json(bucket, history_key, profile)
    records: List[Dict[str, Any]] = []
    if isinstance(existing, dict) and isinstance(existing.get("releases"), list):
        records = existing["releases"]

    records.insert(0, entry)
    records = records[:max_entries]
    s3_write_json(bucket, history_key, {"releases": records}, profile)
    return records


def write_local_log(env: str, message: str) -> None:
    """Append a timestamped deployment line to the local environment log file."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"{env}-deployments.log"
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(f"[{utc_now_iso()}] {message}\n")


def invalidate_cloudfront(
    distribution_id: str,
    profile: Optional[str] = None,
    wait_for_completion: bool = True,
) -> str:
    """Create a CloudFront cache invalidation for /* and optionally wait for completion."""
    res = run_cmd(
        aws_cli_cmd(
            [
                "cloudfront",
                "create-invalidation",
                "--distribution-id",
                distribution_id,
                "--paths",
                "/*",
                "--output",
                "json",
            ],
            profile,
        ),
        check=True,
    )
    payload = json.loads(res.stdout)
    invalidation_id = payload["Invalidation"]["Id"]

    if wait_for_completion:
        run_cmd(
            aws_cli_cmd(
                [
                    "cloudfront",
                    "wait",
                    "invalidation-completed",
                    "--distribution-id",
                    distribution_id,
                    "--id",
                    invalidation_id,
                ],
                profile,
            ),
            check=True,
        )

    return invalidation_id
