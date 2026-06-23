# Shared Workspace

Shared resources for the cleaned TikTok workspace live here.

- `docs`: capability notes, architecture decisions, and shared references.
- `data\raw`: original cross-module exports that do not clearly belong to one module.
- `data\cleaned`: normalized shared datasets.
- `data\exports`: generated shared outputs.
- `prompts`: reusable prompt templates.
- `templates`: reusable document, report, and data templates.

Prefer project-local `data` folders when the data clearly belongs to one workflow. Use `_shared` for reusable or cross-project material.

Key shared planning docs:

- `docs\tiktok-api-permission-map.md`: maps retained TikTok Business API permissions to TikTok Shop use cases with write-safe boundaries. It may mention old module names; treat it as a permission reference, not as the current directory model.
