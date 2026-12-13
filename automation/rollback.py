"""CloudDeployX Intelligent Rollback Engine.

Supports both manual operator rollbacks and automated recovery invoked by
deploy.py when post-deployment health checks fail. Works seamlessly in both
'github_pages' fallback mode and 'cloudfront' mode while keeping S3 private.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from health_check import verify_environment
from pages_publisher import export_local_pages_stage, has_git_origin, publish_to_gh_pages
from release_manager import (
    DeploymentError,
    PROJECT_ROOT,
    append_release_history,
    aws_cli_cmd,
    get_terraform_outputs,
    invalidate_cloudfront,
    run_cmd,
    s3_read_json,
    s3_write_json,
    utc_now_iso,
    validate_environment,
    validate_hosting_mode,
    write_local_log,
)


def find_rollback_target(
    bucket: str,
    profile: Optional[str],
    explicit_release_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Identify a valid previous STABLE release from release-history.json."""
    history = s3_read_json(bucket, "metadata/release-history.json", profile) or {}
    current = s3_read_json(bucket, "metadata/current-release.json", profile) or {}
    current_id = current.get("release_id")
    releases = history.get("releases", [])

    if explicit_release_id:
        for item in releases:
            if item.get("release_id") == explicit_release_id:
                return item
        return {"release_id": explicit_release_id, "version": "1.0.0", "git_commit": "manual"}

    for item in releases:
        if item.get("status") in ("STABLE", "ROLLED_BACK_STABLE") and item.get("release_id") != current_id:
            return item

    prev_id = current.get("previous_release_id")
    if prev_id and prev_id != "none":
        return {"release_id": prev_id, "version": current.get("version", "1.0.0"), "git_commit": "previous"}

    raise DeploymentError(
        "No previous STABLE release found in release history to roll back to."
    )


def list_releases(bucket: str, profile: Optional[str]) -> int:
    """Print recorded release history for operator inspection."""
    history = s3_read_json(bucket, "metadata/release-history.json", profile) or {}
    current = s3_read_json(bucket, "metadata/current-release.json", profile) or {}
    releases = history.get("releases", [])

    print(f"Current active release: {current.get('release_id', 'none')}")
    if not releases:
        print("No release history recorded yet.")
        return 0

    print("\nRecent Releases:")
    for item in releases[:15]:
        print(
            f"  - {item.get('release_id')} | status={item.get('status')} | "
            f"mode={item.get('hosting_mode', 'unknown')} | commit={item.get('git_commit')} | at={item.get('deployed_at')}"
        )
    return 0


