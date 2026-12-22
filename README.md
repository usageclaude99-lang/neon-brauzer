# Neon Browser

Neon is a lightweight desktop browser built with Python, PyQt6, and Qt WebEngine.
Its interface includes top tabs, a compact site-logo sidebar with each site's favicon,
customizable start-page backgrounds, private tabs, ad blocking, and normal/game
browser modes.

## Requirements

- Linux with `pacman`
- Python 3
- `python-pyqt6` and `python-pyqt6-webengine`

Install the system packages and desktop launcher:

```sh
./install.sh
```

Run directly:

```sh
python3 neon.py
```

You can optionally pass a URL:

```sh
python3 neon.py https://example.com
```

## Settings

- Select Google, Yandex, or DuckDuckGo from the settings menu.
- Choose from the available Qt locales in the language selector. This sets the
  `Accept-Language` preference sent to websites; it does not translate the
  browser interface.
- Switch between normal mode and game mode. Game mode uses a purple accent and
  suspends inactive tabs sooner.
- Pick a built-in start-page background or select a local image.
- Open the background gallery to preview the bundled, full-color wallpapers.

The browser limits its HTTP cache and suspends inactive tabs to reduce resource
use. Actual memory consumption depends on Qt WebEngine, open tabs, and the sites
being used, so a fixed 100 MB RAM ceiling cannot be guaranteed.

## Privacy and limitations

The ad blocker downloads the StevenBlack hosts list from GitHub on first run.
Web pages and their favicons are fetched directly from their respective sites.
Private tabs do not use the normal browser profile, but they are not a substitute
for a VPN and do not hide network activity from websites or your provider.

## Wallpaper credits

- `anime-girl.png`: jsks, [CC0](https://creativecommons.org/publicdomain/zero/1.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Red_suit_anime_girl_temple.png).
- `milky-way.jpg`: Astroclubkosova, [CC0](https://creativecommons.org/publicdomain/zero/1.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Milky_Way_over_Brod,_Dragash_%E2%80%93_Long-Exposure_Astrophotography.jpg).
- `ocean-sunset.jpg`: Rick Obst, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
  [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Pacific_Ocean_sunset_at_Harris_Beach_State_Park.jpg).
