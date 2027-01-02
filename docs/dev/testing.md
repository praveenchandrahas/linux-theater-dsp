# Testing

```bash
bash tests/run.sh              # every test, as CI runs it (scripts/ci-test.sh calls this)
python3 tests/test_seteq.py    # or one file at a time
```

They need Python 3 with PyYAML, numpy and scipy (`python3-yaml python3-numpy python3-scipy`), and no PipeWire,
CamillaDSP or sound card. Each file is a plain script that prints `PASS`/`FAIL` lines and exits non-zero on a failure;
`run.sh` stops at the first failing file and ends with a shell syntax check of the checkout scripts. It sets
`ROOMTONE_LAYOUT` to a file that does not exist, so no test reads your real layout.

## What is tested, and how

| File | Covers |
|---|---|
| `test_router.py` | The router against a simulated PipeWire graph: make-before-break, rollback, fallbacks, Chrome, the engine's links and lifecycle, unnamed channels, profile decisions with a stand-in `set-eq.py`, mpv's IPC with a stand-in socket server, the stall watch with a journal file. |
| `test_status.py` | `eq status`'s text, held to golden files in `tests/golden-status/` (one per situation: CamillaDSP up or missing, Chrome patched or not, the card missing or renamed, ...), and the JSON saying the same. `--update` rewrites them. |
| `test_seteq.py` | Configuration generation: the standing profile and several option sets byte-identical to `tests/golden/`, `room.json` validation, `--write-config` in a sandbox whose `PATH` holds only recording shims (it must touch nothing else), the live room file, the in-place reload. |
| `test_engine.py` | The engine on synthetic signals: latency, what it keeps and removes, its cost per step against the real-time budget, the `pw-cat --raw` detection with a fake `pw-cat`. |
| `test_layout.py` | Presets, validation messages, YAML and JSON round trips with and without PyYAML, saving with backups, interface detection from recorded `pw-link` and `pactl` output. |
| `test_layout_golden.py` | With the built-in layout, the upmix configurations and the router's link sets are identical to files made before layouts existed. `--regen` rewrites them (say why in the commit). |
| `test_layouts_dsp.py` | Every other preset through `set-eq.py`, the upmix and the router: the structure of the configurations, the router's links, and the refusals. Simulation only. |

**What is stood in for.** PipeWire by `tests/fake-pw-link`, which keeps the graph in a JSON file named by
`FAKE_PW_STATE` (the router finds it through `THEATER_PW_LINK`); `set-eq.py` by a small script; mpv by a socket
server in the test; CamillaDSP's journal by a file (`THEATER_CAMILLA_JOURNAL`); `systemctl`, `pw-link` and
`camilladsp` by shims on a private `PATH` for `set-eq.py`. `tools/upmixtest/` is different: it runs the real
`camilladsp` offline over synthetic noise and is not part of the suite.

## What the tests touch

Every file works in temporary folders and stands in for PipeWire (`tests/fake-pw-link`), `systemctl`, CamillaDSP's log,
`set-eq.py` and the player's socket. `tests/test_router.py` also loads the router behind a **tripwire**: right after the
router is loaded, its service helpers, CamillaDSP restart, desktop notices, config path, `set-eq.py` path and mpv
socket are replaced by stand-ins, and its `subprocess` refuses `systemctl`, `journalctl`, `notify-send` and the real
`set-eq.py`, failing the run instead. The first check proves the tripwire works. So the suite can run on a computer
where the theatre is installed; a new test that reaches the real machine fails rather than acting on it.

Before January 2027 the router test called `manage()` before its stand-ins were in place, which could run the real
`systemctl --user start` or `stop theater-upmix.service`.

## CI

`.github/workflows/ci.yml` calls the main project's shared `component-ci.yml` on every push to `main` and every pull
request:

| Job | Runs |
|---|---|
| `test` (Ubuntu 24.04; 22.04 informational) | shellcheck on every shell script, a syntax check of every Python file, `scripts/ci-test.sh` |
| `package` | build the `.deb`, lintian, then in a clean `ubuntu:24.04` container: install, `scripts/ci-smoke.sh`, remove, purge, and check nothing is left |

`ci-smoke.sh` runs against the installed package with a throw-away home and the simulated PipeWire: the commands are on
the `PATH`, `roomtone-layout` writes and validates a layout, `theater-set-eq --dry` and `--write-config` produce the
standing profile, `eq status --json` is JSON, and `theater-setup --dry-run` prints and writes nothing.

`docs.yml` builds this site with `mkdocs build --strict` on pull requests that touch it, and publishes it from `main`.

Green means it builds, installs, removes cleanly and passes the simulated tests. It does **not** mean it works on a real
rig: no test plays sound, links real PipeWire ports or runs CamillaDSP in real time. What has been checked in the room
is recorded, with dates, in the main project's
[status page](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/status.md).

## Writing a test

- Add to the file for the part you change; keep it a plain script with the file's own `check()`.
- Stand in for the outside world at its edge (`pw-link`, the socket, `systemctl`), so the real parsing and linking code
  runs. Stub before the first call that could reach the real thing.
- A change that should not alter the author's rig must leave `tests/golden/` and `tests/golden/layout/` byte-identical.
  Regenerate them only on purpose, and say why in the commit.
- When a bug is fixed, add the test that would have caught it, named for what must hold.
