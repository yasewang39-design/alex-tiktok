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
DEFAULT_LANGUAGE = "zh-CN"
DEFAULT_OUTPUT_PROFILE = "team_minimal"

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
    Path("team_handoff"),
    Path("machine_artifacts"),
]
TEAM_HANDOFF_FILES = [
    "team_handoff/00_team_production_brief.md",
    "team_handoff/01_15s_pilot_script.md",
    "team_handoff/02_shooting_list.csv",
    "team_handoff/03_ai_prompt_queue.md",
    "team_handoff/04_asset_classification.csv",
    "team_handoff/05_review_checklist.csv",
    "team_handoff/06_claim_guardrails.md",
]
MACHINE_ARTIFACT_FILES = [
    "machine_artifacts/production_run.json",
    "machine_artifacts/run_manifest.json",
    "machine_artifacts/creative_angles.json",
    "machine_artifacts/hooks.json",
    "machine_artifacts/ugc_scripts.json",
    "machine_artifacts/storyboard.json",
    "machine_artifacts/ai_video_prompts.json",
    "machine_artifacts/real_shot_list.json",
    "machine_artifacts/hybrid_edit_plan.json",
    "machine_artifacts/human_review_sheet.csv",
]
DEBUG_MARKDOWN_FILES = [
    "machine_artifacts/debug_markdown/brief.md",
    "machine_artifacts/debug_markdown/creative_angles.md",
    "machine_artifacts/debug_markdown/hooks.md",
    "machine_artifacts/debug_markdown/ugc_scripts.md",
    "machine_artifacts/debug_markdown/storyboard.md",
    "machine_artifacts/debug_markdown/ai_video_prompts.md",
    "machine_artifacts/debug_markdown/real_shot_list.md",
    "machine_artifacts/debug_markdown/hybrid_edit_plan.md",
]
RUN_FILES = [
    "README.md",
    "input/product_input.json",
    *TEAM_HANDOFF_FILES,
    *MACHINE_ARTIFACT_FILES,
]
LEGACY_ARCHIVE_PREFIX = "_legacy_before_team_minimal"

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
    "review_scope",
    "product_accuracy",
    "claim_risk",
    "platform_risk",
    "ai_look_risk",
    "us_ugc_authenticity",
    "first_3s_strength",
    "product_visibility",
    "needs_edit_reason",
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
    "reference_asset_used",
    "critical_features_match",
    "connector_count_correct",
    "connector_type_correct",
    "charger_side_correct",
    "device_side_correct",
    "connector_side_mapping_correct",
    "cable_count_correct",
    "split_merge_state_correct",
    "light_effect_correct",
    "light_location_correct",
    "light_color_correct",
    "light_pattern_correct",
    "not_whole_cable_neon_tube",
    "not_fake_device_lighting",
    "impossible_charging_state_absent",
    "packaging_text_safe",
    "unsupported_claim_present",
    "product_overlay_needed",
    "fallback_decision",
    "reviewer_notes",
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


def write_table_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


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

    if "product_fidelity_profile" not in data or not isinstance(data.get("product_fidelity_profile"), dict):
        errors.append("missing required product_fidelity_profile")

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
        raise InputError(f"Run directory already exists: {path}. Re-run with --force to rebuild it.")

    resolved_path = path.resolve()
    resolved_parent = parent.resolve()
    try:
        resolved_path.relative_to(resolved_parent)
    except ValueError as exc:
        raise InputError(f"Refusing to modify a path outside the output root: {path}") from exc

    machine_dir = path / "machine_artifacts"
    legacy_root = unique_legacy_archive_dir(machine_dir)
    root_archive = legacy_root / "run_root"
    machine_archive = legacy_root / "machine_artifacts"

    machine_dir.mkdir(parents=True, exist_ok=True)
    root_children = sorted(list(path.iterdir()), key=lambda child: 0 if child.name == "team_handoff" else 1)
    for child in root_children:
        if child.name == "machine_artifacts":
            continue
        root_archive.mkdir(parents=True, exist_ok=True)
        move_to_archive(child, root_archive / child.name)

    for child in list(machine_dir.iterdir()):
        if child.name.startswith(LEGACY_ARCHIVE_PREFIX):
            continue
        machine_archive.mkdir(parents=True, exist_ok=True)
        move_to_archive(child, machine_archive / child.name)


def unique_legacy_archive_dir(machine_dir: Path) -> Path:
    base = machine_dir / LEGACY_ARCHIVE_PREFIX
    if not base.exists():
        return base
    index = 2
    while True:
        candidate = machine_dir / f"{LEGACY_ARCHIVE_PREFIX}_{index}"
        if not candidate.exists():
            return candidate
        index += 1


def move_to_archive(source: Path, target: Path) -> None:
    try:
        shutil.move(str(source), str(target))
    except PermissionError as exc:
        raise InputError(
            "Cannot archive existing run because a file is open or locked. "
            f"Close Excel/WPS/preview windows for this path and rerun with --force: {source}"
        ) from exc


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


def output_directory_contract(run_id: str, keep_debug_artifacts: bool = False) -> dict[str, Any]:
    root = f"data/exports/production_runs/{run_id}"
    files = list(RUN_FILES)
    if keep_debug_artifacts:
        files.extend(DEBUG_MARKDOWN_FILES)
    return {
        "root": root,
        "language": DEFAULT_LANGUAGE,
        "output_profile": DEFAULT_OUTPUT_PROFILE,
        "keep_debug_artifacts": keep_debug_artifacts,
        "directories": [
            {"path": f"{root}/team_handoff", "purpose": "Chinese-first execution package for the production team."},
            {"path": f"{root}/machine_artifacts", "purpose": "Program-readable JSON, CSV, and optional debug artifacts."},
            {"path": f"{root}/input", "purpose": "Immutable copy of the product_input for this run."},
        ],
        "files": [{"path": f"{root}/{file_path}", "status": "generated"} for file_path in files],
    }


def get_product_fidelity_profile(product_input: dict[str, Any]) -> dict[str, Any]:
    profile = product_input.get("product_fidelity_profile")
    if isinstance(profile, dict):
        return profile
    return {}


def profile_list(profile: dict[str, Any], key: str) -> list[str]:
    value = profile.get(key)
    if not isinstance(value, list):
        return []
    return [str(item) for item in value if str(item).strip()]


def profile_forbidden_errors(profile: dict[str, Any]) -> list[str]:
    return profile_list(profile, "forbidden_visual_errors")


def profile_text(profile: dict[str, Any]) -> str:
    pieces = [str(profile.get("product_structure_summary", ""))]
    for key in (
        "critical_visual_features",
        "connectors_or_parts",
        "movable_or_stateful_parts",
        "required_accurate_states",
        "high_risk_actions",
        "lighting_or_effects",
        "forbidden_visual_errors",
    ):
        pieces.extend(profile_list(profile, key))
    return " ".join(pieces).lower()


def is_charging_cable_profile(profile: dict[str, Any]) -> bool:
    text = profile_text(profile)
    return "usb-a" in text and "lightning" in text and "single cable" in text


def action_terms_for_profile(profile: dict[str, Any]) -> list[str]:
    terms: list[str] = []
    for item in profile_list(profile, "high_risk_actions"):
        terms.extend([part.strip().lower() for part in re.split(r"[/,;]", item) if part.strip()])
    return terms


def risk_reason_from_profile(shot: dict[str, Any], profile: dict[str, Any]) -> str:
    visual_text = " ".join(
        str(shot.get(key, "")) for key in ("visual", "voiceover", "on_screen_text", "ai_generation_notes", "risk_notes")
    ).lower()
    matched = [term for term in action_terms_for_profile(profile) if term and term in visual_text]
    if matched:
        return f"Profile high-risk action matched: {', '.join(sorted(set(matched)))}."
    if any(term in visual_text for term in ("connector", "usb", "lightning", "split", "merge", "plug", "breathing light")):
        return "Shot shows connector, split/merge, plug-in, or light-state details from the fidelity profile."
    return "Shot does not match a high-risk product action from the fidelity profile."


def shot_text(shot: dict[str, Any], keys: tuple[str, ...]) -> str:
    return " ".join(str(shot.get(key, "")) for key in keys).lower()


def is_background_or_reaction_shot(shot: dict[str, Any]) -> bool:
    text = shot_text(shot, ("visual", "voiceover", "on_screen_text", "ai_generation_notes", "risk_notes"))
    return any(term in text for term in ("creator reaction", "background scene", "emotion", "atmosphere")) and any(
        term in text
        for term in (
            "no detailed product structure",
            "do not show detailed connector facts",
            "not product connector facts",
            "does not carry product facts",
        )
    )


def is_breathing_light_shot(shot: dict[str, Any]) -> bool:
    text = shot_text(shot, ("visual", "voiceover", "on_screen_text", "ai_generation_notes", "risk_notes", "props"))
    return any(term in text for term in ("breathing light", "gradient light", "light effect"))


def light_review_requirements() -> list[str]:
    return [
        "Light location must match the real cable reference.",
        "Light color must match the real cable reference.",
        "Light pattern must match the real breathing or gradient effect.",
        "Do not turn the whole cable into a neon tube.",
        "Do not create fake device lighting.",
        "Do not show an impossible charging state.",
    ]


