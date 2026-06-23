# TikTok API Permission Map

Updated: 2026-06-24

Status: historical API permission reference after the 2026-06-24 workspace cleanup. Old module names in this file are use-case labels only; they do not mean those folders currently exist. Use `D:\TK\README.md`, `D:\TK\AGENTS.md`, and `D:\TK\CAPABILITIES.md` as the current directory model.

This app should be treated as a shared TikTok operating intelligence layer, not an ads-only token. The retained permission profile shows that official TikTok data is expected to support ads, short-video, creator CRM, shop operations, and product research.

## Operating Boundary

- Use the token for reporting, diagnosis, attribution, planning, and action queues.
- Do not automatically change ads, budgets, bids, audiences, creatives, posts, comments, messages, creator relationships, event uploads, catalogs, store settings, or payment settings.
- Keep token, app secret, auth code, cookies, and browser session data out of chat and tracked repo files.
- If a retained scope is write-only or cannot be limited to read/report usage in practice, remove it from the app or leave it unused.
- Every pipeline that calls an official API should record `permission_group`, `scope_mode`, `data_owner_module`, and `write_blocked`.
- Convert broad retained groups into an exact endpoint allowlist before production sync. Unknown endpoints and mutation endpoints stay blocked.

## Retained Permission Intent

The current retained scopes suggest these intentions:

| Permission area | Interpreted intent | Default usage |
|---|---|---|
| Reporting | Build the core GMV Max, ROAS, spend, product, creative, campaign, and budget performance layer. | Read reports only. |
| Audience Management | Understand audience segments for content angles, PDP messaging, creator fit, and budget allocation. | Read/insight usage only; no audience uploads or edits. |
| Measurement | Check attribution quality, event coverage, and conversion signal health. | Read diagnostics and reports only. |
| Custom Conversion Management partial | Map conversion definitions so ads and shop analysis know which events are being optimized. | Read custom conversions only. |
| Offline Events Management partial | Evaluate offline or imported event coverage when it affects attribution. | Read only unless a separate event-upload project is approved. |
| CRM Event Management partial | Understand CRM event availability for lifecycle and repeat-purchase analysis. | Read only unless a separate event-upload project is approved. |
| CTX Events Management partial | Inspect additional event-source health and coverage. | Read only unless separately approved. |
| Creative Management all | Build a content/material intelligence layer across ads, GMV Max, owned accounts, hooks, posts, and creative reports. | Read reports, metadata, verification, and pre-review status only; no create/update/delete. |
| TikTok Creator Marketplace partial | Connect creator performance, authorization, content fit, and collaboration quality to ads and shop outcomes. | Read/analysis only; no mass outreach or automated creator actions. |
| TikTok Creator partial | Support creator CRM decisions and creator-content performance joins. | Read/analysis only. |
| TikTok Accounts all | Treat owned accounts, including `alexsport_go` and store channel accounts, as first-class performance sources. | Read owned-account and post signals only; no auto posting or account changes. |
| Ad Comments all | Mine voice-of-customer, objections, product complaints, offer confusion, and creative feedback. | Read comments only; no replies, hiding, deletion, or engagement automation. |
| Mentions all | Detect brand/product mentions and creator or customer feedback loops. | Read and classify only. |
| Ad Diagnosis all | Pull platform diagnosis into budget, creative, PDP, and campaign action queues. | Read diagnosis only. |
| Brand Safety all | Surface risk, compliance, and suitability issues for content and ads. | Read/review only. |
| Business Recommendation partial | Capture platform recommendations as signals, then let humans approve actions. | Read recommendations only. |
| Automated Rules partial | Inspect rules that may affect delivery and budget behavior. | Read only; never create/update rules. |
| TikTok Business Plugin all | Support plugin/integration visibility if needed by shop attribution. | Treat as high-risk; read only unless the exact sub-scope is verified. |
| Payment Portfolio read | Add finance context for portfolio/payment visibility. | Read only; no payment writes. |

## Recommended Scope Hygiene

Keep:

- `Reporting`
- `Measurement`
- `Ad Diagnosis`
- `Custom Conversion Management` read
- `Payment Portfolio` read
- `TikTok Creator Marketplace` read/report scopes
- `TikTok Creator` read/report scopes
- `TikTok Accounts` read/report scopes

Keep but fence tightly:

- `Audience Management`: useful for audience strategy, but must not upload, create, or modify audiences without a separate approval.
- `Creative Management`: useful for creative reports and GMV Max creative pre-review, but broad write-capable sub-scopes must remain unused.
- `Ad Comments` and `Mentions`: useful for VOC and creative/product feedback, but no automated response, moderation, or engagement actions.
- `Brand Safety` and `Business Recommendation`: useful as platform signals, but recommendations should become review queues, not automatic edits.
- `Automated Rules`: only if the selected sub-scope is read/inspect. Remove if it grants create/update control.
- `Offline Events Management`, `CRM Event Management`, and `CTX Events Management`: keep only for reading event-source health and attribution coverage. Remove if the selected sub-scope is upload/write.

Strongly remove or leave unselected unless a separate project is approved:

- `Ads Management`
- `Ad Account Management`
- `App Management`
- `Pixel Management`
- `DPA Catalog Management`
- `Reach & Frequency`
- `Lead Management`
- `Onsite Commerce Store`
- `Minis Management`
- `Partner Insights`
- Any budget, bid, campaign, catalog, account, store, event-upload, message, post, comment-reply, or payment write scope

