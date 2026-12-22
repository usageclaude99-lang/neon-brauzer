#!/usr/bin/env python3
"""Neon 2: QtWebEngine (Chromium) brauzeri."""
import os, sys, json, shutil, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS",
    "--process-per-site --renderer-process-limit=2 "
    "--enable-zero-copy --webrtc-ip-handling-policy=disable_non_proxied_udp")
from pathlib import Path
from PyQt6.QtCore import Qt, QUrl, QTimer, QRectF, QSize, QByteArray, QLocale
from PyQt6.QtGui import QColor, QPainter, QPen, QShortcut, QKeySequence, QIcon, QCursor
from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import QWebEngineView

APP_DIR = Path(__file__).resolve().parent
ASSETS = APP_DIR / "assets"
CACHE = Path.home() / ".cache/neon-browser"
CONF = Path.home() / ".config/neon-browser"
for d in (CACHE, CONF): d.mkdir(parents=True, exist_ok=True)
ACCENT = "#fa1e4e"
GAME_ACCENT = "#a78bfa"
ENGINES = {"Google": ("https://www.google.com/search", "q"),
           "Yandex": ("https://yandex.com/search/", "text"),
           "DuckDuckGo": ("https://duckduckgo.com/", "q")}
SITES = {"YouTube": "youtube.com", "Telegram": "web.telegram.org",
         "Discord": "discord.com", "GitHub": "github.com"}
BACKGROUND_IMAGES = {
    "Anime qiz": ASSETS / "anime-girl.png",
    "Koinot": ASSETS / "milky-way.jpg",
    "Okean": ASSETS / "ocean-sunset.jpg",
}
LEGACY_BACKGROUNDS = {
    "Neon": "Anime qiz",
    "Kosmos": "Koinot",
    "Shafaq": "Okean",
    "Zumrad": "Anime qiz",
}
DEFAULT_BACKGROUND = "Anime qiz"
COSMETIC = """(function(){const s=document.createElement('style');
s.textContent='ins.adsbygoogle,[id^="div-gpt-ad"],.ad-banner,ytd-ad-slot-renderer,#masthead-ad{display:none!important}';
document.documentElement.appendChild(s);
if(location.hostname.endsWith('youtube.com'))setInterval(()=>{const v=document.querySelector('.ad-showing video');
if(v&&isFinite(v.duration))v.currentTime=v.duration;
document.querySelector('.ytp-skip-ad-button,.ytp-ad-skip-button-modern')?.click()},700)})();"""


class AdBlocker(QWebEngineUrlRequestInterceptor):
    def __init__(self):
        super().__init__()
        self.enabled = True
        self.accept_language = "en"
        self.allowed_hosts = {"duckduckgo.com", "duck.com"}
        self.domains = {"doubleclick.net", "googlesyndication.com", "googleadservices.com",
                        "adnxs.com", "taboola.com", "outbrain.com", "mc.yandex.ru", "an.yandex.ru"}
        threading.Thread(target=self.load, daemon=True).start()

    def load(self):
        f = CACHE / "hosts.txt"
        try:
            if not f.exists():
                f.write_bytes(urllib.request.urlopen(
                    "https://raw.githubusercontent.com/StevenBlack/hosts/master/hosts", timeout=30).read())
            self.domains = self.domains | {p[1] for p in map(str.split, f.read_text(errors="ignore").splitlines())
                                           if len(p) > 1 and p[0] == "0.0.0.0"}
        except OSError as e:
            print("Filtr yuklanmadi:", e)

    def interceptRequest(self, info):
        info.setHttpHeader(QByteArray(b"Accept-Language"),
                           QByteArray((self.accept_language + ",*;q=0.5").encode()))
        if not self.enabled or info.resourceType() == QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame:
            return
        host = info.requestUrl().host().lower().rstrip(".")
        if any(host == allowed or host.endswith("." + allowed) for allowed in self.allowed_hosts):
            return
        p = host.split(".")
        if any(".".join(p[i:]) in self.domains for i in range(len(p) - 1)):
            info.block(True)