def is_high_risk_visible_action(shot: dict[str, Any]) -> bool:
    visible_text = shot_text(shot, ("visual", "props"))
    high_risk_terms = (
        "connector close-up",
        "all 4 connector",
        "all four connector",
        "usb-a",
        "usb-c",
        "lightning",
        "split",
        "merge",
        "hand manipulation",
        "breathing light",
        "gradient light",
        "light effect",
    )
    plug_action = any(term in visible_text for term in ("plugging into", "plugged into", "plug-in action", "plug into"))
    if "no visible plug-in action" in visible_text:
        plug_action = False
    return plug_action or any(term in visible_text for term in high_risk_terms)


def is_ai_trial_candidate(shot: dict[str, Any], policy: dict[str, Any]) -> bool:
    if is_high_risk_visible_action(shot) or is_background_or_reaction_shot(shot):
        return False
    text = shot_text(shot, ("visual", "props", "ai_generation_notes", "shot_category"))
    if "packaging" in text:
        return bool(policy.get("ai_trial_allowed_for_product_closeups", False))
    if any(term in text for term in ("static", "color", "texture", "material", "simple product", "product display")):
        return bool(policy.get("ai_trial_allowed_for_product_closeups", False))
    if shot.get("shot_category") == "trust_building" and shot.get("product_visibility") in {"low", "medium"}:
        return bool(policy.get("ai_trial_allowed_for_in_use_scene", False))
    if shot.get("shot_category") == "lifestyle_background" and shot.get("product_visibility") in {"low", "medium"}:
        return bool(policy.get("ai_trial_allowed_for_in_use_scene", False))
    return False


def apply_profile_source_strategy(shot: dict[str, Any], profile: dict[str, Any]) -> None:
    if not profile:
        return
    visible_product_text = shot_text(shot, ("visual", "props"))
    strategy = shot["source_strategy"]
    policy = profile.get("ai_generation_policy", {}) if isinstance(profile.get("ai_generation_policy"), dict) else {}
    lifestyle_context = any(
        term in visible_product_text
        for term in ("lifestyle", "desk setup", "messy", "travel bag", "bag", "background", "creator reaction")
    )
    reason = risk_reason_from_profile(shot, profile)

    if is_background_or_reaction_shot(shot):
        source = "ai_background_with_real_product" if shot.get("product_visibility") in {"low", "medium", "high"} else "ai_generated_ok"
        strategy.update(
            {
                "recommended_source": source,
                "fallback_source": "product_photo_overlay" if source == "ai_background_with_real_product" else "stock_or_broll",
                "ai_trial_allowed": True,
                "product_fidelity_required": "low" if shot.get("product_visibility") != "none" else "none",
                "deformation_risk": "low",
                "product_fact_risk": "low",
                "trust_risk": "medium",
                "source_decision_reason": (
                    "Reaction/background shot does not show detailed product structure or connector facts; AI can generate mood or person while avoiding fake buyer claims."
                ),
            }
        )
        return

    if is_high_risk_visible_action(shot):
        light_suffix = (
            " Confirm light location, light color, light pattern, no whole-cable neon effect, no fake device lighting, and no impossible charging state."
            if is_breathing_light_shot(shot)
            else ""
        )
        if policy.get("real_shot_required_for_actions", False):
            strategy.update(
                {
                    "recommended_source": "real_shot",
                    "fallback_source": "real_shot",
                    "ai_trial_allowed": False,
                    "product_fidelity_required": "exact",
                    "deformation_risk": "high",
                    "product_fact_risk": "high",
                    "trust_risk": "high",
                    "source_decision_reason": (
                        f"{reason} AI can change connector count, connector type, split/merge state, cable count, or light state. "
                        "Use real shot or high-risk verification and confirm connector count, connector type, cable count, split/merge state, and light effect."
                        + light_suffix
                    ),
                }
            )
        else:
            strategy.update(
                {
                    "recommended_source": "ai_trial",
                    "fallback_source": "real_shot",
                    "ai_trial_allowed": True,
                    "product_fidelity_required": "exact",
                    "deformation_risk": "medium",
                    "product_fact_risk": "high",
                    "trust_risk": "medium",
                    "source_decision_reason": f"{reason} AI trial is allowed, but exact product fidelity review is required.",
                }
        )
        return

    explicit_static_trial = any(
        term in visible_product_text
        for term in ("static", "color", "texture", "material", "simple product", "product display")
    )
    if is_ai_trial_candidate(shot, policy) and (strategy["recommended_source"] == "ai_trial" or explicit_static_trial):
        strategy.update(
            {
                "recommended_source": "ai_trial",
                "fallback_source": "real_shot",
                "ai_trial_allowed": True,
                "product_fidelity_required": "high",
                "deformation_risk": "medium",
                "product_fact_risk": "medium",
                "trust_risk": "medium",
                "source_decision_reason": (
                    "Static or simple non-action product shot can be tried with AI first, but human review must reject product shape, color, scale, or material changes and fall back to real shot if needed."
                ),
            }
        )
        return

    if lifestyle_context and shot.get("product_visibility") != "none" and policy.get("product_overlay_preferred", False):
        strategy.update(
            {
                "recommended_source": "ai_background_with_real_product",
                "fallback_source": "product_photo_overlay",
                "ai_trial_allowed": True,
                "product_fidelity_required": "high" if shot.get("product_visibility") != "none" else "low",
                "deformation_risk": "medium" if shot.get("product_visibility") != "none" else "low",
                "product_fact_risk": "medium" if shot.get("product_visibility") != "none" else "low",
                "trust_risk": "medium",
                "source_decision_reason": (
                    "Profile allows AI lifestyle/background generation, but product structure should come from reference assets or product overlay."
                ),
            }
        )


def profile_reference_assets_for_shot(shot: dict[str, Any], profile: dict[str, Any]) -> list[dict[str, Any]]:
    assets = profile.get("reference_assets")
    if not isinstance(assets, list):
        return []
    visual_text = shot_text(shot, ("visual", "props", "on_screen_text"))
    selected: list[dict[str, Any]] = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        haystack = " ".join(
            [
                str(asset.get("asset_type", "")),
                str(asset.get("view", "")),
                " ".join(str(item) for item in asset.get("shows", []) if isinstance(asset.get("shows"), list)),
                " ".join(str(item) for item in asset.get("use_for", []) if isinstance(asset.get("use_for"), list)),
            ]
        ).lower()
        if any(term in visual_text for term in ("connector", "usb", "lightning", "split", "merge", "plug")) and any(
            term in haystack for term in ("connector", "usb", "lightning", "split", "merge", "demo")
        ):
            selected.append(asset)
        elif any(term in visual_text for term in ("light", "breathing", "gradient")) and "light" in haystack:
            selected.append(asset)
        elif any(term in visual_text for term in ("packaging", "label")) and "packaging" in haystack:
            selected.append(asset)
        elif shot.get("product_visibility") in {"medium", "high"} and any(
            term in haystack for term in ("front", "product", "in_hand", "in_use", "color")
        ):
            selected.append(asset)
    if selected:
        return selected[:4]
    return [asset for asset in assets if isinstance(asset, dict)][:2]


def use_cases_for_profile(profile: dict[str, Any]) -> list[str]:
    if is_charging_cable_profile(profile):
        return [
            "Travel pouch charging setup",
            "Desk charging setup with fewer loose cables",
            "Car, bag, and everyday carry charging context",
            "Connector fit check before use",
        ]
    return [
        "Small desk work setup",
        "Remote work cable and accessory organization",
        "Dorm or apartment desk reset",
    ]


def evidence_gaps_for_profile(profile: dict[str, Any]) -> list[str]:
    if is_charging_cable_profile(profile):
        return [
            "Real full-product photo showing one soft pink cable",
            "Connector close-ups for USB-A, USB-C, USB-C, and Lightning",
            "Real split/merge demo video",
            "Real breathing or gradient light footage",
            "Verified charging wattage, compatibility, certifications, and packaging claims",
        ]
    return [
        "Verified dimensions",
        "Verified material",
        "Verified load capacity",
        "Real product photos from front, close-up, in-hand, and in-use views",
        "Packaging reference if packaging will appear",
    ]


