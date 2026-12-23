# Win4too Console Shell Integration

Win4too features a lightweight, PSP-inspired console-first graphical shell rather than a Steam Big Picture or SteamOS Gamescope clone.

> **Status:** The graphical shell implementation is maintained separately from this foundation branch. This directory defines the runtime contracts so the shell can integrate cleanly with `win4too-powerd`, the recovered GTK Update Center, and hardware input without depending on Steam.

## Power Management IPC Contract

The shell communicates with `win4too-powerd` over a local Unix domain socket (`/run/win4too-powerd.sock` by default) using newline-delimited JSON requests and responses.

### Supported Commands

| Action | Request JSON | Purpose |
| --- | --- | --- |
| `status` | `{"action": "status"}` | Query active profile, hardware telemetry, and backend capabilities |
| `list_profiles` | `{"action": "list_profiles"}` | Retrieve the four profiles (`retro`, `portable`, `balanced`, `performance`) and metadata |
| `set_profile` | `{"action": "set_profile", "profile": "portable"}` | Switch power profile with reversible state tracking |
| `set_game_mode` | `{"action": "set_game_mode", "active": true}` | Notify `win4too-powerd` that a game is running (triggers launcher idle reduction hooks) |
| `restore` | `{"action": "restore"}` | Revert all sysfs/power settings to pre-daemon defaults |

## Launcher Resource Reduction While Games Are Running

On a 16 GB shared-RAM handheld with a 45.62 Wh battery, keeping a heavy compositor or launcher active behind a game wastes CPU wakeups, GPU bandwidth, and RAM:

1. **Pause shell animations and background polling** when launching a title (`set_game_mode: true`).
2. **Release non-essential GPU textures / framebuffers** while hidden behind a fullscreen game.
3. **Avoid mandatory Electron/Chromium/Steam processes:** native GTK/Wayland/SDL2 rendering keeps idle memory under ~100 MB.
4. **Restore shell rendering** cleanly on game exit (`set_game_mode: false`).

## Optional Steam Compatibility

Steam may be launched as an ordinary game/application entry from the shell, but:
- Controller/mouse mode switching, gyro, rear buttons, TDP, fan telemetry, and system updates **must not** require Steam, Steam Big Picture, or Decky Loader.
