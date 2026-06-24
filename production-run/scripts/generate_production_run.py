#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "data" / "exports" / "production_runs"

REVIEW_STATUSES = ("draft", "usable", "needs_edit", "reject")
RECOMMENDED_SOURCES = (
    "real_shot",
    "ai_trial",
    "ai_background_with_real_product",
    "ai_generated_ok",
    "stock_or_broll_ok",
)
FALLBACK_SOURCES = (
    "real_shot",
    "product_photo_overlay",
    "simplify_action",
    "skip_shot",
    "stock_or_broll",
    "none",
)
PRODUCT_FIDELITY_LEVELS = ("none", "low", "medium", "high", "exact")
RISK_LEVELS = ("low", "medium", "high")
FALLBACK_DECISIONS = (
    "keep_ai",
    "regenerate_ai",
    "use_real_shot",
    "use_product_photo_overlay",
    "simplify_or_cut",
)
PREFERRED_REFERENCE_VIEWS = (
    "front",
    "back",
    "close_up",
    "connector",
    "packaging",
    "in_hand",
    "in_use",
)

RUN_SUBDIRS = [
    Path("input"),
    Path("assets") / "source",
    Path("work"),
    Path("review"),
    Path("exports"),
]
RUN_FILES = [
    "README.md",
    "production_run.json",
    "run_manifest.json",
    "brief.md",
    "creative_angles.json",
    "creative_angles.md",
    "hooks.json",
    "hooks.md",
    "ugc_scripts.json",
    "ugc_scripts.md",
    "storyboard.json",
    "storyboard.md",
    "ai_video_prompts.json",
    "ai_video_prompts.md",
    "real_shot_list.json",
    "real_shot_list.md",
    "hybrid_edit_plan.json",
    "hybrid_edit_plan.md",
    "human_review_sheet.csv",
    "input/product_input.json",
]

AI_PROMPT_SOURCES = {
    "ai_trial",
    "ai_generated_ok",
    "ai_background_with_real_product",
}

AI_TRIAL_REVIEW_CHECKLIST = [
    "Product shape matches the reference product.",
    "Connector count and connector positions match the reference product.",
    "Product color matches the reference product.",
    "Material and surface texture match the reference product.",
    "Size and object proportions look reasonable.",
    "Packaging text is not invented, garbled, or misleading.",
    "Hands and fingers look normal when hands are present.",
    "Product motion is physically plausible.",
    "The shot does not imply a feature that does not exist.",
    "Fallback to real_shot is marked if product fidelity fails.",
]

CSV_FIELDS = [
    "item_type",
    "item_id",
    "parent_id",
    "review_status",
    "product_accuracy",
    "claim_risk",
    "platform_risk",
    "ai_look_risk",
    "us_ugc_authenticity",
    "first_3s_strength",
    "product_visibility",
    "needs_edit_reason",
    "reviewer_notes",
    "recommended_source",
    "fallback_source",
    "ai_trial_allowed",
    "product_fidelity_required",
    "deformation_risk",
    "product_fact_risk",
    "trust_risk",
    "product_shape_ok",
    "product_parts_ok",
    "product_color_ok",
    "product_material_ok",
    "product_motion_ok",
    "claim_safe",
    "ai_trial_passed",
    "fallback_needed",
    "reference_assets_ready",
    "fallback_decision",
]


class InputError(ValueError):
    pass


def load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise InputError(f"Input file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"Input file is not valid JSON: {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise InputError("Input JSON root must be an object.")
    return data


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in CSV_FIELDS})


def get_path(data: dict[str, Any], dotted_path: str) -> Any:
    current: Any = data
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def validate_product_input(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required_fields = [
        "schema_version",
        "product.id",
        "product.name",
        "product.category",
        "product.positioning",
        "market.channel",
        "market.region",
        "market.currency",
        "market.target_customer",
        "economics.landed_cost",
        "economics.target_price",
        "economics.fulfillment_cost",
        "economics.referral_fee_rate",
        "content.audience",
        "content.content_angles",
        "production.format",
        "production.resolution",
        "production.duration_seconds",
        "production.language",
        "review.manual_review_required",
    ]

    for field in required_fields:
        value = get_path(data, field)
        if value is None or value == "":
            errors.append(f"Missing required field: {field}")

    if data.get("schema_version") != "product_input.v1":
        errors.append("schema_version must be product_input.v1")

    angles = get_path(data, "content.content_angles")
    if not isinstance(angles, list) or not angles:
        errors.append("content.content_angles must contain at least one angle.")
    else:
        for index, angle in enumerate(angles, start=1):
            if not isinstance(angle, dict):
                errors.append(f"content.content_angles[{index}] must be an object.")
                continue
            for field in ("id", "hook", "promise"):
                if not angle.get(field):
                    errors.append(f"content.content_angles[{index}].{field} is required.")

    for field in (
        "economics.landed_cost",
        "economics.target_price",
        "economics.fulfillment_cost",
        "economics.referral_fee_rate",
        "production.duration_seconds",
    ):
        value = get_path(data, field)
        if value is not None and not isinstance(value, (int, float)):
            errors.append(f"{field} must be numeric.")

    return errors


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower())
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug or "product"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def relative_to_project(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(PROJECT_ROOT)).replace("\\", "/")
    except ValueError:
        return str(path.resolve())


def safe_reset_dir(path: Path, parent: Path, force: bool) -> None:
    if not path.exists():
        return
    if not force:
        raise InputError(f"Run directory already exists: {path}. Re-run with --force to replace it.")

    resolved_path = path.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved_path.relative_to(resolved_parent)
    except ValueError as exc:
        raise InputError(f"Refusing to delete a path outside the output root: {path}") from exc

    shutil.rmtree(path)


