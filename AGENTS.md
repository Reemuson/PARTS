# PARTS agent instructions

Read the relevant sections of `docs/SPEC.md`, `docs/ARCHITECTURE.md`, and
`docs/TODO.md` before editing. Use `docs/visual-design.md` for the accepted
appearance and `docs/development.md` for repository workflows.

- Follow the typed decode, preflight, immutable plan, and PDF replay boundaries.
- Preserve the accepted visual design. Reuse existing geometry, materials,
  package and symbol composers, and rendering foundations.
- Make focused changes, remove superseded implementations when justified, and
  avoid speculative refactoring and duplicate implementations.
- Add or update meaningful tests for changed behaviour. Run
  `python -m tools.run_tests`, `python -m ruff check .`,
  `python -m ruff format --check .`, `python -m mypy`, and `git diff --check`.
- Inspect affected PDFs after rendering changes. Update `docs/TODO.md` when
  roadmap status changes.
- Put job PDFs in `out/labels/`, calibration sheets in `out/calibration/`,
  and galleries in `out/review/`. Use `.tmp/scratch/` for development
  scratch files and the configured `.cache/` paths for tooling.
- Use separate detached Git worktrees or isolated Git exports for historical
  source. Keep generated, temporary, and bulk historical files out of Git.
- Preserve unrelated work. Review the diff and report verification and any
  remaining risks.
- Commit only when requested. Review the staged diff and use
  `<type>(<scope>): <imperative technical outcome>` within 72 characters.
  Obtain explicit instructions for branch switches, history changes, pushes,
  merges, and tags.
