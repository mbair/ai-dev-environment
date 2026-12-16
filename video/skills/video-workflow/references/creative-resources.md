# Reusable creative resources

Use these selectively when they solve a real editorial problem. A haul stays led by the real speaker, products and verified receipt; motion libraries are supporting tools, not a reason to add filler. Keep a short sample for approval before scaling a new look across an episode.

## Choose by scene

| Need | Use | How to apply |
| --- | --- | --- |
| Talking-head haul edit, cut rhythm, QC or restrained transitions | [Herk Edit Kit](https://github.com/nateherkai/herk-edit-kit) | Borrow the editorial/QC ideas. Do not copy AIS marks, logos, tokens, example media or its overlapping edit workflow wholesale. |
| A reusable price/feature callout or chapter transition | [HyperFrames Motion Library](https://github.com/nutllwhy/hyperframes-motion-library) | Select a ready template such as `key-point-marker`, `compact-number-callout` or `chapter-title`; adapt the information, Hungarian copy, colors, safe area and timing to this episode. Treat its code as a reference and migrate it to the shared HyperFrames `0.10.10` runtime before rendering. |
| A brief handwritten underline, ingredient note or personal annotation | [Tegaki](https://github.com/gkurt/tegaki) | Generate one-shot SVG handwriting only when it fits the footage. Pin `tegaki@1.1.0` for a reproducible one-off, e.g. `npx --yes --package=tegaki@1.1.0 tegaki "Friss illat" --mode once -o handwritten-note.svg`. Check Hungarian accents and exact glyphs; bundled handwriting fonts may not support ő/ű. Keep SVG and any dependencies inside the episode project. |
| A real method with ordered steps, or an explanatory comparison | [animated-diagrams-skill](https://github.com/omkamal/animated-diagrams-skill) | Use its diagram planning principles only for material the narration actually explains. Build with our pinned HyperFrames; do not run its installer or fetch remote icons by default. |
| A short, music-led channel teaser or a clearly requested product-launch montage | [Product Launch Motion](https://github.com/AbubakrChan/product-launch-motion) | Consider its one visual idea, beat-aware pacing and sparse sound design for a separate short promo. Its sample films/logos are excluded from reuse; it does not replace the haul edit or the channel's approved YouTube subscribe animation/audio. |
| Intentionally varied movement across a graphic sequence | [SaaS Motion Kit](https://github.com/tugrawork-creator/saas-motion-kit) | Apply its motion-variety and pacing checks to graphics only. Discard its fictional brand/data and do not install its optional Python audit dependencies unless a project needs them. |
| Distinctive one-off intro, end card or editorial graphic | [Huashu Design](https://github.com/alchaincyf/huashu-design) | Use as visual research for a deliberately designed standalone card. Keep the established channel identity and episode graphics consistent. |
| Motion/design review or a broader visual treatment | [design-engineering](https://github.com/agentsorg/design-engineering) | The shared engineering profile already includes this skill. Reuse it when that profile is installed; do not duplicate it in the video package. |
| A self-contained, motion-first short/reel factory | [ReelForge](https://github.com/gongnyang/reelforge) | Consider only for a separately scoped motion-only short. Its current HyperFrames pin conflicts with our `0.10.10` toolchain, so do not install/run its factory inside a haul project. |
| ChatGPT plugin integration | [OpenAI Plugins](https://github.com/openai/plugins) | Not a video asset or editing library; do not install for video production. |

## Reuse and compatibility rules

- The shared video installer distributes this decision guide with `video-workflow` to each computer. It does not silently install ten unrelated applications or replace the pinned HyperFrames/Remotion versions.
- Before using upstream code, inspect that exact template's license, dependencies, fonts, media and runtime requirements. Preserve required notices. Never copy sample brands, logos, product claims, stock footage or audio unless their license explicitly allows the intended use.
- The motion-library repository is MIT-licensed, but its standalone example projects pin HyperFrames `0.6.115`; this package runs `0.10.10`. Port the chosen scene into a fresh project created by our pinned CLI, then check it and preview a short render. Do not run the old template package scripts as written.
- Use one motion language per episode. Prefer a calm, readable price card for haul products; use a larger graphic only when narration needs a real comparison, verified number or ordered explanation. The displayed product name, amount, Clubcard status and any saving must match the receipt/source exactly. Never imply a discount unless the receipt establishes it for that item.
- Do not add a graphic just to use a library. Keep text mobile-readable, keep annotations clear of captions and platform controls, and check the graphic with the underlying footage and audio.
- Any npm package use must be version-pinned and project-local; do not install packages globally. Record the chosen asset, source revision, license and any glyph/font limitation in the episode handoff.

## Audited upstream revisions

The following source revisions were reviewed for this guidance (licenses and terms may change; review again before vendoring code):

| Source | Reviewed revision | License / disposition |
| --- | --- | --- |
| `gongnyang/reelforge` | `740bf70dc1f068734e054e922c0a602e50f69ebd` | Apache-2.0; factory not installed due to runtime conflict. |
| `gkurt/tegaki` | `bf18556996d9683326e8f2130bd50e7632e9f187` | MIT; use pinned CLI per episode only when suitable. |
| `omkamal/animated-diagrams-skill` | `3de812d90c94baa4f9761684f36c3c322f1fb38c` | Apache-2.0; principles only, installer not run. |
| `agentsorg/design-engineering` | `a79af5c5161dfa36a5cf2ab6423528936bc76df3` | MIT; already present in the shared engineering profile. |
| `alchaincyf/huashu-design` | `43dc901889c24750a5661fd8defdd98695c57155` | MIT; optional visual reference, not haul workflow software. |
| `nateherkai/herk-edit-kit` | `10511e5af86fc47756ea89803b397422e2d89284` | MIT toolkit; NOTICE excludes AIS brand/example assets, so toolkit not installed wholesale. |
| `nutllwhy/hyperframes-motion-library` | `98c40ca18f23d7dc021a5d84308ab10599482cff` | MIT; selected as an optional template source, requiring migration to our pinned runtime. |
| `tugrawork-creator/saas-motion-kit` | `bc7a414d6b66ceb09dfaa511e6237f382571bc84` | MIT; selected motion-direction guidance only. |
| `AbubakrChan/product-launch-motion` | `edbfb105382f21507bad895d8b5f6e0faa67487c` | MIT for code/skill; sample films and logos excluded from reuse. |
| `openai/plugins` | Reviewed repository page on 2026-12-13 | Legacy ChatGPT plugin project; unrelated to video production. |
