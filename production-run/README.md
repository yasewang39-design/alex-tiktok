# Production Run Scaffold

This project turns one local `product_input` JSON file into one local
`production_run` folder. The current scope is a deterministic TikTok UGC
Director MVP scaffold with Product Fidelity First source planning and a
Chinese-first team handoff package.

## Scope

Included:

- Data contracts for `product_input` and `production_run`.
- A project-local output directory standard.
- A standard-library Python generator.
- A stable Chinese team execution package for what to shoot, what AI may
  generate, and what human reviewers must block.
- Machine-readable artifacts for angles, hooks, scripts, storyboard, AI prompt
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
  team_handoff\
    00_team_production_brief.md
    01_15s_pilot_script.md
    02_shooting_list.csv
    03_ai_prompt_queue.md
    04_asset_classification.csv
    05_review_checklist.csv
    06_claim_guardrails.md
  machine_artifacts\
    production_run.json
    run_manifest.json
    creative_angles.json
    hooks.json
    ugc_scripts.json
    storyboard.json
    ai_video_prompts.json
    real_shot_list.json
    hybrid_edit_plan.json
    human_review_sheet.csv
  input\
    product_input.json
```

Directory meanings:

- `team_handoff`: Chinese-first files for the production team. This is the
  default place teammates should open first.
- `machine_artifacts`: complete program-readable JSON and CSV artifacts for
  traceability, tests, and future tools. Teammates usually should not start here.
- `input`: immutable copy of the source `product_input` used for this run.

The current generator creates text, JSON, and CSV planning files only. It does
not generate media.

Default configuration:

- `language`: `zh-CN`
- `output_profile`: `team_minimal`
- `keep_debug_artifacts`: `false`

Use `--keep-debug-artifacts` only when you need full Markdown debug mirrors under
`machine_artifacts\debug_markdown`.

When `--force` is used on an existing run, the generator rebuilds the team
minimal structure non-destructively. Existing root-level files and folders are
archived under `machine_artifacts\_legacy_before_team_minimal*` before the new
`README.md`, `team_handoff`, `machine_artifacts`, and `input` structure is
written. This keeps old assets, review files, and generated artifacts available
without cluttering the run root.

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

Start review from `team_handoff`:

- `00_team_production_brief.md`: product facts, team roles, risky claims, and
  the current pilot scope.
- `01_15s_pilot_script.md`: the first executable 15-second pilot.
- `02_shooting_list.csv`: real product proof shots for the shooting team.
- `03_ai_prompt_queue.md`: Chinese instructions plus English prompt text for
  Seedance/Jimeng-style tools.
- `04_asset_classification.csv`: reference asset roles and usage notes.
- `05_review_checklist.csv`: what reviewers must block before editing.
- `06_claim_guardrails.md`: safe wording and banned claims.

Full traceability remains in `machine_artifacts\human_review_sheet.csv` and
`machine_artifacts\production_run.json`.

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
