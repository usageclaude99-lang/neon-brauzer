#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
sudo -A pacman -S --needed python-pyqt6 python-pyqt6-webengine noto-fonts-emoji tor libsecret
if command -v yay >/dev/null 2>&1; then
  if ! yay -S --needed snowflake-pt-client; then
    echo "Snowflake was not installed; automatic retries will use standard Tor."
  fi
else
  echo "For Snowflake bridge retries, install the AUR package snowflake-pt-client."
fi
APP="$HOME/.local/share/neon-browser"
mkdir -p "$APP/assets" "$HOME/.local/bin" "$HOME/.local/share/applications"
cp neon.py "$APP/"
cp assets/* "$APP/assets/"
printf '#!/bin/sh\nexec /usr/bin/python3 "%s/neon.py" "$@"\n' "$APP" > "$HOME/.local/bin/neon-browser"
chmod +x "$HOME/.local/bin/neon-browser"
cat > "$HOME/.local/share/applications/neon-browser.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Neon Browser
Exec=$HOME/.local/bin/neon-browser %u
Icon=web-browser
Categories=Network;WebBrowser;
MimeType=text/html;x-scheme-handler/http;x-scheme-handler/https;
DESK
echo "Tayyor. Super+Space bosib 'Neon Browser' ni oching."
