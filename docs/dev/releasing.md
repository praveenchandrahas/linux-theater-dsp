# Packaging and releases

linux-theater-dsp is packaged as `linux-theater-dsp_<version>_all.deb` with the Software Defined Home Theatre's shared
[packaging kit](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/tree/main/packaging/kit), like its
siblings. The release process is the main project's
[release process](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/release-process.md).

## What the package holds

Defined in `packaging/deb.sh`, which the kit's `build-deb.sh` sources:

| Path | What |
|---|---|
| `/usr/lib/linux-theater-dsp/` | `theater-route`, `set-eq.py`, `upmix_engine.py`, `route-mpv.sh` (programs) and `upmix.py`, `layout.py` (modules), installed modules first |
| `/usr/bin/theater-route`, `/usr/bin/eq` | links to the router; `eq` works out its role from its own name |
| `/usr/bin/theater-set-eq`, `/usr/bin/roomtone-layout` | small wrappers that start `set-eq.py` and `layout.py` from their own folder, so their imports resolve |
| `/usr/bin/theater-setup` | the per-user switch (`packaging/theater-setup`) |
| `/usr/lib/systemd/user/theater-router.service`, `theater-upmix.service` | the user units (`packaging/*.service`) |
| `/usr/share/doc/linux-theater-dsp/examples/` | `camilladsp.service.example`, `example-drone2-bed.yml` |
| `/usr/share/doc/linux-theater-dsp/upmixtest-README.md` | the offline measurements of the upmixes |
| manual pages | `eq`, `theater-route`, `theater-set-eq`, `roomtone-layout`, `theater-setup` |

Depends on `python3`, `python3-yaml`, `pipewire-bin`, `systemd`; recommends `python3-numpy`, `python3-scipy`,
`pulseaudio-utils`, `wireplumber`; suggests `mpv`, `ffmpeg`. CamillaDSP is not packaged. **The package starts
nothing, enables nothing and writes nothing into a home folder.** `theater-setup install` is the user's choice.

## Build it locally

```bash
git clone https://github.com/praveenchandrahas/Software-Defined-Home-Theatre ../Software-Defined-Home-Theatre
bash ../Software-Defined-Home-Theatre/packaging/kit/build-deb.sh --repo . --out dist   # dist/linux-theater-dsp_<VERSION>_all.deb
```

The build is reproducible: file times are clamped to the last commit's time, owners are root, lists are sorted. The
kit's hooks in this repository are `scripts/ci-test.sh` (the test suite) and `scripts/ci-smoke.sh` (the installed
package, see [Testing](testing.md#ci)).

`ci.yml` and `release.yml` call the main project's reusable workflows, pinned to one commit of it (`kit_ref` is the
same commit). A change to the kit reaches this repository only when that pin is updated in both files; Dependabot
proposes action updates weekly.

## Cut a release

1. Set `VERSION` and add a `## [x.y.z] - YYYY-MM-DD` section at the top of `CHANGELOG.md`. Say plainly what is
   untested.
2. Merge that through a pull request, with CI green.
3. Optionally run the whole release without publishing: `gh workflow run release --ref main -f dry_run=true`.
4. Tag `main` and push the tag:

    ```bash
    git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z
    ```

`release.yml` then runs CI again, checks that the tag, `VERSION` and the changelog agree, builds the package **twice
and compares** them, writes `SHA256SUMS` and a source tarball, attests provenance, publishes a **pre-release**, and
installs the published `.deb` in a clean `ubuntu:24.04` to smoke-test it. It never marks a release as *latest*;
promoting one is a manual step, taken by the author after using it.

Then the main project pins the new release in its `versions.lock` (`packaging/kit/update-lock.sh`) for its own release.

## Check a release

```bash
gh release download vX.Y.Z -R praveenchandrahas/linux-theater-dsp -p 'linux-theater-dsp_*_all.deb' -p SHA256SUMS
sha256sum -c SHA256SUMS --ignore-missing
gh attestation verify linux-theater-dsp_X.Y.Z_all.deb -R praveenchandrahas/linux-theater-dsp
```
