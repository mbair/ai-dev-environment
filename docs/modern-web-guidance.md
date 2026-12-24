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

## Reproduce the setup

The verified desktop versions were modern-web-guidance 1.0.5 and chrome-devtools-mcp 1.17.0. Review upstream releases before changing pins. On a new workstation with compatible Node.js and Chrome, install into a dedicated user directory. The following example uses a POSIX shell.

~~~sh
tools="$HOME/.codex/web-tools"
npm install --prefix "$tools" --save-exact --ignore-scripts modern-web-guidance@1.0.5 chrome-devtools-mcp@1.17.0
export PATH="$tools/node_modules/.bin:$PATH"
mkdir -p "$HOME/.agents/skills"
target="$HOME/.agents/skills/modern-web-guidance"
if [ ! -e "$target" ]; then
  cp -R "$tools/node_modules/modern-web-guidance/skills/modern-web-guidance" "$target"
fi
codex mcp get chrome-devtools
~~~

Check existing registrations first. Only if the entry is absent, register the local executable.

~~~sh
codex mcp add chrome-devtools -- "$tools/node_modules/.bin/chrome-devtools-mcp" --headless --isolated --no-usage-statistics --no-performance-crux
~~~

On Windows use the .cmd CLI wrapper and register Node with the absolute path of the chrome-devtools-mcp bin entry from its package.json. Keep personal profiles, credentials and debugging ports out of the setup. These are manual desktop instructions. The shared installer and lock files are unchanged.

## Measure the affected behavior

When browser verification is requested, use an isolated Chrome DevTools MCP session. Confirm the effective viewport with innerWidth. Use identical page state, viewport, motion preference and interactions before and after. Verify the actual page in addition to checking MCP registration. Record the browser and distinguish mobile emulation from physical devices.

- Dialogs can use closedby="any" for backdrop dismissal. Retain the click fallback only when closedBy is absent from HTMLDialogElement.prototype. Check Escape, focus return and clicks inside and outside the dialog.
- For section navigation, use scroll-target-group and :target-current when both are supported. Keep IntersectionObserver for other browsers. Open collapsed menus before checking active links.
- For decorative SVGs that may restart on reentry, remove automatic animations outside the viewport. Preserve the frame when users explicitly pause. Check getAnimations({subtree:true}) while visible, offscreen and visible again.

In one Chrome comparison at 390 and 1440 CSS pixels, a decorative scene retained 131 paused animations offscreen before the change and zero afterward. It still had 131 when visible. This measures animation objects only. Use performance traces for CPU, frame timing or responsiveness claims.

For deployment verification, match the workflow commit SHA and compare the served HTML, CSS and JS bytes with the release. A private HTTP check does not verify public DNS or TLS.

[Modern Web Guidance](https://developer.chrome.com/blog/modern-web-guidance-v1) · [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) · [Codex MCP](https://developers.openai.com/codex/mcp/)
