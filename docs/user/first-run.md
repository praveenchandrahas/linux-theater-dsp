# First run

From an installed package (or a checkout) to a film playing through CamillaDSP. Commands are given for the package;
in a checkout, use `./scripts/set-eq.py` for `theater-set-eq` and `./scripts/layout.py` for `roomtone-layout`.

!!! note "Not yet tried on a second machine"
    These steps are put together from what the scripts do. The author's own rig was set up with the checkout's
    `make-default.sh`; nobody has yet followed this page on another computer. If a step does not do what it says,
    please [open an issue](https://github.com/praveenchandrahas/linux-theater-dsp/issues).

## 1. Get CamillaDSP

CamillaDSP is not in Ubuntu and not in this package, and it must be a build with the **PipeWire backend**: every
profile talks to PipeWire (`type: PipeWire` at both ends). Either run the main project's `install.sh`, which fetches
the pinned PipeWire build (`camilladsp-linux-pipewire-amd64.tar.gz`) into `~/.local/bin` after checking its SHA256, or
download that asset from [CamillaDSP's releases](https://github.com/HEnquist/camilladsp/releases) yourself
(choose the `linux-pipewire` one). `camilladsp` must be on your `PATH` (`set-eq.py` also looks in `/usr/local/bin`).

## 2. Describe your speakers

Everything reads one layout file, `~/.config/roomtone/layout.yml`. Without it, the author's rig is assumed, with his
sound card's name and his room's numbers. Ask PipeWire what your sound card offers:

```bash
roomtone-layout --detect                    # lists the sinks and proposes a preset; writes nothing, plays nothing
roomtone-layout --detect --device SINK --write   # SINK is the name it printed; writes the proposal
roomtone-layout --validate                  # says what is wrong, if anything, and whether the upmixes fit
```

The proposal is the largest preset your card can drive: 2 outputs → 2.0, 6 → 5.1, 8 → 7.1, 10 → 7.1.2, 12 or more →
7.1.4. `roomtone-layout --presets` lists them all, and `roomtone-layout --init 5.1` writes one directly. An existing
file is backed up first. Check that each speaker really is on the port the file says; Roomtone's Layout page has a
button that plays a quiet tone on one speaker.

What the fields mean, and how to edit the file by hand: [Your speakers and room](../configuration.md).

## 3. Write the first profile

See what the standing profile would be, without writing anything:

```bash
theater-set-eq --dry
```

It prints the bass filter set, the net filter response at a list of frequencies, the delay and trim of each channel,
and what happens to the height speakers. A layout that is not the author's starts neutral: no bass filters, zero delays
and trims. Then write it where CamillaDSP will read it:

```bash
mkdir -p ~/.config/camilladsp
theater-set-eq --write-config="$HOME/.config/camilladsp/config.yml"
```

`--write-config` checks the file with `camilladsp -c` (when `camilladsp` is found), writes it, and does nothing else.

## 4. Run CamillaDSP as a service

The router and `set-eq.py` expect a user service named `camilladsp.service`. The package ships an example:

```bash
mkdir -p ~/.config/systemd/user
cp /usr/share/doc/linux-theater-dsp/examples/camilladsp.service.example ~/.config/systemd/user/camilladsp.service
$EDITOR ~/.config/systemd/user/camilladsp.service     # set ExecStart to your camilladsp (see: command -v camilladsp)
systemctl --user daemon-reload
systemctl --user enable --now camilladsp.service
```

(In a checkout the example is `configs/systemd/camilladsp.service.example`.) The example runs
`camilladsp %h/.config/camilladsp/config.yml`, the file written in step 3.

## 5. Start the router

=== "Debian package"

    ```bash
    theater-setup --dry-run install     # what it would do
    theater-setup install               # enables and starts theater-router.service
    ```

=== "From a checkout"

    ```bash
    ./scripts/make-default.sh           # loads the standing profile, installs and starts the router, switches the EQ on
    ```

    It also adds a line to the `mpv-atmos` it finds on your `PATH` so that it calls `eq ensure` (a backup is kept as
    `mpv-atmos.bak`). `./scripts/make-default.sh --check` only reports.

Both say whether *linger* is on. It only matters if the computer does not log in to the desktop by itself: then
`loginctl enable-linger $USER` lets user services start at boot.

## 6. Check it

```bash
eq status
```

With nothing playing, look for `EQ switch: ON`, `Router daemon: active` and `CamillaDSP: active`. Now play something
in mpv and run `eq status` again. The last line should be:

```
=> audio goes through CamillaDSP (EQ active)
```

If it says something else, see [Troubleshooting](troubleshooting.md).

## 7. Let the router see the audio track

To pick the profile, the router asks mpv what it is playing, over mpv's IPC socket at
`$XDG_RUNTIME_DIR/theater-mpv.sock`. [mpv-object-audio](https://github.com/praveenchandrahas/mpv-object-audio) opens
that socket, and before the film starts it runs `eq ensure` (start the services if they are down) and
`eq prepare FILE` (switch to the right profile now, so there is no switch once the film is playing).

With plain mpv, add the socket to `~/.config/mpv/mpv.conf`, with your own user id (`id -u`) in the path:

```ini
input-ipc-server=/run/user/1000/theater-mpv.sock
```

`eq source` then shows what mpv reports and how it is classified. Without the socket, mpv is still routed through
CamillaDSP, but after 8 seconds it is given the `film` profile (no upmix).

## Next

- [Everyday use](../usage.md): switching the EQ, the profile and the upmix flavour.
- [Your speakers and room](../configuration.md): put in your own measured delays, trims and bass filters.
