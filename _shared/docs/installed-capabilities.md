# Installed Capabilities

Updated: 2026-06-24

Status: retained capability inventory after the 2026-06-24 workspace cleanup. This file records installed skills and local capabilities, not the current project directory model. Use `D:\TK\README.md`, `D:\TK\AGENTS.md`, and `D:\TK\CAPABILITIES.md` for current workspace routing.

## Codex Skills

Installed into `C:\Users\Alex.Wang1\.codex\skills`.

### OpenAI Media Skills

- `speech`
- `transcribe`

### TikTok Shop And Ecommerce Skills

- `tiktok-shop-analytics`
- `tiktok-shop-ads`
- `tiktok-shop-content-strategy`
- `tiktok-shop-affiliate-program`
- `tiktok-shop-cross-border`
- `warehouse-optimization`
- `ecommerce-ppc-strategy-planner`
- `tiktok-shop-product-research`
- `tiktok-shop-trending-products`
- `tiktok-shop-creator-management`
- `tiktok-influencer-marketing`
- `influencer-outreach`
- `inventory-demand-planning`
- `inventory-reorder-calculator`

### Workflow Skills

- `self-improving-agent`
- `cheat-on-content`

### LinkFox Ecommerce Skills

- `e-commerce-find-skills`
- `linkfox-ai`
- `linkfox-echotik-product-search`
- `linkfox-echotik-new-product-rank`
- `linkfox-fastmoss-product-search`
- `linkfox-fastmoss-top-selling`
- `linkfox-dld-product-search`
- `linkfox-dld-product-billboard`
- `linkfox-amazon-reviews`
- `linkfox-amazon-search-by-image`
- `linkfox-google-trends-keyword`
- `linkfox-google-trends-rising`
- `linkfox-sellersprite-product-search`
- `linkfox-keepa-product-search`
- `linkfox-keepa-product-history`
- `linkfox-keepa-product-detail`
- `affiliate-kol-roi-monitor`
- `influencer-marketing`
- `tiktok-short-video`

## Enabled Plugins

- HyperFrames by HeyGen
- HeyGen
- Browser
- Chrome
- Computer Use / Open Computer Use
- Documents
- Spreadsheets
- Presentations
- GitHub

## Local Tools And Shared Software

- MoneyPrinterTurbo installed at `D:\TK\capacity\MoneyPrinterTurbo`
- VoxCPM installed at `D:\TK\capacity\VoxCPM`
- ffmpeg installed at `D:\TK\software\ffmpeg\ffmpeg.exe`
- ImageMagick installed at `D:\TK\software\ImageMagick\magick.exe`

See `D:\TK\CAPABILITIES.md` for automatic trigger rules and manual-use commands.

## Historical Use-Case Mapping

The old broad module folders were removed. Treat the labels below as capability areas, not current folder paths.

- Product research: EchoTik, FastMoss, 1688 DLD, Amazon reviews, Amazon image search, SellerSprite, Keepa, Google Trends.
- Short video: `tiktok-short-video`, `speech`, `transcribe`, `cheat-on-content`, HyperFrames, HeyGen, MoneyPrinterTurbo, VoxCPM.
- Ads: `tiktok-shop-ads`, `tiktok-shop-analytics`, `ecommerce-ppc-strategy-planner`, `affiliate-kol-roi-monitor`.
- Creator CRM: `tiktok-shop-creator-management`, `tiktok-influencer-marketing`, `influencer-outreach`, `influencer-marketing`, `affiliate-kol-roi-monitor`.
- Shop ops: `tiktok-shop-analytics`, `tiktok-shop-cross-border`, `warehouse-optimization`, `inventory-demand-planning`, `inventory-reorder-calculator`.

## Not Installed As Global Skills

- TikTok Business API SDK: SDK dependency, not a Codex skill. Add it later inside the active ads or analytics project folder when building an official API analysis tool.
- Apideck TikTok Shop MCP: no installable Codex plugin was available in the current plugin catalog. Treat it as an optional external MCP/API integration.
- Twenty CRM: standalone app/repository, not a Codex skill. Consider it later only if a concrete creator CRM project needs a full CRM application.
- Scrapling official skill: evaluated but not installed by default. It is a general scraping framework with anti-bot, stealth browser, proxy, and Cloudflare Turnstile capabilities, which should not be part of the default TikTok Shop workspace. Reconsider only for explicitly authorized public-page extraction that does not bypass login, rate limits, CAPTCHAs, anti-abuse systems, or private endpoints.
