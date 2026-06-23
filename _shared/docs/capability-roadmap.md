# Capability Roadmap

Updated: 2026-06-24

Status: historical planning reference after the 2026-06-24 workspace cleanup. The old broad module folders were removed. Use `D:\TK\README.md`, `D:\TK\AGENTS.md`, and `D:\TK\CAPABILITIES.md` as the current directory model.

This note preserves the initial capability research for the TikTok Shop workspace. The main decision was to avoid installing large systems before real workflows and data exports exist. Start with lightweight skills and a clean module structure, then add systems only when the pain is concrete.

## Installed In This Pass

- `linkfox-keepa-product-search`
- `linkfox-keepa-product-history`
- `linkfox-keepa-product-detail`
- `linkfox-google-trends-rising`
- `inventory-demand-planning`
- `inventory-reorder-calculator`

## Module Direction

## Official API Permission Pivot

The first TikTok Business API app should be planned as a shared operating intelligence layer, not just an ads connector. The retained permission profile now covers reporting, audiences, measurement, creative, creators, owned accounts, comments, mentions, diagnosis, brand safety, recommendations, event-source visibility, and payment read context.

Use `D:\TK\_shared\docs\tiktok-api-permission-map.md` before deciding which module owns an API source or output. Keep the implementation official, read-first, and review-gated. Do not use retained write-capable scopes for automatic ads, budget, creative, post, comment, message, audience, event, catalog, store, or payment changes.

### Product Research

Use the installed LinkFox skills first:

- TikTok Shop: EchoTik and FastMoss product search, new product rank, top selling.
- China sourcing: 1688 DLD product search and billboard.
- Amazon competitor research: Amazon reviews, Amazon image search, SellerSprite, Keepa search/history/detail.
- Market trend checks: Google Trends keyword and rising trends.

Future system candidates:

- [DuckDB](https://github.com/duckdb/duckdb): local analytics database for CSV, JSON, Parquet, and Excel-derived data.
- [dlt](https://github.com/dlt-hub/dlt): repeatable data loading into DuckDB or Postgres.
- [Evidence](https://github.com/evidence-dev/evidence) or [Metabase](https://github.com/metabase/metabase): product research reports and dashboards.

Avoid making unofficial TikTok scraping or 1688 reverse-signature projects core dependencies.

### Ads

For a future ads project, create a focused project folder under `D:\TK` instead of assuming the old `ads` folder exists.

Preferred path:

- Official or exported data first.
- Local analysis in DuckDB.
- Reproducible reports in Evidence or dashboards in Metabase.
- Add [TikTok Business API SDK](https://github.com/tiktok/tiktok-business-api-sdk) only after official API access and advertiser IDs are available.

Do not use unofficial reverse-engineered TikTok APIs for GMV Max or ad account automation.

### Shop Ops

Use:

- `warehouse-optimization`
- `inventory-demand-planning`
- `inventory-reorder-calculator`

Historical shop-ops split, preserved as planning reference only. Do not recreate this structure unless a concrete operations project needs it:

- `catalog-listings`: listing quality, SKU mapping, attributes, category, and listing fixes.
- `inventory`: safety stock, reorder points, stockout/overstock risk, and replenishment.
- `orders-fulfillment`: order flow, shipping, 3PL/warehouse handoff, and fulfillment exceptions.
- `returns-refunds`: return reasons, refunds, cancellations, defect patterns, and loss analysis.
- `reviews-customer-service`: reviews, buyer messages, complaints, FAQs, and support patterns.
- `pricing-promotions`: price changes, coupons, bundles, flash deals, promo calendar, and margin checks.
- `store-health-compliance`: account health, policy warnings, listing compliance, and corrective actions.
- `finance-profit`: settlements, fees, contribution margin, refund-adjusted profit, and SKU-level P&L.
- `sops`: operating procedures and checklists.

Do not add more shop-ops submodules yet. `warehouse-logistics` is a future split candidate only if warehouse/3PL work becomes too large for `inventory` and `orders-fulfillment`.

Future system candidates:

- [InvenTree](https://github.com/inventree/InvenTree): inventory and parts/SKU management.
- [ERPNext](https://github.com/frappe/erpnext): heavier ERP if purchasing, inventory, orders, finance, and warehouse flows need one system.

### Creator CRM

Current skills cover strategy and analysis:

- `tiktok-shop-creator-management`
- `tiktok-influencer-marketing`
- `influencer-outreach`
- `influencer-marketing`
- `affiliate-kol-roi-monitor`

Future system candidates:

- [Twenty](https://github.com/twentyhq/twenty): productized CRM candidate.
- [NocoDB](https://github.com/nocodb/nocodb) or [Teable](https://github.com/teableio/teable): fast MVP tables for creators, samples, commissions, and follow-ups.
- [n8n](https://github.com/n8n-io/n8n) or [Activepieces](https://github.com/activepieces/activepieces): email follow-up, reminders, data sync, and approved internal automation.
- [Dub](https://github.com/dubinc/dub): creator links and UTM attribution.
- [Chatwoot](https://github.com/chatwoot/chatwoot): shared inbox if creator communication volume grows.

Do not build TikTok DM bots, mass outreach spam, account automation, CAPTCHA bypass, or private endpoint scraping.

## First Data Stack To Build

When real exports are available, prefer this minimal stack:

```text
CSV/XLSX/API export
  -> data/raw
  -> cleaning script or notebook
  -> data/cleaned
  -> DuckDB
  -> data/exports
  -> Evidence or Metabase report
```

Only add dbt, Airbyte, Superset, Cube, or ERP/CRM platforms after the simple version proves the workflow.
