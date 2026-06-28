from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "generate_production_run.py"
SAMPLE_INPUT = PROJECT_ROOT / "data" / "raw" / "product_inputs" / "sample-desk-organizer.json"
CABLE_SAMPLE_INPUT = PROJECT_ROOT / "data" / "raw" / "product_inputs" / "sample-4in1-charging-cable.json"

REVIEW_STATUSES = {"draft", "usable", "needs_edit", "reject"}
RECOMMENDED_SOURCES = {
    "real_shot",
    "ai_trial",
    "ai_background_with_real_product",
    "ai_generated_ok",
    "stock_or_broll_ok",
}
FALLBACK_SOURCES = {
    "real_shot",
    "product_photo_overlay",
    "simplify_action",
    "skip_shot",
    "stock_or_broll",
    "none",
}
PRODUCT_FIDELITY_LEVELS = {"none", "low", "medium", "high", "exact"}
RISK_LEVELS = {"low", "medium", "high"}
FALLBACK_DECISIONS = {
    "keep_ai",
    "regenerate_ai",
    "use_real_shot",
    "use_product_photo_overlay",
    "simplify_or_cut",
}


class GenerateProductionRunTests(unittest.TestCase):
    def generate_run(
        self,
        output_root: Path,
        run_id: str = "unit-test-run",
        input_path: Path = SAMPLE_INPUT,
    ) -> Path:
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--input",
                str(input_path),
                "--output-root",
                str(output_root),
                "--run-id",
                run_id,
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return output_root / run_id

    def test_sample_input_generates_expected_files(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            expected_files = [
                "README.md",
                "input/product_input.json",
                "team_handoff/00_team_production_brief.md",
                "team_handoff/01_15s_pilot_script.md",
                "team_handoff/02_shooting_list.csv",
                "team_handoff/03_ai_prompt_queue.md",
                "team_handoff/04_asset_classification.csv",
                "team_handoff/05_review_checklist.csv",
                "team_handoff/06_claim_guardrails.md",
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
            for relative_path in expected_files:
                self.assertTrue((run_dir / relative_path).exists(), relative_path)

            root_entries = {path.name for path in run_dir.iterdir()}
            self.assertEqual(root_entries, {"README.md", "input", "team_handoff", "machine_artifacts"})

            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            self.assertEqual(run["schema_version"], "production_run.v1")
            self.assertEqual(run["run_id"], "unit-test-run")
            self.assertEqual(run["status"], "draft")
            self.assertEqual(run["product"]["id"], "sample-desk-organizer")
            self.assertIn("No external API is called.", run["non_goals"])
            readme = (run_dir / "README.md").read_text(encoding="utf-8")
            self.assertIn("team_handoff", readme)
            self.assertIn("中国团队", readme)

    def test_force_archives_existing_run_without_root_clutter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_root = Path(temp_dir) / "runs"
            run_id = "archive-check"
            run_dir = self.generate_run(output_root, run_id, CABLE_SAMPLE_INPUT)
            sentinel = run_dir / "assets" / "source" / "owned-asset.txt"
            sentinel.parent.mkdir(parents=True, exist_ok=True)
            sentinel.write_text("keep this asset", encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--input",
                    str(CABLE_SAMPLE_INPUT),
                    "--output-root",
                    str(output_root),
                    "--run-id",
                    run_id,
                    "--force",
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            root_entries = {path.name for path in run_dir.iterdir()}
            self.assertEqual(root_entries, {"README.md", "input", "team_handoff", "machine_artifacts"})

            legacy_dirs = list((run_dir / "machine_artifacts").glob("_legacy_before_team_minimal*"))
            self.assertTrue(legacy_dirs)
            archived_sentinels = list(legacy_dirs[0].rglob("owned-asset.txt"))
            self.assertEqual(len(archived_sentinels), 1)
            self.assertEqual(archived_sentinels[0].read_text(encoding="utf-8"), "keep this asset")

    def test_production_run_contains_core_structures(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            for key in (
                "creative_angles",
                "hooks",
                "ugc_scripts",
                "storyboard",
                "ai_video_prompts",
                "ai_trial_review_checklist",
                "real_shot_list",
                "hybrid_edit_plan",
                "review_items",
            ):
                self.assertIn(key, run)
                self.assertTrue(run[key], key)

            self.assertGreaterEqual(len(run["creative_angles"]), 3)
            hooks_by_angle: dict[str, int] = {}
            for hook in run["hooks"]:
                hooks_by_angle[hook["angle_id"]] = hooks_by_angle.get(hook["angle_id"], 0) + 1
            for angle in run["creative_angles"]:
                self.assertGreaterEqual(hooks_by_angle.get(angle["angle_id"], 0), 5)

            durations = {script["duration_seconds"] for script in run["ugc_scripts"]}
            self.assertTrue({15, 30}.issubset(durations))

    def test_review_status_and_source_strategy_enums_are_valid(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            statuses: list[str] = []

            def walk(value: Any) -> None:
                if isinstance(value, dict):
                    if "review_status" in value:
                        statuses.append(value["review_status"])
                    for child in value.values():
                        walk(child)
                elif isinstance(value, list):
                    for child in value:
                        walk(child)

            walk(run)
            self.assertTrue(statuses)
            self.assertTrue(set(statuses).issubset(REVIEW_STATUSES))

            recommended_sources = set()
            for shot in run["storyboard"]:
                strategy = shot["source_strategy"]
                recommended_sources.add(strategy["recommended_source"])
                self.assertIn(strategy["recommended_source"], RECOMMENDED_SOURCES)
                self.assertIn(strategy["fallback_source"], FALLBACK_SOURCES)
                self.assertIn(strategy["product_fidelity_required"], PRODUCT_FIDELITY_LEVELS)
                self.assertIn(strategy["deformation_risk"], RISK_LEVELS)
                self.assertIn(strategy["product_fact_risk"], RISK_LEVELS)
                self.assertIn(strategy["trust_risk"], RISK_LEVELS)
                self.assertIn(strategy["review_status"], REVIEW_STATUSES)

            self.assertIn("ai_background_with_real_product", recommended_sources)

    def test_high_deformation_risk_has_real_fallback_or_explanation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            for shot in run["storyboard"]:
                strategy = shot["source_strategy"]
                if strategy["deformation_risk"] != "high":
                    continue
                has_real_coverage = (
                    strategy["recommended_source"] == "real_shot"
                    or strategy["fallback_source"] == "real_shot"
                    or "real" in strategy["source_decision_reason"].lower()
                )
                self.assertTrue(has_real_coverage, shot["shot_id"])

    def test_ai_prompts_trace_to_storyboard_and_include_fidelity_constraints(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            shot_ids = {shot["shot_id"] for shot in run["storyboard"]}

            for prompt in run["ai_video_prompts"]:
                self.assertIn(prompt["shot_id"], shot_ids)
                self.assertIn(prompt["recommended_source"], {"ai_trial", "ai_generated_ok", "ai_background_with_real_product"})
                self.assertIn("product_fidelity_warning", prompt)
                self.assertTrue(prompt["do_not_change_shape"])
                self.assertTrue(prompt["do_not_change_connectors_or_parts"])
                self.assertTrue(prompt["do_not_invent_brand_or_claims"])
                self.assertTrue(prompt["human_review_required"])
                reference_assets = prompt["reference_assets"]
                self.assertIn("required_product_reference", reference_assets)
                self.assertIn("preferred_reference_views", reference_assets)
                self.assertIn("reference_notes", reference_assets)
                self.assertIn("product_overlay_allowed", reference_assets)

    def test_real_shot_list_covers_required_categories(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            real_items = run["real_shot_list"]
            covered = {(item["shot_id"], item["real_shot_role"]) for item in real_items}
            roles = {item["real_shot_role"] for item in real_items}
            self.assertTrue({"primary_real_shot", "fallback_real_shot", "high_risk_verification_shot"}.issubset(roles))

            for shot in run["storyboard"]:
                strategy = shot["source_strategy"]
                if strategy["recommended_source"] == "real_shot":
                    self.assertIn((shot["shot_id"], "primary_real_shot"), covered)
                if strategy["fallback_source"] == "real_shot":
                    self.assertIn((shot["shot_id"], "fallback_real_shot"), covered)
                if strategy["deformation_risk"] == "high":
                    self.assertIn((shot["shot_id"], "high_risk_verification_shot"), covered)

    def test_human_review_sheet_is_excel_friendly_and_has_product_fidelity_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir))
            csv_path = run_dir / "machine_artifacts" / "human_review_sheet.csv"
            with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)

            self.assertTrue(rows)
            required_fields = {
                "item_type",
                "item_id",
                "parent_id",
                "review_status",
                "review_scope",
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
                "charger_side_correct",
                "device_side_correct",
                "connector_side_mapping_correct",
                "packaging_text_safe",
                "fallback_decision",
            }
            self.assertTrue(required_fields.issubset(set(reader.fieldnames or [])))
            fieldnames = reader.fieldnames or []
            ordered_review_fields = [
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
            start = fieldnames.index("critical_features_match")
            self.assertEqual(fieldnames[start : start + len(ordered_review_fields)], ordered_review_fields)
            for row in rows:
                self.assertIn(row["review_status"], REVIEW_STATUSES)
                self.assertIn(row["review_scope"], {"content_review", "product_fidelity_review"})
                if row["fallback_decision"]:
                    self.assertIn(row["fallback_decision"], FALLBACK_DECISIONS)

    def test_cable_sample_generates_complete_production_run(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            self.assertEqual(run["product"]["id"], "sample-4in1-charging-cable")
            self.assertIn("product_fidelity_profile", run)
            self.assertIn("critical_visual_features", run["product_fidelity_profile"])
            for key in (
                "creative_angles",
                "hooks",
                "ugc_scripts",
                "storyboard",
                "ai_video_prompts",
                "real_shot_list",
                "hybrid_edit_plan",
                "review_items",
            ):
                self.assertTrue(run[key], key)

    def test_cable_profile_drives_source_strategy_risk(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            fidelity_terms = ("connector", "usb-a", "usb-c", "lightning", "split", "merge", "plug", "breathing light")
            matched: list[str] = []
            for shot in run["storyboard"]:
                strategy = shot["source_strategy"]
                self.assertIn(strategy["recommended_source"], RECOMMENDED_SOURCES)
                self.assertIn(strategy["fallback_source"], FALLBACK_SOURCES)
                self.assertIn(strategy["deformation_risk"], RISK_LEVELS)
                text = " ".join(
                    str(shot.get(key, ""))
                    for key in ("visual", "props")
                ).lower()
                if any(term in text for term in fidelity_terms):
                    matched.append(shot["shot_id"])
                    self.assertIn(strategy["deformation_risk"], {"high", "medium"}, shot["shot_id"])

            self.assertTrue(matched)

    def test_cable_ai_prompts_include_forbidden_errors_and_reference_assets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            forbidden_errors = run["product_fidelity_profile"]["forbidden_visual_errors"]

            self.assertTrue(forbidden_errors)
            for prompt in run["ai_video_prompts"]:
                self.assertTrue(set(forbidden_errors).issubset(set(prompt["forbidden_visual_errors"])))
                constraints_text = " ".join(prompt["product_constraints"])
                for forbidden_error in forbidden_errors:
                    self.assertIn(forbidden_error, constraints_text)
                reference_assets = prompt["reference_assets"]
                self.assertIn("required_product_reference", reference_assets)
                self.assertIn("preferred_reference_views", reference_assets)
                self.assertIn("reference_notes", reference_assets)
                self.assertIn("product_overlay_allowed", reference_assets)
                self.assertIn("matched_assets", reference_assets)

            prompts_md = (run_dir / "team_handoff" / "03_ai_prompt_queue.md").read_text(encoding="utf-8")
            self.assertIn("Do not turn the single cable into multiple cables.", prompts_md)
            self.assertIn("Do not add extra connectors.", prompts_md)
            self.assertIn("Keep exactly two connector heads on each end.", prompts_md)

    def test_cable_real_shot_list_covers_high_risk_shots_with_reasons(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            high_risk_shots = {
                shot["shot_id"]
                for shot in run["storyboard"]
                if shot["source_strategy"]["deformation_risk"] == "high"
            }
            covered_high_risk = {
                item["shot_id"]
                for item in run["real_shot_list"]
                if item["real_shot_role"] == "high_risk_verification_shot"
            }
            self.assertTrue(high_risk_shots)
            self.assertTrue(high_risk_shots.issubset(covered_high_risk))
            for item in run["real_shot_list"]:
                if item["real_shot_role"] != "high_risk_verification_shot":
                    continue
                self.assertTrue(item["why_ai_can_deform"])
                self.assertTrue(item["why_real_or_fallback_needed"])
                self.assertTrue(item["product_fact_to_confirm"])

    def test_cable_human_review_sheet_contains_product_consistency_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            csv_path = run_dir / "machine_artifacts" / "human_review_sheet.csv"
            with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                fieldnames = reader.fieldnames or []

            for field in (
                "review_scope",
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
                "reference_asset_used",
                "unsupported_claim_present",
                "product_overlay_needed",
            ):
                self.assertIn(field, fieldnames)

    def test_cable_generates_reasonable_ai_trial_prompt(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            ai_trial_prompts = [
                prompt for prompt in run["ai_video_prompts"] if prompt["recommended_source"] == "ai_trial"
            ]

            self.assertTrue(ai_trial_prompts)
            for prompt in ai_trial_prompts:
                shot = next(shot for shot in run["storyboard"] if shot["shot_id"] == prompt["shot_id"])
                text = " ".join([shot["visual"], shot["risk_notes"], " ".join(shot["props"])]).lower()
                self.assertIn(shot["source_strategy"]["fallback_source"], {"real_shot", "product_photo_overlay"})
                self.assertNotIn("split", text)
                self.assertNotIn("merge", text)
                self.assertNotIn("plugging into", text)
                self.assertNotIn("breathing light", text)
                self.assertNotIn("gradient light", text)
                self.assertNotIn("all 4 connector", text)

    def test_creator_reaction_background_is_not_high_risk_real_shot(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            reaction_shots = [
                shot for shot in run["storyboard"] if "creator reaction" in shot["visual"].lower()
            ]

            self.assertTrue(reaction_shots)
            for shot in reaction_shots:
                strategy = shot["source_strategy"]
                self.assertIn(strategy["recommended_source"], {"ai_generated_ok", "ai_background_with_real_product"})
                self.assertNotEqual(strategy["deformation_risk"], "high")

    def test_cable_storyboard_contains_real_plugging_action_shots(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            action_terms = {
                "phone": "plug the device-side cable head into a phone charging port",
                "charger": "plug the charger-side cable head into a wall charger or charger block",
            }
            real_shot_ids = {item["shot_id"] for item in run["real_shot_list"]}
            review_item_ids = {item["item_id"] for item in run["review_items"]}
            for label, term in action_terms.items():
                matches = [shot for shot in run["storyboard"] if term in shot["visual"].lower()]
                self.assertTrue(matches, label)
                for shot in matches:
                    strategy = shot["source_strategy"]
                    self.assertEqual(strategy["recommended_source"], "real_shot")
                    self.assertEqual(strategy["fallback_source"], "real_shot")
                    self.assertEqual(strategy["deformation_risk"], "high")
                    self.assertIn(shot["shot_id"], real_shot_ids)
                    self.assertIn(shot["shot_id"], review_item_ids)

    def test_background_prompts_without_reference_do_not_match_product_assets(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            prompts = [
                prompt
                for prompt in run["ai_video_prompts"]
                if prompt["recommended_source"] == "ai_generated_ok"
                and not prompt["reference_assets"]["required_product_reference"]
            ]
            self.assertTrue(prompts)
            for prompt in prompts:
                self.assertEqual(prompt["reference_assets"].get("matched_assets", []), [])

    def test_breathing_light_review_constraints_are_specific(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))
            light_shots = [shot for shot in run["storyboard"] if "light effect" in shot["visual"].lower()]

            self.assertTrue(light_shots)
            for shot in light_shots:
                real_items = [item for item in run["real_shot_list"] if item["shot_id"] == shot["shot_id"]]
                self.assertTrue(real_items)
                for item in real_items:
                    text = " ".join(
                        [
                            item["source_decision_reason"],
                            item["product_fact_to_confirm"],
                            item["suggested_shooting_requirements"]["must_show"],
                            item["suggested_shooting_requirements"]["avoid"],
                        ]
                    ).lower()
                    for phrase in (
                        "light location",
                        "light color",
                        "light pattern",
                        "whole-cable neon",
                        "fake device lighting",
                        "impossible charging state",
                    ):
                        self.assertIn(phrase, text)

    def test_real_shot_list_contains_structured_shooting_requirements(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)
            run = json.loads((run_dir / "machine_artifacts" / "production_run.json").read_text(encoding="utf-8"))

            for item in run["real_shot_list"]:
                requirements = item["suggested_shooting_requirements"]
                for field in ("camera_angle", "framing", "action_to_capture", "must_show", "avoid", "notes"):
                    self.assertIn(field, requirements)
                    self.assertTrue(requirements[field])

    def test_debug_markdown_artifacts_are_opt_in(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_root = Path(temp_dir) / "runs"
            normal_run = self.generate_run(output_root, "normal-debug-check", CABLE_SAMPLE_INPUT)
            self.assertFalse((normal_run / "machine_artifacts" / "debug_markdown").exists())

            debug_run_id = "debug-check"
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--input",
                    str(CABLE_SAMPLE_INPUT),
                    "--output-root",
                    str(output_root),
                    "--run-id",
                    debug_run_id,
                    "--keep-debug-artifacts",
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            debug_dir = output_root / debug_run_id / "machine_artifacts" / "debug_markdown"
            self.assertTrue((debug_dir / "storyboard.md").exists())
            self.assertTrue((debug_dir / "ai_video_prompts.md").exists())

    def test_team_handoff_csv_notes_are_chinese_first(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            run_dir = self.generate_run(Path(temp_dir), "cable-unit-test-run", CABLE_SAMPLE_INPUT)

            with (run_dir / "team_handoff" / "02_shooting_list.csv").open(
                "r", encoding="utf-8-sig", newline=""
            ) as handle:
                shooting_rows = list(csv.DictReader(handle))
            shooting_text = "\n".join(row["审核重点"] for row in shooting_rows)
            for internal_name in (
                "light_location_correct",
                "connector_count_correct",
                "product_shape_ok",
                "claim_safe",
            ):
                self.assertNotIn(internal_name, shooting_text)
            self.assertIn("灯效位置正确", shooting_text)

            with (run_dir / "team_handoff" / "04_asset_classification.csv").open(
                "r", encoding="utf-8-sig", newline=""
            ) as handle:
                asset_rows = list(csv.DictReader(handle))
            asset_text = "\n".join(
                " ".join(row[field] for field in ("分类", "最适合用途", "执行备注")) for row in asset_rows
            )
            for english_team_note in (
                "Primary overview reference",
                "Listing claim text",
                "connector mapping verification",
                "High-resolution SKU reference",
                "AI trial reference",
                "AI prompt reference",
                "real shot fallback",
                "connector type verification",
                "split merge verification",
                "light effect verification",
                "packaging verification",
                "testimonial",
                "product_photo",
            ):
                self.assertNotIn(english_team_note, asset_text)
            self.assertIn("产品图", asset_text)
            self.assertIn("接口类型核对", asset_text)
            self.assertIn("灯效核对", asset_text)

    def test_invalid_input_returns_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "bad.json"
            input_path.write_text(json.dumps({"schema_version": "product_input.v1"}), encoding="utf-8")
            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--input",
                    str(input_path),
                    "--output-root",
                    str(Path(temp_dir) / "runs"),
                    "--run-id",
                    "bad-run",
                ],
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(result.returncode, 2)
            self.assertIn("Invalid product_input", result.stderr)
            self.assertIn("missing required product_fidelity_profile", result.stderr)
            self.assertNotIn("KeyError", result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse((Path(temp_dir) / "runs" / "bad-run").exists())


if __name__ == "__main__":
    unittest.main()
