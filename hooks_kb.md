# Lumo Code hooks — quick reference for LumoPet

This is a short, original summary of what you need to wire up LumoPet's mood
hooks. It is **not** a copy of Proton's documentation. For the full, authoritative
description of hooks, extensions and trusted project settings, read the official
docs at:

- https://developer.proton.me/lumo-code/reference/hooks
- https://developer.proton.me/lumo-code/reference/plugins
- https://developer.proton.me/lumo-code/reference/permissions

## Where hooks live

- `%USERPROFILE%\.lumo\hooks.json` — applies to every project
- `<project>\.lumo\hooks.json` — applies to that project only (needs `lumo trust`)

A hook is a `{ "event": ..., "command": ... }` entry. The command runs in the
project folder.

## Events LumoPet uses

| Event | Fires when | What LumoPet does |
|---|---|---|
| `session_start` | a session starts or resumes | `set_mood.cmd perk` |
| `user_prompt` | you send a prompt | `set_mood.cmd think` |
| `pre_tool` | before a tool call runs | `set_mood.cmd write` |
| `turn_end` | the assistant finishes replying | `set_mood.cmd celebrate` |
| `session_end` | you quit | `set_mood.cmd sleepy` |

Other events exist (e.g. `post_tool`, `pre_compact`) — see the official docs.

## Optional fields

- `match` — for `pre_tool` / `post_tool` only: a tool-name pattern (`*` wildcard,
  `|` for alternatives), e.g. `bash__run|bash_*`.
- `timeout_ms` — how long the command may run (default 60 s).

## Example `hooks.json` for LumoPet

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

After editing hooks, run `/reload` in a running session to pick them up.
