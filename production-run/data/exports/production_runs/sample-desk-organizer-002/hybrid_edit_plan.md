# Hybrid Edit Plan

Product Fidelity First: use AI where it does not change product facts, and preserve real-shot fallback for product truth.

## Product Truth Shots

- messy-desk-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- messy-desk-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- messy-desk-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- messy-desk-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)

## Trust-Building Shots

- messy-desk-reset-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- messy-desk-reset-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)

## Attention/Emotion Shots

- messy-desk-reset-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- messy-desk-reset-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- messy-desk-reset-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)

## Lifestyle/Background Shots

- messy-desk-reset-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)

## AI Trial First

- messy-desk-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- messy-desk-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)

## Must Shoot Real

- messy-desk-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- messy-desk-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)

## Fallback To Real If AI Fails

- messy-desk-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- messy-desk-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- messy-desk-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- messy-desk-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- tiny-apartment-workspace-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- tiny-apartment-workspace-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-15s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-15s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)
- desk-clutter-reset-30s-s03: real_shot -> fallback real_shot (exact fidelity, high deformation risk)
- desk-clutter-reset-30s-s04: ai_trial -> fallback real_shot (exact fidelity, medium deformation risk)

## Real Product Overlay Candidates

- messy-desk-reset-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- messy-desk-reset-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- messy-desk-reset-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- tiny-apartment-workspace-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-15s-s02: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-15s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)
- desk-clutter-reset-30s-s05: ai_background_with_real_product -> fallback product_photo_overlay (high fidelity, medium deformation risk)

## Background Only Or Emotion

- messy-desk-reset-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- messy-desk-reset-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- messy-desk-reset-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- tiny-apartment-workspace-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-15s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-30s-s01: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
- desk-clutter-reset-30s-s02: ai_generated_ok -> fallback stock_or_broll (none fidelity, low deformation risk)
