# Production Run Scaffold

This project turns one local `product_input` JSON file into one local
`production_run` folder. It is intentionally limited to the first step of the
workflow.

## Scope

Included:

- Data contracts for `product_input` and `production_run`.
- A project-local output directory standard.
- A standard-library Python generator.
- One sample `product_input` fixture and one generated sample run.

Not included:

- UI.
- External APIs.
- Video generation.
- Automatic publishing.
- Account, credential, browser, or platform automation.

## Golden Path

From `D:\TK\production-run`:

```powershell
python scripts\generate_production_run.py `
  --input data\raw\product_inputs\sample-desk-organizer.json `
  --run-id sample-desk-organizer-001 `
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

The current generator creates the folder shape and text/JSON planning files
only. It does not generate media.

## TODO

- Add stricter schema validation if a dependency policy is approved.
- Add real product intake examples from approved non-private exports.
- Add human review status transitions after the review workflow is defined.
- Add later production steps only after explicit approval: script drafting,
  asset mapping, video rendering, publishing package, or platform handoff.