def build_brief(product_input: dict[str, Any]) -> dict[str, Any]:
    content = product_input["content"]
    product = product_input["product"]
    production = product_input["production"]
    profile = get_product_fidelity_profile(product_input)
    return {
        "product_summary": {
            "name": product["name"],
            "category": product["category"],
            "positioning": product["positioning"],
        },
        "target_audience": content["audience"],
        "use_cases": use_cases_for_profile(profile),
        "core_selling_points": content.get("proof_points", []),
        "risky_claims": content.get("claim_guardrails", []),
        "banned_claims": [
            "Do not invent a brand, certification, award, or warranty.",
            "Do not make medical, financial, safety, or performance claims that are not supported.",
            "Do not claim measured capacity, dimensions, or material unless verified.",
        ],
        "evidence_gaps": evidence_gaps_for_profile(profile),
        "product_fidelity_profile": profile,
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


def cable_shot_templates(duration: int) -> list[dict[str, Any]]:
    if duration == 15:
        return [
            {
                "beat": "opening",
                "duration_seconds": 3,
                "shot_category": "attention_emotion",
                "visual": "Messy cable pain point on a desk or travel pouch before the product appears.",
                "voiceover": "If your bag has too many charging cables, start here.",
                "on_screen_text": "Too many cables?",
                "product_visibility": "none",
                "props": ["desk", "travel pouch", "generic cables"],
                "ai_generation_notes": "AI can generate this pain point because it does not show product facts.",
                "risk_notes": "Do not imply this is a verified customer experience.",
                "source_strategy": source_strategy(
                    "ai_generated_ok",
                    "stock_or_broll",
                    True,
                    "none",
                    "low",
                    "low",
                    "low",
                    "No product facts are shown; this only visualizes the messy cable pain point.",
                ),
            },
            {
                "beat": "demo",
                "duration_seconds": 4,
                "shot_category": "product_truth",
                "visual": "Connector close-up showing one soft pink cable with exactly two connector heads on each end and all 4 connector types: USB-A, USB-C, USB-C, and Lightning.",
                "voiceover": "The key detail is the connector layout: two heads on each end.",
                "on_screen_text": "One cable. Two heads per end.",
                "product_visibility": "high",
                "props": ["real product", "connector close-up", "phone", "charger"],
                "ai_generation_notes": "Use real shot or high-risk verification; AI often changes connector count or connector type.",
                "risk_notes": "High deformation risk: connector count and connector type must be correct.",
                "source_strategy": source_strategy(
                    "real_shot",
                    "real_shot",
                    False,
                    "exact",
                    "high",
                    "high",
                    "high",
                    "Connector close-up and all 4 connector types are product truth details that AI can easily deform.",
                ),
            },
            {
                "beat": "proof_or_reason",
                "duration_seconds": 4,
                "shot_category": "product_truth",
                "visual": "Hand manipulation of connector heads showing split and merge state without adding extra connectors.",
                "voiceover": "The heads split and merge, but the cable stays one cable.",
                "on_screen_text": "Split / merge check",
                "product_visibility": "high",
                "props": ["real product", "hands", "connector heads"],
                "ai_generation_notes": "Use real demo video for split and merge action.",
                "risk_notes": "High deformation risk: AI may add connectors, merge the wrong ends, or invent an adapter.",
                "source_strategy": source_strategy(
                    "real_shot",
                    "real_shot",
                    False,
                    "exact",
                    "high",
                    "high",
                    "high",
                    "Split/merge and hand manipulation can change product structure and must be verified with real shot.",
                ),
            },
            {
                "beat": "problem",
                "duration_seconds": 2,
                "shot_category": "lifestyle_background",
                "visual": "Phone charging context on a desk with the real product overlaid; no visible plug-in action.",
                "voiceover": "Use the right connector without packing extra cables.",
                "on_screen_text": "Use product overlay",
                "product_visibility": "medium",
                "props": ["phone", "desk", "real product overlay"],
                "ai_generation_notes": "AI can generate the desk and phone context; preserve the real product with overlay or reference.",
                "risk_notes": "Avoid impossible charging state or wrong connector type.",
                "source_strategy": source_strategy(
                    "ai_background_with_real_product",
                    "product_photo_overlay",
                    True,
                    "high",
                    "medium",
                    "medium",
                    "medium",
                    "Lifestyle background is AI-friendly if the visible cable comes from reference assets.",
                ),
            },
            {
                "beat": "cta",
                "duration_seconds": 2,
                "shot_category": "trust_building",
                "visual": "Static soft pink cable color and texture display in a travel pouch; cable ends stay out of frame.",
                "voiceover": "Use this as a simple color and texture shot, then verify fit separately.",
                "on_screen_text": "Color + texture check",
                "product_visibility": "medium",
                "props": ["travel pouch", "soft pink cable", "real product reference"],
                "ai_generation_notes": "AI trial is allowed for this static non-action color and texture shot with product reference.",
                "risk_notes": "Do not show cable-end details, port types, charging state, or unsupported compatibility.",
                "source_strategy": source_strategy(
                    "ai_trial",
                    "real_shot",
                    True,
                    "high",
                    "medium",
                    "medium",
                    "medium",
                    "Static product display can be AI-tried, but the cable color, shape, material, and scale must be reviewed before use.",
                ),
            },
        ]

    return [
        {
            "beat": "opening",
            "duration_seconds": 3,
            "shot_category": "attention_emotion",
            "visual": "Messy cable pain point with multiple generic cables on a desk before the 4-in-1 cable appears.",
            "voiceover": "This is the moment you realize you packed the wrong cable.",
            "on_screen_text": "Wrong cable again?",
            "product_visibility": "none",
            "props": ["desk", "generic cables", "phone"],
            "ai_generation_notes": "AI can generate this generic pain point; no product facts shown.",
            "risk_notes": "Do not imply a verified buyer experience.",
            "source_strategy": source_strategy(
                "ai_generated_ok",
                "stock_or_broll",
                True,
                "none",
                "low",
                "low",
                "low",
                "No product facts are shown; product fidelity is not at risk.",
            ),
        },
        {
            "beat": "problem",
            "duration_seconds": 5,
            "shot_category": "lifestyle_background",
            "visual": "Travel bag scene with the real soft pink cable product overlaid, showing one cable instead of a tangle.",
            "voiceover": "The goal is fewer loose cables, not fake connector details.",
            "on_screen_text": "One cable setup",
            "product_visibility": "medium",
            "props": ["travel pouch", "phone", "charger", "real product overlay"],
            "ai_generation_notes": "AI can generate bag and lifestyle background; use real product overlay for cable.",
            "risk_notes": "The cable must remain one soft pink cable.",
            "source_strategy": source_strategy(
                "ai_background_with_real_product",
                "product_photo_overlay",
                True,
                "high",
                "medium",
                "medium",
                "medium",
                "Lifestyle background can be AI-generated, but cable shape and color must come from product reference.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 4,
            "shot_category": "trust_building",
            "visual": "Static soft pink cable color and texture display on a clean desk; cable ends stay out of frame and no charging action is shown.",
            "voiceover": "Use this as a simple product look shot, not a connector proof shot.",
            "on_screen_text": "Soft pink cable",
            "product_visibility": "medium",
            "props": ["soft pink cable", "clean desk", "real product reference"],
            "ai_generation_notes": "AI trial is allowed for this static color and texture display with product reference.",
            "risk_notes": "Do not show cable-end details, port types, charging state, or unsupported charging claims.",
            "source_strategy": source_strategy(
                "ai_trial",
                "real_shot",
                True,
                "high",
                "medium",
                "medium",
                "medium",
                "Static product display can be AI-tried, but product color, cable count, material, and scale must be reviewed.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 6,
            "shot_category": "product_truth",
            "visual": "Connector close-up of charger side: exactly two connector heads, USB-A and USB-C, on one end of the soft pink cable.",
            "voiceover": "On the charger side, show USB-A and USB-C clearly.",
            "on_screen_text": "USB-A + USB-C",
            "product_visibility": "high",
            "props": ["real product", "charger side connector close-up"],
            "ai_generation_notes": "Use real connector close-up or high-risk verification.",
            "risk_notes": "High deformation risk: AI may change USB-A into USB-C or add extra connectors.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Connector type and count are product facts; AI can deform them.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 4,
            "shot_category": "product_truth",
            "visual": "Real action shot: plug the device-side cable head into a phone charging port, showing the hand movement and final inserted state.",
            "voiceover": "Show the phone plug-in only with the real cable and the correct device-side head.",
            "on_screen_text": "Phone plug-in: real shot",
            "product_visibility": "high",
            "props": ["real product", "phone", "hands", "device-side cable head"],
            "ai_generation_notes": "Use real footage; AI can easily change the connector type, port alignment, hand pose, or charging state.",
            "risk_notes": "High deformation risk: real plugging action must not imply impossible compatibility or unsupported charging state.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Plugging into phone is a high-risk product action and must be filmed with the real cable.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 4,
            "shot_category": "product_truth",
            "visual": "Real action shot: plug the charger-side cable head into a wall charger or charger block, showing the hand movement and final inserted state.",
            "voiceover": "Show the charger plug-in only with the real cable and the correct charger-side head.",
            "on_screen_text": "Charger plug-in: real shot",
            "product_visibility": "high",
            "props": ["real product", "charger block", "hands", "charger-side cable head"],
            "ai_generation_notes": "Use real footage; AI can easily change the USB-A or USB-C head, port alignment, hand pose, or charging state.",
            "risk_notes": "High deformation risk: real charger-side plugging action must not imply unsupported fast charging or impossible charging state.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Plugging into charger is a high-risk product action and must be filmed with the real cable.",
            ),
        },
        {
            "beat": "demo",
            "duration_seconds": 6,
            "shot_category": "product_truth",
            "visual": "Connector close-up of device side: exactly two connector heads, USB-C and Lightning, on the other end of the soft pink cable.",
            "voiceover": "On the device side, show USB-C and Lightning clearly.",
            "on_screen_text": "USB-C + Lightning",
            "product_visibility": "high",
            "props": ["real product", "device side connector close-up", "phone"],
            "ai_generation_notes": "Use real connector close-up or high-risk verification.",
            "risk_notes": "High deformation risk: AI may turn Lightning into USB-C or invent a third connector.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Device-side connector types are product facts and need real-shot verification.",
            ),
        },
        {
            "beat": "proof_or_reason",
            "duration_seconds": 5,
            "shot_category": "product_truth",
            "visual": "Hand manipulation showing connector split and connector merge states while keeping one cable body.",
            "voiceover": "Show the split and merge motion only if it matches the real product.",
            "on_screen_text": "Split / merge must be real",
            "product_visibility": "high",
            "props": ["real product", "hands", "connector heads"],
            "ai_generation_notes": "Use real demo video for this movement.",
            "risk_notes": "High deformation risk: AI can create impossible split/merge states.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Split/merge state changes product structure and must be filmed or verified.",
            ),
        },
        {
            "beat": "proof_or_reason",
            "duration_seconds": 5,
            "shot_category": "product_truth",
            "visual": "Breathing light effect or gradient light effect close-up on the soft pink cable without changing connector structure.",
            "voiceover": "If the light effect is shown, keep it exactly as the real product shows it.",
            "on_screen_text": "Verify light effect",
            "product_visibility": "high",
            "props": ["real product", "light effect close-up"],
            "ai_generation_notes": "Use real light-effect footage or high-risk verification.",
            "risk_notes": "High deformation risk: AI may invent LED locations, colors, or impossible charging states.",
            "source_strategy": source_strategy(
                "real_shot",
                "real_shot",
                False,
                "exact",
                "high",
                "high",
                "high",
                "Lighting state is a product fact and can be misrepresented by AI.",
            ),
        },
        {
            "beat": "cta",
            "duration_seconds": 5,
            "shot_category": "trust_building",
            "visual": "Creator reaction or background scene with phone and desk; no detailed product structure is visible.",
            "voiceover": "Before using the shot, verify the connectors match your device.",
            "on_screen_text": "Verify connector fit",
            "product_visibility": "low",
            "props": ["creator hand", "desk background", "phone"],
            "ai_generation_notes": "AI can generate the reaction or background scene; do not present it as a real buyer testimonial.",
            "risk_notes": "Do not show packaging claims, fake ratings, or unsupported fast charging claims.",
            "source_strategy": source_strategy(
                "ai_generated_ok",
                "stock_or_broll",
                True,
                "low",
                "low",
                "medium",
                "medium",
                "The shot carries attention and context, not product connector facts.",
            ),
        },
    ]


