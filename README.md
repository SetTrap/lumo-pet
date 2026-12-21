# LumoPet — an 8-bit Lumo desktop pet for Windows

A tiny desktop companion that lives in the corner of your screen. Plays 35
animated moods of Proton's 8-bit Lumo pixel cat, reacts to your
[Lumo Code](https://github.com/ProtonLumo/lumo-code) sessions, panics about
floods, and falls asleep when your Lumo allowance runs low.

Inspired by [lumo-deskbuddy](https://github.com/eamonnmag/lumo-deskbuddy)
(the ESP32 hardware version) — this is the software-only Windows cousin.

## Features

- **35 animated moods** — sit, think, write, search, celebrate, slay,
  chef's kiss, mild-panic, Schrödinger's box, and more
- **Lumo Code hooks** — react to sessions: `perk` on session start,
  `think` when you prompt, `write` while tools run, celebration on turn end,
  `sleepy` when you quit
- **Randomized mood pools** — celebrations, greetings and idle variants
  rotate so he never repeats himself
- **Tool-aware reactions** — shell commands make him a cowboy, web searches
  send him looking
- **Ambient daemon** (optional, auto-spawned): every 15 minutes he checks
  a local quota CSV and a NOAA river gauge, and panics accordingly
- **Draggable with position memory**, transparent borderless always-on-top
  window, configurable scale (0.5x to 2x)
- **Idle decay** — 10 minutes of silence and he puts himself to bed

## Requirements

- Windows 10/11
- Python 3.10+ with `pillow` (`pip install pillow`)
- Lumo Code (optional, for session reactions)

## Setup

1. Extract frames (one time) — the repo ships the GIFs in `assets/` but not
   the PNG frames the pet plays, so this step is required:

   ```
   python _extract_frames.py
   ```

   (Or run `_download_assets.py` first to re-fetch the source GIFs from the
   deskbuddy repo, then extract. It expects an `anims_tree.json` listing you
   can get from the GitHub API's contents endpoint.)

2. Double-click `Start Lumo.bat`. Done.

Right-click the pet for the full mood menu, pause, and quit. Quit also
stops the ambient daemon (he owns its lifecycle). Left-click cycles
animations, drag to move him anywhere — he remembers the spot.

## Wiring up Lumo Code hooks

Add entries like these to `%USERPROFILE%\.lumo\hooks.json` (global) or
`<project>\.lumo\hooks.json` (per-project — requires `lumo trust`), pointing
at wherever you put the folder:

```json
{
  "hooks": [
    { "event": "session_start", "command": "cmd /c \"\"C:\\path\\to\\lumo_pet\\set_mood.cmd\" perk\"" },
    { "event": "user_prompt",   "command": "cmd /c \"\"C:\\path\\to\\lumo_pet\\set_mood.cmd\" think\"" },
    { "event": "pre_tool",      "command": "cmd /c \"\"C:\\path\\to\\lumo_pet\\set_mood.cmd\" write\"" },
    { "event": "turn_end",      "command": "cmd /c \"\"C:\\path\\to\\lumo_pet\\set_mood.cmd\" celebrate\"" },
    { "event": "session_end",   "command": "cmd /c \"\"C:\\path\\to\\lumo_pet\\set_mood.cmd\" sleepy\"" }
  ]
}
```

For tool-specific moods, use `match` patterns on `pre_tool` (see
[the official hooks docs](https://developer.proton.me/lumo-code/reference/hooks)),
e.g. `"match": "bash__run|bash_*"` for a shell-command reaction. A short
quick-reference of the hook fields LumoPet uses is in `hooks_kb.md`; it links
to the official docs for anything beyond that.

## Ambient moods (quota + flood anxiety)

`ambient_daemon.py` is spawned automatically by the pet. Edit its constants
at the top to point at your own quota CSV (any file with
`timestamp,lite_remaining,max_remaining,...` rows) and NOAA gauge id
(set `GAUGE_URL` at the top of `ambient_daemon.py` to
`https://api.water.noaa.gov/nwps/v1/gauges/<ID>` for whichever
USGS/NOAA river gauge you want to watch; it ships empty, so the flood mood
is off until you set one). Ambient moods
only apply when the pet has been quiet for 5+ minutes, so they never fight
with active session reactions.

To disable ambient behavior: delete or rename `ambient_daemon.py` — the
pet skips spawning it if absent.

## Configuration

`lumopet_config.json`:

```json
{ "scale": 0.5, "margin": 24 }
```

- `scale` — 0.5 renders 64px (downscaled with box filtering), 1 is native
  128px, 2 is 256px. Fractional scales are fine.
- `margin` — pixels from the screen edge for the default corner position.

## Acknowledgments & licenses

- The 8-bit Lumo character, animations and artwork are Proton's, used under
  **CC BY-NC 4.0** (see `LICENSE-ART.md`). Non-commercial use only.
- This project is not affiliated with or endorsed by Proton AG.
- Code: MIT (see `LICENSE`).
- Hook reference (`hooks_kb.md`) is an original summary; the authoritative
  documentation is Proton's at
  <https://developer.proton.me/lumo-code/reference/hooks>.
- Original inspiration: [desk-buddy](https://github.com/joebentham/desk-buddy)
  by Joe Bentham and the [lumo-deskbuddy](https://github.com/eamonnmag/lumo-deskbuddy)
  fork by eamonnmag.
