# Conventions

This repository has no contributor guide of its own; these are the habits the code and its history show.

## Code

- **Small dependencies.** The router and `layout.py` use only Python's standard library (`layout.py` uses PyYAML when
  it is installed, and its own small reader otherwise); `set-eq.py` needs numpy through `upmix.py`; only the engine
  needs scipy. The tests need PyYAML. Shell scripts are bash, checked by
  shellcheck in CI.
- **Make before break, never silent.** Every change to the links adds the new ones, checks they all exist, and only
  then removes the old ones, rolling back otherwise. Anything that cannot reach CamillaDSP falls back to the direct
  route, with a message that says so.
- **Refuse, don't guess.** A bad layout or room file, option or flavour stops with a message that says where and why,
  and changes nothing (exit code 2 for bad input files). The only exception is the router, which keeps the built-in
  layout rather than take the sound down.
- **Keep the author's rig byte-identical.** A new feature must leave the golden configurations and link sets
  unchanged for the built-in layout, or change them on purpose with the reason in the commit.
- **Comments explain why.** Each script opens with what it is for; each constant says what it means and, for a
  measured value, when and how it was measured (`ALIGN`: "measured at the seat on 21 Oct 2026").
- **Every setting has a default in one place**: an environment variable read once near the top of the script, with a
  comment beside it. Add new ones to [Settings](../user/settings.md).
- **Messages are for the person at the rig.** Plain sentences that say what happened and what to check next
  (`CamillaDSP's ports did not appear. Check: systemctl --user status camilladsp`).
- **Installers write modules before the program that imports them**, so a service restarted mid-install never finds a
  module missing (`install-autoroute.sh`, `packaging/deb.sh`).

## Shared code

`scripts/layout.py` is the original; Roomtone's `autocal/layout.py` is an identical copy, and Roomtone's tests compare
them when both checkouts sit side by side. The filter sets and default room are also copied in Roomtone's
`autocal/profile.py` and checked against `set-eq.py`. Change them in step, in both repositories.

## Words

Plain, short sentences, British spelling (*colour*, *theatre*, *flavour*). A technical word is explained where it
first appears. Say what was not measured or not tested, rather than leave it out.

## Commits and pull requests

- A title that is one sentence saying what changed (`The router restarts CamillaDSP when it stalls and passes on only
  a trickle.`), and a body saying **why**: what was seen, on what date, and what the change does about it.
- A `Co-Authored-By:` trailer naming the model when an AI assistant wrote it.
- One pull request per piece of work, merged when CI is green.
- A change that the rig should confirm says so, and the main project's
  [status page](https://github.com/praveenchandrahas/Software-Defined-Home-Theatre/blob/main/docs/status.md) records
  what was checked in the room, when, and by whom. Never claim a check that did not happen.
- Update the pages of this site that the change touches, in the same pull request. `mkdocs build --strict` must pass
  (the `docs` workflow runs it).
