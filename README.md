# Neon Browser

Neon is a lightweight desktop browser built with Python, PyQt6, and Qt WebEngine.
Its interface includes top tabs, a compact site-logo sidebar with crisp bundled vector logos,
customizable start-page backgrounds, private tabs, ad blocking, and normal/game
browser modes.

## Linux requirements

- Linux with `pacman`
- Python 3
- `python-pyqt6` and `python-pyqt6-webengine`
- `libsecret` and a running Linux Secret Service provider for saved passwords
- Tor client (required for Tor windows)
- `snowflake-pt-client` AUR package (optional; enables Snowflake bridges)

Install the system packages and desktop launcher:

```sh
bash install.sh
```

Run directly:

```sh
python3 neon.py
```

You can optionally pass a URL:

```sh
python3 neon.py https://example.com
```

## Windows

Download [NeonBrowser.exe from the latest Windows release](https://github.com/usageclaude99-lang/neon-brauzer/releases/download/windows-latest/NeonBrowser.exe)
and run it. The Windows build stores saved passwords in Windows Credential
Manager. History and download records are kept under `%APPDATA%\NeonBrowser`;
downloaded files remain in the selected destination folder.

To build or refresh the executable, open **Actions → Build Windows EXE** on
GitHub and run the workflow from `main`. It builds the standalone executable
and publishes it to the `windows-latest` GitHub Release. Windows Tor routing
requires a separate Tor client (`tor.exe`) available on `PATH`. The executable
is unsigned, so Windows may show a publisher warning.

## Settings

- Select Google, Yandex, or DuckDuckGo from the settings menu.
- Open **Browsing history** from the settings menu to search and revisit
  previously loaded pages, including search results. Regular windows share this
  local history; private windows never add entries. History can be deleted
  entry by entry or cleared.
- Use **Password manager** to save credentials in the Linux Secret Service
  keyring and fill them on the matching website. Password values are not stored
  in Neon files. After a typical non-GET login form is submitted, Neon offers
  to save the username and password; only choosing **Save** stores them, while
  **Not now** discards the offer. Filling does not submit the form automatically.
  A running Secret Service provider (such as GNOME Keyring or KWallet) is
  required.
- Open **Downloads** from the browser menu to view active, paused, interrupted,
  and completed files. Pause or resume a transfer, open completed files or their
  folder, remove an entry without deleting its file, or explicitly delete the
  file.
- Use the browser menu for tabs and windows, private browsing, zoom, full
  screen, settings, problem reports, and exit. "Report a problem" opens the
  GitHub issue form; Neon does not automatically attach diagnostics or browsing
  data.
- Choose from the available Qt locales in the language selector. This sets the
  `Accept-Language` preference sent to websites. The browser interface is
  available in Uzbek and English.
- Regular windows share the same browsing profile.
- Regular HTTP/HTTPS file downloads have no Neon-imposed speed limit. Interrupted
  downloads resume from their saved byte offset when the server supports HTTP
  byte ranges; servers without range support restart the file from the beginning.
  Incomplete files use a `.part` suffix until finished. Private-window downloads,
  saved pages, and browser-generated `blob:` downloads keep Qt's normal handling
  and do not resume after the browser closes.
- Switch between normal mode and game mode. Game mode applies a coordinated
  dark-purple palette throughout the browser and adds a one-click action to
  suspend inactive tabs. It does not impose a hard CPU or RAM limit.
- Normal-mode browser windows fade in when opened. Game mode disables that
  transition and Qt's menu, tooltip, and combo-box animations; switching back
  restores the UI effects that were enabled before Game mode.
- Inactive tabs are suspended after five minutes while the selected tab stays
  active; suspended tabs remain open and wake when selected.
- Open a separate private window from the browser menu or with `Ctrl+Shift+N`.
  Its tabs are labeled as private and its home page and browser chrome always
  use a dark-blue theme, regardless of the selected wallpaper. It does not
  persist browsing history, cookies, or site data.
- Open **VPN / Tor settings → Open a Tor window by country** to open a
  separate private window routed through a locally started Tor client. Only
  windows in that Tor session use Tor; normal Neon windows and other
  applications are not routed through it. Choose Automatic if a selected
  country has no available exit relay. Tor is an anonymity network, not a VPN,
  and can be slower; this routing does not include all Tor Browser
  anti-fingerprinting protections.
- For direct DNS or network connection failures, Neon automatically retries
  that page in a separate private Tor window. It uses Snowflake bridges when
  `snowflake-pt-client` is installed, otherwise it tries standard Tor. It does
  not reroute the original browser session. The fallback cannot guarantee
  access: Tor bridges, destination networks, or local firewalls may still block
  the connection, and HTTP error pages or certificate errors are not
  automatically bypassed. Loopback, private-network, and single-label local
  hostnames are never sent through Tor.
- When a fallback window starts successfully, Neon remembers only that hostname
  in memory for the lifetime of the browser session. Later main-frame visits to
  that host open in a separate private Tor window; the remembered route can be
  cleared from **VPN / Tor settings**. Route memory stores no full URLs,
  cookies, or browsing history. Form submissions are never automatically
  replayed through Tor.
- New installs start with the Neon Glow wallpaper. Pick it or another built-in
  start-page background from the gallery, or select a local image; existing
  background choices are preserved.
- Open the background gallery to preview the bundled, full-color wallpapers.

The browser limits its HTTP cache and suspends inactive tabs to reduce resource
use. Actual memory consumption depends on Qt WebEngine, open tabs, and the sites
being used, so a fixed 100 MB RAM ceiling cannot be guaranteed.

## Privacy and limitations

The ad blocker downloads the StevenBlack hosts list from GitHub on first run.
Web pages are fetched directly from their respective sites. Sidebar brand marks
are bundled SVGs and do not require a network request.
Private windows use a separate off-the-record profile, but they are not a
substitute for a VPN and do not hide network activity from websites or your
provider. Files you download are still saved to disk.
Browsing history is stored locally in `~/.config/neon-browser/browser.sqlite3`;
credential metadata is stored there while passwords remain in the system
keyring. The configuration directory and database are restricted to the
current user. To resume downloads, Neon also stores the download URL, referring
page URL, and destination path in that database; these URLs may contain
temporary access tokens. Completed download records remain there until removed
from **Downloads**. Cookies are not copied into the download metadata.
Tor windows also use an off-the-record profile; downloaded files are still
saved to disk. The Tor client is started only when a Tor window is opened and
stopped when that window's browser process exits. Snowflake retries use the
`snowflake-pt-client` AUR package when available and a per-process Tor state
directory to avoid conflicts between simultaneous retry windows. This state
is not site history or cookie data.

Game mode's visual customization and inactive-tab action are inspired by
[Opera GX Control](https://www.opera.com/gx/features/gx-control) and
[GX Mods](https://www.opera.com/gx/features/mods); Neon does not claim their
system-level CPU or RAM limiting features.

## Logo credits

The YouTube, Telegram, Discord, and GitHub SVG marks are based on
[Simple Icons](https://simpleicons.org/) and are licensed under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Brand names and
trademarks belong to their respective owners. The private-window mask is a
custom vector icon.

## Wallpaper credits

- `anime-girl.png`: jsks, [CC0](https://creativecommons.org/publicdomain/zero/1.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Red_suit_anime_girl_temple.png).
- `milky-way.jpg`: Astroclubkosova, [CC0](https://creativecommons.org/publicdomain/zero/1.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Milky_Way_over_Brod,_Dragash_%E2%80%93_Long-Exposure_Astrophotography.jpg).
- `ocean-sunset.jpg`: Rick Obst, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Pacific_Ocean_sunset_at_Harris_Beach_State_Park.jpg).
