# AGENTS.md instructions for D:\TK

## Role

This directory is the cleaned root workspace for new TikTok and TikTok Shop projects.

The previous broad product folders were removed because the first generated product was not sufficiently usable. Do not assume these deleted folders exist, and do not recreate them unless the user explicitly asks:

- `D:\TK\product-research`
- `D:\TK\short-video`
- `D:\TK\ads`
- `D:\TK\shop-ops`
- `D:\TK\creator-crm`

Work pragmatically. Inspect the current folder first, make narrow changes, preserve existing files, verify outputs, and explain results clearly.

## Current Directory Model

- `D:\TK\capacity`: retained shared local tools and cloned repositories, including `MoneyPrinterTurbo`, `VoxCPM`, and `agency-agents`.
- `D:\TK\software`: shared local software, binaries, runtimes, browser automation helpers, model caches, and package caches.
- `D:\TK\_shared`: shared documentation, templates, prompts, and cross-project data.
- `D:\TK\.codex\agents`: local Codex subagent definitions.
- The root legacy Chinese-named short-video folder: legacy short-video workspace and historical assets. This may still contain active older work. Do not rename, move, delete, or migrate it unless explicitly asked.

Future project folders should be created only for concrete work. Keep names purpose-specific and keep the project root focused on human-facing files.

Recommended new project structure:

```text
D:\TK\<project-name>
  README.md
  data\
    raw\
    cleaned\
    exports\
  reports\
  capacity\
```

Add `scripts`, `prompts`, `assets`, or `outputs` only when the project actually needs them.

## Default Work Mode

Before editing:

- Read `D:\TK\README.md`, `D:\TK\CAPABILITIES.md`, and this file.
- Inspect the target project folder and its README if it exists.
- Inspect the relevant `capacity` folder before proposing installs or new tooling.
- Identify the smallest coherent change.

Do not edit immediately when the task is broad, risky, destructive, or unclear.

Documentation-only updates that the user directly asks for can be made after inspection.

## Product Contract First

For any non-trivial product feature, workflow, UI, automation, or AI-assisted production tool, do not start implementation first.

First produce a Product Contract with:

1. User intent
2. Golden Path
3. Final deliverables
4. Non-goals
5. Kill List
6. Information architecture
7. Data flow
8. LLM/API strategy, if applicable
9. Acceptance criteria
10. Traceability matrix

Implementation must wait for user approval unless the user explicitly asks for direct implementation.

Every visible feature, UI section, API endpoint, data field, test, and document must trace back to a final deliverable, acceptance criterion, safety requirement, compliance requirement, or data-protection requirement.

## Working Rules

- Do not recreate deleted module skeletons just because old docs or memory mention them.
- Keep project working files inside the owning project folder.
- Put installed local tools, cloned repositories, model-specific runtimes, and large third-party app folders under that project folder's `capacity` folder.
- Put truly shared local tools under `D:\TK\capacity`.
- Put shared binaries, runtimes, caches, browser automation helpers, and model caches under `D:\TK\software`.
- Put shared data dictionaries, common templates, reusable prompts, and cross-project references in `_shared`.
- Preserve raw exports under `_shared\data\raw` or the active project's `data\raw`.
- Create cleaned or derived outputs separately; do not overwrite raw files.
- Put generated files intended for sharing, upload, or reports under `data\exports`, `reports`, or the active project's output folder.
- Never print secrets, cookies, tokens, API keys, `.env` values, private browser profile data, payment credentials, or private personal data.
- Treat `.env`, browser profiles such as `chrome-profiles`, `.learnings`, caches, and similar local state as private unless the user explicitly asks to inspect them.
- Prefer official APIs, dashboard exports, and user-controlled review steps over fragile browser automation.
- Do not bypass authentication, CAPTCHA, device fingerprints, login protections, anti-abuse systems, or private endpoints.
- Do not build fake engagement, spam, mass following, mass commenting, unauthorized DM automation, or review manipulation.

## Skill Routing

For ecommerce, cross-border ecommerce, TikTok Shop, Amazon, 1688, product research, competitor research, listing optimization, keyword research, ads analysis, logistics, creator, or influencer workflows, prefer the installed `e-commerce-find-skills` skill before general skill discovery.

Use LinkFox data-source skills for research and analysis support only. Verify important sourcing, fee, compliance, logistics, and ads decisions against official dashboards, exported source data, or clearly stated assumptions before acting.

When a request matches one of the areas below, prefer the corresponding aggregate skill even if the user does not name it explicitly:

- Product ideas, sourcing, candidate ranking, validation, landed cost, content fit, creator fit, compliance risk, or sell/no-sell decisions: use `tiktok-product-evaluator`.
- Ads, GMV Max, ROAS, attribution, campaign diagnosis, budget allocation, tracking, Spark Ads, Product Shopping Ads, or creative fatigue: use `tiktok-ads-auditor`.
- Short-video hooks, scripts, UGC briefs, shot lists, captions, product demos, edits, retention, or content tests: use `tiktok-short-video-optimizer`.
- Profit, pricing, fees, contribution margin, inventory, reorder timing, warehouse, fulfillment, returns, refunds, cash flow, or shop operations: use `tiktok-profit-ops-analyst`.
- Customer messages, reviews, complaints, return reasons, support SOPs, refund handling, or product feedback loops: use `tiktok-customer-returns-advisor`.

For broad or high-risk TikTok Shop work, combine the matching aggregate skill with relevant local subagents under `D:\TK\.codex\agents`. Use subagents for second opinions, audits, or parallel specialist passes, not for every small task.

Keep final recommendations traceable to source exports, official dashboards, or clearly stated assumptions.

## Local Tool Routing

- MoneyPrinterTurbo: `D:\TK\capacity\MoneyPrinterTurbo`
- VoxCPM: `D:\TK\capacity\VoxCPM`
- Local subagent source repository: `D:\TK\capacity\agency-agents`
- Active Codex subagent definitions: `D:\TK\.codex\agents`
- ffmpeg: `D:\TK\software\ffmpeg`
- ImageMagick: `D:\TK\software\ImageMagick`
- Browser automation helpers: `D:\TK\software\browser-automation`
- Browser profiles: `D:\TK\software\chrome-profiles` private local state

## TikTok Shop Defaults

- Default video format: vertical `9:16`, `1080x1920`, mobile-first captions.
- For GMV Max, distinguish reported attributed GMV/ROAS from true incremental lift.
- For product research, track landed cost, referral fees, fulfillment cost, return/refund risk, content angle, and creator fit.
- For creator work, track contact source, niche, audience fit, sample status, commission, deliverables, authorization, and follow-up date.

## Verification

Before finishing changes:

- Run the most relevant checks available for the active project.
- If no code is involved, verify by listing changed files and checking that docs match the actual directory structure.
- Do not claim a check passed unless it actually ran.