def money(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return round(float(value), 2)
    return None


def estimate_economics(economics: dict[str, Any], currency: str) -> dict[str, Any]:
    landed_cost = money(economics.get("landed_cost"))
    target_price = money(economics.get("target_price"))
    fulfillment_cost = money(economics.get("fulfillment_cost"))
    referral_fee_rate = economics.get("referral_fee_rate")
    sample_cost = money(economics.get("sample_cost"))
    estimate: dict[str, Any] = {
        "currency": currency,
        "landed_cost": landed_cost,
        "target_price": target_price,
        "fulfillment_cost": fulfillment_cost,
        "referral_fee_rate": referral_fee_rate,
        "sample_cost": sample_cost,
        "unit_margin_estimate": None,
        "margin_estimate_note": "Directional only. Verify fees, shipping, coupons, returns, and platform rules before use.",
    }
    if (
        target_price is not None
        and landed_cost is not None
        and fulfillment_cost is not None
        and isinstance(referral_fee_rate, (int, float))
    ):
        referral_fee = round(target_price * float(referral_fee_rate), 2)
        estimate["referral_fee_estimate"] = referral_fee
        estimate["unit_margin_estimate"] = round(target_price - landed_cost - fulfillment_cost - referral_fee, 2)
    return estimate


def output_directory_contract(run_id: str) -> dict[str, Any]:
    root = f"data/exports/production_runs/{run_id}"
    return {
        "root": root,
        "directories": [
            {"path": f"{root}/input", "purpose": "Immutable copy of the product_input for this run."},
            {"path": f"{root}/assets/source", "purpose": "Manual source product photos, clips, screenshots, or references."},
            {"path": f"{root}/work", "purpose": "Intermediate drafts, prompts, and notes for later phases."},
            {"path": f"{root}/review", "purpose": "Human review notes and approval records."},
            {"path": f"{root}/exports", "purpose": "Final shareable artifacts created by later phases."},
        ],
        "files": [{"path": f"{root}/{file_path}", "status": "generated"} for file_path in RUN_FILES],
    }


def build_brief(product_input: dict[str, Any]) -> dict[str, Any]:
    content = product_input["content"]
    product = product_input["product"]
    production = product_input["production"]
    return {
        "product_summary": {
            "name": product["name"],
            "category": product["category"],
            "positioning": product["positioning"],
        },
        "target_audience": content["audience"],
        "use_cases": [
            "Small desk work setup",
            "Remote work cable and accessory organization",
            "Dorm or apartment desk reset",
        ],
        "core_selling_points": content.get("proof_points", []),
        "risky_claims": content.get("claim_guardrails", []),
        "banned_claims": [
            "Do not invent a brand, certification, award, or warranty.",
            "Do not make medical, financial, safety, or performance claims that are not supported.",
            "Do not claim measured capacity, dimensions, or material unless verified.",
        ],
        "evidence_gaps": [
            "Verified dimensions",
            "Verified material",
            "Verified load capacity",
            "Real product photos from front, close-up, in-hand, and in-use views",
            "Packaging reference if packaging will appear",
        ],
        "format": {
            "aspect_ratio": production["format"],
            "resolution": production["resolution"],
            "language": production["language"],
        },
    }


def build_creative_angles(product_input: dict[str, Any]) -> list[dict[str, Any]]:
    pain_points = product_input["content"].get("primary_pain_points", [])
    source_angles = product_input["content"].get("content_angles", [])
    default_angles = [
        {
            "id": "desk-clutter-reset",
            "hook": "This is the fastest way to clear the tiny stuff off your desk.",
            "promise": "Turn a cramped desk into a cleaner work zone.",
        },
        {
            "id": "edge-space-hack",
            "hook": "Use the desk edge you already have.",
            "promise": "Add a small landing zone without buying another organizer.",
        },
        {
            "id": "end-of-day-reset",
            "hook": "Give your cables and remotes a place to land.",
            "promise": "Make the desk easier to reset after work or study.",
        },
    ]
    merged = [*source_angles, *default_angles]
    angles: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, source in enumerate(merged, start=1):
        angle_id = slugify(str(source.get("id") or f"angle-{index}"))
        if angle_id in seen:
            continue
        seen.add(angle_id)
        pain = pain_points[(len(angles)) % len(pain_points)] if pain_points else "A small desk gets cluttered quickly."
        angles.append(
            {
                "angle_id": angle_id,
                "angle_name": source.get("id", angle_id).replace("-", " ").title(),
                "target_pain": pain,
                "promise": source.get("promise", ""),
                "seed_hook": source.get("hook", ""),
                "risk_notes": "Keep claims limited to visible organization use; verify exact specs before stating them.",
                "review_status": "draft",
            }
        )
        if len(angles) == 3:
            break
    return angles


def build_hooks(angles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    templates = [
        ("question", "Is your desk actually too small, or is the loose stuff just winning?"),
        ("problem", "If cables and tiny items keep taking over your desk, try this edge-space fix."),
        ("pov", "POV: you made a landing zone without adding another drawer."),
        ("demo", "Here is the desk reset I would do before my next work call."),
        ("contrast", "Before you buy a bigger desk, use the edge space you already have."),
    ]
    hooks: list[dict[str, Any]] = []
    for angle in angles:
        for index, (hook_type, text) in enumerate(templates, start=1):
            hooks.append(
                {
                    "hook_id": f"{angle['angle_id']}-h{index:02d}",
                    "angle_id": angle["angle_id"],
                    "hook_text": text,
                    "hook_type": hook_type,
                    "risk_level": "low" if hook_type in {"question", "pov", "contrast"} else "medium",
                    "review_status": "draft",
                }
            )
    return hooks


def build_ugc_scripts(angles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    scripts: list[dict[str, Any]] = []
    for angle in angles:
        for duration in (15, 30):
            suffix = "15s" if duration == 15 else "30s"
            scripts.append(
                {
                    "script_id": f"{angle['angle_id']}-{suffix}",
                    "angle_id": angle["angle_id"],
                    "duration_seconds": duration,
                    "opening": "Start with a cramped desk moment and one clear visual problem.",
                    "problem": angle["target_pain"],
                    "demo": "Show the tray placed at the desk edge, then show small items moved into it.",
                    "proof_or_reason": "Use only visible proof: cleaner surface, raised lip, and fold-flat storage if verified by real product reference.",
                    "cta": "Invite the viewer to check the product only after the visual use case is clear.",
                    "review_status": "draft",
                }
            )
    return scripts


def source_strategy(
    recommended_source: str,
    fallback_source: str,
    ai_trial_allowed: bool,
    product_fidelity_required: str,
    deformation_risk: str,
    product_fact_risk: str,
    trust_risk: str,
    source_decision_reason: str,
) -> dict[str, Any]:
    return {
        "recommended_source": recommended_source,
        "fallback_source": fallback_source,
        "ai_trial_allowed": ai_trial_allowed,
        "product_fidelity_required": product_fidelity_required,
        "deformation_risk": deformation_risk,
        "product_fact_risk": product_fact_risk,
        "trust_risk": trust_risk,
        "source_decision_reason": source_decision_reason,
        "review_status": "draft",
    }


def shot_templates(duration: int) -> list[dict[str, Any]]:
    if duration == 15:
        return [
            {
                "beat": "opening",
                "duration_seconds": 3,
                "shot_category": "attention_emotion",
                "visual": "Messy small desk with cables, remotes, and tiny items competing for space.",
                "voiceover": "Your desk may not be too small.",
                "on_screen_text": "Tiny desk problem?",
                "product_visibility": "none",
                "props": ["desk", "cables", "remote", "small accessories"],
                "ai_generation_notes": "Can be generated as a generic pain visualization without product details.",
                "risk_notes": "Do not imply this is a real customer before/after.",
                "source_strategy": source_strategy(
                    "ai_generated_ok",
                    "stock_or_broll",
                    True,
                    "none",
                    "low",
                    "low",
                    "low",
                    "No product facts are shown; this shot only visualizes clutter.",
                ),
            },
            {
                "beat": "problem",
                "duration_seconds": 3,
                "shot_category": "lifestyle_background",
                "visual": "Clean lifestyle desk background with the real product reference kept as the visible desk-edge subject.",
                "voiceover": "The loose stuff just needs a place to land.",
                "on_screen_text": "Give loose items a home",
                "product_visibility": "medium",
                "props": ["desk", "laptop", "small accessories"],
                "ai_generation_notes": "Generate background and desk mood, but keep the real product image or reference as the product constraint.",
                "risk_notes": "Product shape and attachment position must not change.",
                "source_strategy": source_strategy(
                    "ai_background_with_real_product",
                    "product_photo_overlay",
                    True,
                    "high",
                    "medium",
                    "medium",
                    "medium",
                    "AI may help with lifestyle context, but the product must come from reference assets.",
                ),
            },
            {
                "beat": "demo",
                "duration_seconds": 4,
                "shot_category": "product_truth",
                "visual": "Clip the tray to the desk edge and place small desk items inside.",
                "voiceover": "Clip it on and move the small stuff off the surface.",
                "on_screen_text": "Clip on. Clear space.",
                "product_visibility": "high",
                "props": ["real product", "desk edge", "cables", "remote"],
                "ai_generation_notes": "Use real footage for the attaching action and hand interaction.",
                "risk_notes": "High deformation risk: attachment, hand motion, and product structure must be accurate.",
                "source_strategy": source_strategy(
                    "real_shot",
                    "real_shot",
                    False,
                    "exact",
                    "high",
                    "high",
                    "high",
                    "Attachment and hand operation can change product understanding if AI deforms it.",
                ),
            },
            {
                "beat": "proof_or_reason",
                "duration_seconds": 3,
                "shot_category": "product_truth",
                "visual": "Static close-up of the raised lip and surface texture with no moving parts.",
                "voiceover": "The raised edge helps keep small items from sliding off.",
                "on_screen_text": "Raised edge",
                "product_visibility": "high",
                "props": ["product close-up", "small accessories"],
                "ai_generation_notes": "AI trial is allowed only with strong product reference views.",
                "risk_notes": "Do not invent texture, dimensions, logos, or materials.",
                "source_strategy": source_strategy(
                    "ai_trial",
                    "real_shot",
                    True,
                    "exact",
                    "medium",
                    "high",
                    "medium",
                    "Static close-ups can be AI-tried, but product fidelity must be exact.",
                ),
            },
            {
                "beat": "cta",
                "duration_seconds": 2,
                "shot_category": "trust_building",
                "visual": "Final clean desk with real product visible as the organizing tray.",
                "voiceover": "Use the edge space you already have.",
                "on_screen_text": "Use the desk edge",
                "product_visibility": "medium",
                "props": ["desk", "real product reference", "organized small items"],
                "ai_generation_notes": "AI can generate the environment; product should be constrained or overlaid from reference.",
                "risk_notes": "Do not imply verified customer results.",
                "source_strategy": source_strategy(
                    "ai_background_with_real_product",
                    "product_photo_overlay",
                    True,
                    "high",
                    "medium",
                    "medium",
                    "medium",
                    "The product supports trust, so keep the product image stable while AI handles background.",
                ),
            },
        ]

    return [
        {
            "beat": "opening",
            "duration_seconds": 3,
            "shot_category": "attention_emotion",
            "visual": "Fast sequence of cluttered desk moments before the product appears.",
            "voiceover": "This is what a tiny desk looks like after one busy morning.",
            "on_screen_text": "Small desk chaos",
            "product_visibility": "none",
            "props": ["desk", "cables", "notebook", "small accessories"],
            "ai_generation_notes": "Generic clutter and emotion shot; no product detail.",
            "risk_notes": "Do not present as a real customer's exact result.",
            "source_strategy": source_strategy(
                "ai_generated_ok",
                "stock_or_broll",
                True,
                "none",
                "low",
                "low",
                "low",
                "This shot carries attention, not product facts.",
            ),
        },
        {
            "beat": "problem",
            "duration_seconds": 6,
            "shot_category": "attention_emotion",
            "visual": "User reaches for a cable or remote and bumps other small items on the crowded desk.",
            "voiceover": "The problem is not the laptop. It is all the tiny stuff with nowhere to go.",
            "on_screen_text": "The tiny stuff adds up",
            "product_visibility": "none",
            "props": ["hand", "cable", "remote", "small accessories"],
            "ai_generation_notes": "AI or b-roll is acceptable because product facts are not shown.",
            "risk_notes": "Do not imply the person is a verified buyer.",
            "source_strategy": source_strategy(
                "ai_generated_ok",
                "stock_or_broll",
                True,
                "none",
                "low",
                "low",
                "low",
                "No product is visible; product fidelity is not at risk.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 8,
            "shot_category": "product_truth",
            "visual": "Real hands attach the tray to the desk edge and add small items.",
            "voiceover": "This creates a small landing zone right on the edge of the desk.",
            "on_screen_text": "Desk-edge landing zone",
            "product_visibility": "high",
            "props": ["real product", "desk edge", "hands", "small accessories"],
            "ai_generation_notes": "Use real shot. AI can distort attachment, product scale, or hand interaction.",
            "risk_notes": "High deformation and product fact risk.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Attachment and hand operation are product truth moments and must be real.",
            ),
        },
        {
            "beat": "proof_or_reason",
            "duration_seconds": 8,
            "shot_category": "product_truth",
            "visual": "Static front close-up, then close-up of raised lip and folded-flat profile if verified.",
            "voiceover": "Keep the visible proof simple: edge placement, raised lip, and compact storage.",
            "on_screen_text": "Visible proof only",
            "product_visibility": "high",
            "props": ["product close-up", "desk", "small accessories"],
            "ai_generation_notes": "AI trial is allowed for static close-ups only with required product references.",
            "risk_notes": "Do not invent dimensions, material, logos, or folding behavior.",
            "source_strategy": source_strategy(
                "ai_trial",
                "real_shot",
                True,
                "exact",
                "medium",
                "high",
                "medium",
                "Static close-up can be tested with AI, but it must pass product fidelity review.",
            ),
        },
        {
            "beat": "cta",
            "duration_seconds": 5,
            "shot_category": "trust_building",
            "visual": "Final clean desk lifestyle scene with the real product kept consistent as the visible tray.",
            "voiceover": "If your desk has no drawer space, use the edge you already have.",
            "on_screen_text": "Use the edge space",
            "product_visibility": "medium",
            "props": ["real product reference", "desk", "small accessories"],
            "ai_generation_notes": "AI background with real product reference or overlay is preferred.",
            "risk_notes": "Do not show fake logos, fake ratings, or impossible scale.",
            "source_strategy": source_strategy(
                "ai_background_with_real_product",
                "product_photo_overlay",
                True,
                "high",
                "medium",
                "medium",
                "medium",
                "Lifestyle background can be AI-generated, but product identity must be constrained.",
            ),
        },
    ]


def build_storyboard(scripts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    shots: list[dict[str, Any]] = []
    for script in scripts:
        for index, template in enumerate(shot_templates(script["duration_seconds"]), start=1):
            shots.append(
                {
                    "shot_id": f"{script['script_id']}-s{index:02d}",
                    "script_id": script["script_id"],
                    "angle_id": script["angle_id"],
                    "shot_number": index,
                    "beat": template["beat"],
                    "shot_category": template["shot_category"],
                    "duration_seconds": template["duration_seconds"],
                    "visual": template["visual"],
                    "voiceover": template["voiceover"],
                    "on_screen_text": template["on_screen_text"],
                    "product_visibility": template["product_visibility"],
                    "props": template["props"],
                    "ai_generation_notes": template["ai_generation_notes"],
                    "risk_notes": template["risk_notes"],
                    "source_strategy": template["source_strategy"],
                    "review_status": "draft",
                }
            )
    return shots


def reference_assets_for_shot(shot: dict[str, Any]) -> dict[str, Any]:
    source = shot["source_strategy"]["recommended_source"]
    visibility = shot["product_visibility"]
    requires_reference = source in {"ai_trial", "ai_background_with_real_product"} or visibility in {"medium", "high"}
    views: list[str]
    if visibility == "high":
        views = ["front", "close_up", "in_hand", "in_use"]
    elif visibility == "medium":
        views = ["front", "in_use"]
    else:
        views = []
    if "packaging" in shot["visual"].lower():
        views.append("packaging")
    if "attach" in shot["visual"].lower() or "clip" in shot["visual"].lower():
        views.append("connector")
    return {
        "required_product_reference": bool(requires_reference),
        "preferred_reference_views": sorted(set(views), key=views.index) if views else [],
        "reference_notes": "Use real product reference assets to preserve product shape, parts, color, material, and scale."
        if requires_reference
        else "No product reference is required because the shot does not carry product facts.",
        "product_overlay_allowed": source == "ai_background_with_real_product" or shot["source_strategy"]["fallback_source"] == "product_photo_overlay",
    }


def build_ai_video_prompts(storyboard: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prompts: list[dict[str, Any]] = []
    for shot in storyboard:
        source = shot["source_strategy"]["recommended_source"]
        if source not in AI_PROMPT_SOURCES:
            continue
        fidelity = shot["source_strategy"]["product_fidelity_required"]
        product_constraints = [
            "Product Fidelity First: preserve the exact reference product.",
            "Do not change the product shape, edge profile, proportions, connectors, parts, color, or material.",
            "Do not invent logos, packaging text, ratings, certifications, claims, or brand names.",
            "Do not show medical, financial, safety, or performance claims.",
            "Do not imitate copyrighted styles or celebrity faces.",
        ]
        prompts.append(
            {
                "prompt_id": f"{shot['shot_id']}-prompt",
                "shot_id": shot["shot_id"],
                "script_id": shot["script_id"],
                "angle_id": shot["angle_id"],
                "recommended_source": source,
                "subject": "Foldable desk organizer tray and a small desk workspace" if shot["product_visibility"] != "none" else "Small desk clutter moment",
                "scene": shot["visual"],
                "camera": "Vertical 9:16 mobile UGC framing, natural handheld feel, product kept readable when visible.",
                "action": shot["voiceover"],
                "lighting": "Soft natural room light, no dramatic product-altering reflections.",
                "product_constraints": product_constraints,
                "negative_prompt": "no fake brand, no fake logo, no garbled packaging text, no changed connectors, no changed parts, no warped product, no extra features, no medical claim, no financial claim, no celebrity face, no copyrighted style imitation",
                "duration": shot["duration_seconds"],
                "product_fidelity_warning": f"Requires {fidelity} product fidelity; reject the result if the product changes shape, parts, color, material, connector placement, or implied function.",
                "must_match_reference_product": shot["product_visibility"] != "none",
                "do_not_change_shape": True,
                "do_not_change_connectors_or_parts": True,
                "do_not_invent_brand_or_claims": True,
                "human_review_required": True,
                "reference_assets": reference_assets_for_shot(shot),
                "ai_trial_review_checklist": AI_TRIAL_REVIEW_CHECKLIST,
                "review_status": "draft",
            }
        )
    return prompts


def build_real_shot_list(storyboard: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for shot in storyboard:
        strategy = shot["source_strategy"]
        roles: list[tuple[str, str]] = []
        if strategy["recommended_source"] == "real_shot":
            roles.append(("primary_real_shot", "Recommended source is real_shot."))
        if strategy["fallback_source"] == "real_shot":
            roles.append(("fallback_real_shot", "Fallback source is real_shot if AI or simplification fails."))
        if strategy["deformation_risk"] == "high":
            roles.append(("high_risk_verification_shot", "High deformation risk requires real-world verification."))
        for role, reason in roles:
            items.append(
                {
                    "real_shot_item_id": f"{shot['shot_id']}-{role}",
                    "shot_id": shot["shot_id"],
                    "script_id": shot["script_id"],
                    "angle_id": shot["angle_id"],
                    "real_shot_role": role,
                    "visual": shot["visual"],
                    "source_decision_reason": f"{reason} {strategy['source_decision_reason']}",
                    "product_fidelity_required": strategy["product_fidelity_required"],
                    "deformation_risk": strategy["deformation_risk"],
                    "review_status": "draft",
                }
            )
    return items


def build_hybrid_edit_plan(storyboard: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {
        "product_truth_shots": [],
        "trust_building_shots": [],
        "attention_emotion_shots": [],
        "lifestyle_background_shots": [],
        "ai_trial_first": [],
        "must_shoot_real": [],
        "fallback_to_real_if_ai_fails": [],
        "real_product_overlay_candidates": [],
        "background_only_or_emotion": [],
    }
    for shot in storyboard:
        strategy = shot["source_strategy"]
        item = {
            "shot_id": shot["shot_id"],
            "script_id": shot["script_id"],
            "angle_id": shot["angle_id"],
            "visual": shot["visual"],
            "recommended_source": strategy["recommended_source"],
            "fallback_source": strategy["fallback_source"],
            "product_fidelity_required": strategy["product_fidelity_required"],
            "deformation_risk": strategy["deformation_risk"],
            "source_decision_reason": strategy["source_decision_reason"],
            "review_status": "draft",
        }
        if shot["shot_category"] == "product_truth":
            groups["product_truth_shots"].append(item)
        elif shot["shot_category"] == "trust_building":
            groups["trust_building_shots"].append(item)
        elif shot["shot_category"] == "attention_emotion":
            groups["attention_emotion_shots"].append(item)
        elif shot["shot_category"] == "lifestyle_background":
            groups["lifestyle_background_shots"].append(item)

        if strategy["recommended_source"] == "ai_trial":
            groups["ai_trial_first"].append(item)
        if strategy["recommended_source"] == "real_shot":
            groups["must_shoot_real"].append(item)
        if strategy["fallback_source"] == "real_shot":
            groups["fallback_to_real_if_ai_fails"].append(item)
        if strategy["recommended_source"] == "ai_background_with_real_product":
            groups["real_product_overlay_candidates"].append(item)
        if strategy["recommended_source"] in {"ai_generated_ok", "stock_or_broll_ok"}:
            groups["background_only_or_emotion"].append(item)
    return {
        "strategy": "Product Fidelity First: use AI where it does not change product facts, and preserve real-shot fallback for product truth.",
        **groups,
    }


def fallback_decision_for_strategy(strategy: dict[str, Any]) -> str:
    if strategy["fallback_source"] == "real_shot":
        return "use_real_shot"
    if strategy["fallback_source"] == "product_photo_overlay":
        return "use_product_photo_overlay"
    if strategy["fallback_source"] in {"simplify_action", "skip_shot"}:
        return "simplify_or_cut"
    if strategy["recommended_source"] in AI_PROMPT_SOURCES:
        return "regenerate_ai"
    return "keep_ai"


def base_review_row(item_type: str, item_id: str, parent_id: str = "") -> dict[str, Any]:
    return {
        "item_type": item_type,
        "item_id": item_id,
        "parent_id": parent_id,
        "review_status": "draft",
        "product_accuracy": "",
        "claim_risk": "",
        "platform_risk": "",
        "ai_look_risk": "",
        "us_ugc_authenticity": "",
        "first_3s_strength": "",
        "product_visibility": "",
        "needs_edit_reason": "",
        "reviewer_notes": "",
        "recommended_source": "",
        "fallback_source": "",
        "ai_trial_allowed": "",
        "product_fidelity_required": "",
        "deformation_risk": "",
        "product_fact_risk": "",
        "trust_risk": "",
        "product_shape_ok": "",
        "product_parts_ok": "",
        "product_color_ok": "",
        "product_material_ok": "",
        "product_motion_ok": "",
        "claim_safe": "",
        "ai_trial_passed": "",
        "fallback_needed": "",
        "reference_assets_ready": "",
        "fallback_decision": "",
    }


def build_review_items(
    angles: list[dict[str, Any]],
    hooks: list[dict[str, Any]],
    scripts: list[dict[str, Any]],
    storyboard: list[dict[str, Any]],
    prompts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for angle in angles:
        row = base_review_row("angle", angle["angle_id"])
        row.update({"claim_risk": "medium", "platform_risk": "low", "claim_safe": ""})
        rows.append(row)
    for hook in hooks:
        row = base_review_row("hook", hook["hook_id"], hook["angle_id"])
        row.update({"claim_risk": hook["risk_level"], "first_3s_strength": "", "claim_safe": ""})
        rows.append(row)
    for script in scripts:
        row = base_review_row("script", script["script_id"], script["angle_id"])
        row.update({"claim_risk": "medium", "platform_risk": "medium", "claim_safe": ""})
        rows.append(row)
    for shot in storyboard:
        strategy = shot["source_strategy"]
        row = base_review_row("shot", shot["shot_id"], shot["script_id"])
        row.update(
            {
                "product_visibility": shot["product_visibility"],
                "recommended_source": strategy["recommended_source"],
                "fallback_source": strategy["fallback_source"],
                "ai_trial_allowed": str(strategy["ai_trial_allowed"]).lower(),
                "product_fidelity_required": strategy["product_fidelity_required"],
                "deformation_risk": strategy["deformation_risk"],
                "product_fact_risk": strategy["product_fact_risk"],
                "trust_risk": strategy["trust_risk"],
                "reference_assets_ready": "false" if strategy["recommended_source"] in AI_PROMPT_SOURCES else "",
                "fallback_decision": fallback_decision_for_strategy(strategy),
            }
        )
        rows.append(row)
    for prompt in prompts:
        row = base_review_row("ai_prompt", prompt["prompt_id"], prompt["shot_id"])
        matching_reference = prompt["reference_assets"]["required_product_reference"]
        row.update(
            {
                "product_visibility": "requires_reference" if matching_reference else "none",
                "recommended_source": prompt["recommended_source"],
                "ai_trial_allowed": "true",
                "product_fidelity_required": "high" if matching_reference else "none",
                "deformation_risk": "medium" if matching_reference else "low",
                "product_fact_risk": "high" if matching_reference else "low",
                "trust_risk": "medium",
                "reference_assets_ready": "false" if matching_reference else "true",
                "fallback_decision": "regenerate_ai" if prompt["recommended_source"] == "ai_generated_ok" else "use_product_photo_overlay",
            }
        )
        rows.append(row)
    return rows


def build_production_run(product_input: dict[str, Any], input_path: Path, run_id: str) -> dict[str, Any]:
    product = product_input["product"]
    market = product_input["market"]
    production = product_input["production"]
    review = product_input["review"]
    brief = build_brief(product_input)
    angles = build_creative_angles(product_input)
    hooks = build_hooks(angles)
    scripts = build_ugc_scripts(angles)
    storyboard = build_storyboard(scripts)
    prompts = build_ai_video_prompts(storyboard)
    real_shot_list = build_real_shot_list(storyboard)
    hybrid_edit_plan = build_hybrid_edit_plan(storyboard)
    review_items = build_review_items(angles, hooks, scripts, storyboard, prompts)

    return {
        "schema_version": "production_run.v1",
        "run_id": run_id,
        "created_at": utc_now(),
        "status": "draft",
        "source": {
            "product_input_path": relative_to_project(input_path),
            "input_sha256": sha256_file(input_path),
        },
        "product": {
            "id": product["id"],
            "name": product["name"],
            "category": product["category"],
            "positioning": product["positioning"],
            "source": product.get("source", {}),
        },
        "market": market,
        "economics": estimate_economics(product_input["economics"], market["currency"]),
        "output_directory": output_directory_contract(run_id),
        "production_brief": {
            "objective": f"Create a local TikTok UGC Director production package for {product['name']}.",
            "format": {
                "aspect_ratio": production["format"],
                "resolution": production["resolution"],
                "duration_seconds": production["duration_seconds"],
                "language": production["language"],
            },
            **brief,
        },
        "creative_angles": angles,
        "hooks": hooks,
        "ugc_scripts": scripts,
        "storyboard": storyboard,
        "ai_video_prompts": prompts,
        "ai_trial_review_checklist": AI_TRIAL_REVIEW_CHECKLIST,
        "real_shot_list": real_shot_list,
        "hybrid_edit_plan": hybrid_edit_plan,
        "review_items": review_items,
        "review_workflow": {
            "allowed_statuses": list(REVIEW_STATUSES),
            "default_status": "draft",
            "rule": "Generated items start as draft. A human reviewer may change them to usable, needs_edit, or reject after checking product fidelity and claim safety.",
        },
        "manual_review": {
            "required": bool(review.get("manual_review_required", True)),
            "status": "draft",
            "checklist": review.get("review_notes", []),
            "product_fidelity_first": AI_TRIAL_REVIEW_CHECKLIST,
        },
        "non_goals": [
            "No UI is generated.",
            "No external API is called.",
            "No LLM call is made.",
            "No video or image media is generated.",
            "No automatic publishing or account action is performed.",
            "This step does not evaluate copy quality or viral potential.",
        ],
        "next_actions": [
            "Review product fidelity and claim safety in human_review_sheet.csv.",
            "Provide product reference assets for prompts that require reference_assets.",
            "Use real_shot fallback for shots that fail product fidelity review.",
            "Only add script quality scoring, media generation, or publishing phases after explicit approval.",
        ],
    }


def md_list(items: list[str]) -> list[str]:
    return [f"- {item}" for item in items]


def render_brief(run: dict[str, Any]) -> str:
    brief = run["production_brief"]
    lines = [
        f"# Production Brief: {run['product']['name']}",
        "",
        f"- Run ID: {run['run_id']}",
        f"- Status: {run['status']}",
        f"- Product ID: {run['product']['id']}",
        f"- Channel: {run['market']['channel']}",
        f"- Region: {run['market']['region']}",
        f"- Format: {brief['format']['aspect_ratio']} at {brief['format']['resolution']}",
        "",
        "## Product Summary",
        "",
        f"- Name: {brief['product_summary']['name']}",
        f"- Category: {brief['product_summary']['category']}",
        f"- Positioning: {brief['product_summary']['positioning']}",
        "",
        "## Target Audience",
        "",
        brief["target_audience"],
        "",
        "## Use Cases",
        "",
        *md_list(brief["use_cases"]),
        "",
        "## Core Selling Points",
        "",
        *md_list(brief["core_selling_points"]),
        "",
        "## Risky Claims / Banned Claims",
        "",
        *md_list(brief["risky_claims"]),
        *md_list(brief["banned_claims"]),
        "",
        "## Evidence Gaps",
        "",
        *md_list(brief["evidence_gaps"]),
        "",
    ]
    return "\n".join(lines)


def render_angles(angles: list[dict[str, Any]]) -> str:
    lines = ["# Creative Angles", ""]
    for angle in angles:
        lines.extend(
            [
                f"## {angle['angle_id']} - {angle['angle_name']}",
                "",
                f"- Target pain: {angle['target_pain']}",
                f"- Promise: {angle['promise']}",
                f"- Risk notes: {angle['risk_notes']}",
                f"- Review status: {angle['review_status']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_hooks(hooks: list[dict[str, Any]]) -> str:
    lines = ["# Hooks", ""]
    for hook in hooks:
        lines.extend(
            [
                f"## {hook['hook_id']}",
                "",
                f"- Angle ID: {hook['angle_id']}",
                f"- Hook type: {hook['hook_type']}",
                f"- Risk level: {hook['risk_level']}",
                f"- Review status: {hook['review_status']}",
                "",
                hook["hook_text"],
                "",
            ]
        )
    return "\n".join(lines)


def render_scripts(scripts: list[dict[str, Any]]) -> str:
    lines = ["# UGC Scripts", ""]
    for script in scripts:
        lines.extend(
            [
                f"## {script['script_id']} ({script['duration_seconds']}s)",
                "",
                f"- Angle ID: {script['angle_id']}",
                f"- Review status: {script['review_status']}",
                f"- Opening: {script['opening']}",
                f"- Problem: {script['problem']}",
                f"- Demo: {script['demo']}",
                f"- Proof or reason: {script['proof_or_reason']}",
                f"- CTA: {script['cta']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_storyboard(storyboard: list[dict[str, Any]]) -> str:
    lines = ["# Storyboard", ""]
    for shot in storyboard:
        strategy = shot["source_strategy"]
        lines.extend(
            [
                f"## {shot['shot_id']}",
                "",
                f"- Script ID: {shot['script_id']}",
                f"- Shot number: {shot['shot_number']}",
                f"- Duration: {shot['duration_seconds']}s",
                f"- Category: {shot['shot_category']}",
                f"- Visual: {shot['visual']}",
                f"- Voiceover: {shot['voiceover']}",
                f"- On-screen text: {shot['on_screen_text']}",
                f"- Product visibility: {shot['product_visibility']}",
                f"- Props: {', '.join(shot['props'])}",
                f"- AI generation notes: {shot['ai_generation_notes']}",
                f"- Risk notes: {shot['risk_notes']}",
                f"- Recommended source: {strategy['recommended_source']}",
                f"- Fallback source: {strategy['fallback_source']}",
                f"- AI trial allowed: {strategy['ai_trial_allowed']}",
                f"- Product fidelity required: {strategy['product_fidelity_required']}",
                f"- Deformation risk: {strategy['deformation_risk']}",
                f"- Source decision reason: {strategy['source_decision_reason']}",
                f"- Review status: {shot['review_status']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_ai_prompts(prompts: list[dict[str, Any]]) -> str:
    lines = ["# AI Video Prompts", "", "Copy only prompts that have matching reference assets ready.", ""]
    for prompt in prompts:
        reference = prompt["reference_assets"]
        lines.extend(
            [
                f"## {prompt['prompt_id']}",
                "",
                f"- Shot ID: {prompt['shot_id']}",
                f"- Recommended source: {prompt['recommended_source']}",
                f"- Duration: {prompt['duration']}s",
                f"- Required product reference: {reference['required_product_reference']}",
                f"- Preferred reference views: {', '.join(reference['preferred_reference_views']) if reference['preferred_reference_views'] else 'none'}",
                f"- Product overlay allowed: {reference['product_overlay_allowed']}",
                f"- Reference notes: {reference['reference_notes']}",
                f"- Human review required: {prompt['human_review_required']}",
                f"- Product fidelity warning: {prompt['product_fidelity_warning']}",
                "",
                "Prompt:",
                "",
                f"Subject: {prompt['subject']}",
                f"Scene: {prompt['scene']}",
                f"Camera: {prompt['camera']}",
                f"Action: {prompt['action']}",
                f"Lighting: {prompt['lighting']}",
                f"Product constraints: {' '.join(prompt['product_constraints'])}",
                f"Negative prompt: {prompt['negative_prompt']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_real_shot_list(items: list[dict[str, Any]]) -> str:
    lines = ["# Real Shot List", ""]
    for item in items:
        lines.extend(
            [
                f"## {item['real_shot_item_id']}",
                "",
                f"- Shot ID: {item['shot_id']}",
                f"- Role: {item['real_shot_role']}",
                f"- Visual: {item['visual']}",
                f"- Product fidelity required: {item['product_fidelity_required']}",
                f"- Deformation risk: {item['deformation_risk']}",
                f"- Reason: {item['source_decision_reason']}",
                f"- Review status: {item['review_status']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_hybrid_edit_plan(plan: dict[str, Any]) -> str:
    labels = [
        ("product_truth_shots", "Product Truth Shots"),
        ("trust_building_shots", "Trust-Building Shots"),
        ("attention_emotion_shots", "Attention/Emotion Shots"),
        ("lifestyle_background_shots", "Lifestyle/Background Shots"),
        ("ai_trial_first", "AI Trial First"),
        ("must_shoot_real", "Must Shoot Real"),
        ("fallback_to_real_if_ai_fails", "Fallback To Real If AI Fails"),
        ("real_product_overlay_candidates", "Real Product Overlay Candidates"),
        ("background_only_or_emotion", "Background Only Or Emotion"),
    ]
    lines = ["# Hybrid Edit Plan", "", plan["strategy"], ""]
    for key, label in labels:
        lines.extend([f"## {label}", ""])
        if not plan[key]:
            lines.extend(["- None", ""])
            continue
        for item in plan[key]:
            lines.append(
                f"- {item['shot_id']}: {item['recommended_source']} -> fallback {item['fallback_source']} "
                f"({item['product_fidelity_required']} fidelity, {item['deformation_risk']} deformation risk)"
            )
        lines.append("")
    return "\n".join(lines)


def render_run_readme(run: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# Production Run {run['run_id']}",
            "",
            "This folder is a deterministic TikTok UGC Director MVP scaffold generated from one local product_input file.",
            "",
            "## Use This Run",
            "",
            "1. Read `brief.md` to understand product facts, risks, banned claims, and evidence gaps.",
            "2. Review `creative_angles.md`, `hooks.md`, `ugc_scripts.md`, and `storyboard.md` for structure only.",
            "3. Use `human_review_sheet.csv` to mark product fidelity, claim safety, source strategy, and fallback decisions.",
            "4. Copy prompts from `ai_video_prompts.md` or `ai_video_prompts.json` into Seedance/Jimeng only when the listed reference assets are ready.",
            "5. Use `real_shot_list.md` and `hybrid_edit_plan.md` to decide what must be filmed, what can be AI-tried, and what can use real product overlay.",
            "",
            "## Product Fidelity First",
            "",
            "The core risk is not AI use itself. The core risk is product deformation: wrong structure, wrong parts, wrong scale, wrong material, wrong packaging text, wrong lights, or invented product functions.",
            "",
            "Every storyboard shot has a `source_strategy`. AI-trial shots must pass human review before use. High deformation risk shots must have a real-shot fallback or be real-shot primary.",
            "",
            "## What This Step Does Not Judge",
            "",
            "- It does not evaluate copy quality.",
            "- It does not evaluate viral potential.",
            "- It does not generate video.",
            "- It does not call external APIs or LLMs.",
            "- It does not publish anything.",
            "",
            "## Acceptance Focus",
            "",
            "- Output structure is stable.",
            "- Every shot has source_strategy.",
            "- AI-trial shots have product fidelity review requirements.",
            "- High deformation risk shots have fallback coverage.",
            "- The review sheet can guide humans to reject AI outputs that deform the product.",
            "",
        ]
    )


def create_run(product_input: dict[str, Any], input_path: Path, output_root: Path, run_id: str, force: bool) -> Path:
    errors = validate_product_input(product_input)
    if errors:
        raise InputError("Invalid product_input:\n- " + "\n- ".join(errors))

    run_dir = output_root / run_id
    safe_reset_dir(run_dir, output_root, force)
    for subdir in RUN_SUBDIRS:
        target = run_dir / subdir
        target.mkdir(parents=True, exist_ok=True)
        if subdir != Path("input"):
            (target / ".gitkeep").write_text("", encoding="utf-8")

    run = build_production_run(product_input, input_path, run_id)
    manifest = {
        "run_id": run_id,
        "created_at": run["created_at"],
        "generator": "scripts/generate_production_run.py",
        "files": RUN_FILES,
        "directories": [str(path).replace("\\", "/") for path in RUN_SUBDIRS],
        "non_goals": run["non_goals"],
    }

    write_json(run_dir / "input" / "product_input.json", product_input)
    write_json(run_dir / "production_run.json", run)
    write_json(run_dir / "run_manifest.json", manifest)
    write_json(run_dir / "creative_angles.json", run["creative_angles"])
    write_json(run_dir / "hooks.json", run["hooks"])
    write_json(run_dir / "ugc_scripts.json", run["ugc_scripts"])
    write_json(run_dir / "storyboard.json", run["storyboard"])
    write_json(run_dir / "ai_video_prompts.json", run["ai_video_prompts"])
    write_json(run_dir / "real_shot_list.json", run["real_shot_list"])
    write_json(run_dir / "hybrid_edit_plan.json", run["hybrid_edit_plan"])
    write_csv(run_dir / "human_review_sheet.csv", run["review_items"])

    write_text(run_dir / "brief.md", render_brief(run))
    write_text(run_dir / "creative_angles.md", render_angles(run["creative_angles"]))
    write_text(run_dir / "hooks.md", render_hooks(run["hooks"]))
    write_text(run_dir / "ugc_scripts.md", render_scripts(run["ugc_scripts"]))
    write_text(run_dir / "storyboard.md", render_storyboard(run["storyboard"]))
    write_text(run_dir / "ai_video_prompts.md", render_ai_prompts(run["ai_video_prompts"]))
    write_text(run_dir / "real_shot_list.md", render_real_shot_list(run["real_shot_list"]))
    write_text(run_dir / "hybrid_edit_plan.md", render_hybrid_edit_plan(run["hybrid_edit_plan"]))
    write_text(run_dir / "README.md", render_run_readme(run))

    return run_dir


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a local production_run folder from a product_input JSON file.")
    parser.add_argument("--input", required=True, type=Path, help="Path to product_input JSON.")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT, help="Directory that stores run folders.")
    parser.add_argument("--run-id", help="Optional deterministic run id. Defaults to timestamp plus product slug.")
    parser.add_argument("--force", action="store_true", help="Replace an existing run folder under the output root.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    try:
        input_path = args.input.resolve()
        output_root = args.output_root.resolve()
        product_input = load_json(input_path)
        product_slug = slugify(str(get_path(product_input, "product.id") or get_path(product_input, "product.name") or "product"))
        run_id = args.run_id or f"{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{product_slug}"
        run_id = slugify(run_id)
        run_dir = create_run(product_input, input_path, output_root, run_id, args.force)
    except InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"Generated production_run: {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
