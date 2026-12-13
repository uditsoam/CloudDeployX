"""CloudDeployX Automated Health Verification.

Supports both hosting modes:
  - github_pages: Verifies https://<org>.github.io/<repo>/<env>/ (no CloudFront dependency)
  - cloudfront:   Verifies https://<cloudfront-domain>/ and CloudFront security headers

In BOTH modes, verifies direct S3 bucket access returns HTTP 403 AccessDenied.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

from release_manager import (
    DeploymentError,
    get_terraform_outputs,
    validate_environment,
    validate_hosting_mode,
    write_local_log,
)


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_get(
    url: str,
    timeout: int = 15,
    follow_redirects: bool = True,
) -> Tuple[int, Dict[str, str], str]:
    """Perform an HTTP(S) GET request returning (status_code, headers_lower, body_text)."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "CloudDeployX-HealthCheck/1.0", "Cache-Control": "no-cache"},
    )
    opener = (
        urllib.request.build_opener()
        if follow_redirects
        else urllib.request.build_opener(_NoRedirectHandler())
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, headers, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, headers, body
    except urllib.error.URLError as exc:
        raise DeploymentError(f"Network error requesting {url}: {exc.reason}") from exc


def _normalize_base_url(website_url: str, domain: str, env: str, hosting_mode: str) -> str:
    if website_url:
        base = website_url.rstrip("/") + "/"
        return base
    if hosting_mode == "cloudfront" and domain:
        return f"https://{domain.strip('/')}/"
    raise DeploymentError(
        f"Cannot determine target website_url for hosting_mode='{hosting_mode}' (env={env})."
    )


def run_single_verification_pass(
    base_url: str,
    env: str,
    hosting_mode: str,
    bucket_name: Optional[str],
    region: str,
    expected_release_id: Optional[str],
) -> List[str]:
    """Execute one full suite of edge and origin security checks."""
    checks_passed: List[str] = []
    parsed = urllib.parse.urlparse(base_url)
    http_url = urllib.parse.urlunparse(("http", parsed.netloc, parsed.path, "", "", ""))

    # 1. Homepage HTTPS 200 & expected HTML content
    status, headers, body = http_get(base_url)
    if status != 200:
        raise DeploymentError(f"Homepage {base_url} returned HTTP {status} (expected 200)")
    if "CloudDeployX" not in body:
        raise DeploymentError("Homepage body missing expected 'CloudDeployX' marker")
    checks_passed.append(f"HTTPS GET {base_url} -> 200 OK ({len(body)} bytes)")

    # 2. HTTP -> HTTPS redirect enforcement
    r_status, r_headers, _ = http_get(http_url, follow_redirects=False)
    location = r_headers.get("location", "")
    if r_status not in (301, 302, 307, 308) or not location.startswith("https://"):
        raise DeploymentError(
            f"HTTP redirect check failed for {http_url}: status={r_status}, location='{location}'"
        )
    checks_passed.append(f"HTTP -> HTTPS redirect -> {r_status} ({location})")

    # 3. Verify secondary pages and static assets relative to base_url
    for rel_path in (
        "about.html",
        "services.html",
        "contact.html",
        "css/style.css",
        "js/app.js",
        "assets/logo.svg",
    ):
        asset_url = urllib.parse.urljoin(base_url, rel_path)
        a_status, _, a_body = http_get(asset_url)
        if a_status != 200 or not a_body.strip():
            raise DeploymentError(f"Asset/page check failed for {asset_url}: HTTP {a_status}")
    checks_passed.append("All HTML pages, CSS, JS, and SVG assets returned HTTP 200")

    # 4. Verify release-info.json metadata
    meta_url = urllib.parse.urljoin(base_url, "release-info.json")
    m_status, _, m_body = http_get(meta_url)
    if m_status != 200:
        raise DeploymentError(f"{meta_url} returned HTTP {m_status}")
    try:
        meta = json.loads(m_body)
    except json.JSONDecodeError as exc:
        raise DeploymentError(f"{meta_url} is not valid JSON: {exc}") from exc

    if str(meta.get("environment", "")).upper() != env.upper():
        raise DeploymentError(
            f"Environment mismatch in release-info.json: got '{meta.get('environment')}', expected '{env.upper()}'"
        )
    if expected_release_id and meta.get("release_id") != expected_release_id:
        raise DeploymentError(
            f"Release ID mismatch: live '{meta.get('release_id')}' != expected '{expected_release_id}'"
        )
    checks_passed.append(
        f"release-info.json verified (env={meta.get('environment')}, release_id={meta.get('release_id')})"
    )

    # 5. Verify direct S3 bucket access is blocked (HTTP 403 AccessDenied)
    if bucket_name:
        s3_url = f"https://{bucket_name}.s3.{region}.amazonaws.com/live/index.html"
        s3_status, _, _ = http_get(s3_url)
        if s3_status != 403:
            raise DeploymentError(
                f"SECURITY FAILURE: Direct S3 access to {s3_url} returned HTTP {s3_status} (expected 403)"
            )
        checks_passed.append("Direct S3 public access denied -> 403 AccessDenied (private bucket verified)")

    # 6. CloudFront-only header verification when hosting_mode == 'cloudfront'
    if hosting_mode == "cloudfront":
        if "strict-transport-security" not in headers or "x-content-type-options" not in headers:
            raise DeploymentError("CloudFront security headers (HSTS / X-Content-Type-Options) missing")
        checks_passed.append("CloudFront security headers present (HSTS, nosniff)")
    else:
        checks_passed.append("GitHub Pages fallback mode active (CloudFront checks skipped)")

    return checks_passed


def verify_environment(
    env: str,
    website_url: str = "",
    domain: str = "",
    hosting_mode: str = "github_pages",
    bucket_name: Optional[str] = None,
    region: str = "ap-south-1",
    expected_release_id: Optional[str] = None,
    retries: Optional[int] = None,
    retry_delay_sec: int = 10,
) -> List[str]:
    """Run health checks with retry/backoff to tolerate CDN propagation."""
    hosting_mode = validate_hosting_mode(hosting_mode)
    base_url = _normalize_base_url(website_url, domain, env, hosting_mode)
    effective_retries = retries if retries is not None else (12 if hosting_mode == "github_pages" else 4)

    last_error: Optional[Exception] = None
    for attempt in range(1, effective_retries + 1):
        try:
            print(f"[health-check] Attempt {attempt}/{effective_retries} for {base_url} ...")
            results = run_single_verification_pass(
                base_url=base_url,
                env=env,
                hosting_mode=hosting_mode,
                bucket_name=bucket_name,
                region=region,
                expected_release_id=expected_release_id,
            )
            for line in results:
                print(f"  [PASS] {line}")
            write_local_log(env, f"HEALTH_CHECK_PASS mode={hosting_mode} url={base_url} release={expected_release_id or 'any'}")
            return results
        except DeploymentError as exc:
            last_error = exc
            print(f"  [WARN] Attempt {attempt} failed: {exc}")
            if attempt < effective_retries:
                time.sleep(retry_delay_sec)

    write_local_log(env, f"HEALTH_CHECK_FAIL mode={hosting_mode} url={base_url} error={last_error}")
    raise DeploymentError(f"Health checks failed after {effective_retries} attempts: {last_error}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CloudDeployX Automated Health Checker")
    parser.add_argument("--env", required=True, help="Target environment (dev, staging, prod)")
    parser.add_argument("--hosting-mode", default="", help="github_pages or cloudfront (auto-detected if omitted)")
    parser.add_argument("--website-url", default="", help="Full HTTPS base URL (e.g. https://org.github.io/CloudDeployX/dev/)")
    parser.add_argument("--domain", default="", help="CloudFront domain name (used in cloudfront mode)")
    parser.add_argument("--bucket", default="", help="S3 bucket name for private-access 403 check")
    parser.add_argument("--region", default="ap-south-1", help="AWS region of the S3 bucket")
    parser.add_argument("--expected-release-id", default="", help="Expected release_id in release-info.json")
    parser.add_argument("--retries", type=int, default=0, help="Override health check attempts (0 = auto)")
    parser.add_argument("--retry-delay", type=int, default=10, help="Seconds between retries")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    env = validate_environment(args.env)
    hosting_mode = args.hosting_mode.strip()
    website_url = args.website_url.strip()
    domain = args.domain.strip()
    bucket = args.bucket.strip()

    if not hosting_mode or not bucket or (not website_url and not domain):
        outputs = get_terraform_outputs(env)
        hosting_mode = hosting_mode or str(outputs.get("hosting_mode", "github_pages"))
        website_url = website_url or str(outputs.get("website_url", ""))
        domain = domain or str(outputs.get("cloudfront_domain_name", ""))
        bucket = bucket or str(outputs.get("s3_bucket_name", ""))

    hosting_mode = validate_hosting_mode(hosting_mode)
    try:
        verify_environment(
            env=env,
            website_url=website_url,
            domain=domain,
            hosting_mode=hosting_mode,
            bucket_name=bucket or None,
            region=args.region,
            expected_release_id=args.expected_release_id.strip() or None,
            retries=args.retries if args.retries > 0 else None,
            retry_delay_sec=args.retry_delay,
        )
        print(f"[SUCCESS] All health checks passed for {env.upper()} ({website_url or domain})")
        return 0
    except DeploymentError as exc:
        print(f"[FAILED] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
