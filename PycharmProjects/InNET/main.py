import sys
import os
import json
import base64
import urllib.request
import urllib.parse
from datetime import datetime
from PySide6.QtCore import QUrl, QTimer, Qt, QStringListModel, QThread, Signal, QSize
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabBar, QStackedWidget, QPushButton, QLineEdit, QMenu,
    QDialog, QLabel, QComboBox, QMessageBox, QCompleter,
    QListWidget, QListWidgetItem, QCheckBox, QSpinBox, QGroupBox,
    QFormLayout, QDialogButtonBox, QFrame, QScrollArea
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineSettings


LOGO_FILE = "logo.png"
DATA_FILE = "innet_data.json"
BACKGROUND_FILE = "background.jpg"
HOME_TMP_FILE = "_innet_home.html"


# =====================================================================
# 1. ГЕНЕРАТОР СТИЛЕЙ И ТЕМ ОФОРМЛЕНИЯ
# =====================================================================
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
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {bg_input};
        color: {text_main};
        border: 1px solid {border_col};
        border-radius: 2px;
        padding: 6px 14px;
        font-size: 14px;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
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
    QListWidget#SettingsNav {{
        background-color: {bg_top};
        color: {text_main};
        border: none;
        border-radius: 2px;
        padding: 4px;
        font-size: 14px;
    }}
    QListWidget#SettingsNav::item {{
        padding: 10px 14px;
        border-radius: 2px;
        margin-bottom: 2px;
    }}
    QListWidget#SettingsNav::item:selected {{
        background-color: {hover_col};
        color: {accent_col};
    }}
    QGroupBox {{
        border: 1px solid {border_col};
        border-radius: 2px;
        margin-top: 18px;
        padding-top: 10px;
        font-size: 13px;
        color: {text_muted};
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 6px;
        color: {text_muted};
    }}
    QLabel#SettingsTitle {{
        font-size: 20px;
        font-weight: 600;
        color: {text_main};
    }}
    QLabel#SettingsHint {{
        color: {text_muted};
        font-size: 12px;
    }}
    QCheckBox {{
        color: {text_main};
        font-size: 14px;
        spacing: 8px;
    }}
    QDialogButtonBox QPushButton {{
        min-width: 90px;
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


# =====================================================================
# 2. HTML ГЛАВНОЙ
# =====================================================================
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
            font-size: {clock_size}px;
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


# =====================================================================
# 3. ПОТОК ПОДСКАЗОК
# =====================================================================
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


# =====================================================================
# 4. ДИАЛОГ НАСТРОЕК (как в нормальных браузерах)
# =====================================================================
class SettingsDialog(QDialog):
    """Настройки с боковым меню разделов: Общие, Внешний вид, Поиск, Конфиденциальность, О браузере."""

    SECTIONS = [
        ("general", "Общие"),
        ("appearance", "Внешний вид"),
        ("search", "Поиск"),
        ("privacy", "Конфиденциальность"),
        ("about", "О браузере"),
    ]

    def __init__(self, browser: "InNETBrowser", parent=None):
        super().__init__(parent)
        self.browser = browser
        self.setWindowTitle("Настройки InNET")
        self.resize(760, 520)
        self.setStyleSheet(THEMES.get(browser.current_theme, THEMES["dark"])["qss"])

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- Левое меню ---
        self.nav = QListWidget()
        self.nav.setObjectName("SettingsNav")
        self.nav.setFixedWidth(200)
        for key, label in self.SECTIONS:
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, key)
            self.nav.addItem(item)
        self.nav.currentRowChanged.connect(self._switch_section)
        root.addWidget(self.nav)

        # --- Правая часть: заголовок + стек страниц ---
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(24, 20, 24, 16)
        right_layout.setSpacing(12)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_general())
        self.stack.addWidget(self._build_appearance())
        self.stack.addWidget(self._build_search())
        self.stack.addWidget(self._build_privacy())
        self.stack.addWidget(self._build_about())
        right_layout.addWidget(self.stack, 1)

        # --- Кнопки ---
        buttons = QDialogButtonBox()
        save_btn = buttons.addButton("Сохранить", QDialogButtonBox.AcceptRole)
        cancel_btn = buttons.addButton("Отмена", QDialogButtonBox.RejectRole)
        apply_btn = buttons.addButton("Применить", QDialogButtonBox.ApplyRole)
        save_btn.clicked.connect(self._save_and_close)
        cancel_btn.clicked.connect(self.reject)
        apply_btn.clicked.connect(self._apply)
        right_layout.addWidget(buttons)

        root.addWidget(right, 1)

        # Выбираем первый раздел
        self.nav.setCurrentRow(0)

    # ---------- Раздел «Общие» ----------
    def _build_general(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("Общие")
        title.setObjectName("SettingsTitle")
        layout.addWidget(title)

        group = QGroupBox("Запуск")
        form = QFormLayout(group)
        form.setLabelAlignment(Qt.AlignLeft)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)

        self.start_page_combo = QComboBox()
        self.start_page_combo.addItem("Главная страница InNET", "home")
        self.start_page_combo.addItem("Пустая страница", "blank")
        idx = self.start_page_combo.findData(self.browser.settings.get("start_page", "home"))
        if idx >= 0:
            self.start_page_combo.setCurrentIndex(idx)
        form.addRow("Стартовая страница:", self.start_page_combo)

        self.restore_tabs_check = QCheckBox("Восстанавливать вкладки при запуске (в разработке)")
        self.restore_tabs_check.setChecked(self.browser.settings.get("restore_tabs", False))
        self.restore_tabs_check.setEnabled(False)
        form.addRow("", self.restore_tabs_check)

        layout.addWidget(group)

        group2 = QGroupBox("История")
        form2 = QFormLayout(group2)
        self.history_limit_spin = QSpinBox()
        self.history_limit_spin.setRange(10, 2000)
        self.history_limit_spin.setSingleStep(10)
        self.history_limit_spin.setValue(int(self.browser.settings.get("history_limit", 150)))
        form2.addRow("Хранить записей истории:", self.history_limit_spin)
        layout.addWidget(group2)

        layout.addStretch()
        return page

    # ---------- Раздел «Внешний вид» ----------
    def _build_appearance(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("Внешний вид")
        title.setObjectName("SettingsTitle")
        layout.addWidget(title)

        group = QGroupBox("Тема")
        form = QFormLayout(group)
        self.theme_combo = QComboBox()
        for key, val in THEMES.items():
            self.theme_combo.addItem(val["name"], key)
        idx = self.theme_combo.findData(self.browser.current_theme)
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        form.addRow("Тема оформления:", self.theme_combo)
        layout.addWidget(group)

        group2 = QGroupBox("Главная страница")
        form2 = QFormLayout(group2)
        self.clock_size_spin = QSpinBox()
        self.clock_size_spin.setRange(48, 200)
        self.clock_size_spin.setSingleStep(4)
        self.clock_size_spin.setValue(int(self.browser.settings.get("clock_size", 112)))
        form2.addRow("Размер часов (px):", self.clock_size_spin)

        self.show_clock_check = QCheckBox("Показывать часы на главной")
        self.show_clock_check.setChecked(self.browser.settings.get("show_clock", True))
        form2.addRow("", self.show_clock_check)

        self.bg_overlay_spin = QSpinBox()
        self.bg_overlay_spin.setRange(0, 90)
        self.bg_overlay_spin.setSuffix(" %")
        self.bg_overlay_spin.setValue(int(self.browser.settings.get("bg_overlay", 45)))
        form2.addRow("Затемнение фона:", self.bg_overlay_spin)
        layout.addWidget(group2)

        layout.addStretch()
        return page

    # ---------- Раздел «Поиск» ----------
    def _build_search(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("Поиск")
        title.setObjectName("SettingsTitle")
        layout.addWidget(title)

        group = QGroupBox("Поисковая система по умолчанию")
        form = QFormLayout(group)
        self.search_combo = QComboBox()
        self.search_combo.addItem("Google", "https://google.com/search?q=")
        self.search_combo.addItem("Яндекс", "https://ya.ru/search/?text=")
        self.search_combo.addItem("Startpage (Приватный)", "https://startpage.com/sp/search?query=")
        self.search_combo.addItem("DuckDuckGo (Приватный)", "https://duckduckgo.com/?q=")
        self.search_combo.addItem("Bing", "https://www.bing.com/search?q=")
        idx = self.search_combo.findData(self.browser.search_engine)
        if idx >= 0:
            self.search_combo.setCurrentIndex(idx)
        form.addRow("Поисковик:", self.search_combo)
        layout.addWidget(group)

        group2 = QGroupBox("Подсказки")
        form2 = QFormLayout(group2)
        self.suggest_enabled_check = QCheckBox("Показывать живые подсказки при вводе")
        self.suggest_enabled_check.setChecked(self.browser.settings.get("suggest_enabled", True))
        form2.addRow("", self.suggest_enabled_check)

        self.suggest_delay_spin = QSpinBox()
        self.suggest_delay_spin.setRange(100, 1500)
        self.suggest_delay_spin.setSingleStep(50)
        self.suggest_delay_spin.setSuffix(" мс")
        self.suggest_delay_spin.setValue(int(self.browser.settings.get("suggest_delay", 250)))
        form2.addRow("Задержка перед запросом:", self.suggest_delay_spin)
        layout.addWidget(group2)

        layout.addStretch()
        return page

    # ---------- Раздел «Конфиденциальность» ----------
    def _build_privacy(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("Конфиденциальность")
        title.setObjectName("SettingsTitle")
        layout.addWidget(title)

        group = QGroupBox("Данные")
        v = QVBoxLayout(group)
        clear_history_btn = QPushButton("Очистить историю")
        clear_history_btn.clicked.connect(self._clear_history)
        clear_cache_btn = QPushButton("Очистить кэш и куки")
        clear_cache_btn.clicked.connect(self._clear_cache)
        v.addWidget(clear_history_btn)
        v.addWidget(clear_cache_btn)
        layout.addWidget(group)

        group2 = QGroupBox("Приватность")
        v2 = QVBoxLayout(group2)
        self.dnt_check = QCheckBox("Отправлять запрос Do Not Track")
        self.dnt_check.setChecked(self.browser.settings.get("do_not_track", False))
        v2.addWidget(self.dnt_check)
        layout.addWidget(group2)

        layout.addStretch()
        return page

    # ---------- Раздел «О браузере» ----------
    def _build_about(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        title = QLabel("О браузере")
        title.setObjectName("SettingsTitle")
        layout.addWidget(title)

        info = QLabel(
            "<b>InNET</b> — лёгкий браузер на PySide6.<br><br>"
            "Версия: <b>1.1.0</b><br>"
            "Движок: QtWebEngine (Chromium)<br>"
            "Темы: Dark / Light / Neon<br>"
            "Функции: вкладки, история, избранное, живые подсказки, темы, фон на главной.<br><br>"
            "<span style='opacity:0.6'>Сделано на Python + PySide6.</span>"
        )
        info.setWordWrap(True)
        info.setObjectName("SettingsHint")
        layout.addWidget(info)

        data_label = QLabel(f"Файл данных: <code>{os.path.abspath(DATA_FILE)}</code>")
        data_label.setObjectName("SettingsHint")
        data_label.setWordWrap(True)
        layout.addWidget(data_label)

        layout.addStretch()
        return page

    # ---------- Переключение разделов ----------
    def _switch_section(self, row):
        if 0 <= row < self.stack.count():
            self.stack.setCurrentIndex(row)

    # ---------- Действия ----------
    def _clear_history(self):
        self.browser.history_list.clear()
        self.browser.save_data()
        QMessageBox.information(self, "InNET", "История очищена.")

    def _clear_cache(self):
        self.browser.profile.cookieStore().deleteAllCookies()
        self.browser.profile.clearHttpCache()
        QMessageBox.information(self, "InNET", "Куки и кэш очищены.")

    def _apply(self):
        b = self.browser
        # Общие
        b.settings["start_page"] = self.start_page_combo.currentData()
        b.settings["history_limit"] = self.history_limit_spin.value()
        # Внешний вид
        b.current_theme = self.theme_combo.currentData()
        b.settings["clock_size"] = self.clock_size_spin.value()
        b.settings["show_clock"] = self.show_clock_check.isChecked()
        b.settings["bg_overlay"] = self.bg_overlay_spin.value()
        # Поиск
        b.search_engine = self.search_combo.currentData()
        b.settings["suggest_enabled"] = self.suggest_enabled_check.isChecked()
        b.settings["suggest_delay"] = self.suggest_delay_spin.value()
        # Приватность
        b.settings["do_not_track"] = self.dnt_check.isChecked()

        b.apply_theme(refresh_home=True)
        b.save_data()

        # Применяем задержку подсказок на лету
        b.suggest_timer.setInterval(int(b.settings["suggest_delay"]))

    def _save_and_close(self):
        self._apply()
        self.accept()


# =====================================================================
# 5. ГЛАВНОЕ ОКНО
# =====================================================================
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

        # Значения настроек по умолчанию
        self.settings = {
            "start_page": "home",
            "history_limit": 150,
            "clock_size": 112,
            "show_clock": True,
            "bg_overlay": 45,
            "suggest_enabled": True,
            "suggest_delay": 250,
            "do_not_track": False,
        }
        self.load_data()

        self.profile = QWebEngineProfile.defaultProfile()
        self.profile.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        self.profile.settings().setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)

        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.setCentralWidget(central_widget)

        # --- ЭТАЖ 1: Вкладки ---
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

        # --- ЭТАЖ 2: Навигация ---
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
        self.suggest_timer.setInterval(int(self.settings.get("suggest_delay", 250)))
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
        menu.addAction("Настройки", self.open_settings)
        menu.addSeparator()
        menu.addAction("Удалить данные", self.clear_all_data)
        menu_btn.setMenu(menu)

        nav_layout.addWidget(back_btn)
        nav_layout.addWidget(forward_btn)
        nav_layout.addWidget(reload_btn)
        nav_layout.addWidget(home_btn)
        nav_layout.addWidget(self.url_bar)
        nav_layout.addWidget(favourite_btn)
        nav_layout.addWidget(menu_btn)
        main_layout.addWidget(nav_panel)

        # --- ЭТАЖ 3: Стек страниц ---
        self.pages_stack = QStackedWidget()
        main_layout.addWidget(self.pages_stack)

        self.apply_theme(refresh_home=False)

        if self.settings.get("start_page") == "blank":
            self.add_new_tab(url="about:blank")
        else:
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

                # Подтягиваем дополнительные настройки
                saved_settings = data.get("settings", {})
                for key in self.settings:
                    if key in saved_settings:
                        self.settings[key] = saved_settings[key]
            except Exception:
                pass

    def save_data(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "search_engine": self.search_engine,
                    "theme": self.current_theme,
                    "favourites": self.favourites,
                    "history": self.history_list[-int(self.settings.get("history_limit", 150)):],
                    "settings": self.settings,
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
        if not self.settings.get("suggest_enabled", True):
            self.completer_model.setStringList([])
            return
        text = text.strip()
        if not text or text.startswith(("http://", "https://", "innet://")):
            self.completer_model.setStringList([])
            return
        self.suggest_timer.start(int(self.settings.get("suggest_delay", 250)))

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

    # ---------- Вкладки ----------
    def current_browser(self):
        return self.pages_stack.currentWidget()

    def _background_css(self):
        if not os.path.exists(BACKGROUND_FILE):
            return "none"
        return f"url('{os.path.basename(BACKGROUND_FILE)}')"

    def get_home_html(self):
        t = THEMES.get(self.current_theme, THEMES["dark"])

        logo_html = ""
        if os.path.exists(LOGO_FILE):
            try:
                with open(LOGO_FILE, "rb") as f:
                    img_base64 = base64.b64encode(f.read()).decode("utf-8")
                logo_html = f'<img class="brand-logo" src="data:image/png;base64,{img_base64}" alt="InNET">'
            except Exception:
                logo_html = ""

        bg_css = self._background_css()
        if bg_css == "none":
            bg_overlay = "transparent"
        else:
            alpha = max(0, min(90, int(self.settings.get("bg_overlay", 45)))) / 100.0
            if self.current_theme == "light":
                bg_overlay = f"rgba(255, 255, 255, {alpha})"
            else:
                bg_overlay = f"rgba(0, 0, 0, {alpha})"

        clock_size = int(self.settings.get("clock_size", 112))
        clock_visible = self.settings.get("show_clock", True)

        html = (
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
            .replace("{clock_size}", str(clock_size))
        )

        if not clock_visible:
            html = html.replace(
                '<div class="clock" id="clock">--:--</div>',
                '<div class="clock" id="clock" style="display:none">--:--</div>'
            ).replace(
                '<div class="date" id="date"></div>',
                '<div class="date" id="date" style="display:none"></div>'
            )

        return html

    def _load_home(self, browser):
        html = self.get_home_html()
        try:
            with open(HOME_TMP_FILE, "w", encoding="utf-8") as f:
                f.write(html)
            file_url = QUrl.fromLocalFile(os.path.abspath(HOME_TMP_FILE))
            browser.setUrl(file_url)
        except Exception:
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

    # ---------- История ----------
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

    # ---------- Настройки ----------
    def open_settings(self):
        dialog = SettingsDialog(self, self)
        dialog.exec()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InNETBrowser()
    window.show()
    sys.exit(app.exec())