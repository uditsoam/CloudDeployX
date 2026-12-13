"""CloudDeployX Intelligent Deployment Engine.

Supports both:
  - github_pages: Private S3 release archiving + gh-pages subpath publishing (/dev/, /staging/, /prod/)
  - cloudfront:   Private S3 origin + CloudFront OAC invalidation

Automatically runs post-deployment health checks and triggers self-healing
rollback on any verification failure.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from health_check import verify_environment
from pages_publisher import export_local_pages_stage, has_git_origin, publish_to_gh_pages
from release_manager import (
    DeploymentError,
    PROJECT_ROOT,
    WEBSITE_DIR,
    acquire_deploy_lock,
    append_release_history,
    aws_cli_cmd,
    generate_release_id,
    get_git_commit,
    get_terraform_outputs,
    invalidate_cloudfront,
    release_deploy_lock,
    run_cmd,
    s3_read_json,
    s3_write_json,
    utc_now_iso,
    validate_environment,
    validate_hosting_mode,
    validate_website_source,
    write_local_log,
)
from rollback import perform_rollback


def stage_release_bundle(
    staging_dir: Path,
    metadata: Dict[str, Any],
    simulate_failure: bool = False,
) -> None:
    """Copy website assets to a staging directory and write environment metadata."""
    shutil.copytree(WEBSITE_DIR, staging_dir, dirs_exist_ok=True)
    meta_path = staging_dir / "release-info.json"
    meta_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    if simulate_failure:
        broken_asset = staging_dir / "js" / "app.js"
        if broken_asset.exists():
            broken_asset.unlink()
        print("[deploy] [SIMULATE FAILURE] Removed js/app.js in staged release to test automated rollback.")


def deploy_environment(
    env: str,
    version: str,
    hosting_mode: str,
    profile: Optional[str],
    region: str,
    bucket: str,
    website_url: str = "",
    distribution_id: str = "",
    domain: str = "",
    simulate_failure: bool = False,
    publish_pages: bool = True,
    skip_health_check: bool = False,
) -> int:
    """Run full deployment + automated verification + auto-rollback on failure."""
    hosting_mode = validate_hosting_mode(hosting_mode)
    if simulate_failure and env != "dev":
        raise DeploymentError("--simulate-failure is restricted to 'dev' environment for safety.")

    validate_website_source(WEBSITE_DIR)
    commit_sha = get_git_commit()
    release_id = generate_release_id(commit_sha)

    print(f"=== CloudDeployX Deployment :: {env.upper()} :: {release_id} :: mode={hosting_mode} ===")
    acquire_deploy_lock(bucket, env, release_id, profile)

    try:
        current = s3_read_json(bucket, "metadata/current-release.json", profile) or {}
        prev_release_id = str(current.get("release_id", "none"))

        metadata = {
            "environment": env.upper(),
            "version": version,
            "release_id": release_id,
            "deployed_at": utc_now_iso(),
            "git_commit": commit_sha,
            "status": "STABLE" if not simulate_failure else "CANDIDATE_FAILURE_TEST",
            "previous_release_id": prev_release_id,
            "hosting_mode": hosting_mode,
        }

        can_verify_live = not skip_health_check
        with tempfile.TemporaryDirectory() as tmp_dir:
            bundle_dir = Path(tmp_dir) / "bundle"
            stage_release_bundle(bundle_dir, metadata, simulate_failure=simulate_failure)

            # 1. Preserve immutable release snapshot in private S3 /releases/<release_id>/
            print(f"[1/4] Archiving release snapshot to s3://{bucket}/releases/{release_id}/ ...")
            run_cmd(
                aws_cli_cmd(
                    ["s3", "sync", str(bundle_dir), f"s3://{bucket}/releases/{release_id}/", "--delete"],
                    profile,
                ),
                check=True,
            )

            # 2. Sync active release files to s3://<bucket>/live/
            print(f"[2/4] Updating private S3 live prefix s3://{bucket}/live/ ...")
            run_cmd(
                aws_cli_cmd(
                    ["s3", "sync", str(bundle_dir), f"s3://{bucket}/live/", "--delete"],
                    profile,
                ),
                check=True,
            )

            # 3. Publish via active hosting mode
            if hosting_mode == "cloudfront":
                if not distribution_id:
                    raise DeploymentError("cloudfront_distribution_id is required when hosting_mode='cloudfront'.")
                print(f"[3/4] Invalidating CloudFront distribution {distribution_id} ...")
                inv_id = invalidate_cloudfront(distribution_id, profile, wait_for_completion=True)
                print(f"      Invalidation completed: {inv_id}")
            else:
                export_local_pages_stage(env, bundle_dir, PROJECT_ROOT / "_pages_out")
                if publish_pages and has_git_origin(PROJECT_ROOT):
                    print(f"[3/4] Publishing {env.upper()} bundle to GitHub Pages (gh-pages/{env}/) ...")
                    publish_to_gh_pages(
                        env=env,
                        source_dir=bundle_dir,
                        release_id=release_id,
                        action_label="Deploy",
                    )
                else:
                    can_verify_live = False
                    print(
                        "[3/4] [INFO] Git 'origin' remote not configured (or --no-pages-push set). "
                        "Bundle staged in _pages_out/; skipping live GitHub Pages HTTP probe."
                    )

        # 4. Run automated health verification
        target_display = website_url or (f"https://{domain}/" if domain else "")
        if can_verify_live and target_display:
            print(f"[4/4] Running post-deployment health checks on {target_display} ...")
            try:
                verify_environment(
                    env=env,
                    website_url=website_url,
                    domain=domain,
                    hosting_mode=hosting_mode,
                    bucket_name=bucket,
                    region=region,
                    expected_release_id=release_id,
                )
            except DeploymentError as verify_err:
                print(f"\n[ALERT] Post-deployment verification FAILED: {verify_err}", file=sys.stderr)
                failed_record = dict(metadata)
                failed_record["status"] = "FAILED"
                failed_record["error"] = str(verify_err)
                append_release_history(bucket, failed_record, profile)
                write_local_log(env, f"DEPLOY_FAILED mode={hosting_mode} release={release_id} error={verify_err}")

                if prev_release_id and prev_release_id != "none":
                    print(f"[AUTO-ROLLBACK] Restoring previous stable release '{prev_release_id}' ...")
                    perform_rollback(
                        env=env,
                        bucket=bucket,
                        hosting_mode=hosting_mode,
                        website_url=website_url,
                        distribution_id=distribution_id,
                        domain=domain,
                        profile=profile,
                        region=region,
                        target_release_id=prev_release_id,
                        reason=f"Auto-rollback after failed release {release_id}",
                        publish_pages=publish_pages,
                        skip_health_check=skip_health_check,
                    )
                else:
                    print(
                        "[WARN] No previous stable release exists in this environment yet; skipping auto-rollback.",
                        file=sys.stderr,
                    )
                return 1
        else:
            print("[4/4] Live HTTP health check skipped (offline stage or --skip-health-check).")

        s3_write_json(bucket, "metadata/current-release.json", metadata, profile)
        append_release_history(bucket, metadata, profile)
        write_local_log(env, f"DEPLOY_SUCCESS mode={hosting_mode} release={release_id} url={target_display}")
        print(f"\n[SUCCESS] Deployment {release_id} recorded as STABLE ({target_display or 'S3 staged'})")
        return 0
    finally:
        release_deploy_lock(bucket, profile)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CloudDeployX Deployment Orchestrator")
    parser.add_argument("--env", required=True, help="Target environment (dev, staging, prod)")
    parser.add_argument("--version", default="1.0.0", help="Application semantic version")
    parser.add_argument("--hosting-mode", default="", help="github_pages or cloudfront (auto-detected if omitted)")
    parser.add_argument("--website-url", default="", help="Full HTTPS base URL")
    parser.add_argument("--profile", default="clouddeployx", help="AWS CLI profile (empty in CI OIDC)")
    parser.add_argument("--region", default="ap-south-1", help="Primary AWS region")
    parser.add_argument("--bucket", default="", help="Override S3 bucket name")
    parser.add_argument("--distribution-id", default="", help="Override CloudFront distribution ID")
    parser.add_argument("--domain", default="", help="Override CloudFront domain name")
    parser.add_argument("--no-pages-push", action="store_true", help="Stage _pages_out/ without pushing gh-pages")
    parser.add_argument("--skip-health-check", action="store_true", help="Skip live HTTP verification")
    parser.add_argument(
        "--simulate-failure",
        action="store_true",
        help="Controlled DEV-only drill that breaks js/app.js to trigger automated rollback",
    )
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
    if not bucket:
        print("[ERROR] Missing S3 bucket output.", file=sys.stderr)
        return 1

    try:
        return deploy_environment(
            env=env,
            version=args.version,
            hosting_mode=hosting_mode,
            profile=profile,
            region=args.region,
            bucket=bucket,
            website_url=website_url,
            distribution_id=dist_id,
            domain=domain,
            simulate_failure=args.simulate_failure,
            publish_pages=not args.no_pages_push,
            skip_health_check=args.skip_health_check,
        )
    except DeploymentError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
