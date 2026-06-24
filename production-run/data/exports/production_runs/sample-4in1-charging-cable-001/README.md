# Production Run sample-4in1-charging-cable-001

This folder is a deterministic TikTok UGC Director MVP scaffold generated from one local product_input file.

## Use This Run

1. Read `brief.md` to understand product facts, risks, banned claims, and evidence gaps.
2. Review `creative_angles.md`, `hooks.md`, `ugc_scripts.md`, and `storyboard.md` for structure only.
3. Use `human_review_sheet.csv` to mark product fidelity, claim safety, source strategy, and fallback decisions.
4. Copy prompts from `ai_video_prompts.md` or `ai_video_prompts.json` into Seedance/Jimeng only when the listed reference assets are ready.
5. Use `real_shot_list.md` and `hybrid_edit_plan.md` to decide what must be filmed, what can be AI-tried, and what can use real product overlay.
6. Replace placeholder `reference_assets.file_path` values with real product photos, connector close-ups, packaging photos, demo videos, or diagrams when available; this step does not check whether those placeholder files exist.

## Product Fidelity First

The core risk is not AI use itself. The core risk is product deformation: wrong structure, wrong parts, wrong scale, wrong material, wrong packaging text, wrong lights, or invented product functions.

Every storyboard shot has a `source_strategy`. AI-trial shots must pass human review before use. High deformation risk shots must have a real-shot fallback or be real-shot primary.

## Review Scope

`human_review_sheet.csv` uses `review_scope` to reduce review noise.

- `content_review`: angle, hook, and script rows. Review claim safety, platform risk, authenticity, and first-3-second strength.
- `product_fidelity_review`: shot, ai_prompt, and real_shot_item rows. Review product shape, connector side mapping, cable count, color, material, motion, light effect, reference asset usage, and fallback decisions.

## What This Step Does Not Judge

- It does not evaluate copy quality.
- It does not evaluate viral potential.
- It does not generate video.
- It does not call external APIs or LLMs.
- It does not publish anything.

## Acceptance Focus

- Output structure is stable.
- Every shot has source_strategy.
- product_fidelity_profile influences source_strategy, ai_video_prompts, real_shot_list, and human_review_sheet.
- AI-trial shots have product fidelity review requirements.
- High deformation risk shots have fallback coverage and real-world verification reasons.
- The review sheet can guide humans to reject AI outputs that deform the product.
