#!/usr/bin/env python3
"""Neon 2: QtWebEngine (Chromium) brauzeri."""
import os, sys, json, shutil, threading, urllib.request
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS",
    "--process-per-site --renderer-process-limit=2 "
    "--enable-zero-copy --webrtc-ip-handling-policy=disable_non_proxied_udp")
from pathlib import Path
from PyQt6.QtCore import Qt, QUrl, QTimer, QRectF, QSize, QByteArray, QLocale
from PyQt6.QtGui import QColor, QPainter, QPen, QShortcut, QKeySequence, QIcon, QCursor
from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtWebEngineWidgets import QWebEngineView

CACHE = Path.home() / ".cache/neon-browser"
CONF = Path.home() / ".config/neon-browser"
for d in (CACHE, CONF): d.mkdir(parents=True, exist_ok=True)
ACCENT = "#fa1e4e"
ENGINES = {"Google": ("https://www.google.com/search", "q"),
           "Yandex": ("https://yandex.com/search/", "text"),
           "DuckDuckGo": ("https://duckduckgo.com/", "q")}
SITES = {"YouTube": "youtube.com", "Telegram": "web.telegram.org",
         "Discord": "discord.com", "GitHub": "github.com"}
ANIME = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 360'>
<path d='M45 340Q20 40 150 30Q280 40 255 340Z' fill='#6d4bd8'/>
<path d='M60 360Q75 250 150 250Q225 250 240 360Z' fill='#27213f'/>
<ellipse cx='150' cy='160' rx='82' ry='92' fill='#ffe0d0'/>
<path d='M66 165Q55 55 150 55Q245 55 234 165Q200 140 190 95Q165 140 130 145L140 110Q110 150 66 165Z' fill='#8b66f0'/>
<g fill='#3b2a7a'><ellipse cx='118' cy='175' rx='15' ry='21'/><ellipse cx='182' cy='175' rx='15' ry='21'/></g>
<g fill='#fff'><circle cx='123' cy='167' r='6'/><circle cx='187' cy='167' r='6'/></g>
<g fill='#ff8fa8' opacity='.6'><ellipse cx='98' cy='207' rx='14' ry='7'/><ellipse cx='202' cy='207' rx='14' ry='7'/></g>
<path d='M137 218Q150 230 163 218' stroke='#a3405a' stroke-width='4' fill='none' stroke-linecap='round'/></svg>"""
BACKGROUNDS = {
    "Neon": f"radial-gradient(ellipse at 50% 110%,{ACCENT}66,transparent 58%),linear-gradient(145deg,#171322,#090a12)",
    "Kosmos": "radial-gradient(ellipse at 20% 20%,#3546a0,transparent 55%),radial-gradient(ellipse at 80% 80%,#482665,transparent 55%),#080916",
    "Shafaq": "radial-gradient(ellipse at 10% 100%,#f29a5c,transparent 50%),linear-gradient(145deg,#24183f,#8d3e68)",
    "Okean": "radial-gradient(ellipse at 80% 15%,#38bdf866,transparent 48%),linear-gradient(145deg,#061a2b,#102f47 55%,#111827)",
    "Zumrad": "radial-gradient(ellipse at 15% 90%,#34d39977,transparent 48%),linear-gradient(145deg,#09251e,#122a30 60%,#111827)",
    "Anime qiz": "url(anime.svg) right bottom/auto 80% no-repeat,linear-gradient(135deg,#171233,#4a2d73)"}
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
        self.cfg = {"engine": "Google", "bg": "Neon", "language": "en", "mode": "normal"}
        try:
            config = json.loads((CONF / "config.json").read_text())
            if isinstance(config, dict):
                self.cfg.update(config)
        except (OSError, ValueError):
            pass
        if self.cfg["engine"] not in ENGINES:
            self.cfg["engine"] = "Google"
        if (not isinstance(self.cfg["bg"], str)
                or (self.cfg["bg"] not in BACKGROUNDS and not Path(self.cfg["bg"]).is_file())):
            self.cfg["bg"] = "Neon"
        if self.cfg["mode"] not in ("normal", "game"):
            self.cfg["mode"] = "normal"
        if not isinstance(self.cfg["language"], str):
            self.cfg["language"] = "en"
        self.accent = "#8b5cf6" if self.cfg["mode"] == "game" else ACCENT
        (CONF / "anime.svg").write_text(ANIME)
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
        self.mode = QComboBox(toolTip="Oddiy yoki o'yin rejimi")
        self.mode.addItem("Oddiy rejim", "normal")
        self.mode.addItem("O'yin rejimi", "game")
        self.mode.setCurrentIndex(0 if self.cfg["mode"] == "normal" else 1)
        self.mode.currentIndexChanged.connect(self.change_mode)
        nav.addWidget(self.mode)
        self.language = QComboBox(toolTip="Veb-sahifalar uchun til")
        self.language.setEditable(True)
        self.language.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.language.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        languages = {}
        for locale in QLocale.matchingLocales(
                QLocale.Language.AnyLanguage, QLocale.Script.AnyScript, QLocale.Country.AnyCountry):
            code = locale.bcp47Name().split("-")[0].lower()
            name = locale.nativeLanguageName() or QLocale.languageToString(locale.language())
            if code and code not in languages:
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
        side = QVBoxLayout(self.side); side.setContentsMargins(4, 8, 4, 8); side.setSpacing(6)
        self.side.setFixedWidth(92)
        side.addWidget(self.button("⌂", "Bosh sahifa", self.go))
        self.icons = {}
        for name, host in SITES.items():
            b = QToolButton(toolTip=name)
            b.setText(name)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(82, 62)
            b.clicked.connect(lambda _=False, h=host: self.go("https://" + h))
            self.icons[host] = b
            side.addWidget(b)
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
        b = QPushButton(text, toolTip=tip)
        b.setFixedSize(40, 36)
        b.clicked.connect(lambda _=False: fn())
        return b

    def fetch_icons(self):
        for host in SITES.values():
            f = CACHE / f"{host}-favicon.png"
            if not f.exists():
                try: f.write_bytes(urllib.request.urlopen(
                    f"https://{host}/favicon.ico", timeout=10).read())
                except OSError: pass

    def style_all(self):
        self.accent = "#8b5cf6" if self.cfg["mode"] == "game" else ACCENT
        self.setStyleSheet(f"""QWidget{{color:#f2eef7;font-size:14px}}
        QPushButton,QToolButton,QComboBox{{background:#191722;border:1px solid #302b3e;border-radius:10px;padding:0 5px}}
        QToolButton{{padding:5px 2px;font-size:11px}} QToolButton:hover{{background:#29243a}}
        QComboBox{{height:34px;padding:0 10px}} QPushButton:hover{{border-color:{self.accent}}}
        QLineEdit{{background:#191722;border:1px solid {self.accent};border-radius:18px;padding:8px 16px}}
        QTabBar::tab{{background:#191722;width:180px;padding:9px 10px;margin-right:3px;
          border-top-left-radius:11px;border-top-right-radius:11px}}
        QTabBar::tab:selected{{background:#302a40;border-bottom:2px solid {self.accent}}}
        QMenu{{background:#191722;padding:6px}} QMenu::item{{padding:6px 24px}} QMenu::item:selected{{background:{self.accent}}}
        QLabel{{color:#a7a1b5;font-size:12px}}""")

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
        css = BACKGROUNDS.get(bg) or f"url('{Path(bg).as_uri()}') center/cover no-repeat"
        f = CONF / "home.html"
        f.write_text(f"""<meta charset=utf-8><title>Yangi tab</title><body style="margin:0;height:100vh;
display:grid;place-content:center;text-align:center;background:{css};color:#fff;font-family:Inter,system-ui,sans-serif">
<main style="width:min(680px,90vw);padding:48px 24px;border:1px solid #ffffff20;border-radius:28px;
background:#100e1766;backdrop-filter:blur(16px);box-shadow:0 24px 80px #0006">
<div style="font-size:13px;letter-spacing:.42em;color:#ffffffa8">YOUR SPACE, YOUR WEB</div>
<h1 style="font-size:clamp(54px,9vw,82px);letter-spacing:.08em;margin:12px 0 28px;
text-shadow:0 0 35px {self.accent}aa">NEON</h1>
<form action="{action}"><input name="{q}" autofocus placeholder="{self.cfg['engine']} orqali qidiring"
style="box-sizing:border-box;width:min(520px,80vw);padding:16px 24px;border-radius:30px;
border:1px solid {self.accent};outline:none;background:#171421e8;color:#fff;font-size:17px;
box-shadow:0 8px 35px #0005"></form>
<div style="margin-top:20px;color:#ffffff9c;font-size:13px">Manzil yoki qidiruv so'zini yuqoridagi satrga yozing</div>
</main>""")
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
        for title, key, names in [("Qidiruv tizimi", "engine", ENGINES), ("Fon", "bg", BACKGROUNDS)]:
            sub = m.addMenu(title)
            for n in names:
                a = sub.addAction(n); a.setCheckable(True); a.setChecked(self.cfg[key] == n)
                a.triggered.connect(lambda _=False, k=key, n=n: self.save(k, n))
        sub.addAction("O'z rasmim...").triggered.connect(self.pick)
        m.exec(QCursor.pos())

    def change_mode(self, index):
        mode = self.mode.itemData(index)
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
        path, _ = QFileDialog.getOpenFileName(self, "Fon rasmi", str(Path.home()), "Rasm (*.png *.jpg *.jpeg *.webp *.gif)")
        if path:
            copy = CONF / ("custom" + Path(path).suffix)
            shutil.copy(path, copy)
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
