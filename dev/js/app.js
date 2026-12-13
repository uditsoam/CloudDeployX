/* ==========================================================================
   CloudDeployX — Client Runtime & Release Telemetry Controller
   ========================================================================== */

(function () {
  "use strict";

  const DEFAULT_METADATA = {
    environment: "LOCAL",
    version: "1.0.0",
    release_id: "local-preview",
    deployed_at: "Not deployed to AWS yet",
    git_commit: "local-working-tree",
    status: "PREVIEW",
    previous_release_id: "none",
    hosting_mode: "local"
  };

  function setText(selector, value) {
    const nodes = document.querySelectorAll(selector);
    nodes.forEach(function (node) {
      node.textContent = value;
    });
  }

  function applyReleaseMetadata(meta) {
    const env = String(meta.environment || "LOCAL").toUpperCase();
    document.body.setAttribute("data-env", env);

    const bannerLabels = {
      DEV: "DEV ENVIRONMENT — Active Integration & Automated Rollback Sandbox",
      STAGING: "STAGING ENVIRONMENT — Pre-Production Security & Release Gate",
      PROD: "PRODUCTION ENVIRONMENT — Protected Release Edge",
      LOCAL: "LOCAL PREVIEW — Run scripts/deploy.ps1 to publish"
    };

    const hostingLabels = {
      github_pages: "GitHub Pages Fallback (CloudFront verification pending) + Private S3 Releases",
      cloudfront: "Amazon CloudFront OAC + Private S3 Origin",
      local: "Local Static Preview"
    };
    const modeKey = String(meta.hosting_mode || "local").toLowerCase();

    setText("[data-meta='env']", env);
    setText("[data-meta='banner-label']", bannerLabels[env] || bannerLabels.LOCAL);
    setText("[data-meta='version']", meta.version || DEFAULT_METADATA.version);
    setText("[data-meta='release-id']", meta.release_id || DEFAULT_METADATA.release_id);
    setText("[data-meta='timestamp']", meta.deployed_at || DEFAULT_METADATA.deployed_at);
    setText("[data-meta='commit']", meta.git_commit || DEFAULT_METADATA.git_commit);
    setText("[data-meta='status']", meta.status || DEFAULT_METADATA.status);
    setText("[data-meta='prev-release']", meta.previous_release_id || "none");
    setText("[data-meta='hosting-mode']", hostingLabels[modeKey] || modeKey);
  }

  async function loadReleaseMetadata() {
    try {
      const response = await fetch("./release-info.json", { cache: "no-store" });
      if (!response.ok) {
        applyReleaseMetadata(DEFAULT_METADATA);
        return;
      }
      const data = await response.json();
      applyReleaseMetadata(data);
    } catch (_err) {
      applyReleaseMetadata(DEFAULT_METADATA);
    }
  }

  function setupMobileMenu() {
    const toggle = document.querySelector(".nav-toggle");
    const menu = document.querySelector(".nav-links");
    if (!toggle || !menu) {
      return;
    }

    toggle.addEventListener("click", function () {
      const isOpen = menu.classList.toggle("open");
      toggle.setAttribute("aria-expanded", String(isOpen));
    });
  }

  function setupScrollReveal() {
    const items = document.querySelectorAll(".reveal");
    if (!items.length) {
      return;
    }

    if (!("IntersectionObserver" in window)) {
      items.forEach(function (el) {
        el.classList.add("visible");
      });
      return;
    }

    const observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );

    items.forEach(function (el) {
      observer.observe(el);
    });
  }

  function setupServiceFilters() {
    const buttons = document.querySelectorAll(".filter-btn");
    const cards = document.querySelectorAll("[data-category]");
    if (!buttons.length || !cards.length) {
      return;
    }

    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        const target = btn.getAttribute("data-filter");
        buttons.forEach(function (b) {
          b.classList.remove("active");
        });
        btn.classList.add("active");

        cards.forEach(function (card) {
          const category = card.getAttribute("data-category");
          card.style.display = target === "all" || category === target ? "block" : "none";
        });
      });
    });
  }

  function setupRollbackSimulator() {
    const btnHealthy = document.getElementById("sim-healthy");
    const btnFailure = document.getElementById("sim-failure");
    const logBox = document.getElementById("sim-log");
    const steps = document.querySelectorAll(".sim-step");
    if (!btnHealthy || !btnFailure || !logBox || !steps.length) {
      return;
    }

    function resetSteps() {
      steps.forEach(function (s) {
        s.classList.remove("ok", "fail", "recover");
      });
    }

    btnHealthy.addEventListener("click", function () {
      resetSteps();
      steps[0].classList.add("ok");
      steps[1].classList.add("ok");
      steps[2].classList.add("ok");
      steps[3].classList.add("ok");
      logBox.textContent =
        "[1] Release snapshot archived to private S3 prefix releases/dev/\n" +
        "[2] Live prefix synced & CloudFront invalidation completed\n" +
        "[3] Health checks: HTTPS 200 OK, CSS/JS loaded, direct S3 blocked (403)\n" +
        "[4] Release marked STABLE in release-history.json";
    });

    btnFailure.addEventListener("click", function () {
      resetSteps();
      steps[0].classList.add("ok");
      steps[1].classList.add("ok");
      steps[2].classList.add("fail");
      steps[3].classList.add("recover");
      logBox.textContent =
        "[1] Release snapshot archived to private S3 prefix releases/dev/\n" +
        "[2] Broken artifact synced & CloudFront cache invalidated\n" +
        "[3] Health check FAILED: missing JS asset / release-info mismatch\n" +
        "[4] AUTO-ROLLBACK TRIGGERED -> Previous stable release restored, CloudFront invalidated, recovery verified!";
    });
  }

  function setupStaticInquiryComposer() {
    const form = document.getElementById("static-inquiry-form");
    const copyBtn = document.getElementById("copy-inquiry-btn");
    const statusBox = document.getElementById("inquiry-status");
    if (!form || !statusBox) {
      return;
    }

    function buildPayload() {
      const name = document.getElementById("inq-name").value.trim() || "Security Engineer";
      const org = document.getElementById("inq-org").value.trim() || "N/A";
      const topic = document.getElementById("inq-topic").value;
      const msg = document.getElementById("inq-message").value.trim() || "Requesting CloudDeployX architecture review.";
      return {
        subject: "[CloudDeployX Inquiry] " + topic + " - " + org,
        body: "Name: " + name + "\nOrganization: " + org + "\nTopic: " + topic + "\n\nMessage:\n" + msg
      };
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      const payload = buildPayload();
      const mailtoUrl =
        "mailto:security@clouddeployx.example?subject=" +
        encodeURIComponent(payload.subject) +
        "&body=" +
        encodeURIComponent(payload.body);
      statusBox.textContent = "Opening your local email client (static site — no backend server stores this message).";
      window.location.href = mailtoUrl;
    });

    if (copyBtn) {
      copyBtn.addEventListener("click", async function () {
        const payload = buildPayload();
        const text = payload.subject + "\n\n" + payload.body;
        try {
          await navigator.clipboard.writeText(text);
          statusBox.textContent = "Inquiry text copied to clipboard.";
        } catch (_err) {
          statusBox.textContent = "Clipboard permission unavailable — please use Open Email Client.";
        }
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    loadReleaseMetadata();
    setupMobileMenu();
    setupScrollReveal();
    setupServiceFilters();
    setupRollbackSimulator();
    setupStaticInquiryComposer();
  });
})();
