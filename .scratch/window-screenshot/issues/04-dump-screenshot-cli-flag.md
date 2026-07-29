# 04 — Add `--screenshot` Flag to `dump` CLI Subcommand

**What to build:** The `dump` subcommand gains an optional `--screenshot <path>` flag. When provided, after printing the JSON widget tree the inspector also saves a PNG screenshot of the live window.

**Blocked by:** 01 — Signature Refactor (02 and 03 can be in-progress simultaneously)

**Status:** resolved

- [x] Replace bare `sys.argv` parsing in `main()` with `argparse` via `_build_arg_parser()`, adding `--screenshot` (optional, `metavar="OUTPUT_PNG"`) to `dump` subcommand.
- [x] `scan` subcommand is unaffected — no `--screenshot` flag there.
- [x] After printing JSON, if `--screenshot` is given, call `capture_window_screenshot(args.screenshot, root=root)`.
- [x] If screenshot fails (returns `False`), print a warning to stderr but exit with code `0` (JSON dump succeeded).
- [x] Updated help text: `dump <target_file.py> [--screenshot OUTPUT_PNG]` confirmed via `--help`.
- [x] Verify: `dump <file.py> --screenshot /tmp/out.png` runs end-to-end (stderr hint + JSON output + exit 0).
- [x] Verify: `dump <file.py>` (no flag) still works identically — root class Tk confirmed.
