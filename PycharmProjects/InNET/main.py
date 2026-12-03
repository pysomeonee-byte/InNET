import sys
import os
import json
import base64
import urllib.request
import urllib.parse
from datetime import datetime
from PySide6.QtCore import QUrl, QTimer, Qt, QStringListModel, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabBar, QStackedWidget, QPushButton, QLineEdit, QMenu,
    QDialog, QLabel, QComboBox, QMessageBox, QCompleter
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineSettings


LOGO_FILE = "logo.png"
DATA_FILE = "innet_data.json"
BACKGROUND_FILE = "background.jpg"
HOME_TMP_FILE = "_innet_home.html"   # временный файл главной


def build_qss(bg_main, bg_top, bg_input, text_main, text_muted, border_col, hover_col, accent_col):
    return f"""
    QMainWindow, QWidget#TopPanel {{
        background-color: {bg_main};
        color: {text_main};
    }}
    QTabBar {{
        background-color: {bg_top};
    }}
    QTabBar::tab {{
        background-color: {bg_main};
        color: {text_muted};
        padding: 8px 16px;
        margin-right: 2px;
        border-top-left-radius: 2px;
        border-top-right-radius: 2px;
        min-width: 120px;
    }}
    QTabBar::tab:selected {{
        background-color: {hover_col};
        color: {text_main};
    }}
    QPushButton {{
        background-color: {hover_col};
        color: {text_main};
        border: 1px solid transparent;
        border-radius: 2px;
        padding: 6px 12px;
        font-size: 14px;
    }}
    QPushButton:hover {{
        border: 1px solid {accent_col};
    }}
    QPushButton::menu-indicator {{
        image: none;
    }}
    QLineEdit, QComboBox {{
        background-color: {bg_input};
        color: {text_main};
        border: 1px solid {border_col};
        border-radius: 2px;
        padding: 6px 14px;
        font-size: 14px;
    }}
    QLineEdit:focus, QComboBox:focus {{
        border: 1px solid {accent_col};
    }}
    QComboBox QAbstractItemView {{
        background-color: {bg_main};
        color: {text_main};
        selection-background-color: {hover_col};
        selection-color: {accent_col};
    }}
    QMenu, QListView {{
        background-color: {bg_main};
        color: {text_main};
        border: 1px solid {border_col};
        border-radius: 2px;
        padding: 4px;
        font-size: 14px;
    }}
    QMenu::item, QListView::item {{
        padding: 8px 16px;
        border-radius: 2px;
    }}
    QMenu::item:selected, QListView::item:selected {{
        background-color: {hover_col};
        color: {accent_col};
    }}
    """


THEMES = {
    "dark": {
        "name": "Темная (Классическая)",
        "qss": build_qss("#18181b", "#09090b", "#09090b", "#ffffff", "#a1a1aa", "#3f3f46", "#27272a", "#38bdf8"),
        "home_bg": "#121212",
        "home_text": "#ffffff",
        "home_card": "#1e1e22",
        "home_border": "#2e2e34",
        "accent": "#38bdf8"
    },
    "light": {
        "name": "Светлая (Дневная)",
        "qss": build_qss("#f4f4f5", "#e4e4e7", "#ffffff", "#18181b", "#52525b", "#d4d4d8", "#e4e4e7", "#0284c7"),
        "home_bg": "#fafafa",
        "home_text": "#18181b",
        "home_card": "#ffffff",
        "home_border": "#e4e4e7",
        "accent": "#0284c7"
    },
    "neon": {
        "name": "Киберпанк (Matrix / Neon)",
        "qss": build_qss("#050807", "#000000", "#0a120e", "#d1fae5", "#6ee7b7", "#065f46", "#064e3b", "#10b981"),
        "home_bg": "#030705",
        "home_text": "#ecfdf5",
        "home_card": "#091510",
        "home_border": "#065f46",
        "accent": "#10b981"
    }
}


