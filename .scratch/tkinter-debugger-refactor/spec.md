Status: ready-for-agent

# Specification: Tkinter Debugger & Observability Harness Refactor

## Problem Statement

The initial implementation of the `diagnosing-tkinter-bugs` skill and its `tkinter_inspector.py` helper script contains hardcoded absolute system paths, CLI command mapping bugs (where `dump` executes a static AST scan rather than a runtime DOM dump), missing `StringVar`/`IntVar` control variable extraction, and documentation inconsistency (5-phase vs 6-phase workflow).

## Solution

Refactor the `diagnosing-tkinter-bugs` skill and `scripts/tkinter_inspector.py` to fix all code review findings:
1. Ensure `dump` CLI command extracts live runtime widget trees and control variables (`StringVar`, `IntVar`, `DoubleVar`).
2. Replace machine-dependent absolute paths with portable repository-relative paths.
3. Synchronize `SKILL.md` to consistently document the 6-Phase Diagnostic Workflow.
4. Enhance exception handling and prevent `IndexError` on CLI argument parsing.

## User Stories

1. As a Python GUI developer, I want the CLI `dump` command to output full runtime widget trees and dynamic `StringVar`/`IntVar` control variable values, so that I can inspect the live application state.
2. As an AI agent or developer, I want skill files and ADR documentation to use repository-relative paths, so that the skill works portably across different machines.
3. As a developer, I want the CLI tool to gracefully handle missing arguments with usage guidance rather than throwing unhandled `IndexError` exceptions.
4. As a developer, I want `SKILL.md` documentation to accurately reflect all 6 diagnostic phases in both text and diagrams.
5. As a developer, I want geometry manager conflict detection to key on parent container frames rather than child variable names, so that sibling widget conflicts are accurately flagged.

## Implementation Decisions

- **CLI Command Alignment**: Re-wire `main()` in `scripts/tkinter_inspector.py` so that `scan` executes AST static checks and `dump` executes runtime DOM/variable extraction.
- **Dynamic Control Variable Extraction**: Extend `TkinterRuntimeInspector.inspect_widget` to inspect associated `textvariable` / `variable` instances and extract `.get()` values for `StringVar`, `IntVar`, `DoubleVar`, and `BooleanVar`.
- **Path Portability**: Replace all `/Users/hekote/...` paths in `SKILL.md` and `docs/adr/0001-tkinter-debugger-skill-architecture.md` with relative `skills/diagnosing-tkinter-bugs/` references.
- **Documentation Synchronization**: Update `SKILL.md` header and Mermaid diagram to represent all 6 diagnostic phases (Static AST Scan, Traceback Analysis, Widget Hierarchy Dump, Visual Snapshot, State Observability, Interactive Automation).
- **AST Conflict Logic Fix**: Update `_check_geometry_managers` to group calls by parent container frame references rather than child variable identifiers.

## Testing Decisions

- Tests should verify external behavior of the inspector CLI and runtime API without depending on internal implementation details.
- `scripts/tkinter_inspector.py` will be tested via unit/integration CLI calls (`scan` and `dump`) against sample Tkinter scripts.
- Prior art: Existing AST scanner tests and CLI output JSON schema validation.

## Out of Scope

- Remote web-based debugging interfaces.
- Non-Tkinter GUI frameworks (PyQt, wxPython).

## Further Notes

- Published to local issue tracker under `.scratch/tkinter-debugger-refactor/spec.md`.
