# TikTok Workspace Capability Guide

This file records the retained local tools, installed skills, and routing rules for the cleaned `D:\TK` workspace.

The old broad module folders were removed. Do not assume these paths exist unless the user recreates them:

- `D:\TK\product-research`
- `D:\TK\short-video`
- `D:\TK\ads`
- `D:\TK\shop-ops`
- `D:\TK\creator-crm`

## Retained Local Tools

Shared retained tools live under `D:\TK\capacity`.

- `D:\TK\capacity\MoneyPrinterTurbo`: local video generation API and workflow.
- `D:\TK\capacity\VoxCPM`: authorized voice design and TTS workflow.
- `D:\TK\capacity\agency-agents`: source repository for the local agent catalog.

Active Codex subagent definitions live under:

- `D:\TK\.codex\agents`

Shared software and runtimes live under `D:\TK\software`.

- `D:\TK\software\ffmpeg`: video/audio processing binaries.
- `D:\TK\software\ImageMagick`: image processing binaries.
- `D:\TK\software\browser-automation`: browser automation helpers.
- `D:\TK\software\chrome-profiles`: private local browser profiles.
- `D:\TK\software\models`: shared model cache root.
- `D:\TK\software\uv-cache`: shared uv package cache.
- `D:\TK\software\uv-python`: uv-managed Python runtimes.

## Usually Automatic

These installed skills should trigger from task wording when the request is clear:

- Product research: TikTok Shop product research, TikTok trends, EchoTik, FastMoss, 1688 search, 1688 hot lists, SellerSprite, Keepa, Amazon reviews, Amazon image search, and Google Trends.
- Short video: TikTok Shop content strategy, hooks, scripts, UGC briefs, captions, shot lists, subtitles, content calendars, and performance retros.
- Ads and analytics: TikTok Shop ads, GMV Max analysis, PPC strategy, ROAS, attribution, budget allocation, and shop analytics.
- Creator and affiliate: creator management, influencer outreach, TikTok influencer marketing, affiliate/KOL ROI, commissions, samples, usage rights, and renewal decisions.
- Operations: cross-border TikTok Shop, warehouse optimization, inventory demand planning, reorder calculators, inventory health, fulfillment cost, and US warehouse planning.
- Media processing: `speech` for text-to-speech, `transcribe` for audio/video transcription, documents, spreadsheets, PDFs, presentations, and browser checks when the task requires them.

## Manual Or Explicit Is Better

Name these directly when you want a specific local engine or workflow:

- MoneyPrinterTurbo: say "use MoneyPrinterTurbo" or "start MoneyPrinterTurbo API". Local path: `D:\TK\capacity\MoneyPrinterTurbo`.
- VoxCPM: say "use VoxCPM" for authorized narration, brand voice design, or TTS. Local path: `D:\TK\capacity\VoxCPM`.
- LinkFox AI: say "use LinkFox AI" for image/video operations such as model swap, background removal, image expansion, image editing, or product video generation. Requires `LINKFOXAI_API_KEY`.
- HyperFrames or HeyGen: name them when you want rendered HTML video, animation, avatar video, or presenter-led video.
- Chrome, Browser, or Playwright: name them when you need logged-in pages, screenshots, browser automation, or local web testing.
- Subagents: say "use subagents" when you want parallel research, coding, analysis, or review.
- Skill installation/search: say "search ecommerce skills" or "install a skill".

## New Project Routing

For a new TikTok project, first create or inspect a focused project folder under `D:\TK`. Do not route new work into the deleted old module paths.

Recommended project-local structure:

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

Only add more folders when the project has a concrete need.

## Shared Reference Docs

Retained shared references live under `D:\TK\_shared\docs`.

- `tiktok-api-permission-map.md`: historical API permission routing reference. It may mention old module names; use it as a permission and safety reference, not as proof that those module folders exist.
- `installed-capabilities.md`: historical note about installed capabilities.
- `capability-roadmap.md`: historical roadmap reference.

## Deferred System Candidates

Evaluate these only when a real workflow proves the need:

- Ads and shop analytics: DuckDB, dlt, Metabase, Evidence, dbt, Great Expectations, TikTok Business API SDK.
- Creator CRM: Twenty, NocoDB or Teable, n8n or Activepieces, Dub, Chatwoot.
- Shop operations: InvenTree or ERPNext if SKU, warehouse, purchasing, and finance workflows become heavy.

## Safety Boundaries

Do not use workspace capabilities for fake engagement, spam, mass following/commenting, CAPTCHA or fingerprint bypass, scraping private endpoints, unauthorized voice cloning, review manipulation, or copying competitor creative assets without permission.
