# 0002. Internal design system and branding in the web UI

- **Status:** Accepted
- **Date:** 2026-12-04
- **Deciders:** owner
- **Scope:** auto-ontology
- **Related:** G-0005, [0003](0003-upstream-sync-and-customization-policy.md)

> Recorded retroactively from existing code/docs on 2026-12-08 (commit `28e8a5e60`).

## Context

The Auto Ontology web UI (`frontend/`) ships with NVIDIA branding (`nvidia-logo.svg`,
`nvidia-eye.svg`) and NVIDIA's color palette. Domain owners (Risk, Treasury,
Ops, Finance) use this UI to inspect and certify fund semantics internally, so
Ctnx aligns its visual theme and branding with the internal design system.

## Options considered

1. **Keep upstream NVIDIA branding and styling verbatim**: zero frontend merge
   conflicts on upstream syncs, but visibly third-party branded for internal
   users.
2. **Apply Ctnx design-system tokens and replace NVIDIA logos in `frontend/`**:
   consistent internal UX, at the cost of maintaining a frontend diff on
   upstream syncs.

## Decision

Option 2, implemented in commit `28e8a5e60`:

- Update color tokens (foreground, background, text hierarchy, action/hover
  states) in `frontend/app/globals.css` and component styling across
  `frontend/common/`, `frontend/components/`, and `frontend/app/`.
- Replace `frontend/common/icons/svg/nvidia-logo.svg` and
  `frontend/public/header/nvidia-eye.svg` with a generic `logo.svg` and updated
  navigation/empty-state SVGs.
- Do not modify `skills/` or upstream docs for branding.

## Consequences

- Internal users get a consistent Ctnx-aligned UI for glossary review and
  certification.
- Because the diff touches 74 frontend files (CSS tokens, SVGs, and component
  classes), upstream UI redesigns will require deliberate merge conflict
  resolution during syncs. Future UI tweaks should prefer CSS variables in
  `frontend/app/globals.css` over per-component edits (see ADR-0003).