Notes:

- `Pixel Management` should remain removed/unselected. Measurement and event-source health checks are separate read-only analysis uses and do not require pixel write control.
- `TikTok Business Plugin` remains ambiguous. If its exact read-only sub-scopes cannot be verified, mark it unused or remove it from the app.

## Sensitive Data Boundaries

- Event-source permissions must not be used to upload events, upload hashed email or phone identifiers, run server-side backfills, or create audience/event matching flows unless a separate privacy-reviewed project is approved.
- Comment and mention data should be treated as sensitive customer feedback. Store only fields needed for analysis, avoid unnecessary handles/profile details in shared exports, and prefer aggregate topic/action queues for cross-module use.
- TikTok Creator Marketplace and TikTok Creator data must not trigger automated invites, private messages, contracts, relationship changes, or creator actions. Do not download or reuse creator materials unless usage rights are explicit.
- Payment Portfolio read data is finance context only. Do not store or share payment method, billing instrument, or other unnecessary payment details.

## Cross-Module Data Products

### Ads

Owner label: Ads use case. No current folder is implied.

- `ad_daily`
- `campaign_daily`
- `product_ad_performance`
- `creative_ad_performance`
- `budget_change_impact`
- `ad_diagnosis`
- `audience_segment_ad_performance`

Uses:

- GMV Max problem diagnosis.
- Product, creative, creator, and budget attribution.
- Campaign merchandising and budget action queues.

### Short Video

Owner label: Short-video use case. No current folder is implied.

- `owned_account_post_performance`
- `creative_hook_matrix`
- `audience_objection_bank`
- `comment_mention_topics`
- `gmv_max_authorized_post_feedback`

Uses:

- Feed `audience.md`, `script_patterns.md`, candidate pools, hooks, captions, and retros.
- Separate owned-account learning from affiliate creator learning.
- Turn comments and mentions into objections, FAQs, PDP copy ideas, and video angles.

### Creator CRM

Owner label: Creator CRM use case. No current folder is implied.

- `creator_profile_snapshot`
- `creator_video_performance`
- `creator_product_fit`
- `creator_keep_test_stop`
- `authorization_type`
- `creator_comment_risk`
- `creator_renewal_queue`

Uses:

- Decide keep/test/stop buckets.
- Prioritize samples, renewals, commission tests, usage-rights decisions, and creator-product fit.
- Avoid mass outreach or automated TikTok DM workflows.

### Shop Ops

Owner label: Shop ops use case. No current folder is implied.

- `conversion_event_health`
- `custom_conversion_map`
- `payment_read_context`
- `refund_return_join`
- `listing_pdp_exception_queue`

Uses:

- Connect ad/conversion symptoms to listing, PDP, stock, refund, customer-service, pricing, and finance action owners.
- Separate product-demand problems from operational leakage.
- `refund_return_join`, listing/order/refund fields, and PDP exception data require TikTok Shop Open API exports, Seller Center exports, or manual operational exports. They are not guaranteed by TikTok Business API permissions alone.

### Product Research

Owner label: Product research use case. No current folder is implied.

- `product_market_fit_from_ads`
- `winning_hooks_by_product`
- `audience_fit_by_product`
- `creative_saturation`
- `test_or_scale_recommendation`

Uses:

- Validate whether a product should be scaled, re-positioned, bundled, re-shot, repriced, or stopped.
- Feed future product tests with real audience, creative, and conversion evidence.

## Build Plan

### P0: Permission And Token Governance

- Finalize app scopes in the UI only after human confirmation.
- Save token and advertiser IDs outside tracked files.
- Build a local permission audit table from the app UI/API with `read`, `write`, and `unknown` labels.
- Build `permission_scope_audit` with `permission_group`, exact scope, read/write/unknown mode, owner module, allowed endpoints, sensitive level, and `write_blocked`.
- Build `api_endpoint_allowlist` with method, path, permission group, scope mode, owner module, and mutation status. `POST` is allowed only for documented report/search/read endpoints; mutation paths remain disabled.
- Fail closed: if a scope is unknown or write-only, pipelines must not call it.

### P1: Extend The Official API Scaffold

- If an official API project is created, build its pipeline inside that active project folder instead of assuming the old `ads` folder exists.
- Tag each endpoint/source with `permission_group`, `scope_mode`, `data_owner_module`, and `write_blocked`.
- Add source origin labels so downstream modules know whether a table came from TikTok Business API, TikTok Shop Open API, Seller Center export, or manual CSV.
- Keep raw API responses local and treat them as sensitive.

### P2: Create Shared Canonical Outputs

- Keep raw pulls under the active project's `data\raw` folder first.
- Create canonical CSVs that other modules can consume without needing direct token access.
- Move only truly reusable cross-module exports into `D:\TK\_shared\data` after the schema is stable.

### P3: Route Actions To Owners

- Ads owns budget, GMV Max, creative delivery, and ROAS action queues.
- Short video owns hooks, scripts, owned-account content, and post retros.
- Creator CRM owns creator keep/test/stop, samples, commissions, renewals, and usage-rights actions.
- Shop ops owns PDP, listing, stock, refund, support, pricing, and finance actions.
- Product research owns product validation, sourcing follow-up, market tests, and scale/stop recommendations.

Shared review queues to add first:

- `ad_diagnosis_action_queue`
- `platform_recommendation_queue`
- `brand_safety_issue_queue`
- `automated_rule_snapshot`
- `business_plugin_integration_status`
