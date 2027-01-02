# Code map

Every script opens with a docstring or comment that says what it is for and why; read that first.

## The programs (`scripts/`)

| File | What it is |
|---|---|
| `theater-route` | The router and the `eq` command, one file (about 1,000 lines, standard library only). Its own name decides its default: `eq` shows the status, `theater-route` runs the daemon. Sections: PipeWire access (`pw`, `Graph`), the routing decision (`apply`, `route_mpv`, `route_apps`, `route_engine`, `mpv_ports` for unnamed channels), profiles (`classify`, `want_profile`, `decide`, `manage`), the engine and stall watches, the daemon loop, and the user commands (`collect_status`, `render_status`, `cmd_*`). |
| `set-eq.py` | The CamillaDSP configuration generator (about 900 lines). The bass filter sets, the author's measured delays, trims and height tone match, `room.json` validation, `configure(layout)`, `build_config()`, and the loading: `camilladsp -c`, `SIGHUP` with a check, or restart and relink. |
| `upmix.py` | The fixed upmix as CamillaDSP blocks: the flavour tables, the decorrelator (an all-pass FIR whose group delay wanders randomly) and `blocks()`, which returns the filters, mixers and pipeline steps for `stereo`, `stereo-ad` and `bed`. Imported by `set-eq.py`; needs numpy. |
| `upmix_engine.py` | The adaptive ambience engine: a streaming STFT that separates direct sound from ambience per time-frequency tile, fed and drained through `pw-cat`. `run`, `stdio`, `bench`. Needs numpy and scipy. |
| `layout.py` | The speaker layout: presets, strict validation, a small YAML reader for when PyYAML is missing, saving with backups, and interface detection from `pw-link -i` or `pactl`. Also the `roomtone-layout` command. The original of Roomtone's `autocal/layout.py`. |
| `install-autoroute.sh` | Installs the programs into `~/.local/bin` and writes the two user units. Installs the modules before `theater-route`, so a router restarted mid-install never finds `layout.py` missing. `remove` undoes it. |
| `make-default.sh` | Loads the standing profile and sets up everything so it survives a reboot; `--check` reports only. |
| `route-mpv.sh` | The manual linker from before the router: make-before-break links for mpv, hard-wired to the author's interface. |
| `ci-test.sh`, `ci-smoke.sh` | The packaging kit's hooks: the full test suite, and the smoke test of an installed package. See [Testing](testing.md). |

## Packaging (`packaging/`)

| File | What it is |
|---|---|
| `deb.sh` | What goes in the `.deb`, sourced by the kit's `build-deb.sh`. See [Packaging and releases](releasing.md). |
| `theater-setup` | Turns the packaged router on or off for one user; `--dry-run`, `check`. |
| `theater-router.service`, `theater-upmix.service` | The packaged user units, pointing at `/usr/bin` and `/usr/lib/linux-theater-dsp`. |

## Other folders

| Path | What it is |
|---|---|
| `configs/camilladsp/example-drone2-bed.yml` | An example generated configuration (`--set=drone2 --align=bed`, October 2026). Generated, not edited. |
| `configs/systemd/` | `camilladsp.service.example` (an example only; the real unit was not captured) and the checkout's router unit. |
| `tools/upmixtest/` | Offline measurements of the upmixes with the real CamillaDSP over synthetic signals: `run_levels.py`, `decor_eval.py`, `adaptive.py` (the engine's offline prototype), `adaptive_eval.py`, `adaptive_scan.py`, `run_adaptive.py`, with `harness.py` and `metrics.py`. Its README holds the findings. |
| `tests/` | The test scripts, `fake-pw-link` (a simulated PipeWire graph in a JSON file), golden configurations (`golden/`, `golden/layout/`) and golden `eq status` texts (`golden-status/`). See [Testing](testing.md). |
| `docs/`, `mkdocs.yml` | This site. |
| `.github/workflows/` | `ci.yml` and `release.yml` (calling the main project's shared workflows) and `docs.yml` (this site). |
