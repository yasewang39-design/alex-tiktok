# TikTok Workspace

This is the cleaned root workspace for new TikTok and TikTok Shop projects.

The previous experimental module split was removed. Do not assume these old folders exist:

- `product-research`
- `short-video`
- `ads`
- `shop-ops`
- `creator-crm`

## Current Layout

- `AGENTS.md`: workspace rules for Codex agents.
- `CAPABILITIES.md`: retained tools, skills, and routing notes.
- `capacity`: retained shared local tools and cloned repositories.
- `software`: shared runtimes, binaries, browser automation helpers, and model caches.
- `_shared`: shared docs, templates, prompts, and cross-project data.
- `.codex\agents`: local Codex subagent definitions.
- The root legacy Chinese-named short-video folder: legacy short-video workspace and historical assets. It may still contain active older work; inspect it before using and do not migrate, rename, or delete it unless explicitly asked.

## Starting A New Project

Create a focused project folder under `D:\TK` only when there is a concrete project to start. Prefer a short, purpose-specific name over recreating the old broad module split.

Recommended structure for a new project:

```text
D:\TK\<project-name>
  README.md
  data\
    raw\
    cleaned\
    exports\
  reports\
  capacity\
```

Use `capacity` only for project-local installed tools, cloned repositories, large runtimes, or app folders. Keep human-facing work at the project root.

## Preserved Local Tools

Shared retained tools live under `D:\TK\capacity`; shared binaries and runtimes live under `D:\TK\software`.

See:

- `D:\TK\capacity\README.md`
- `D:\TK\software\README.md`
- `D:\TK\CAPABILITIES.md`

## Work Rule

Before changing or building anything non-trivial, inspect `README.md`, `CAPABILITIES.md`, `AGENTS.md`, and the target project folder. For non-trivial product, workflow, UI, automation, or AI production tools, write a Product Contract first and wait for approval unless the user explicitly asks for direct implementation.