def build_storyboard(scripts: list[dict[str, Any]], product_input: dict[str, Any]) -> list[dict[str, Any]]:
    profile = get_product_fidelity_profile(product_input)
    template_builder = cable_shot_templates if is_charging_cable_profile(profile) else shot_templates
    shots: list[dict[str, Any]] = []
    for script in scripts:
        for index, template in enumerate(template_builder(script["duration_seconds"]), start=1):
            source = dict(template["source_strategy"])
            shot = {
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
                "source_strategy": source,
                "review_status": "draft",
            }
            apply_profile_source_strategy(shot, profile)
            shots.append(
                shot
            )
    return shots


def reference_assets_for_shot(shot: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    source = shot["source_strategy"]["recommended_source"]
    visibility = shot["product_visibility"]
    product_fact_visible = source in {"ai_trial", "ai_background_with_real_product"} or (
        visibility in {"medium", "high"} and not is_background_or_reaction_shot(shot)
    )
    requires_reference = source in {"ai_trial", "ai_background_with_real_product"} or product_fact_visible
    matched_assets = profile_reference_assets_for_shot(shot, profile) if requires_reference else []
    views: list[str]
    if not requires_reference:
        views = []
    elif visibility == "high":
        views = ["front", "close_up", "in_hand", "in_use"]
    elif visibility == "medium":
        views = ["front", "in_use"]
    else:
        views = []
    if "packaging" in shot["visual"].lower():
        views.append("packaging")
    if "attach" in shot["visual"].lower() or "clip" in shot["visual"].lower():
        views.append("connector")
    for asset in matched_assets:
        view = str(asset.get("view", "")).strip()
        if view and view not in views:
            views.append(view)
    return {
        "required_product_reference": bool(requires_reference),
        "preferred_reference_views": sorted(set(views), key=views.index) if views else [],
        "reference_notes": "Use real product reference assets to preserve product shape, parts, color, material, and scale."
        if requires_reference
        else "No product reference is required because the shot does not carry product facts.",
        "product_overlay_allowed": source == "ai_background_with_real_product" or shot["source_strategy"]["fallback_source"] == "product_photo_overlay",
        "matched_assets": matched_assets,
    }


def build_ai_video_prompts(storyboard: list[dict[str, Any]], product_input: dict[str, Any]) -> list[dict[str, Any]]:
    profile = get_product_fidelity_profile(product_input)
    forbidden_errors = profile_forbidden_errors(profile)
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
        if is_breathing_light_shot(shot):
            product_constraints.extend(light_review_requirements())
        product_constraints.extend(forbidden_errors)
        negative_prompt = (
            "no fake brand, no fake logo, no garbled packaging text, no changed connectors, no changed parts, "
            "no warped product, no extra features, no medical claim, no financial claim, no celebrity face, "
            "no copyrighted style imitation"
        )
        if is_breathing_light_shot(shot):
            negative_prompt += (
                ", no wrong light location, no wrong light color, no wrong breathing pattern, "
                "no whole cable neon tube, no fake device lighting, no impossible charging state"
            )
        if forbidden_errors:
            negative_prompt += ", " + ", ".join(forbidden_errors)
        prompts.append(
            {
                "prompt_id": f"{shot['shot_id']}-prompt",
                "shot_id": shot["shot_id"],
                "script_id": shot["script_id"],
                "angle_id": shot["angle_id"],
                "recommended_source": source,
                "subject": f"{product_input['product']['name']} and a realistic TikTok UGC scene"
                if shot["product_visibility"] != "none"
                else "TikTok UGC context moment without product detail",
                "scene": shot["visual"],
                "camera": "Vertical 9:16 mobile UGC framing, natural handheld feel, product kept readable when visible.",
                "action": shot["voiceover"],
                "lighting": "Soft natural room light, no dramatic product-altering reflections.",
                "product_constraints": product_constraints,
                "forbidden_visual_errors": forbidden_errors,
                "negative_prompt": negative_prompt,
                "duration": shot["duration_seconds"],
                "product_fidelity_warning": f"Requires {fidelity} product fidelity; reject the result if the product changes shape, parts, color, material, connector placement, or implied function.",
                "must_match_reference_product": shot["product_visibility"] != "none",
                "do_not_change_shape": True,
                "do_not_change_connectors_or_parts": True,
                "do_not_invent_brand_or_claims": True,
                "human_review_required": True,
                "reference_assets": reference_assets_for_shot(shot, profile),
                "ai_trial_review_checklist": AI_TRIAL_REVIEW_CHECKLIST,
                "review_status": "draft",
            }
        )
    return prompts


def suggested_shooting_requirements_for_shot(shot: dict[str, Any]) -> dict[str, Any]:
    text = shot_text(shot, ("visual", "risk_notes", "ai_generation_notes", "props"))
    if is_breathing_light_shot(shot):
        return {
            "camera_angle": "Locked close-up or slight macro angle on the real light area.",
            "framing": "Keep the cable color, light location, and surrounding connector structure visible in one stable frame.",
            "action_to_capture": "Show the real breathing or gradient light pattern long enough to verify the cycle.",
            "must_show": "Correct light location, color, pattern, cable structure, and real charging context if any device is visible.",
            "avoid": "Avoid whole-cable neon effects, fake device lighting, hidden connector structure, and impossible charging states.",
            "notes": "Use the real product or real demo footage; do not rely on AI for the light-state proof shot.",
        }
    if any(term in text for term in ("plugging into phone", "phone charging port", "plug the device-side")):
        return {
            "camera_angle": "Over-the-shoulder or side close-up of the phone port and cable head.",
            "framing": "Keep the hand, phone port, cable head, and final inserted state in frame.",
            "action_to_capture": "Capture the full plug-in motion from approach to seated connector.",
            "must_show": "Correct device-side head, one cable body, believable port alignment, and no impossible charging state.",
            "avoid": "Avoid hiding the connector, swapping connector types mid-shot, or implying unsupported compatibility.",
            "notes": "Use real footage; this is a product-truth action shot.",
        }
    if any(term in text for term in ("plugging into charger", "charger block", "plug the charger-side")):
        return {
            "camera_angle": "Side close-up of the charger block port and cable head.",
            "framing": "Keep the charger port, charger-side head, hand, and final inserted state in frame.",
            "action_to_capture": "Capture the full plug-in motion from approach to seated connector.",
            "must_show": "Correct charger-side head, one cable body, believable port alignment, and no unsupported fast-charge claim.",
            "avoid": "Avoid changing USB-A/USB-C shape, hiding the insertion, or showing impossible charging states.",
            "notes": "Use real footage; this is a product-truth action shot.",
        }
    if any(term in text for term in ("split", "merge", "hand manipulation")):
        return {
            "camera_angle": "Top-down or 45-degree close-up on hands and cable heads.",
            "framing": "Keep both moving heads and the single cable body visible before, during, and after the motion.",
            "action_to_capture": "Show the connector heads splitting or merging without cuts that hide the state change.",
            "must_show": "Exactly two heads per relevant end, correct alignment, one cable body, and realistic hand motion.",
            "avoid": "Avoid extra heads, merged wrong ends, impossible adapters, warped fingers, or hidden motion.",
            "notes": "Use a real demo video or real shot fallback for this mechanism.",
        }
    if any(term in text for term in ("connector", "usb", "lightning", "all 4")):
        return {
            "camera_angle": "Stable macro or close-up at a slight angle that makes connector shapes readable.",
            "framing": "Keep the relevant cable end and both heads visible without cropping tips.",
            "action_to_capture": "Static hold or slow rotation only; no AI-generated connector action.",
            "must_show": "Correct connector count, connector types, side mapping, one cable body, and soft pink color.",
            "avoid": "Avoid extra connectors, wrong USB-A/USB-C/Lightning shapes, fake logos, or unreadable tips.",
            "notes": "Use real product close-ups for connector proof.",
        }
    return {
        "camera_angle": "Stable vertical UGC framing.",
        "framing": "Keep the real product visible at a believable size and avoid cropping important product facts.",
        "action_to_capture": "Capture the stated visual without adding unsupported product behavior.",
        "must_show": "Product shape, color, material, scale, and any visible parts accurately.",
        "avoid": "Avoid fake claims, fake packaging text, warped product shape, and misleading scale.",
        "notes": "Use real shot fallback if AI trial fails product fidelity review.",
    }


def build_real_shot_list(storyboard: list[dict[str, Any]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for shot in storyboard:
        strategy = shot["source_strategy"]
        product_fact_to_confirm = "product shape, part count, color, material, motion, and claim safety"
        visual_text = " ".join(str(shot.get(key, "")) for key in ("visual", "risk_notes", "ai_generation_notes")).lower()
        if any(term in visual_text for term in ("breathing light", "gradient light", "light effect")):
            product_fact_to_confirm = (
                "light location, light color, light pattern, cable color, cable structure, no whole-cable neon effect, "
                "no fake device lighting, and no impossible charging state"
            )
        elif any(term in visual_text for term in ("split", "merge")):
            product_fact_to_confirm = "split/merge state, connector count, connector alignment, and one-cable structure"
        elif any(term in visual_text for term in ("connector", "usb", "lightning")):
            product_fact_to_confirm = "connector count, connector type, cable count, and visible product structure"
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
                    "why_ai_can_deform": strategy["source_decision_reason"],
                    "why_real_or_fallback_needed": reason,
                    "product_fact_to_confirm": product_fact_to_confirm,
                    "suggested_shooting_requirements": suggested_shooting_requirements_for_shot(shot),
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


def has_text_terms(value: str, terms: tuple[str, ...]) -> bool:
    return any(term in value for term in terms)


def base_review_row(item_type: str, item_id: str, parent_id: str = "") -> dict[str, Any]:
    return {
        "item_type": item_type,
        "item_id": item_id,
        "parent_id": parent_id,
        "review_status": "draft",
        "review_scope": "",
        "product_accuracy": "",
        "claim_risk": "",
        "platform_risk": "",
        "ai_look_risk": "",
        "us_ugc_authenticity": "",
        "first_3s_strength": "",
        "product_visibility": "",
        "needs_edit_reason": "",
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
        "reference_asset_used": "",
        "critical_features_match": "",
        "connector_count_correct": "",
        "connector_type_correct": "",
        "charger_side_correct": "",
        "device_side_correct": "",
        "connector_side_mapping_correct": "",
        "cable_count_correct": "",
        "split_merge_state_correct": "",
        "light_effect_correct": "",
        "light_location_correct": "",
        "light_color_correct": "",
        "light_pattern_correct": "",
        "not_whole_cable_neon_tube": "",
        "not_fake_device_lighting": "",
        "impossible_charging_state_absent": "",
        "packaging_text_safe": "",
        "unsupported_claim_present": "",
        "product_overlay_needed": "",
        "fallback_decision": "",
        "reviewer_notes": "",
    }


def build_review_items(
    angles: list[dict[str, Any]],
    hooks: list[dict[str, Any]],
    scripts: list[dict[str, Any]],
    storyboard: list[dict[str, Any]],
    prompts: list[dict[str, Any]],
    real_shot_list: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for angle in angles:
        row = base_review_row("angle", angle["angle_id"])
        row.update({"review_scope": "content_review", "claim_risk": "medium", "platform_risk": "low", "claim_safe": ""})
        rows.append(row)
    for hook in hooks:
        row = base_review_row("hook", hook["hook_id"], hook["angle_id"])
        row.update({"review_scope": "content_review", "claim_risk": hook["risk_level"], "first_3s_strength": "", "claim_safe": ""})
        rows.append(row)
    for script in scripts:
        row = base_review_row("script", script["script_id"], script["angle_id"])
        row.update({"review_scope": "content_review", "claim_risk": "medium", "platform_risk": "medium", "claim_safe": ""})
        rows.append(row)
    for shot in storyboard:
        strategy = shot["source_strategy"]
        shot_review_text = shot_text(shot, ("visual", "voiceover", "on_screen_text", "ai_generation_notes", "risk_notes", "props"))
        row = base_review_row("shot", shot["shot_id"], shot["script_id"])
        row.update(
            {
                "review_scope": "product_fidelity_review",
                "product_visibility": shot["product_visibility"],
                "recommended_source": strategy["recommended_source"],
                "fallback_source": strategy["fallback_source"],
                "ai_trial_allowed": str(strategy["ai_trial_allowed"]).lower(),
                "product_fidelity_required": strategy["product_fidelity_required"],
                "deformation_risk": strategy["deformation_risk"],
                "product_fact_risk": strategy["product_fact_risk"],
                "trust_risk": strategy["trust_risk"],
                "reference_assets_ready": "false" if strategy["recommended_source"] in AI_PROMPT_SOURCES else "",
                "packaging_text_safe": "" if "packaging" in shot_review_text else "",
                "product_overlay_needed": "true" if strategy["recommended_source"] == "ai_background_with_real_product" or strategy["fallback_source"] == "product_photo_overlay" else "",
                "fallback_decision": fallback_decision_for_strategy(strategy),
            }
        )
        rows.append(row)
    for prompt in prompts:
        row = base_review_row("ai_prompt", prompt["prompt_id"], prompt["shot_id"])
        matching_reference = prompt["reference_assets"]["required_product_reference"]
        prompt_text = " ".join([prompt["scene"], prompt["action"], " ".join(prompt["product_constraints"])]).lower()
        row.update(
            {
                "review_scope": "product_fidelity_review",
                "product_visibility": "requires_reference" if matching_reference else "none",
                "recommended_source": prompt["recommended_source"],
                "ai_trial_allowed": "true",
                "product_fidelity_required": "high" if matching_reference else "none",
                "deformation_risk": "medium" if matching_reference else "low",
                "product_fact_risk": "high" if matching_reference else "low",
                "trust_risk": "medium",
                "reference_assets_ready": "false" if matching_reference else "true",
                "reference_asset_used": "",
                "packaging_text_safe": "" if "packaging" in prompt_text else "",
                "product_overlay_needed": "true" if prompt["reference_assets"]["product_overlay_allowed"] else "",
                "fallback_decision": "regenerate_ai" if prompt["recommended_source"] == "ai_generated_ok" else "use_product_photo_overlay",
            }
        )
        rows.append(row)
    for item in real_shot_list:
        item_text = " ".join([item["visual"], item["product_fact_to_confirm"], item["source_decision_reason"]]).lower()
        row = base_review_row("real_shot_item", item["real_shot_item_id"], item["shot_id"])
        row.update(
            {
                "review_scope": "product_fidelity_review",
                "product_visibility": "real_shot_required",
                "recommended_source": "real_shot",
                "fallback_source": "real_shot" if item["real_shot_role"] == "fallback_real_shot" else "",
                "ai_trial_allowed": "false",
                "product_fidelity_required": item["product_fidelity_required"],
                "deformation_risk": item["deformation_risk"],
                "product_fact_risk": "high" if item["deformation_risk"] == "high" else "medium",
                "trust_risk": "high" if item["deformation_risk"] == "high" else "medium",
                "reference_assets_ready": "false",
                "fallback_decision": "use_real_shot",
                "packaging_text_safe": "" if "packaging" in item_text else "",
            }
        )
        rows.append(row)
    return rows


def build_production_run(
    product_input: dict[str, Any],
    input_path: Path,
    run_id: str,
    keep_debug_artifacts: bool = False,
) -> dict[str, Any]:
    product = product_input["product"]
    market = product_input["market"]
    production = product_input["production"]
    review = product_input["review"]
    brief = build_brief(product_input)
    angles = build_creative_angles(product_input)
    hooks = build_hooks(angles)
    scripts = build_ugc_scripts(angles)
    storyboard = build_storyboard(scripts, product_input)
    prompts = build_ai_video_prompts(storyboard, product_input)
    real_shot_list = build_real_shot_list(storyboard)
    hybrid_edit_plan = build_hybrid_edit_plan(storyboard)
    review_items = build_review_items(angles, hooks, scripts, storyboard, prompts, real_shot_list)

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
        "output_directory": output_directory_contract(run_id, keep_debug_artifacts),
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
        "product_fidelity_profile": get_product_fidelity_profile(product_input),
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
                f"- Matched reference assets: {', '.join(asset.get('asset_id', '') for asset in reference.get('matched_assets', [])) if reference.get('matched_assets') else 'none'}",
                f"- Human review required: {prompt['human_review_required']}",
                f"- Product fidelity warning: {prompt['product_fidelity_warning']}",
                f"- Forbidden visual errors: {' '.join(prompt.get('forbidden_visual_errors', [])) if prompt.get('forbidden_visual_errors') else 'none'}",
                "",
                "Prompt:",
                "",
                f"Subject: {prompt['subject']}",
                f"Scene: {prompt['scene']}",
                f"Camera: {prompt['camera']}",
                f"Action: {prompt['action']}",
                f"Lighting: {prompt['lighting']}",
                f"Product constraints: {' '.join(prompt['product_constraints'])}",
                f"Forbidden visual errors: {' '.join(prompt.get('forbidden_visual_errors', [])) if prompt.get('forbidden_visual_errors') else 'none'}",
                f"Negative prompt: {prompt['negative_prompt']}",
                "",
            ]
        )
    return "\n".join(lines)


def render_real_shot_list(items: list[dict[str, Any]]) -> str:
    lines = ["# Real Shot List", ""]
    for item in items:
        shooting = item["suggested_shooting_requirements"]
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
                f"- Why AI can deform this: {item['why_ai_can_deform']}",
                f"- Why real/fallback/verification is needed: {item['why_real_or_fallback_needed']}",
                f"- Product fact to confirm: {item['product_fact_to_confirm']}",
                f"- Camera angle: {shooting['camera_angle']}",
                f"- Framing: {shooting['framing']}",
                f"- Action to capture: {shooting['action_to_capture']}",
                f"- Must show: {shooting['must_show']}",
                f"- Avoid: {shooting['avoid']}",
                f"- Notes: {shooting['notes']}",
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


def classify_shot_for_team(text: str) -> dict[str, str]:
    lower = text.lower()
    if any(term in lower for term in ("breathing light", "gradient light", "light effect", "led")):
        return {
            "shot_name": "LED/呼吸灯真实近景",
            "purpose": "证明灯效位置、颜色、节奏真实，不让 AI 乱生成灯效。",
            "must_show": "灯效位置正确、颜色正确、节奏正确、线材结构不变。",
            "avoid": "不要整根线变霓虹管，不要手机或充电器假发光，不要暗示不存在的充电状态。",
            "review_focus": "light_location_correct; light_color_correct; light_pattern_correct; not_whole_cable_neon_tube",
        }
    if any(term in lower for term in ("plug the device-side", "phone charging port", "plugging into phone")):
        return {
            "shot_name": "插入手机真实动作",
            "purpose": "证明设备端接口动作真实，避免 AI 生成错误接口或不可能插入状态。",
            "must_show": "手机接口、线头、插入前后状态、手部动作完整可见。",
            "avoid": "不要遮挡接口，不要中途变接口，不要暗示不支持的兼容性或充电速度。",
            "review_focus": "device_side_correct; connector_type_correct; impossible_charging_state_absent",
        }
    if any(term in lower for term in ("plug the charger-side", "wall charger", "charger block", "plugging into charger")):
        return {
            "shot_name": "插入充电器真实动作",
            "purpose": "证明充电器侧 USB-A/USB-C 接口真实，不把接口类型拍错。",
            "must_show": "充电器接口、线头、插入前后状态、手部动作完整可见。",
            "avoid": "不要把 USB-A 变 USB-C，不要遮挡插入动作，不要说 240W 已验证。",
            "review_focus": "charger_side_correct; connector_type_correct; unsupported_claim_present",
        }
    if any(term in lower for term in ("split", "merge", "hand manipulation", "assembly", "disassembly")):
        return {
            "shot_name": "接口组合/拆分真实动作",
            "purpose": "证明接口结构和动作真实，不让 AI 生成多余接口或错误合体结构。",
            "must_show": "接口动作前、中、后状态，接口数量正确，线体结构不变。",
            "avoid": "不要出现额外接口、错误合并、手指异常、动作被剪掉。",
            "review_focus": "split_merge_state_correct; connector_count_correct; product_motion_ok",
        }
    if any(term in lower for term in ("connector", "usb", "lightning", "all 4")):
        return {
            "shot_name": "接口类型真实近景",
            "purpose": "证明 USB-A、USB-C、Lightning 等接口类型和数量真实。",
            "must_show": "接口数量、接口类型、接口位置、线材数量清楚可辨。",
            "avoid": "不要多接口、少接口、接口类型错误、接口尖端被裁切。",
            "review_focus": "connector_count_correct; connector_type_correct; connector_side_mapping_correct",
        }
    return {
        "shot_name": "产品展示/信任镜头",
        "purpose": "展示真实产品外观、颜色、比例或套装价值。",
        "must_show": "产品形状、颜色、材质、比例正确。",
        "avoid": "不要变形、不要伪造包装文字、不要加入未经验证卖点。",
        "review_focus": "product_shape_ok; product_color_ok; claim_safe",
    }


REVIEW_FOCUS_LABELS = {
    "light_location_correct": "灯效位置正确",
    "light_color_correct": "灯效颜色正确",
    "light_pattern_correct": "灯效节奏正确",
    "not_whole_cable_neon_tube": "不能把整根线生成霓虹管",
    "device_side_correct": "设备端接口正确",
    "connector_type_correct": "接口类型正确",
    "impossible_charging_state_absent": "不能出现不可能的充电状态",
    "charger_side_correct": "充电器端接口正确",
    "unsupported_claim_present": "检查是否出现未证实卖点",
    "split_merge_state_correct": "分合状态正确",
    "connector_count_correct": "接口数量正确",
    "product_motion_ok": "产品动作真实",
    "connector_side_mapping_correct": "两端接口对应关系正确",
    "product_shape_ok": "产品形状一致",
    "product_color_ok": "产品颜色一致",
    "claim_safe": "卖点表达安全",
}


ASSET_TYPE_LABELS = {
    "product_photo": "产品图",
    "packaging_photo": "包装图",
    "connector_closeup": "接口近景图",
    "in_hand_photo": "手持实拍图",
    "demo_video": "演示视频",
    "product_diagram": "产品结构/说明图",
    "other": "其他素材",
}


ASSET_USE_LABELS = {
    "product overview": "产品整体外观参考",
    "4-pack verification": "4 件套/多色套装核对",
    "color verification": "颜色核对",
    "AI background with real product reference": "AI 背景 + 真实产品参考",
    "connector mapping verification": "接口对应关系核对",
    "forbidden visual errors": "禁止生成错误核对",
    "claim guardrails": "卖点风险边界",
    "connector close-up": "接口近景参考",
    "static product display": "静态产品展示",
    "AI trial reference": "AI 试生成参考",
    "product overlay": "真实产品图叠加",
    "high-risk connector action planning": "高风险接口动作规划",
    "real shot fallback": "实拍兜底",
    "human review checklist": "人工审核清单",
    "single-color product display": "单色产品展示",
    "variant color verification": "颜色变体核对",
    "scale verification": "尺寸/比例核对",
    "real shot requirement": "必须实拍参考",
    "handheld scale verification": "手持比例核对",
    "trust-building real reference": "建立信任的真实参考",
    "product overlay planning": "产品叠加方案参考",
    "cable count verification": "线材数量核对",
    "connector type verification": "接口类型核对",
    "AI prompt reference": "AI 生成参考",
    "split merge verification": "接口分合状态核对",
    "motion reference": "动作参考",
    "light effect verification": "灯效核对",
    "packaging verification": "包装核对",
    "label text verification": "包装/标签文字核对",
}


def team_review_focus(value: str) -> str:
    labels = []
    for item in value.split(";"):
        key = item.strip()
        if not key:
            continue
        labels.append(REVIEW_FOCUS_LABELS.get(key, key))
    return "；".join(labels)


def team_asset_type_label(asset_type: str) -> str:
    return ASSET_TYPE_LABELS.get(asset_type, "其他素材")


def team_asset_use_for(use_for_items: list[str]) -> str:
    labels = [ASSET_USE_LABELS.get(item, item) for item in use_for_items]
    return "；".join(labels)


def team_asset_note(asset: dict[str, Any], asset_type: str, use_for_items: list[str]) -> str:
    text = " ".join(
        [
            str(asset.get("notes", "")),
            " ".join(use_for_items),
            asset_type,
        ]
    ).lower()
    if "240w" in text or "wattage" in text or "claim" in text:
        return "图中如含 240W、功率、快充等文案，只能作为待验证信息，不要直接当正式卖点。"
    if "testimonial" in text or "buyer" in text or "review" in text:
        return "只作为内部产品参考，不要当作买家证言、用户评价或效果承诺使用。"
    if any(term in text for term in ("assembly", "disassembly", "plug", "connector action", "split", "merge")):
        return "拆装、分合、插拔动作属于高变形风险，优先实拍，并保留实拍兜底。"
    if "light effect" in text or "breathing light" in text or "gradient light" in text:
        return "灯效位置、颜色、节奏必须以真实素材为准；不要让 AI 把整根线做成发光管。"
    if "connector" in text:
        return "用于核对接口数量、类型、位置和两端对应关系；不要复制未验证卖点。"
    if "color" in text or "sku" in text or asset_type == "product_photo":
        return "用于核对产品颜色、外观、套装数量和真实产品叠加效果。"
    if asset_type == "packaging_photo":
        return "用于核对包装外观和文字；包装文字不清楚时不要让 AI 自动补字。"
    return "用于内部素材定位和拍前/剪前人工确认。"


def selected_real_shot_rows(run: dict[str, Any], limit: int = 7) -> list[dict[str, Any]]:
    priority_terms = (
        "all 4",
        "connector close-up",
        "split",
        "merge",
        "plug the device-side",
        "phone charging port",
        "plug the charger-side",
        "wall charger",
        "breathing light",
        "gradient light",
        "light effect",
    )
    candidates = [
        item
        for item in run["real_shot_list"]
        if item["real_shot_role"] == "primary_real_shot"
    ]
    def score(item: dict[str, Any]) -> tuple[int, str]:
        text = " ".join(str(item.get(key, "")) for key in ("visual", "source_decision_reason", "product_fact_to_confirm")).lower()
        matched = [index for index, term in enumerate(priority_terms) if term in text]
        return (min(matched) if matched else 999, item["shot_id"])

    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in sorted(candidates, key=score):
        if item["shot_id"] in seen:
            continue
        seen.add(item["shot_id"])
        selected.append(item)
        if len(selected) >= limit:
            break
    return selected


def render_team_production_brief(run: dict[str, Any]) -> str:
    brief = run["production_brief"]
    risky_claims = brief["risky_claims"] + brief["banned_claims"]
    return "\n".join(
        [
            f"# 团队试产 Brief：{run['product']['name']}",
            "",
            "## 核心目的",
            "",
            "把这个 TikTok Shop 商品整理成中国团队能直接执行的一版 UGC 试产生产单。当前阶段只回答三件事：团队能拍什么，AI 能生成什么，人工审核要卡住什么。",
            "",
            "## 本次主线",
            "",
            "- 先做 15 秒试产版本，不执行完整大 run。",
            "- 团队交付中文为主；AI prompt 正文、英文口播、英文字幕和视频内英文文案可以保留英文。",
            "- Product Fidelity First：产品结构、接口、颜色、灯效、包装、尺寸不能被 AI 生成错。",
            "",
            "## 商品事实",
            "",
            f"- 商品：{brief['product_summary']['name']}",
            f"- 类目：{brief['product_summary']['category']}",
            f"- 定位：{brief['product_summary']['positioning']}",
            f"- 目标人群：{brief['target_audience']}",
            "",
            "## 可以先讲的卖点",
            "",
            *md_list(brief["core_selling_points"]),
            "",
            "## 禁止直接当正式卖点的内容",
            "",
            *md_list(risky_claims),
            "",
            "## 团队分工",
            "",
            "| 角色 | 先看文件 | 要做什么 |",
            "|---|---|---|",
            "| 负责人/运营 | `00_team_production_brief.md`, `06_claim_guardrails.md` | 定主线、删掉无证据 claim、确认试产范围 |",
            "| 拍摄同事 | `02_shooting_list.csv` | 只拍真实产品事实和高风险动作 |",
            "| AI 同事 | `03_ai_prompt_queue.md` | 只生成背景、氛围、低风险静态展示 |",
            "| 审核同事 | `05_review_checklist.csv` | 卡住接口错误、产品变形、灯效错误、claim 违规 |",
            "| 剪辑同事 | `01_15s_pilot_script.md` | 按 15 秒块剪，不要打开完整 45 shot 明细 |",
            "",
        ]
    )


def render_15s_pilot_script(run: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# 15 秒试产脚本：{run['product']['name']}",
            "",
            "这不是完整脚本库，只是第一版试产执行脚本。先把这一版跑通，再决定是否扩展 30 秒版本。",
            "",
            "| 时间 | 模块 | 来源 | 负责人 | 画面 | 英文口播/字幕建议 | 审核卡点 |",
            "|---:|---|---|---|---|---|---|",
            "| 0-2s | 痛点开场 | AI 背景或通用 b-roll | AI 同事 | 桌面/旅行包里有多根线，先不展示产品细节 | \"Still carrying different cables for every setup?\" | 不出现产品事实，不需要产品参考图 |",
            "| 2-4s | 产品全貌 | 实拍或真实产品图 overlay | 拍摄/剪辑 | 展示套装或核心产品外观，突出一套解决多接口场景 | \"One cable set for common USB-A, USB-C, and Lightning setups.\" | 产品数量、颜色、线材结构不能错 |",
            "| 4-7s | 接口真实近景 | 实拍 | 拍摄同事 | USB-A、USB-C、Lightning 等接口近景 | \"The connector details are the part we need to show clearly.\" | 接口数量、类型、位置必须正确 |",
            "| 7-10s | 真实使用动作 | 实拍 | 拍摄同事 | 插手机、插充电器或连接动作 | \"Match the right side to your charger and device.\" | 不展示不可能插入状态，不暗示未经验证兼容性 |",
            "| 10-12s | 灯效/细节证明 | 实拍 | 拍摄同事 | LED/呼吸灯或透明接口结构真实近景 | \"If we show the light, it has to be the real light.\" | 灯效位置、颜色、节奏正确，不能整根线发光 |",
            "| 12-15s | CTA 收尾 | 实拍或真实产品 overlay | 剪辑同事 | 产品回到桌面/旅行包，干净收尾 | \"One set, fewer loose cables. Check your device fit before use.\" | 不说 240W 已验证、认证、极速充电 |",
            "",
            "## 本版不要做",
            "",
            "- 不做完整 45 shot。",
            "- 不让 AI 生成接口近景、插入动作、接口拆装、真实灯效。",
            "- 不使用 240W、0-80%、认证、万能兼容、游戏不断电等未经证据验证的表达。",
            "",
        ]
    )


def build_shooting_rows(run: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(selected_real_shot_rows(run), start=1):
        text = " ".join(str(item.get(key, "")) for key in ("visual", "source_decision_reason", "product_fact_to_confirm"))
        classification = classify_shot_for_team(text)
        rows.append(
            {
                "优先级": "P0" if index <= 5 else "P1",
                "镜头名称": classification["shot_name"],
                "来源策略": "必须实拍",
                "建议时长": "2-3s",
                "拍摄目的": classification["purpose"],
                "必须拍清楚": classification["must_show"],
                "避免": classification["avoid"],
                "对应 shot_id": item["shot_id"],
                "审核重点": team_review_focus(classification["review_focus"]),
            }
        )
    return rows


def selected_ai_prompts(run: dict[str, Any]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    limits = {"ai_generated_ok": 2, "ai_background_with_real_product": 2, "ai_trial": 1}
    counts = {key: 0 for key in limits}
    for prompt in run["ai_video_prompts"]:
        source = prompt["recommended_source"]
        if source not in limits or counts[source] >= limits[source]:
            continue
        selected.append(prompt)
        counts[source] += 1
    return selected


def render_ai_prompt_queue(run: dict[str, Any]) -> str:
    lines = [
        "# AI Prompt 队列",
        "",
        "只跑下面这些低风险或可控镜头。不要把完整 AI prompt 明细全部丢给同事执行。",
        "",
        "## 全局规则",
        "",
        "- 中文说明给团队看。",
        "- Prompt 正文保留英文，方便复制到 Seedance/即梦等工具。",
        "- 背景/痛点镜头不承载产品事实，可以不带产品参考图。",
        "- 产品可见镜头必须用真实产品图或 overlay 约束。",
        "- 接口近景、插入动作、接口拆装、灯效证明不要交给 AI 硬生成。",
        "",
    ]
    for index, prompt in enumerate(selected_ai_prompts(run), start=1):
        reference = prompt["reference_assets"]
        matched_assets = reference.get("matched_assets") or []
        matched = ", ".join(str(asset.get("asset_id", "")) for asset in matched_assets) if matched_assets else "不需要"
        lines.extend(
            [
                f"## AI-{index:02d} {prompt['recommended_source']}",
                "",
                f"- 对应 shot_id：`{prompt['shot_id']}`",
                f"- 是否需要产品参考图：{'是' if reference['required_product_reference'] else '否'}",
                f"- 是否允许真实产品图 overlay：{'是' if reference['product_overlay_allowed'] else '否'}",
                f"- 建议参考素材：{matched}",
                f"- 人工审核：{'必须审核' if prompt['human_review_required'] else '可选'}",
                "",
                "英文 prompt 正文：",
                "",
                "```text",
                f"Subject: {prompt['subject']}",
                f"Scene: {prompt['scene']}",
                f"Camera: {prompt['camera']}",
                f"Action: {prompt['action']}",
                f"Lighting: {prompt['lighting']}",
                f"Product constraints: {' '.join(prompt['product_constraints'])}",
                f"Negative prompt: {prompt['negative_prompt']}",
                "```",
                "",
                "使用条件：如果生成结果改变产品形状、颜色、接口、灯效、包装文字或暗示未经验证 claim，直接退回 `use_real_shot` 或 `use_product_photo_overlay`。",
                "",
            ]
        )
    return "\n".join(lines)


def build_asset_classification_rows(run: dict[str, Any]) -> list[dict[str, Any]]:
    profile = run["product_fidelity_profile"]
    rows: list[dict[str, Any]] = []
    for asset in profile.get("reference_assets", []):
        asset_type = str(asset.get("asset_type", "other"))
        use_for_items = [str(item) for item in asset.get("use_for", [])]
        rows.append(
            {
                "素材ID": asset.get("asset_id", ""),
                "分类": team_asset_type_label(asset_type),
                "文件路径": asset.get("file_path", ""),
                "可用状态": "可用-拍前/剪前再人工确认",
                "最适合用途": team_asset_use_for(use_for_items),
                "执行备注": team_asset_note(asset, asset_type, use_for_items),
            }
        )
    return rows


def build_review_checklist_rows() -> list[dict[str, str]]:
    return [
        {
            "审核项": "卖点/claim",
            "负责人": "运营/合规",
            "必须确认": "240W、快充、认证、兼容性等是否有证据。",
            "不通过就": "改成中性表达或删除。",
        },
        {
            "审核项": "接口数量和类型",
            "负责人": "产品/拍摄审核",
            "必须确认": "USB-A、USB-C、Lightning 等接口数量、类型、位置正确。",
            "不通过就": "使用实拍替换，禁止 AI 版本上线。",
        },
        {
            "审核项": "产品颜色和套装数量",
            "负责人": "产品/剪辑审核",
            "必须确认": "颜色、套装数量、线材数量和真实素材一致。",
            "不通过就": "改用真实产品图 overlay 或重拍。",
        },
        {
            "审核项": "插入动作",
            "负责人": "拍摄审核",
            "必须确认": "插手机/插充电器动作真实，接口匹配。",
            "不通过就": "重拍真实动作。",
        },
        {
            "审核项": "灯效",
            "负责人": "产品/拍摄审核",
            "必须确认": "灯的位置、颜色、节奏真实，不是整根线发光。",
            "不通过就": "使用真实灯效镜头。",
        },
        {
            "审核项": "AI 背景",
            "负责人": "AI 同事/剪辑审核",
            "必须确认": "AI 背景没有编造产品、包装、品牌、认证或接口。",
            "不通过就": "重新生成或只保留背景。",
        },
        {
            "审核项": "最终剪辑",
            "负责人": "负责人/剪辑",
            "必须确认": "高风险产品事实都来自实拍或真实产品图。",
            "不通过就": "替换镜头后再导出。",
        },
    ]


def render_claim_guardrails(run: dict[str, Any]) -> str:
    brief = run["production_brief"]
    risky_claims = brief["risky_claims"] + brief["banned_claims"]
    lines = [
        "# 禁用 Claim 和安全表达",
        "",
        "这份文件给运营、拍摄、AI 和剪辑共用。没有证据的卖点不要写进口播、字幕、画面文字或 AI prompt。",
        "",
        "## 可以优先使用的安全表达",
        "",
        "- 4-in-1 cable set",
        "- for common USB-A, USB-C, and Lightning setups",
        "- helps reduce loose cables",
        "- check your device and charger fit before use",
        "- product details shown with real product references",
        "",
        "## 禁止直接使用的表达",
        "",
        *md_list(risky_claims),
        "",
        "## 画面也不能暗示",
        "",
        "- 不要展示不可能的多设备同时充电状态。",
        "- 不要让整根线发光成霓虹管。",
        "- 不要给手机、电脑、充电器加假灯效。",
        "- 不要生成不存在的包装文字、品牌名、认证标志。",
        "- 不要把线材生成成充电宝、扩展坞、转接站或其它商品。",
        "",
    ]
    return "\n".join(lines)


def render_team_root_readme(run: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# UGC 试产生产包：{run['product']['name']}",
            "",
            "这个目录已经按中国团队执行方式收敛。第一次打开时，只需要看 `team_handoff`。",
            "",
            "## 先看这里",
            "",
            "- `team_handoff/00_team_production_brief.md`：本次试产主线和团队分工。",
            "- `team_handoff/01_15s_pilot_script.md`：第一版 15 秒试产脚本。",
            "- `team_handoff/02_shooting_list.csv`：拍摄同事执行清单。",
            "- `team_handoff/03_ai_prompt_queue.md`：AI 同事执行清单，中文说明 + 英文 prompt 正文。",
            "- `team_handoff/04_asset_classification.csv`：素材分类和用途。",
            "- `team_handoff/05_review_checklist.csv`：人工审核卡点。",
            "- `team_handoff/06_claim_guardrails.md`：禁用 claim 和安全表达。",
            "",
            "## 不要先打开这里",
            "",
            "`machine_artifacts` 是程序留存和调试数据，包含完整 JSON、CSV 和可追溯结构。团队成员日常执行不需要先看。",
            "",
            "## 当前边界",
            "",
            "- 不接 LLM/API。",
            "- 不生成视频。",
            "- 不自动发布。",
            "- 不评价爆款潜力。",
            "- 只解决：团队能拍什么、AI 能生成什么、人工审核要卡住什么。",
            "",
        ]
    )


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
            "6. Replace placeholder `reference_assets.file_path` values with real product photos, connector close-ups, packaging photos, demo videos, or diagrams when available; this step does not check whether those placeholder files exist.",
            "",
            "## Product Fidelity First",
            "",
            "The core risk is not AI use itself. The core risk is product deformation: wrong structure, wrong parts, wrong scale, wrong material, wrong packaging text, wrong lights, or invented product functions.",
            "",
            "Every storyboard shot has a `source_strategy`. AI-trial shots must pass human review before use. High deformation risk shots must have a real-shot fallback or be real-shot primary.",
            "",
            "## Review Scope",
            "",
            "`human_review_sheet.csv` uses `review_scope` to reduce review noise.",
            "",
            "- `content_review`: angle, hook, and script rows. Review claim safety, platform risk, authenticity, and first-3-second strength.",
            "- `product_fidelity_review`: shot, ai_prompt, and real_shot_item rows. Review product shape, connector side mapping, cable count, color, material, motion, light effect, reference asset usage, and fallback decisions.",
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
            "- product_fidelity_profile influences source_strategy, ai_video_prompts, real_shot_list, and human_review_sheet.",
            "- AI-trial shots have product fidelity review requirements.",
            "- High deformation risk shots have fallback coverage and real-world verification reasons.",
            "- The review sheet can guide humans to reject AI outputs that deform the product.",
            "",
        ]
    )


