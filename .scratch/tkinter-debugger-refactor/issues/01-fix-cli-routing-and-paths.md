# 01 — Fix CLI Command Routing, Error Handling & Portable Paths

**What to build:** Re-wire `main()` in `scripts/tkinter_inspector.py` so `dump` invokes runtime tree extraction (`dump_root()`) instead of static AST scanning, add CLI argument length validation to prevent `IndexError`, and replace hardcoded absolute user home paths in documentation and ADRs with relative paths.

**Blocked by:** None — can start immediately.

**Status:** resolved

- [x] `main()` in `scripts/tkinter_inspector.py` routes `dump` to `TkinterRuntimeInspector.dump_root()`.
- [x] `main()` validates `len(sys.argv) >= 3` and prints clean usage instructions instead of throwing `IndexError`.
- [x] Hardcoded `/Users/hekote/...` paths in `SKILL.md` and `docs/adr/0001-tkinter-debugger-skill-architecture.md` are replaced with relative `skills/diagnosing-tkinter-bugs/` paths.