def perform_rollback(
    env: str,
    bucket: str,
    hosting_mode: str = "github_pages",
    website_url: str = "",
    distribution_id: str = "",
    domain: str = "",
    profile: Optional[str] = None,
    region: str = "ap-south-1",
    target_release_id: Optional[str] = None,
    reason: str = "Manual rollback requested",
    publish_pages: bool = True,
    skip_health_check: bool = False,
) -> Dict[str, Any]:
    """Restore an immutable release snapshot from /releases/<id>/ to /live/, republish, and verify."""
    hosting_mode = validate_hosting_mode(hosting_mode)
    target = find_rollback_target(bucket, profile, target_release_id)
    target_id = target["release_id"]
    print(f"[rollback] Restoring release '{target_id}' in {env.upper()} (mode={hosting_mode}) ...")

    check = run_cmd(
        aws_cli_cmd(["s3", "ls", f"s3://{bucket}/releases/{target_id}/index.html"], profile),
        check=False,
    )
    if check.returncode != 0:
        raise DeploymentError(
            f"Release snapshot s3://{bucket}/releases/{target_id}/ does not exist or is incomplete."
        )

    # Restore S3 /live/ cleanly with --delete so obsolete broken assets are removed
    run_cmd(
        aws_cli_cmd(
            [
                "s3",
                "sync",
                f"s3://{bucket}/releases/{target_id}/",
                f"s3://{bucket}/live/",
                "--delete",
            ],
            profile,
        ),
        check=True,
    )

    if hosting_mode == "cloudfront":
        if not distribution_id:
            raise DeploymentError("cloudfront_distribution_id is required in cloudfront mode.")
        print("[rollback] Invalidating CloudFront cache ...")
        invalidation_id = invalidate_cloudfront(distribution_id, profile, wait_for_completion=True)
        print(f"[rollback] CloudFront invalidation completed: {invalidation_id}")
    else:
        with tempfile.TemporaryDirectory() as tmp_dir:
            restored_dir = Path(tmp_dir) / "restored"
            restored_dir.mkdir(parents=True, exist_ok=True)
            run_cmd(
                aws_cli_cmd(["s3", "sync", f"s3://{bucket}/live/", str(restored_dir)], profile),
                check=True,
            )
            export_local_pages_stage(env, restored_dir, PROJECT_ROOT / "_pages_out")
            if publish_pages and has_git_origin(PROJECT_ROOT):
                print("[rollback] Republishing restored release to GitHub Pages (gh-pages branch) ...")
                publish_to_gh_pages(
                    env=env,
                    source_dir=restored_dir,
                    release_id=target_id,
                    action_label="Rollback",
                )
            elif publish_pages:
                print("[rollback] [INFO] No git 'origin' remote found; restored bundle exported to _pages_out/.")

    if not skip_health_check and (website_url or domain):
        if hosting_mode == "github_pages" and publish_pages and has_git_origin(PROJECT_ROOT):
            print("[rollback] Verifying restored live GitHub Pages deployment ...")
            verify_environment(
                env=env,
                website_url=website_url,
                domain=domain,
                hosting_mode=hosting_mode,
                bucket_name=bucket,
                region=region,
                expected_release_id=target_id,
            )
        elif hosting_mode == "cloudfront":
            print("[rollback] Verifying restored CloudFront deployment ...")
            verify_environment(
                env=env,
                website_url=website_url,
                domain=domain,
                hosting_mode=hosting_mode,
                bucket_name=bucket,
                region=region,
                expected_release_id=target_id,
            )

    restored_record = {
        "environment": env.upper(),
        "version": target.get("version", "1.0.0"),
        "release_id": target_id,
        "deployed_at": utc_now_iso(),
        "git_commit": target.get("git_commit", "restored"),
        "status": "ROLLED_BACK_STABLE",
        "previous_release_id": target.get("previous_release_id", "none"),
        "hosting_mode": hosting_mode,
        "reason": reason,
    }
    s3_write_json(bucket, "metadata/current-release.json", restored_record, profile)
    append_release_history(bucket, restored_record, profile)
    write_local_log(env, f"ROLLBACK_SUCCESS mode={hosting_mode} target={target_id} reason={reason}")

    print(f"[SUCCESS] Rollback to '{target_id}' completed ({website_url or domain})")
    return restored_record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CloudDeployX Rollback Tool")
    parser.add_argument("--env", required=True, help="Target environment (dev, staging, prod)")
    parser.add_argument("--target-release", default="", help="Specific release ID to restore")
    parser.add_argument("--list", action="store_true", help="List available release history and exit")
    parser.add_argument("--hosting-mode", default="", help="github_pages or cloudfront")
    parser.add_argument("--website-url", default="", help="Live website URL for verification")
    parser.add_argument("--profile", default="clouddeployx", help="AWS CLI profile (empty for env creds)")
    parser.add_argument("--region", default="ap-south-1", help="Primary AWS region")
    parser.add_argument("--bucket", default="", help="Override S3 bucket name")
    parser.add_argument("--distribution-id", default="", help="Override CloudFront distribution ID")
    parser.add_argument("--domain", default="", help="Override CloudFront domain name")
    parser.add_argument("--no-pages-push", action="store_true", help="Do not push gh-pages branch")
    parser.add_argument("--skip-health-check", action="store_true", help="Skip live HTTP verification")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    env = validate_environment(args.env)
    profile = args.profile.strip() or None

    hosting_mode = args.hosting_mode.strip()
    website_url = args.website_url.strip()
    bucket = args.bucket.strip()
    dist_id = args.distribution_id.strip()
    domain = args.domain.strip()

    if not hosting_mode or not bucket or not website_url:
        outputs = get_terraform_outputs(env)
        hosting_mode = hosting_mode or str(outputs.get("hosting_mode", "github_pages"))
        website_url = website_url or str(outputs.get("website_url", ""))
        bucket = bucket or str(outputs.get("s3_bucket_name", ""))
        dist_id = dist_id or str(outputs.get("cloudfront_distribution_id", ""))
        domain = domain or str(outputs.get("cloudfront_domain_name", ""))

    hosting_mode = validate_hosting_mode(hosting_mode)
    if args.list:
        return list_releases(bucket, profile)

    try:
        perform_rollback(
            env=env,
            bucket=bucket,
            hosting_mode=hosting_mode,
            website_url=website_url,
            distribution_id=dist_id,
            domain=domain,
            profile=profile,
            region=args.region,
            target_release_id=args.target_release.strip() or None,
            reason="Manual operator rollback",
            publish_pages=not args.no_pages_push,
            skip_health_check=args.skip_health_check,
        )
        return 0
    except DeploymentError as exc:
        print(f"[ERROR] Rollback failed: {exc}", file=sys.stderr)
        write_local_log(env, f"ROLLBACK_FAIL error={exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