class View(QWebEngineView):
    def __init__(self, win, profile, private):
        super().__init__()
        self.win, self.private, self.home, self.idle = win, private, False, 0
        page = QWebEnginePage(profile, self)
        self.setPage(page)
        page.fullScreenRequested.connect(win.fullscreen)

    def createWindow(self, _):
        return self.win.new_tab(blank=True, private=self.private).page()


class Browser(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = {"engine": "Google", "bg": DEFAULT_BACKGROUND, "language": "en", "mode": "normal"}
        try:
            config = json.loads((CONF / "config.json").read_text())
            if isinstance(config, dict):
                self.cfg.update(config)
        except (OSError, ValueError):
            pass
        if self.cfg["engine"] not in ENGINES:
            self.cfg["engine"] = "Google"
        if not isinstance(self.cfg["bg"], str):
            self.cfg["bg"] = DEFAULT_BACKGROUND
        self.cfg["bg"] = LEGACY_BACKGROUNDS.get(self.cfg["bg"], self.cfg["bg"])
        if (self.cfg["bg"] not in BACKGROUND_IMAGES
                and not Path(self.cfg["bg"]).is_file()):
            self.cfg["bg"] = DEFAULT_BACKGROUND
        if self.cfg["mode"] not in ("normal", "game"):
            self.cfg["mode"] = "normal"
        if not isinstance(self.cfg["language"], str):
            self.cfg["language"] = "en"
        self.accent = GAME_ACCENT if self.cfg["mode"] == "game" else ACCENT
        self.setWindowTitle("Neon")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1280, 800)
        self.blocker, self.closed, self.private = AdBlocker(), [], None
        self.script = QWebEngineScript()
        self.script.setSourceCode(COSMETIC)
        self.script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        self.script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        self.profile = self.setup(QWebEngineProfile("neon", QApplication.instance()))
        self.profile.setCachePath(str(CACHE / "http"))
        self.profile.setPersistentStoragePath(str(CONF / "storage"))
        self.profile.setHttpCacheMaximumSize(50 * 1024 * 1024)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        top = QHBoxLayout()
        self.bar = QTabBar(tabsClosable=True, movable=True, expanding=False, documentMode=True,
                           drawBase=False, elideMode=Qt.TextElideMode.ElideRight)
        self.stack = QStackedWidget()
        self.bar.currentChanged.connect(self.switch)
        self.bar.tabCloseRequested.connect(self.close_tab)
        top.addWidget(self.bar)
        top.addWidget(self.button("+", "Yangi tab (Ctrl+T)", self.new_tab))
        top.addStretch()
        top.addWidget(self.button("✕", "Yopish (Ctrl+Q)", self.close))
        self.top, self.nav, self.side = QWidget(), QWidget(), QWidget()
        self.top.setLayout(top); root.addWidget(self.top)

        nav = QHBoxLayout(self.nav)
        nav.setContentsMargins(0, 0, 0, 0)
        for text, tip, fn in [("←", "Orqaga", lambda: self.view().back()),
                              ("→", "Oldinga", lambda: self.view().forward()),
                              ("⟳", "Yangilash", lambda: self.view().reload())]:
            nav.addWidget(self.button(text, tip, fn))
        self.url = QLineEdit(placeholderText="Qidiring yoki manzil yozing")
        self.url.returnPressed.connect(self.navigate)
        nav.addWidget(self.url, 1)
        self.mode_selector = QWidget(objectName="modeSelector")
        mode_layout = QHBoxLayout(self.mode_selector)
        mode_layout.setContentsMargins(3, 3, 3, 3)
        mode_layout.setSpacing(3)
        mode_group = QButtonGroup(self)
        mode_group.setExclusive(True)
        self.mode_buttons = {}
        for mode, label, tip, object_name in (
                ("normal", "Oddiy", "Oddiy rejim", "modeNormal"),
                ("game", "O'yin", "O'yin rejimi", "modeGame")):
            button = QToolButton(text=label, toolTip=tip, checkable=True,
                                 objectName=object_name)
            button.setFixedSize(76, 34)
            mode_group.addButton(button)
            mode_layout.addWidget(button)
            self.mode_buttons[mode] = button
        self.mode_buttons[self.cfg["mode"]].setChecked(True)
        self.mode_buttons["normal"].toggled.connect(
            lambda checked: checked and self.change_mode("normal"))
        self.mode_buttons["game"].toggled.connect(
            lambda checked: checked and self.change_mode("game"))
        nav.addWidget(self.mode_selector)
        self.language = QComboBox(toolTip="Veb-sahifalar uchun til")
        self.language.setMinimumWidth(150)
        self.language.setMaximumWidth(190)
        languages = {}
        for locale in QLocale.matchingLocales(
                QLocale.Language.AnyLanguage, QLocale.Script.AnyScript, QLocale.Country.AnyCountry):
            code = locale.bcp47Name().split("-")[0].lower()
            name = locale.nativeLanguageName() or QLocale.languageToString(locale.language())
            if code and code not in languages and name not in ("C", "und"):
                languages[code] = name
        languages.setdefault("en", "English")
        for code, name in sorted(languages.items(), key=lambda item: item[1].casefold()):
            self.language.addItem(name, code)
        if self.cfg["language"] not in languages:
            self.language.addItem(self.cfg["language"], self.cfg["language"])
        language_index = self.language.findData(self.cfg["language"])
        self.language.setCurrentIndex(language_index if language_index >= 0 else 0)
        self.blocker.accept_language = self.cfg["language"]
        self.language.currentIndexChanged.connect(self.change_language)
        nav.addWidget(self.language)
        self.shield = self.button("🛡", "Adblock (Ctrl+Shift+B)", self.toggle_block)
        nav.addWidget(self.shield)
        nav.addWidget(self.button("🕶", "Inkognito (Ctrl+Shift+N)", lambda: self.new_tab(private=True)))
        nav.addWidget(self.button("⚙", "Qidiruv tizimi va fon", self.menu))
        root.addWidget(self.nav)

        body = QHBoxLayout(); root.addLayout(body, 1)
        side = QVBoxLayout(self.side); side.setContentsMargins(2, 8, 2, 8); side.setSpacing(6)
        self.side.setFixedWidth(64)
        home_button = self.button("⌂", "Bosh sahifa", self.go)
        home_button.setObjectName("homeButton")
        home_button.setFixedSize(48, 48)
        side.addWidget(home_button, 0, Qt.AlignmentFlag.AlignHCenter)
        self.icons = {}
        for name, host in SITES.items():
            b = QToolButton(toolTip=name, objectName="siteButton")
            b.setAccessibleName(name)
            b.setIconSize(QSize(28, 28))
            b.setFixedSize(48, 48)
            b.clicked.connect(lambda _=False, h=host: self.go("https://" + h))
            self.icons[host] = b
            side.addWidget(b, 0, Qt.AlignmentFlag.AlignHCenter)
        side.addStretch()
        body.addWidget(self.side); body.addWidget(self.stack, 1)
        self.status = QLabel(); root.addWidget(self.status)
        threading.Thread(target=self.fetch_icons, daemon=True).start()

        keys = {"Ctrl+T": self.new_tab, "Ctrl+W": lambda: self.close_tab(self.bar.currentIndex()),
            "Ctrl+Shift+T": self.reopen, "Ctrl+Shift+N": lambda: self.new_tab(private=True),
            "Ctrl+L": lambda: (self.url.setFocus(), self.url.selectAll()),
            "Ctrl+R": lambda: self.view().reload(), "F5": lambda: self.view().reload(),
            "Ctrl+Tab": lambda: self.step(1), "Ctrl+Shift+Tab": lambda: self.step(-1),
            "Alt+Left": lambda: self.view().back(), "Alt+Right": lambda: self.view().forward(),
            "Ctrl+=": lambda: self.zoom(.1), "Ctrl+-": lambda: self.zoom(-.1),
            "Ctrl+0": lambda: self.view().setZoomFactor(1), "Ctrl+H": self.go,
            "Ctrl+Shift+B": self.toggle_block, "Ctrl+Q": self.close,
            "F11": lambda: self.showNormal() if self.isFullScreen() else self.showFullScreen()}
        for i in range(9):
            keys[f"Ctrl+{i+1}"] = lambda i=i: self.bar.setCurrentIndex(i)
        for key, fn in keys.items():
            QShortcut(QKeySequence(key), self).activated.connect(lambda f=fn: f())

        self.style_all()
        self.timer = QTimer(self, interval=5000, timeout=self.tick); self.timer.start()
        self.new_tab(sys.argv[1] if len(sys.argv) > 1 else None)

    def setup(self, profile):
        profile.setUrlRequestInterceptor(self.blocker)
        profile.downloadRequested.connect(lambda d: d.accept())
        if self.blocker.enabled: profile.scripts().insert(self.script)
        return profile

    def button(self, text, tip, fn):
        b = QToolButton(text=text, toolTip=tip, objectName="toolbarButton")
        b.setAccessibleName(tip)
        b.setFixedSize(42, 40)
        b.clicked.connect(lambda _=False: fn())
        return b

    def fetch_icons(self):
        with ThreadPoolExecutor(max_workers=len(SITES)) as pool:
            list(pool.map(self.fetch_icon, SITES.values()))

    def fetch_icon(self, host):
        path = CACHE / f"{host}-favicon.png"
        if path.exists():
            return
        urls = (
            f"https://{host}/favicon.ico",
            f"https://www.google.com/s2/favicons?domain={host}&sz=64",
        )
        last_error = "server returned non-image content"
        for url in urls:
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "NeonBrowser/1.0"})
                with urllib.request.urlopen(request, timeout=10) as response:
                    image = response.read()
                    is_ico = image.startswith(b"\x00\x00\x01\x00")
                    if image and (response.headers.get("Content-Type", "").startswith("image/")
                                  or is_ico):
                        path.write_bytes(image)
                        return
            except OSError as error:
                last_error = error
        print(f"Favicon yuklanmadi ({host}): {last_error}")

    def style_all(self):
        self.accent = GAME_ACCENT if self.cfg["mode"] == "game" else ACCENT
        self.setStyleSheet(f"""QWidget{{color:#f3f1f8;font-size:13px}}
        QToolButton#toolbarButton{{color:#e7e3ef;background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #262331,stop:1 #191722);
          border:1px solid #373244;border-radius:12px;font-size:17px;font-weight:600}}
        QToolButton#toolbarButton:hover{{color:#fff;background:#302a40;border-color:{self.accent}}}
        QToolButton#toolbarButton:pressed{{background:{self.accent};border-color:{self.accent}}}
        QToolButton#homeButton{{color:#d8d3e2;background:transparent;
          border:1px solid transparent;border-radius:15px;padding:0}}
        QToolButton#siteButton{{background:#f5f4f8;border:1px solid #ffffff;border-radius:14px;padding:0}}
        QToolButton#homeButton:hover{{background:#292536;border-color:#393347}}
        QToolButton#siteButton:hover{{background:#fff;border-color:{self.accent}}}
        QWidget#modeSelector{{background:#17151e;border:1px solid #35303f;border-radius:12px}}
        QToolButton#modeNormal,QToolButton#modeGame{{color:#a9a4b4;background:transparent;border:1px solid transparent;
          border-radius:9px;font-size:12px;font-weight:600}}
        QToolButton#modeNormal:hover,QToolButton#modeGame:hover{{color:#fff;background:#2c2837}}
        QToolButton#modeNormal:checked,QToolButton#modeGame:checked{{color:#fff;
          background:{self.accent};border-color:{self.accent}}}
        QComboBox{{color:#f3f1f8;background:#1a1822;border:1px solid #373244;border-radius:11px;
          padding:0 10px;height:38px;selection-background-color:{self.accent}}}
        QComboBox:hover{{border-color:{self.accent}}}
        QComboBox:focus,QLineEdit:focus{{border:1px solid {self.accent}}}
        QComboBox::drop-down{{border:0;width:25px}}
        QComboBox QAbstractItemView{{color:#f3f1f8;background:#201e29;border:1px solid #403a4c;
          selection-background-color:{self.accent};selection-color:#fff;outline:0;padding:5px}}
        QLineEdit{{color:#f7f5fb;background:#191720;border:1px solid #393444;border-radius:15px;
          padding:9px 15px;selection-background-color:{self.accent}}}
        QTabBar::tab{{color:#bdb7c9;background:#191720;width:180px;padding:10px 12px;margin-right:4px;
          border:1px solid #302b3a;border-bottom:0;border-top-left-radius:12px;border-top-right-radius:12px}}
        QTabBar::tab:hover{{color:#fff;background:#282432}}
        QTabBar::tab:selected{{color:#fff;background:#302a3d;border-bottom:2px solid {self.accent}}}
        QMenu{{color:#f3f1f8;background:#201e29;border:1px solid #403a4c;border-radius:12px;padding:6px}}
        QMenu::item{{padding:8px 28px;border-radius:7px}} QMenu::item:selected{{background:{self.accent};color:#fff}}
        QMenu::separator{{height:1px;background:#403a4c;margin:5px 8px}}
        QDialog{{color:#f3f1f8;background:#15131c}}
        QListWidget{{color:#f3f1f8;background:#191720;border:1px solid #393444;border-radius:12px;outline:0}}
        QListWidget::item{{border:2px solid transparent;border-radius:10px;padding:8px}}
        QListWidget::item:selected{{background:#302a3d;border-color:{self.accent}}}
        QLabel{{color:#aaa4b5;font-size:12px}}
        QDialogButtonBox QPushButton{{color:#f3f1f8;background:#24212e;border:1px solid #403a4c;
          border-radius:10px;padding:8px 16px;min-width:82px}}
        QDialogButtonBox QPushButton:hover{{border-color:{self.accent};background:#302a3d}}""")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setBrush(QColor("#100e17")); p.setPen(QPen(QColor(self.accent), 2))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 20, 20)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()

    def view(self): return self.stack.currentWidget()

    def views(self): return [self.bar.tabData(i) for i in range(self.bar.count())]

    def new_tab(self, url=None, blank=False, private=False):
        private = private or bool(url is None and not blank and self.view() and self.view().private)
        if private and not self.private:
            self.private = self.setup(QWebEngineProfile(QApplication.instance()))
        v = View(self, self.private if private else self.profile, private)
        self.stack.addWidget(v)
        i = self.bar.addTab("Yangi tab")
        self.bar.setTabData(i, v)
        v.titleChanged.connect(lambda t, v=v: self.title(v, t))
        v.iconChanged.connect(lambda icon, v=v: v in self.views() and self.bar.setTabIcon(self.views().index(v), icon))
        v.urlChanged.connect(lambda _, v=v: v == self.view() and self.sync())
        self.bar.setCurrentIndex(i)
        self.switch(i)
        self.title(v, "Yangi tab")
        if not blank: self.go(url)
        return v

    def title(self, v, text):
        if v in self.views():
            self.bar.setTabText(self.views().index(v), ("🕶 " if v.private else "") + text[:24])

    def switch(self, i):
        v = self.bar.tabData(i)
        if v:
            v.idle = 0
            v.page().setLifecycleState(QWebEnginePage.LifecycleState.Active)
            self.stack.setCurrentWidget(v)
            self.sync()

    def go(self, url=None):
        v = self.view()
        v.home = not url
        if url:
            v.setUrl(QUrl.fromUserInput(url)); return
        action, q = ENGINES[self.cfg["engine"]]
        bg = self.cfg["bg"]
        image = BACKGROUND_IMAGES.get(bg, Path(bg))
        f = CONF / "home.html"
        f.write_text(f"""<!doctype html><html lang="uz"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Neon — yangi tab</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;min-height:100vh;
background:#100e17 url("{image.as_uri()}") center/cover no-repeat fixed;
color:#fff;font-family:Inter,system-ui,sans-serif}}
main{{position:fixed;left:30px;bottom:30px;display:flex;flex-direction:column;align-items:flex-start;
gap:12px;width:min(470px,calc(100vw - 40px));padding:16px;border:1px solid #ffffff24;
border-radius:20px;background:#111018b8;backdrop-filter:blur(16px);box-shadow:0 12px 40px #0005}}
.brand{{display:flex;align-items:center;gap:8px}}
.brand img{{width:30px;height:30px;display:block}}
.brand span{{font-size:16px;font-weight:700;letter-spacing:.12em}}
form{{width:100%}}
input{{width:100%;height:48px;padding:0 18px;border:1px solid #ffffff42;border-radius:14px;
outline:none;background:#111018d9;color:#fff;font-size:15px;box-shadow:0 6px 22px #0004}}
input::placeholder{{color:#cbc6d6}} input:focus{{border-color:{self.accent};box-shadow:0 0 0 3px {self.accent}55,0 10px 38px #0005}}
</style></head><body><main><div class="brand"><img src="{(ASSETS / 'neon-mark.svg').as_uri()}" alt="">
<span>NEON</span></div><form action="{action}"><input name="{q}" autofocus
placeholder="{self.cfg['engine']} orqali qidiring"></form></main></body></html>""")
        v.setUrl(QUrl.fromLocalFile(str(f)))
        self.url.clear()

    def navigate(self):
        t = self.url.text().strip()
        if not t: return
        if " " in t or ("." not in t and "://" not in t and not t.startswith("localhost")):
            action, q = ENGINES[self.cfg["engine"]]
            t = f"{action}?{q}=" + bytes(QUrl.toPercentEncoding(t)).decode()
        self.view().home = False
        self.view().setUrl(QUrl.fromUserInput(t)); self.view().setFocus()

    def sync(self):
        u = self.view().url()
        self.url.setText("" if u.toLocalFile() == str(CONF / "home.html") or u.scheme() in ("data", "about") else u.toString())

    def close_tab(self, i):
        if self.bar.count() == 1:
            self.close(); return
        v = self.bar.tabData(i)
        if not v.private and self.url_of(v): self.closed.append(self.url_of(v))
        self.bar.removeTab(i)
        self.stack.removeWidget(v)
        if v.private and not any(x.private for x in self.views()):
            v.destroyed.connect(self.private.deleteLater)
            self.private = None
        v.deleteLater()
        self.switch(self.bar.currentIndex())

    def url_of(self, v):
        u = v.url()
        return "" if u.isLocalFile() else u.toString()

    def reopen(self):
        if self.closed: self.new_tab(self.closed.pop())

    def step(self, n): self.bar.setCurrentIndex((self.bar.currentIndex() + n) % self.bar.count())

    def zoom(self, n): self.view().setZoomFactor(self.view().zoomFactor() + n)

    def menu(self):
        m = QMenu(self)
        search_menu = m.addMenu("Qidiruv tizimi")
        for name in ENGINES:
            action = search_menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(self.cfg["engine"] == name)
            action.triggered.connect(lambda _=False, value=name: self.save("engine", value))
        m.addSeparator()
        m.addAction("Fon rasmlarini ko'rish…").triggered.connect(self.choose_background)
        m.addAction("O'z rasmimni tanlash…").triggered.connect(self.pick)
        m.exec(QCursor.pos())

    def choose_background(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Fon rasmini tanlang")
        dialog.resize(780, 500)
        layout = QVBoxLayout(dialog)
        gallery = QListWidget()
        gallery.setViewMode(QListView.ViewMode.IconMode)
        gallery.setFlow(QListView.Flow.LeftToRight)
        gallery.setWrapping(True)
        gallery.setMovement(QListView.Movement.Static)
        gallery.setResizeMode(QListView.ResizeMode.Adjust)
        gallery.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        gallery.setIconSize(QSize(210, 126))
        gallery.setGridSize(QSize(238, 166))
        gallery.setSpacing(8)
        for name, image in BACKGROUND_IMAGES.items():
            item = QListWidgetItem(QIcon(str(image)), name)
            item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom)
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setSizeHint(QSize(226, 158))
            gallery.addItem(item)
            if self.cfg["bg"] == name:
                gallery.setCurrentItem(item)
        gallery.itemDoubleClicked.connect(lambda _item: dialog.accept())
        layout.addWidget(gallery)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Tanlash")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Bekor qilish")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted and gallery.currentItem():
            self.save("bg", gallery.currentItem().data(Qt.ItemDataRole.UserRole))

    def change_mode(self, mode):
        if mode == self.cfg["mode"]:
            return
        self.cfg["mode"] = mode
        self.style_all()
        self.update()
        self.persist_config()
        for v in self.views():
            if v is self.view() and v.home:
                self.go()

    def change_language(self, index):
        code = self.language.itemData(index)
        if not code:
            return
        self.cfg["language"] = code
        self.blocker.accept_language = code
        self.persist_config()
        for v in self.views():
            if not v.url().isLocalFile():
                v.reload()

    def persist_config(self):
        (CONF / "config.json").write_text(json.dumps(self.cfg, ensure_ascii=False, indent=2))

    def pick(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Fon rasmi", str(Path.home()), "Rasm (*.png *.jpg *.jpeg *.webp *.gif)")
        if path:
            copy = CONF / ("custom" + Path(path).suffix)
            shutil.copy2(path, copy)
            self.save("bg", str(copy))

    def save(self, key, value):
        self.cfg[key] = value
        self.persist_config()
        for v in self.views():
            if v == self.view() and v.home: self.go()

    def toggle_block(self):
        self.blocker.enabled = not self.blocker.enabled
        for p in filter(None, (self.profile, self.private)):
            if self.blocker.enabled: p.scripts().insert(self.script)
            else: p.scripts().remove(self.script)
        self.shield.setText("🛡" if self.blocker.enabled else "✗")
        self.view().reload()

    def fullscreen(self, request):
        request.accept()
        on = request.toggleOn()
        for w in (self.top, self.nav, self.side, self.status): w.setVisible(not on)
        self.showFullScreen() if on else self.showNormal()

    def tick(self):
        for host, b in self.icons.items():
            f = CACHE / f"{host}-favicon.png"
            if f.exists() and not b.property("favicon_loaded"):
                icon = QIcon(str(f))
                if not icon.isNull():
                    b.setIcon(icon)
                    b.setProperty("favicon_loaded", True)
        idle_limit = 120_000 if self.cfg["mode"] == "game" else 300_000
        for v in self.views():
            if v is self.view() or v.page().recentlyAudible(): v.idle = 0; continue
            v.idle += self.timer.interval() if self.sender() is self.timer else 0
            if v.idle >= idle_limit:
                v.page().setLifecycleState(QWebEnginePage.LifecycleState.Discarded)
        self.status.setText(
            "O'yin rejimi · faol bo'lmagan tablar 2 daqiqada uxlatiladi"
            if self.cfg["mode"] == "game"
            else "Oddiy rejim · faol bo'lmagan tablar 5 daqiqada uxlatiladi")

    def closeEvent(self, e):
        e.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("neon-browser")
    app.setDesktopFileName("neon-browser")
    w = Browser(); w.show()
    sys.exit(app.exec())
