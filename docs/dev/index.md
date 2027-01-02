# Developing linux-theater-dsp

Three Python programs and a few shell scripts, with no build step:

- `scripts/theater-route`, the router and the `eq` command (standard library only);
- `scripts/set-eq.py`, which writes CamillaDSP configuration files, with the fixed upmix in `scripts/upmix.py` (needs
  numpy) and the speaker layout in `scripts/layout.py` (standard library; PyYAML when present);
- `scripts/upmix_engine.py`, the adaptive ambience engine (numpy and scipy), which streams through `pw-cat`.

## Get it running

```bash
git clone https://github.com/praveenchandrahas/linux-theater-dsp && cd linux-theater-dsp
sudo apt install python3-yaml python3-numpy python3-scipy
python3 scripts/set-eq.py --dry                             # the standing profile, printed; nothing written
python3 scripts/set-eq.py --write-config=/tmp/film.yml      # the whole CamillaDSP file, to read
python3 scripts/layout.py --presets
bash tests/run.sh                                           # every test (read Testing first)
```

`set-eq.py --dry` and `--write-config` touch nothing outside the path you give. The router cannot be tried without
PipeWire and CamillaDSP; its tests run it against a simulated PipeWire graph instead.

!!! warning "Not on a machine that is playing"
    `tests/test_router.py` reaches a real `systemctl --user` and mpv's real IPC socket in a few places before it stands
    in for them (see [Testing](testing.md#what-the-tests-touch)). Run the suite in CI, in a container, or on a computer
    where the theatre's services are not installed. Never develop against the running rig: a wrong link or profile
    is heard at once.

## Where to read next

| To… | Read |
|---|---|
| understand the moving parts, the PipeWire graph and what happens when a film starts | [How it is built](architecture.md) |
| find the file that does something | [Code map](code-map.md) |
| know what it reads from and offers to its siblings: the JSON status, the state files, the config header, the engine's ports | [Interfaces and siblings](interfaces.md) |
| write and run tests, and know what green means | [Testing](testing.md) |
| match the house style | [Conventions](conventions.md) |
| change the `.deb` or cut a release | [Packaging and releases](releasing.md) |

## Ground rules

- **Never silent.** Build the new route before removing the old one; if CamillaDSP is not ready, put the player on the
  sound card directly. A failed profile build changes nothing.
- **The author's rig stays byte-identical.** With no layout file, the generated configurations and the router's links
  must not change by a byte or a link; golden files in `tests/golden/` check it.
- **Files you are given are data.** Layout and room files are validated strictly and never run.
- **`layout.py` has two copies.** This repository's `scripts/layout.py` is the original; Roomtone carries an identical
  `autocal/layout.py`. Change both in step.
- **Honest status.** What has been tried on the real rig is recorded, with dates, in the main project's
  [status page](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/status.md); nothing
  else is claimed.