HOME_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>
        * { box-sizing: border-box; }
        html, body {
            margin: 0;
            padding: 0;
            min-height: 100vh;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            color: {home_text};
            background-color: {home_bg};
        }

        .bg-layer {
            position: fixed;
            inset: 0;
            background-image: {bg_image_css};
            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            z-index: -2;
        }
        .bg-overlay {
            position: fixed;
            inset: 0;
            background: {bg_overlay};
            z-index: -1;
        }

        .brand {
            position: fixed;
            top: 28px;
            left: 32px;
            display: flex;
            align-items: center;
            gap: 12px;
            font-size: 26px;
            font-weight: 600;
            letter-spacing: 1.5px;
            color: {home_text};
            z-index: 10;
            text-shadow: 0 1px 4px rgba(0,0,0,0.35);
        }
        .brand span { color: {accent}; }
        .brand-logo {
            width: 38px;
            height: 38px;
            border-radius: 2px;
            object-fit: cover;
        }

        .center {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: flex-start;
            padding-top: 16vh;
            min-height: 100vh;
        }

        .clock {
            font-size: 112px;
            font-weight: 200;
            letter-spacing: -2px;
            line-height: 1;
            color: {home_text};
            font-variant-numeric: tabular-nums;
            text-shadow: 0 2px 12px rgba(0,0,0,0.35);
        }
        .date {
            margin-top: 8px;
            font-size: 16px;
            opacity: 0.7;
            letter-spacing: 1px;
            text-transform: capitalize;
            text-shadow: 0 1px 6px rgba(0,0,0,0.35);
        }

        .search-box {
            display: flex;
            width: 100%;
            max-width: 720px;
            margin-top: 56px;
        }
        input {
            flex: 1;
            padding: 18px 24px;
            font-size: 18px;
            border: 1px solid {home_border};
            border-radius: 2px;
            background-color: {home_card};
            color: {home_text};
            outline: none;
            transition: border-color 0.15s;
        }
        input:focus {
            border-color: {accent};
        }
        input::placeholder {
            color: {home_text};
            opacity: 0.4;
        }

        .tiles {
            margin-top: 48px;
            display: flex;
            gap: 24px;
        }
        .tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-decoration: none;
            color: {home_text};
            width: 84px;
            transition: transform 0.15s;
        }
        .tile:hover {
            transform: translateY(-2px);
        }
        .tile-icon {
            width: 64px;
            height: 64px;
            background-color: {home_card};
            border: 1px solid {home_border};
            border-radius: 2px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 8px;
        }
        .tile:hover .tile-icon {
            border-color: {accent};
        }
        .tile-icon img {
            width: 32px;
            height: 32px;
            border-radius: 0px;
        }
        .tile span {
            font-size: 12px;
            text-align: center;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            width: 100%;
            text-shadow: 0 1px 4px rgba(0,0,0,0.4);
        }
    </style>
</head>
<body>
    <div class="bg-layer"></div>
    <div class="bg-overlay"></div>

    <div class="brand">
        {logo}
        <div>In<span>NET</span></div>
    </div>

    <div class="center">
        <div class="clock" id="clock">--:--</div>
        <div class="date" id="date"></div>

        <div class="search-box">
            <input id="searchInput" type="text" placeholder="Поиск в сети или ввод адреса..." autofocus>
        </div>

        <div class="tiles">
            <a class="tile" href="https://github.com">
                <div class="tile-icon">
                    <img src="https://github.com/fluidicon.png" alt="GitHub">
                </div>
                <span>GitHub</span>
            </a>
            <a class="tile" href="https://netlify.app">
                <div class="tile-icon">
                    <img src="https://www.netlify.com/favicon.ico" alt="Cork">
                </div>
                <span>Cork</span>
            </a>
            <a class="tile" href="https://youtube.com">
                <div class="tile-icon">
                    <img src="https://www.youtube.com/s/desktop/f7b5e8d4/img/favicon_32.png" alt="YouTube">
                </div>
                <span>YouTube</span>
            </a>
            <a class="tile" href="https://stepik.org">
                <div class="tile-icon">
                    <img src="https://stepik.org/favicon.ico" alt="Stepik">
                </div>
                <span>Stepik</span>
            </a>
        </div>
    </div>

    <script>
        function updateClock() {
            const now = new Date();
            const hh = String(now.getHours()).padStart(2, "0");
            const mm = String(now.getMinutes()).padStart(2, "0");
            document.getElementById("clock").textContent = hh + ":" + mm;

            const days = ["Воскресенье","Понедельник","Вторник","Среда","Четверг","Пятница","Суббота"];
            const months = ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"];
            const d = now.getDate();
            const dayName = days[now.getDay()];
            const monthName = months[now.getMonth()];
            document.getElementById("date").textContent = dayName + ", " + d + " " + monthName;
        }
        updateClock();
        setInterval(updateClock, 1000);

        document.getElementById("searchInput").addEventListener("keydown", function(e) {
            if (e.key === "Enter" && this.value.trim() !== "") {
                const query = encodeURIComponent(this.value.trim());
                window.location.href = "{search_engine}" + query;
            }
        });
    </script>
