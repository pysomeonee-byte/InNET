import sys
import os
import json
import base64
import urllib.request
import urllib.parse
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


HOME_HTML = """
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <style>
        body {
            background-color: #121212;
            color: #e0e0e0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100vh;
            margin: 0;
        }
        h1 {
            display: flex;
            align-items: center;
            gap: 14px;
            font-size: 48px;
            letter-spacing: 2px;
            margin-bottom: 28px;
            color: #ffffff;
        }
        h1 span { color: #38bdf8; }
        .brand-logo {
            width: 50px;
            height: 50px;
            border-radius: 0;
            object-fit: cover;
        }
        .search-box {
            display: flex;
            width: 100%;
            max-width: 580px;
        }
        input {
            flex: 1;
            padding: 14px 18px;
            font-size: 16px;
            border: 1px solid #3f3f46;
            border-radius: 4px;
            background-color: #1e1e22;
            color: #ffffff;
            outline: none;
        }
        input:focus {
            border-color: #38bdf8;
        }
        .tiles {
            margin-top: 36px;
            display: flex;
            gap: 24px;
        }
        .tile {
            display: flex;
            flex-direction: column;
            align-items: center;
            text-decoration: none;
            color: #cbd5e1;
            width: 84px;
            transition: transform 0.15s;
        }
        .tile:hover {
            transform: translateY(-2px);
            color: #ffffff;
        }
        .tile-icon {
            width: 64px;
            height: 64px;
            background-color: #1e1e22;
            border: 1px solid #2e2e34;
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 8px;
        }
        .tile:hover .tile-icon {
            border-color: #38bdf8;
            background-color: #27272a;
        }
        .tile-icon img {
            width: 32px;
            height: 32px;
            border-radius: 4px;
        }
        .tile span {
            font-size: 12px;
            text-align: center;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            width: 100%;
        }
    </style>
</head>
<body>
    <h1>{logo}<div>In<span>NET</span></div></h1>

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
        
        <a class="tile" href="https://youtube.com">
            <div class="tile-icon">
                <img src="https://www.youtube.com/s/desktop/f7b5e8d4/img/favicon_32.png" alt="YouTube">
            </div>
            <span>YouTube</span>
        </a>
      
    </div>

    <script>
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

DARK_STYLE = """
QMainWindow, QWidget#TopPanel {
    background-color: #18181b;
    color: #e4e4e7;
}
QTabBar {
    background-color: #09090b;
}
QTabBar::tab {
    background-color: #18181b;
    color: #a1a1aa;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    min-width: 120px;
}
QTabBar::tab:selected {
    background-color: #27272a;
    color: #ffffff;
}
QPushButton {
    background-color: #27272a;
    color: #e4e4e7;
    border: none;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 14px;
}
QPushButton:hover {
    background-color: #3f3f46;
}
QPushButton::menu-indicator {
    image: none;
}
QLineEdit {
    background-color: #09090b;
    color: #ffffff;
    border: 1px solid #3f3f46;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 14px;
}
QLineEdit:focus {
    border: 1px solid #38bdf8;
}
QMenu, QListView {
    background-color: #18181b;
    color: #e4e4e7;
    border: 1px solid #3f3f46;
    border-radius: 6px;
    padding: 4px;
    font-size: 14px;
}
QMenu::item, QListView::item {
    padding: 8px 16px;
    border-radius: 4px;
}
QMenu::item:selected, QListView::item:selected {
    background-color: #27272a;
    color: #38bdf8;
}
"""


# Фоновый поток для загрузки подсказок поиска без зависания интерфейса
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
                suggestions = data[1][:6]  # Берем первые 6 подсказок
                self.results_ready.emit(suggestions)
        except Exception:
            self.results_ready.emit([])


class InNETBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("InNET")
        self.resize(1600, 900)
        self.setStyleSheet(DARK_STYLE)

        if os.path.exists(LOGO_FILE):
            self.setWindowIcon(QIcon(LOGO_FILE))

        # Загружаем сохраненные настройки и историю из файла
        self.history_list = []
        self.search_engine = "https://google.com/search?q="
        self.load_data()

        # Основной профиль браузера
        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)

        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.setCentralWidget(central_widget)

        # --- БЛОК 1: Вкладки сверху ---
        tab_bar_container = QWidget()
        tab_bar_container.setStyleSheet("background-color: #09090b;")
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

        # --- БЛОК 2: Панель навигации и строка с подсказками ---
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

        # Настройка живых поисковых подсказок (QCompleter)
        self.completer_model = QStringListModel()
        self.completer = QCompleter(self.completer_model, self)
        self.completer.setCaseSensitivity(Qt.CaseInsensitive)
        self.completer.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self.completer.activated.connect(self.on_suggestion_clicked)
        self.url_bar.setCompleter(self.completer)

        # Таймер задержки (250 мс), чтобы не отправлять запрос на каждую букву мгновенно
        self.suggest_timer = QTimer()
        self.suggest_timer.setSingleShot(True)
        self.suggest_timer.timeout.connect(self.fetch_suggestions)
        self.url_bar.textEdited.connect(self.on_text_edited)
        self.worker = None

        # Меню "Три точки"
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
        nav_layout.addWidget(menu_btn)
        main_layout.addWidget(nav_panel)

        # --- БЛОК 3: Область отображения сайтов ---
        self.pages_stack = QStackedWidget()
        main_layout.addWidget(self.pages_stack)

        self.add_new_tab()

    # --- Работа с файлом сохранения (innet_data.json) ---
    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.search_engine = data.get("search_engine", self.search_engine)
                self.history_list = data.get("history", [])
            except Exception:
                pass

    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "search_engine": self.search_engine,
                    "history": self.history_list[-100:]  # Храним последние 100 ссылок
                }, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    # --- Живые поисковые подсказки ---
    def on_text_edited(self, text):
        text = text.strip()
        if not text or text.startswith(("http://", "https://", "innet://")):
            self.completer_model.setStringList([])
            return
        self.suggest_timer.start(250)

    def fetch_suggestions(self):
        query = self.url_bar.text().strip()
        if not query:
            return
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

    # --- Логика вкладок и навигации ---
    def current_browser(self):
        return self.pages_stack.currentWidget()

    def get_home_html(self):
        logo_html = ""
        if os.path.exists(LOGO_FILE):
            with open(LOGO_FILE, "rb") as f:
                img_base64 = base64.b64encode(f.read()).decode("utf-8")
            logo_html = f'<img class="brand-logo" src="data:image/png;base64,{img_base64}" alt="InNET">'
        return (
            HOME_HTML
            .replace("{logo}", logo_html)
            .replace("{search_engine}", self.search_engine)
        )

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
            browser.setHtml(self.get_home_html())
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
        if index != -1:
            if browser.url().toString().startswith("data:text/html"):
                if self.url_bar.text() == "innet://history":
                    self.tab_bar.setTabText(index, "История")
                else:
                    self.tab_bar.setTabText(index, "Главная")
            else:
                short_title = title[:18] + "..." if len(title) > 18 else title
                self.tab_bar.setTabText(index, short_title or "Загрузка...")

    def open_home(self):
        browser = self.current_browser()
        if browser:
            browser.setHtml(self.get_home_html())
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
            search_url = f"{self.search_engine}{encoded}"
            browser.setUrl(QUrl(search_url))

    def update_url_bar(self, qurl, browser):
        url_str = qurl.toString()
        if not url_str.startswith("data:text/html"):
            if not self.history_list or self.history_list[-1] != url_str:
                self.history_list.append(url_str)
                self.save_data()

        if browser != self.current_browser():
            return
        if url_str.startswith("data:text/html"):
            if self.url_bar.text() != "innet://history":
                self.url_bar.setText("innet://home")
        else:
            self.url_bar.setText(url_str)

    def show_history(self):
        items_html = "".join(
            f'<li><a href="{url}">{url}</a></li>' for url in reversed(self.history_list)
        ) or "<li>История пуста</li>"

        history_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <meta charset="UTF-8">
        <style>
            body {{ background: #121212; color: #e0e0e0; font-family: sans-serif; padding: 40px; }}
            h2 {{ color: #38bdf8; }}
            li {{ margin: 10px 0; }}
            a {{ color: #cbd5e1; text-decoration: none; }}
            a:hover {{ color: #38bdf8; }}
        </style>
        </head>
        <body>
            <h2>История посещений InNET</h2>
            <ul>{items_html}</ul>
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
        dialog = QDialog(self)
        dialog.setWindowTitle("Настройки InNET")
        dialog.setFixedSize(360, 180)
        dialog.setStyleSheet("background-color: #18181b; color: #e4e4e7;")

        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Поисковая система по умолчанию:"))

        combo = QComboBox()
        combo.addItem("Google", "https://google.com/search?q=")
        combo.addItem("Яндекс", "https://ya.ru/search/?text=")
        combo.addItem("Startpage (Приватный)", "https://startpage.com/sp/search?query=")
        combo.setStyleSheet("background-color: #27272a; padding: 6px; border-radius: 4px;")

        idx = combo.findData(self.search_engine)
        if idx >= 0:
            combo.setCurrentIndex(idx)

        save_btn = QPushButton("Сохранить")
        save_btn.setStyleSheet("background-color: #0284c7; color: white; padding: 8px; border-radius: 4px;")

        def save_settings():
            self.search_engine = combo.currentData()
            self.save_data()
            dialog.accept()

        save_btn.clicked.connect(save_settings)
        layout.addWidget(combo)
        layout.addStretch()
        layout.addWidget(save_btn)

        dialog.exec()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InNETBrowser()
    window.show()
    sys.exit(app.exec())