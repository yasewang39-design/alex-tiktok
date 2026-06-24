#!/usr/bin/env python3
from __future__ import annotations

import argparse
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
    "input/product_input.json",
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


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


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
            {"path": f"{root}/assets/source", "purpose": "Manual source assets for later phases."},
            {"path": f"{root}/work", "purpose": "Intermediate drafts, prompts, and notes for later phases."},
            {"path": f"{root}/review", "purpose": "Human review notes and approval records."},
            {"path": f"{root}/exports", "purpose": "Final shareable artifacts created by later phases."},
        ],
        "files": [
            {"path": f"{root}/{file_path}", "status": "generated"} for file_path in RUN_FILES
        ],
    }


def build_production_run(product_input: dict[str, Any], input_path: Path, run_id: str, run_dir: Path) -> dict[str, Any]:
    product = product_input["product"]
    market = product_input["market"]
    content = product_input["content"]
    production = product_input["production"]
    review = product_input["review"]
    angles = content.get("content_angles", [])
    primary_angle = angles[0] if angles else {}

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
            "objective": f"Create a local production planning package for {product['name']}.",
            "audience": content["audience"],
            "target_customer": market["target_customer"],
            "format": {
                "aspect_ratio": production["format"],
                "resolution": production["resolution"],
                "duration_seconds": production["duration_seconds"],
                "language": production["language"],
            },
            "primary_angle": primary_angle,
            "supporting_angles": angles[1:],
            "pain_points": content.get("primary_pain_points", []),
            "proof_points": content.get("proof_points", []),
            "claim_guardrails": content.get("claim_guardrails", []),
            "asset_requirements": production.get("asset_requirements", []),
        },
        "manual_review": {
            "required": bool(review.get("manual_review_required", True)),
            "status": "pending",
            "checklist": review.get("review_notes", []),
        },
        "non_goals": [
            "No UI is generated.",
            "No external API is called.",
            "No video or image media is generated.",
            "No automatic publishing or account action is performed.",
        ],
        "next_actions": [
            "Add real source assets under assets/source when approved.",
            "Complete manual review in the review folder before later production steps.",
            "Only add script, media, or publishing phases after explicit approval.",
        ],
    }


def render_brief(run: dict[str, Any]) -> str:
    brief = run["production_brief"]
    economics = run["economics"]
    lines = [
        f"# Production Brief: {run['product']['name']}",
        "",
        f"- Run ID: {run['run_id']}",
        f"- Status: {run['status']}",
        f"- Product ID: {run['product']['id']}",
        f"- Channel: {run['market']['channel']}",
        f"- Region: {run['market']['region']}",
        f"- Format: {brief['format']['aspect_ratio']} at {brief['format']['resolution']}",
        f"- Duration: {brief['format']['duration_seconds']} seconds",
        "",
        "## Objective",
        "",
        brief["objective"],
        "",
        "## Audience",
        "",
        brief["audience"],
        "",
        "## Primary Angle",
        "",
        f"- Hook: {brief['primary_angle'].get('hook', '')}",
        f"- Promise: {brief['primary_angle'].get('promise', '')}",
        "",
        "## Proof Points",
        "",
    ]
    lines.extend(f"- {item}" for item in brief.get("proof_points", []))
    lines.extend(["", "## Claim Guardrails", ""])
    lines.extend(f"- {item}" for item in brief.get("claim_guardrails", []))
    lines.extend(["", "## Asset Requirements", ""])
    lines.extend(f"- {item}" for item in brief.get("asset_requirements", []))
    lines.extend(
        [
            "",
            "## Economics Snapshot",
            "",
            f"- Target price: {economics.get('currency')} {economics.get('target_price')}",
            f"- Landed cost: {economics.get('currency')} {economics.get('landed_cost')}",
            f"- Fulfillment cost: {economics.get('currency')} {economics.get('fulfillment_cost')}",
            f"- Referral fee estimate: {economics.get('currency')} {economics.get('referral_fee_estimate')}",
            f"- Unit margin estimate: {economics.get('currency')} {economics.get('unit_margin_estimate')}",
            "",
            "## Manual Review",
            "",
        ]
    )
    lines.extend(f"- [ ] {item}" for item in run["manual_review"].get("checklist", []))
    lines.extend(["", "## Non-Goals", ""])
    lines.extend(f"- {item}" for item in run["non_goals"])
    lines.append("")
    return "\n".join(lines)


def render_run_readme(run: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# Production Run {run['run_id']}",
            "",
            "This folder was generated from one local product_input file.",
            "",
            "Start with:",
            "",
            "1. `production_run.json` for the machine-readable run record.",
            "2. `brief.md` for human review.",
            "3. `input/product_input.json` for the immutable source snapshot.",
            "",
            "This run does not contain generated video, external API output, or publishing actions.",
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

    run = build_production_run(product_input, input_path, run_id, run_dir)
    manifest = {
        "run_id": run_id,
        "created_at": run["created_at"],
        "generator": "scripts/generate_production_run.py",
        "files": RUN_FILES,
        "directories": [str(path).replace("\\", "/") for path in RUN_SUBDIRS],
    }

    write_json(run_dir / "input" / "product_input.json", product_input)
    write_json(run_dir / "production_run.json", run)
    write_json(run_dir / "run_manifest.json", manifest)
    write_text(run_dir / "brief.md", render_brief(run))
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