def create_run(
    product_input: dict[str, Any],
    input_path: Path,
    output_root: Path,
    run_id: str,
    force: bool,
    language: str = DEFAULT_LANGUAGE,
    output_profile: str = DEFAULT_OUTPUT_PROFILE,
    keep_debug_artifacts: bool = False,
) -> Path:
    errors = validate_product_input(product_input)
    if errors:
        raise InputError("Invalid product_input:\n- " + "\n- ".join(errors))

    run_dir = output_root / run_id
    safe_reset_dir(run_dir, output_root, force)
    for subdir in RUN_SUBDIRS:
        (run_dir / subdir).mkdir(parents=True, exist_ok=True)

    run = build_production_run(product_input, input_path, run_id, keep_debug_artifacts)
    generated_files = list(RUN_FILES)
    if keep_debug_artifacts:
        generated_files.extend(DEBUG_MARKDOWN_FILES)
    manifest = {
        "run_id": run_id,
        "created_at": run["created_at"],
        "generator": "scripts/generate_production_run.py",
        "language": language,
        "output_profile": output_profile,
        "keep_debug_artifacts": keep_debug_artifacts,
        "files": generated_files,
        "directories": [str(path).replace("\\", "/") for path in RUN_SUBDIRS],
        "non_goals": run["non_goals"],
    }

    write_json(run_dir / "input" / "product_input.json", product_input)
    machine_dir = run_dir / "machine_artifacts"
    write_json(machine_dir / "production_run.json", run)
    write_json(machine_dir / "run_manifest.json", manifest)
    write_json(machine_dir / "creative_angles.json", run["creative_angles"])
    write_json(machine_dir / "hooks.json", run["hooks"])
    write_json(machine_dir / "ugc_scripts.json", run["ugc_scripts"])
    write_json(machine_dir / "storyboard.json", run["storyboard"])
    write_json(machine_dir / "ai_video_prompts.json", run["ai_video_prompts"])
    write_json(machine_dir / "real_shot_list.json", run["real_shot_list"])
    write_json(machine_dir / "hybrid_edit_plan.json", run["hybrid_edit_plan"])
    write_csv(machine_dir / "human_review_sheet.csv", run["review_items"])

    handoff_dir = run_dir / "team_handoff"
    write_text(handoff_dir / "00_team_production_brief.md", render_team_production_brief(run))
    write_text(handoff_dir / "01_15s_pilot_script.md", render_15s_pilot_script(run))
    write_table_csv(
        handoff_dir / "02_shooting_list.csv",
        ["优先级", "镜头名称", "来源策略", "建议时长", "拍摄目的", "必须拍清楚", "避免", "对应 shot_id", "审核重点"],
        build_shooting_rows(run),
    )
    write_text(handoff_dir / "03_ai_prompt_queue.md", render_ai_prompt_queue(run))
    write_table_csv(
        handoff_dir / "04_asset_classification.csv",
        ["素材ID", "分类", "文件路径", "可用状态", "最适合用途", "执行备注"],
        build_asset_classification_rows(run),
    )
    write_table_csv(
        handoff_dir / "05_review_checklist.csv",
        ["审核项", "负责人", "必须确认", "不通过就"],
        build_review_checklist_rows(),
    )
    write_text(handoff_dir / "06_claim_guardrails.md", render_claim_guardrails(run))
    write_text(run_dir / "README.md", render_team_root_readme(run))

    if keep_debug_artifacts:
        debug_dir = machine_dir / "debug_markdown"
        write_text(debug_dir / "brief.md", render_brief(run))
        write_text(debug_dir / "creative_angles.md", render_angles(run["creative_angles"]))
        write_text(debug_dir / "hooks.md", render_hooks(run["hooks"]))
        write_text(debug_dir / "ugc_scripts.md", render_scripts(run["ugc_scripts"]))
        write_text(debug_dir / "storyboard.md", render_storyboard(run["storyboard"]))
        write_text(debug_dir / "ai_video_prompts.md", render_ai_prompts(run["ai_video_prompts"]))
        write_text(debug_dir / "real_shot_list.md", render_real_shot_list(run["real_shot_list"]))
        write_text(debug_dir / "hybrid_edit_plan.md", render_hybrid_edit_plan(run["hybrid_edit_plan"]))

    return run_dir


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a local production_run folder from a product_input JSON file.")
    parser.add_argument("--input", required=True, type=Path, help="Path to product_input JSON.")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT, help="Directory that stores run folders.")
    parser.add_argument("--run-id", help="Optional deterministic run id. Defaults to timestamp plus product slug.")
    parser.add_argument("--force", action="store_true", help="Replace an existing run folder under the output root.")
    parser.add_argument("--language", default=DEFAULT_LANGUAGE, choices=("zh-CN",), help="Team-facing output language.")
    parser.add_argument("--output-profile", default=DEFAULT_OUTPUT_PROFILE, choices=("team_minimal",), help="Output package profile.")
    parser.add_argument("--keep-debug-artifacts", action="store_true", help="Also write full Markdown debug artifacts under machine_artifacts/debug_markdown.")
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
        run_dir = create_run(
            product_input,
            input_path,
            output_root,
            run_id,
            args.force,
            args.language,
            args.output_profile,
            args.keep_debug_artifacts,
        )
    except InputError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(f"Generated production_run: {run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
