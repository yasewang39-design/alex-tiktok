# Production Run Scaffold

This project turns one local `product_input` JSON file into one local
`production_run` folder. The current scope is a deterministic TikTok UGC
Director MVP scaffold with Product Fidelity First source planning.

## Scope

Included:

- Data contracts for `product_input` and `production_run`.
- A project-local output directory standard.
- A standard-library Python generator.
- Stable UGC planning outputs for angles, hooks, scripts, storyboard, AI prompt
  candidates, real-shot fallback, hybrid edit planning, and human review.
- Sample `product_input` fixtures and generated sample runs.

Not included:

- UI.
- External APIs.
- LLM calls.
- Video generation.
- Automatic publishing.
- Account, credential, browser, or platform automation.
- Copy quality scoring or viral-potential scoring.

## Golden Path

From `D:\TK\production-run`:

```powershell
python scripts\generate_production_run.py `
  --input data\raw\product_inputs\sample-desk-organizer.json `
  --run-id sample-desk-organizer-002 `
  --force
```

For the Product Fidelity First real-product sample:

```powershell
python scripts\generate_production_run.py `
  --input data\raw\product_inputs\sample-4in1-charging-cable.json `
  --run-id sample-4in1-charging-cable-001 `
  --force
```

Run checks:

```powershell
python -m unittest discover -s tests
```

## Data Contracts

- `schemas/product_input.schema.json` defines the operator-owned source input.
- `schemas/production_run.schema.json` defines the generated run record.

The generator performs minimal required-field validation with Python standard
library code. The schema files are the human-readable contract for future tools
and stricter validators.

`product_input.product_fidelity_profile` is required. It carries product facts
that AI must not deform: critical visual features, connector or part rules,
movable or stateful parts, accurate states, high-risk actions, material, color,
scale, lighting, packaging constraints, forbidden visual errors, AI generation
policy, and reference asset placeholders.

`reference_assets.file_path` may point to placeholder paths in this step. The
generator writes those paths into the run for planning, but does not read those
files and does not fail if they do not exist. Later phases can replace them with
real product photos, connector close-ups, packaging photos, demo videos, or
product diagrams.

## Output Directory Standard

Generated runs live under:

```text
data\exports\production_runs\<run_id>\
```

Each run folder uses this structure:

```text
<run_id>\
  README.md
  production_run.json
  run_manifest.json
  brief.md
  creative_angles.json
  creative_angles.md
  hooks.json
  hooks.md
  ugc_scripts.json
  ugc_scripts.md
  storyboard.json
  storyboard.md
  ai_video_prompts.json
  ai_video_prompts.md
  real_shot_list.json
  real_shot_list.md
  hybrid_edit_plan.json
  hybrid_edit_plan.md
  human_review_sheet.csv
  input\
    product_input.json
  assets\
    source\
      .gitkeep
  work\
    .gitkeep
  review\
    .gitkeep
  exports\
    .gitkeep
```

Directory meanings:

- `input`: immutable copy of the source `product_input` used for this run.
- `assets/source`: manually supplied product photos, clips, screenshots, or
  source references for later phases.
- `work`: intermediate scripts, prompts, notes, or drafts for later phases.
- `review`: human review notes and approval records for later phases.
- `exports`: final shareable artifacts created by later phases.

The current generator creates text, JSON, and CSV planning files only. It does
not generate media.

## Product Fidelity First

AI is allowed to try some product display shots, but product identity must not
change. The main risk is product deformation: wrong structure, wrong parts,
wrong scale, wrong material, wrong packaging text, wrong lights, or invented
functions.

Every storyboard shot has a `source_strategy`:

- `recommended_source`
- `fallback_source`
- `ai_trial_allowed`
- `product_fidelity_required`
- `deformation_risk`
- `product_fact_risk`
- `trust_risk`
- `source_decision_reason`
- `review_status`

`ai_background_with_real_product` is a first-class recommended source. Use it
when AI can generate the background, person, or mood, but the visible product
must come from real product photos, reference images, or real product overlay.

## Step 3.5 Strategy Corrections

Step 3.5 only corrects Product Fidelity First routing details discovered during
manual inspection. It does not expand scope, create a skill, call an LLM, call an
external API, generate video, build UI, or publish anything.

The corrected strategy keeps high-risk product actions as real-shot first:
split/merge connector heads, real plug-in actions, breathing or gradient light
effects, complex hand manipulation, and shots where all connector types are
visible. It allows `ai_trial` only for reasonable non-action shots such as
static product display, simple in-use context, packaging, color, texture, or
non-action trust-building shots. AI trial is not approval; it still requires
human product-fidelity review and fallback if the result changes the product.

## Human Review

Start review from:

- `brief.md`: product facts, risky claims, banned claims, and evidence gaps.
- `storyboard.md`: source strategy for every shot.
- `ai_video_prompts.md`: prompts that can be copied into Seedance/Jimeng when
  required reference assets are ready.
- `real_shot_list.md`: shots that are primary real shots, fallback real shots,
  or high-risk verification shots.
- `hybrid_edit_plan.md`: what can be AI-tried, what must be shot real, and what
  can use real product overlay.
- `human_review_sheet.csv`: Excel-friendly review sheet for product fidelity and
  fallback decisions.

`human_review_sheet.csv` uses `review_scope` to reduce review noise:

- `content_review`: angle, hook, and script rows. Review claims, platform risk,
  UGC authenticity, first-three-second strength, and copy-level edit notes.
- `product_fidelity_review`: shot, ai_prompt, and real_shot_item rows. Review
  product shape, connector count, connector type, charger/device side mapping,
  cable count, split/merge state, light location, light color, light pattern,
  reference asset usage, packaging text safety, and fallback decisions.

For every AI-trial output, manually check:

- product shape
- connector or part count and position
- color
- material and surface texture
- size/proportion
- packaging text
- hands/fingers
- product motion
- invented or implied features
- whether fallback to real shot is needed

This third step does not evaluate copy quality and does not evaluate whether a
script will go viral. It does not generate video. It validates:

- output structure stability
- every shot has `source_strategy`
- `product_fidelity_profile` influences `source_strategy`
- `product_fidelity_profile.forbidden_visual_errors` are injected into JSON and
  Markdown AI prompts
- high deformation risk shots have real-shot or fallback coverage
- `real_shot_list` explains why high-risk shots need real-world verification
- `human_review_sheet.csv` can guide humans to reject AI results that deform the
  product

## TODO

- Add stricter schema validation if a dependency policy is approved.
- Replace placeholder reference assets with real product photos, connector
  close-ups, packaging photos, demo videos, or product diagrams when available.
- Add a controlled review-status updater after the manual workflow is defined.
- Add later production steps only after explicit approval: script drafting,
  asset mapping, video rendering, publishing package, or platform handoff.
