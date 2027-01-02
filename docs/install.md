# Install

=== "Debian package (Ubuntu 24.04)"

    Releases are marked **pre-release** on the
    [releases page](https://github.com/praveenchandrahas/linux-theater-dsp/releases). Download the `.deb` and
    `SHA256SUMS` from one release, check, then install:

    ```bash
    sha256sum -c --ignore-missing SHA256SUMS
    sudo apt install ./linux-theater-dsp_*_all.deb
    theater-setup --dry-run install     # shows what it would do; then: theater-setup install
    ```

    This installs:

    | Where | What |
    |---|---|
    | `/usr/bin/eq`, `/usr/bin/theater-route` | the router and its command (both are links to the same program) |
    | `/usr/bin/theater-set-eq` | `set-eq.py`, the profile generator |
    | `/usr/bin/roomtone-layout` | the speaker-layout tool (`layout.py`) |
    | `/usr/bin/theater-setup` | turns the router on or off for one user |
    | `/usr/lib/linux-theater-dsp/` | the programs themselves, the upmix and layout modules, the engine, and `route-mpv.sh` |
    | `/usr/lib/systemd/user/` | `theater-router.service` and `theater-upmix.service` |
    | `/usr/share/doc/linux-theater-dsp/examples/` | `camilladsp.service.example` and an example generated configuration |
    | `man eq`, `man theater-set-eq`, ... | short manual pages for each command |

    It needs `python3`, `python3-yaml`, `pipewire-bin` and `systemd`, and recommends `python3-numpy` and
    `python3-scipy` (numpy is needed to generate any profile; scipy only for the adaptive engine). CamillaDSP itself
    is not packaged: the main repository's `install.sh` fetches its PipeWire build and checks its checksum (see
    [First run](user/first-run.md#1-get-camilladsp)).

    The package puts files under `/usr` only. Its install and remove scripts do not enable or start services, do not
    write into any home folder, and do not touch CamillaDSP or PipeWire configuration. `theater-setup install` does
    the per-user part (it enables and starts `theater-router.service`), and `--dry-run` shows what it would do first.
    Details, the other repositories' packages, and the one-command installer are in the main repository's
    [packaging notes](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/packaging.md).

=== "From a checkout"

    Needs Python 3 with PyYAML, numpy and scipy, PipeWire (`pw-link`) and
    [CamillaDSP](https://github.com/HEnquist/camilladsp), with a `camilladsp.service` user unit (see
    [First run](user/first-run.md#4-run-camilladsp-as-a-service)).

    ```bash
    git clone https://github.com/praveenchandrahas/linux-theater-dsp && cd linux-theater-dsp
    ./scripts/make-default.sh       # writes and loads the standing profile, installs the router and `eq`, enables the services
    ```

    `make-default.sh` runs `install-autoroute.sh` when the router is not installed yet. That copies the programs into
    `~/.local/bin` and writes the two units into `~/.config/systemd/user`. Re-run `./scripts/install-autoroute.sh` to
    update after a `git pull`: it restarts the router, so it runs the new code.

    `make-default.sh --check` only reports. What both scripts do, step by step, is on [Commands](user/commands.md).

!!! warning "Not both"
    Hand-installed copies in `~/.local/bin` and `~/.config/systemd/user` hide the packaged ones. `theater-setup check`
    lists any it finds; `./scripts/install-autoroute.sh remove` deletes them.

## What was checked

Written with an AI assistant; checked against simulated rooms and REW exports; used and checked by the author in his own room (one room, one author). No external or second-person validation yet. The packages are unsigned. CI installs and removes them in a clean Ubuntu 24.04 container; the author has installed the packages on the rig laptop (owner's report, 2026-12-21; which packages and versions were not recorded), but nobody has tried them on another machine.

## Then

Go to [First run](user/first-run.md): describe your speakers, write the first profile, and check that a film goes
through CamillaDSP.

## Remove it

=== "Debian package"

    ```bash
    theater-setup uninstall              # stops and disables both services for you
    sudo apt remove linux-theater-dsp
    ```

=== "From a checkout"

    ```bash
    ./scripts/install-autoroute.sh remove
    ```

The player stays on whatever route it has when the router stops; restart the player to get the direct route back.
Your layout file (`~/.config/roomtone/layout.yml`), the router's switches (`~/.local/state/theater/`) and CamillaDSP's
configuration (`~/.config/camilladsp/`) are left in place. See [Files](user/files.md).

## Repository layout

What a checkout holds. Every script is described in the [code map](dev/code-map.md).

| Path | What it is |
|---|---|
| `scripts/theater-route`, `set-eq.py`, `upmix.py`, `upmix_engine.py`, `layout.py` | the router and `eq` command, the config generator, the fixed upmix, the adaptive engine, the speaker layout |
| `scripts/install-autoroute.sh` | installs the above and the systemd units into `~/.local/bin` and `~/.config/systemd/user` (safe to re-run; this is also how you update) |
| `scripts/make-default.sh` | writes and loads the standing profile, installs the router, enables the services |
| `scripts/route-mpv.sh` | manual helper that links an mpv instance by hand (the author's interface and 8 channels only) |
| `scripts/ci-test.sh`, `scripts/ci-smoke.sh` | the test suite and the installed-package smoke test, as CI runs them |
| `configs/` | an example generated CamillaDSP config and the systemd unit files |
| `packaging/` | the Debian package definition, `theater-setup` and the packaged units |
| `tools/upmixtest/` | offline checks that run the real CamillaDSP over synthetic noise (levels, correlations, decorrelator quality); see its README |
| `tests/` | router tests against a simulated PipeWire graph (`tests/fake-pw-link`), config-generation tests and engine tests; no audio hardware needed |