</body>
</html>
"""


class SuggestWorker(QThread):
    results_ready = Signal(list)

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        try:
            encoded = urllib.parse.quote(self.query)
            url = f"https://suggestqueries.google.com/complete/search?client=firefox&q={encoded}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=2) as response:
                data = json.loads(response.read().decode("utf-8"))
                self.results_ready.emit(data[1][:6])
        except Exception:
            self.results_ready.emit([])


class InNETBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("InNET")
        self.resize(1600, 900)

        if os.path.exists(LOGO_FILE):
            self.setWindowIcon(QIcon(LOGO_FILE))

        self.history_list = []
        self.favourites = []
        self.search_engine = "https://google.com/search?q="
        self.current_theme = "dark"
        self.load_data()

        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        self.profile.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)

        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.setCentralWidget(central_widget)

        tab_bar_container = QWidget()
        tab_layout = QHBoxLayout(tab_bar_container)
        tab_layout.setContentsMargins(6, 4, 6, 0)
        tab_layout.setSpacing(4)

        self.tab_bar = QTabBar()
        self.tab_bar.setTabsClosable(True)
        self.tab_bar.setMovable(True)
        self.tab_bar.setExpanding(False)
        self.tab_bar.currentChanged.connect(self.switch_tab)
        self.tab_bar.tabCloseRequested.connect(self.close_tab)

        new_tab_btn = QPushButton("+")
        new_tab_btn.setToolTip("Новая вкладка")
        new_tab_btn.clicked.connect(lambda: self.add_new_tab())

        tab_layout.addWidget(self.tab_bar)
        tab_layout.addWidget(new_tab_btn)
        tab_layout.addStretch()

        main_layout.addWidget(tab_bar_container)

        nav_panel = QWidget()
        nav_panel.setObjectName("TopPanel")
        nav_layout = QHBoxLayout(nav_panel)
        nav_layout.setContentsMargins(8, 6, 8, 6)
        nav_layout.setSpacing(6)

        back_btn = QPushButton("←")
        back_btn.clicked.connect(lambda: self.current_browser().back())

        forward_btn = QPushButton("→")
        forward_btn.clicked.connect(lambda: self.current_browser().forward())

        reload_btn = QPushButton("↻")
        reload_btn.clicked.connect(lambda: self.current_browser().reload())

        home_btn = QPushButton("⌂")
        home_btn.clicked.connect(self.open_home)

        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Введите адрес или вопрос для поиска...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)

        self.completer_model = QStringListModel()
        self.completer = QCompleter(self.completer_model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self.completer.activated.connect(self.on_suggestion_clicked)
        self.url_bar.setCompleter(self.completer)

        self.suggest_timer = QTimer()
        self.suggest_timer.setSingleShot(True)
        self.suggest_timer.timeout.connect(self.fetch_suggestions)
        self.url_bar.textEdited.connect(self.on_text_edited)
        self.worker = None

        favourite_btn = QPushButton("★")
        favourite_btn.setFixedWidth(36)
        favourite_btn.setToolTip("Избранное")
        self.favourite_menu = QMenu(self)
        self.favourite_menu.aboutToShow.connect(self.update_favourite_menu)
        favourite_btn.setMenu(self.favourite_menu)

        menu_btn = QPushButton("⋮")
        menu_btn.setFixedWidth(32)
        menu = QMenu(self)
        menu.addAction("Новая вкладка", lambda: self.add_new_tab())
        menu.addSeparator()
        menu.addAction("История", self.show_history)
        menu.addAction("Удалить данные", self.clear_all_data)
        menu.addSeparator()
        menu.addAction("Настройки", self.open_settings)
        menu_btn.setMenu(menu)

        nav_layout.addWidget(back_btn)
        nav_layout.addWidget(forward_btn)
        nav_layout.addWidget(reload_btn)
        nav_layout.addWidget(home_btn)
        nav_layout.addWidget(self.url_bar)
        nav_layout.addWidget(favourite_btn)
        nav_layout.addWidget(menu_btn)
        main_layout.addWidget(nav_panel)

        self.pages_stack = QStackedWidget()
        main_layout.addWidget(self.pages_stack)

        self.apply_theme(refresh_home=False)
        self.add_new_tab()

    # ---------- Избранное ----------
    def update_favourite_menu(self):
        self.favourite_menu.clear()
        self.favourite_menu.addAction("★ Добавить эту страницу", self.add_favourite)
        self.favourite_menu.addSeparator()

        if not self.favourites:
            empty_action = self.favourite_menu.addAction("Список пуст")
            empty_action.setEnabled(False)
            return

        for fav in self.favourites:
            title = fav["title"][:28] + "..." if len(fav["title"]) > 28 else fav["title"]
            self.favourite_menu.addAction(
                title,
                lambda checked=False, u=fav["url"]: self.current_browser().setUrl(QUrl(u))
            )

    def add_favourite(self):
        url = self.current_browser().url().toString()
        if url.startswith(("data:text/html", "file://")):
            return
        title = self.current_browser().title() or url
        if not any(fav["url"] == url for fav in self.favourites):
            self.favourites.append({"title": title, "url": url})
            self.save_data()

    # ---------- JSON ----------
    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.search_engine = data.get("search_engine", self.search_engine)
                self.current_theme = data.get("theme", "dark")
                self.favourites = data.get("favourites", [])
                raw_hist = data.get("history", [])
                self.history_list = [h for h in raw_hist if isinstance(h, dict)]
            except Exception:
                pass

    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "search_engine": self.search_engine,
                    "theme": self.current_theme,
                    "favourites": self.favourites,
                    "history": self.history_list[-150:]
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # ---------- Тема ----------
    def apply_theme(self, refresh_home=True):
        theme = THEMES.get(self.current_theme, THEMES["dark"])
        self.setStyleSheet(theme["qss"])
        if refresh_home and self.url_bar.text() == "innet://home":
            self.open_home()

    # ---------- Подсказки ----------
    def on_text_edited(self, text):
        text = text.strip()
        if not text or text.startswith(("http://", "https://", "innet://")):
            self.completer_model.setStringList([])
            return
        self.suggest_timer.start(250)

    def fetch_suggestions(self):
        query = self.url_bar.text().strip()
        if query:
            self.worker = SuggestWorker(query)
            self.worker.results_ready.connect(self.update_suggestions)
            self.worker.start()

    def update_suggestions(self, suggestions):
        self.completer_model.setStringList(suggestions)
        if suggestions and self.url_bar.hasFocus():
            self.completer.complete()

    def on_suggestion_clicked(self, text):
        self.url_bar.setText(text)
        self.navigate_to_url()

    # ---------- Навигация ----------
    def current_browser(self):
        return self.pages_stack.currentWidget()

    def _background_css(self):
        if not os.path.exists(BACKGROUND_FILE):
            print("[InNET] BG: файл не найден:", os.path.abspath(BACKGROUND_FILE))
            return "none"
        abs_path = os.path.abspath(BACKGROUND_FILE)
        print("[InNET] BG path:", abs_path, "| size:", os.path.getsize(abs_path), "bytes")
        # Относительный путь — резолвится от baseUrl (file:// папка проекта)
        return f"url('{os.path.basename(BACKGROUND_FILE)}')"

    def get_home_html(self):
        t = THEMES.get(self.current_theme, THEMES["dark"])

        logo_html = ""
        if os.path.exists(LOGO_FILE):
            try:
                with open(LOGO_FILE, "rb") as f:
                    img_base64 = base64.b64encode(f.read()).decode("utf-8")
                logo_html = f'<img class="brand-logo" src="data:image/png;base64,{img_base64}" alt="InNET">'
            except Exception as e:
                print("[InNET] Ошибка чтения логотипа:", e)
                logo_html = ""

        bg_css = self._background_css()
        if bg_css == "none":
            bg_overlay = "transparent"
        else:
            if self.current_theme == "light":
                bg_overlay = "rgba(255, 255, 255, 0.55)"
            else:
                bg_overlay = "rgba(0, 0, 0, 0.45)"

        return (
            HOME_HTML
            .replace("{logo}", logo_html)
            .replace("{search_engine}", self.search_engine)
            .replace("{home_bg}", t["home_bg"])
            .replace("{home_text}", t["home_text"])
            .replace("{home_card}", t["home_card"])
            .replace("{home_border}", t["home_border"])
            .replace("{accent}", t["accent"])
            .replace("{bg_image_css}", bg_css)
            .replace("{bg_overlay}", bg_overlay)
        )

    def _load_home(self, browser):
        """Сохраняем HTML в файл рядом с картинкой и грузим через file:// URL.
        Это гарантирует, что QtWebEngine увидит background.jpg."""
        html = self.get_home_html()
        try:
            with open(HOME_TMP_FILE, "w", encoding="utf-8") as f:
                f.write(html)
            file_url = QUrl.fromLocalFile(os.path.abspath(HOME_TMP_FILE))
            browser.setUrl(file_url)
        except Exception as e:
            print("[InNET] Не удалось загрузить главную через файл:", e)
            # fallback
            base_url = QUrl.fromLocalFile(os.path.abspath(".") + os.sep)
            browser.setHtml(html, base_url)

    def add_new_tab(self, url=None):
        browser = QWebEngineView()
        page = QWebEnginePage(self.profile, browser)
        browser.setPage(page)

        self.pages_stack.addWidget(browser)

        index = self.tab_bar.addTab("Новая вкладка")
        self.tab_bar.setCurrentIndex(index)

        browser.urlChanged.connect(lambda qurl, b=browser: self.update_url_bar(qurl, b))
        browser.titleChanged.connect(lambda t, b=browser: self.update_tab_title(t, b))

        if url:
            browser.setUrl(QUrl(url))
        else:
            self._load_home(browser)
            self.url_bar.setText("innet://home")

    def switch_tab(self, index):
        if index >= 0:
            self.pages_stack.setCurrentIndex(index)
            browser = self.current_browser()
            if browser:
                self.update_url_bar(browser.url(), browser)

    def close_tab(self, index):
        if self.tab_bar.count() < 2:
            self.open_home()
            return
        widget = self.pages_stack.widget(index)
        self.tab_bar.removeTab(index)
        self.pages_stack.removeWidget(widget)
        widget.deleteLater()

    def update_tab_title(self, title, browser):
        index = self.pages_stack.indexOf(browser)
        url_str = browser.url().toString()
        if index != -1:
            if url_str.startswith(("data:text/html", "file://")) or url_str.endswith(HOME_TMP_FILE):
                self.tab_bar.setTabText(index, "История" if self.url_bar.text() == "innet://history" else "Главная")
            else:
                short_title = title[:18] + "..." if len(title) > 18 else title
                self.tab_bar.setTabText(index, short_title or "Загрузка...")

        if title and not url_str.startswith(("data:text/html", "file://")):
            if not self.history_list or self.history_list[-1]["url"] != url_str:
                self.history_list.append({
                    "title": title,
                    "url": url_str,
                    "time": datetime.now().strftime("%H:%M · %d.%m")
                })
                self.save_data()

    def open_home(self):
        browser = self.current_browser()
        if browser:
            self._load_home(browser)
            self.url_bar.setText("innet://home")

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text or text == "innet://home":
            self.open_home()
            return
        if text == "innet://history":
            self.show_history()
            return

        browser = self.current_browser()
        if "." in text and " " not in text:
            if not text.startswith(("http://", "https://")):
                text = "https://" + text
            browser.setUrl(QUrl(text))
        else:
            encoded = urllib.parse.quote(text)
            browser.setUrl(QUrl(f"{self.search_engine}{encoded}"))

    def update_url_bar(self, qurl, browser):
        if browser != self.current_browser():
            return
        url_str = qurl.toString()
        if url_str.startswith(("data:text/html", "file://")):
            if self.url_bar.text() != "innet://history":
                self.url_bar.setText("innet://home")
        else:
            self.url_bar.setText(url_str)

    # ---------- История и настройки ----------
    def show_history(self):
        t = THEMES.get(self.current_theme, THEMES["dark"])
        items_html = "".join(
            f'<div class="item">'
            f'<span class="time">{item["time"]}</span>'
            f'<a href="{item["url"]}">{item["title"]}</a>'
            f'<div class="url">{item["url"]}</div>'
            f'</div>'
            for item in reversed(self.history_list)
        ) or "<p>История посещений пока пуста</p>"

        history_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="UTF-8">
        <style>
            body {{ background: {t['home_bg']}; color: {t['home_text']}; font-family: sans-serif; padding: 40px; max-width: 800px; margin: 0 auto; }}
            h2 {{ color: {t['accent']}; border-bottom: 1px solid {t['home_border']}; padding-bottom: 12px; }}
            .item {{ background: {t['home_card']}; border: 1px solid {t['home_border']}; padding: 12px 16px; border-radius: 2px; margin-bottom: 10px; }}
            .time {{ opacity: 0.6; font-size: 12px; margin-right: 10px; }}
            a {{ color: {t['home_text']}; font-weight: bold; text-decoration: none; font-size: 15px; }}
            a:hover {{ color: {t['accent']}; }}
            .url {{ opacity: 0.7; font-size: 12px; margin-top: 4px; }}
        </style>
        </head>
        <body>
            <h2>История посещений InNET</h2>
            {items_html}
        </body>
        </html>
        """
        self.add_new_tab()
        self.url_bar.setText("innet://history")
        self.current_browser().setHtml(history_html)
        self.tab_bar.setTabText(self.tab_bar.currentIndex(), "История")

    def clear_all_data(self):
        self.profile.cookieStore().deleteAllCookies()
        self.profile.clearHttpCache()
        self.history_list.clear()
        self.save_data()
        QMessageBox.information(self, "InNET", "Куки, кэш и история очищены!")

    def open_settings(self):
        theme = THEMES.get(self.current_theme, THEMES["dark"])
        dialog = QDialog(self)
        dialog.setWindowTitle("Настройки InNET")
        dialog.setFixedSize(380, 240)
        dialog.setStyleSheet(theme["qss"])

        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Тема оформления:"))
        theme_combo = QComboBox()
        for key, val in THEMES.items():
            theme_combo.addItem(val["name"], key)
        idx_t = theme_combo.findData(self.current_theme)
        if idx_t >= 0:
            theme_combo.setCurrentIndex(idx_t)
        layout.addWidget(theme_combo)

        layout.addWidget(QLabel("Поисковая система по умолчанию:"))
        search_combo = QComboBox()
        search_combo.addItem("Google", "https://google.com/search?q=")
        search_combo.addItem("Яндекс", "https://ya.ru/search/?text=")
        search_combo.addItem("Startpage (Приватный)", "https://startpage.com/sp/search?query=")
        idx_s = search_combo.findData(self.search_engine)
        if idx_s >= 0:
            search_combo.setCurrentIndex(idx_s)
        layout.addWidget(search_combo)

        layout.addStretch()

        save_btn = QPushButton("Сохранить настройки")
        save_btn.setStyleSheet(f"background-color: {theme['accent']}; color: #ffffff; font-weight: bold; padding: 8px; border-radius: 2px;")

        def save_settings():
            self.current_theme = theme_combo.currentData()
            self.search_engine = search_combo.currentData()
            self.save_data()
            self.apply_theme()
            dialog.accept()

        save_btn.clicked.connect(save_settings)
        layout.addWidget(save_btn)

        dialog.exec()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InNETBrowser()
    window.show()
    sys.exit(app.exec())