# Modern Web Guidance and Chrome DevTools

Use this workflow for HTML, CSS and client-side JavaScript, including framework components. Skip it for unrelated backend and infrastructure work.

## Work from a focused guide

1. Use the modern-web-guidance skill before editing. Search for one capability at a time and retrieve only relevant guides. Use the local pinned CLI with telemetry disabled.
2. For modernization, scan only the affected directory. A finding is a candidate for review. A clean scan covers only the patterns recognized by that version.
3. Check browser support and keep a fallback where required. Preserve keyboard focus, accessible names, reduced motion and manual playback controls.

~~~sh
modern-web-guidance search "dismiss modal dialog" --telemetry=false
modern-web-guidance retrieve light-dismiss-a-dialog --telemetry=false
modern-web-guidance legacy-scan web --telemetry=false
~~~

## Automatic setup on Linux and WSL

Run bash scripts/setup.sh to preview, then bash scripts/setup.sh --apply with the repository Node version active. The npm lock pins modern-web-guidance 1.0.5 and chrome-devtools-mcp 1.17.0. Setup copies the complete upstream skill with backups and adds only a missing chrome-devtools entry to the Linux Codex profile. Existing entries, including disabled ones, remain untouched. Use scripts/codex.sh for the local CLI tools.

Preview with `bash scripts/setup.sh --install-browser`. Only `bash scripts/setup.sh --apply --install-browser` downloads a missing browser. Plain `--apply` permits browserless setup. Detection checks CHROME_PATH, Linux PATH, system locations, the managed cache and Playwright/Puppeteer Chrome caches using --version. A broken explicit override stops setup.

Automatic installation uses curl and unzip on Linux x64 or arm64, downloads the current stable Chrome for Testing from Google and stages it under the user cache (mbair-dev/chrome). No sudo, system library installation or sandbox bypass.

### Managed browser updates

Run setup with --apply once to enroll an existing managed Chrome when it is the detected browser. A new managed installation enrolls immediately. The installer uses a daily persistent systemd user timer (mbair-chrome-update.timer) with up to 30 minutes jitter. WSL must be running with a user manager for scheduled execution. Without user systemd, setup --apply checks for updates on subsequent runs. System and third-party browsers are never replaced.

The updater checks Google's stable version, stages only newer builds and swaps directories atomically on Linux. A failed launch probe restores the previous directory. The private updater copy is refreshed by setup. Inspect with systemctl --user status mbair-chrome-update.timer or journalctl --user -u mbair-chrome-update.service. Disable with systemctl --user disable --now mbair-chrome-update.timer (a later setup --apply can enable it again).

Existing MCP definitions remain unchanged. If a previously registered server cannot find Chrome, set its --executable-path to the reported browser path. For Chromium or a nonstandard location, set CHROME_PATH to an absolute executable path before the first registration. Browserless machines can install the tools but cannot run browser checks. The MCP launches headless, isolated, with usage statistics and CrUX queries disabled. Keep the checkout and Node runtime at their installed paths. Review existing registration manually after moving them.

To verify, query the guide CLI and use list_pages through the configured server. A configuration check alone does not establish browser availability. Native Windows desktop settings remain independent.

## Measure the affected behavior

When browser verification is requested, use an isolated Chrome DevTools MCP session. Confirm the effective viewport with innerWidth. Use identical page state, viewport, motion preference and interactions before and after. Verify the actual page in addition to checking MCP registration. Record the browser and distinguish mobile emulation from physical devices.

- Dialogs can use closedby="any" for backdrop dismissal. Retain the click fallback only when closedBy is absent from HTMLDialogElement.prototype. Check Escape, focus return and clicks inside and outside the dialog.
- For section navigation, use scroll-target-group and :target-current when both are supported. Keep IntersectionObserver for other browsers. Open collapsed menus before checking active links.
- For decorative SVGs that may restart on reentry, remove automatic animations outside the viewport. Preserve the frame when users explicitly pause. Check getAnimations({subtree:true}) while visible, offscreen and visible again.

In one Chrome comparison at 390 and 1440 CSS pixels, a decorative scene retained 131 paused animations offscreen before the change and zero afterward. It still had 131 when visible. This measures animation objects only. Use performance traces for CPU, frame timing or responsiveness claims.

For deployment verification, match the workflow commit SHA and compare the served HTML, CSS and JS bytes with the release. A private HTTP check does not verify public DNS or TLS.

[Modern Web Guidance](https://developer.chrome.com/blog/modern-web-guidance-v1) · [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) · [Codex MCP](https://developers.openai.com/codex/mcp/)
