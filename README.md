# InNET

**A lightweight, minimalist desktop browser built with Python and PySide6.**

[![Version](https://img.shields.io/badge/version-0.5-blue.svg)](https://github.com/pysomeonee-byte/InNET/releases)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)]()
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)]()
[![PySide6](https://img.shields.io/badge/PySide6-6.x-green.svg)]()
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

InNET is not "yet another Chrome". It is a small, focused project: a comfortable browser without unnecessary parts, where every feature is clear and configurable in a couple of clicks.

![InNET screenshot](screenshot.png)

## Features

- **Three themes:** Dark, Light, and a neon Cyberpunk "Matrix" theme — switched in settings, applied instantly without restart.
- **Live home page:** A large clock with the date, a search bar, and quick-link tiles. You can replace the background with your own image and adjust the dim overlay so the text stays readable.
- **Address bar with suggestions:** Live search suggestions appear as you type. Choose your default engine: Google, Yandex, Startpage, DuckDuckGo, or Bing.
- **History and bookmarks:** Stored locally with visit date and time. Clear history in one click; add bookmarks with the star on the toolbar.
- **Bilingual UI:** English by default, switchable to Russian in settings — including day and month names on the home page.
- **Local data:** Everything is stored in a single `innet_data.json` file next to the executable. No sync, no cloud.

## Installation

### For users (Windows)

Download the latest installer from the [Releases](https://github.com/pysomeonee-byte/InNET/releases) page and run it.

> **Note:** Windows SmartScreen may show a warning because the build is unsigned. Click **"More info" → "Run anyway"**. This is normal for open-source projects.

### For developers (from source)

1. Clone the repository:
   ```bash
   git clone https://github.com/pysomeonee-byte/InNET.git
   cd InNET

    Create and activate a virtual environment:
    bash

    python -m venv .venv
    .venv\Scripts\activate  # On Windows
    # source .venv/bin/activate  # On Linux/macOS

    Install dependencies:
    bash

    pip install -r requirements.txt

    Run the browser:
    bash

    python main.py

Building the executable

To build the .exe yourself using PyInstaller:

    Make sure you have pillow installed (needed to convert the icon):
    bash

    pip install pillow

    Build the app:
    bash

    pyinstaller --noconfirm --windowed --name InNET --icon=logo.ico --add-data "logo.png;." --add-data "background.jpg;." --collect-all PySide6 main.py

The executable will be in the dist/InNET/ folder.

    To build the installer, open installer.iss in Inno Setup and compile it. The result will be in the installer_output/ folder.

Tech Stack

    Python 3.9+

    PySide6 (Qt 6) — for the UI and the QtWebEngine (Chromium) browser engine.

    PyInstaller — for building the standalone executable.

    Inno Setup — for creating the Windows installer.

Project Structure
text

InNET/
├── main.py             # The main application code
├── installer.iss       # Inno Setup script for the installer
├── requirements.txt    # Python dependencies
├── logo.png            # App logo (for the home page)
├── logo.ico            # App icon (for the exe and installer)
├── background.jpg      # Default background for the home page
├── screenshot.png      # Screenshot for the README and website
└── index.html          # The landing page for the browser

License

This project is licensed under the MIT License. See the LICENSE file for details.
🇷🇺 О проекте (на русском)

InNET — это лёгкий и минималистичный десктопный браузер для Windows, написанный на Python с использованием PySide6 (QtWebEngine).

Это не «ещё один Chrome»: у проекта скромная цель — собрать удобный браузер без лишних деталей, в котором каждая функция понятна и настраивается в пару кликов.
Возможности

    Три темы: тёмная, светлая и неоновая «киберпанк» — переключаются в настройках и применяются сразу.

    Живая главная страница: крупные часы с датой, строка поиска и плитки быстрых ссылок. Фон можно заменить своей картинкой, а затемнение отрегулировать ползунком.

    Адресная строка с подсказками: при вводе подтягиваются живые подсказки. Поисковик выбирается в настройках.

    История и избранное: хранятся локально, с датой и временем визита.

    Два языка интерфейса: по умолчанию английский, в настройках переключается на русский.

Как запустить (для разработчика)

    Клонируйте репозиторий: git clone https://github.com/pysomeonee-byte/InNET.git

    Создайте виртуальное окружение: python -m venv .venv

    Активируйте его: .venv\Scripts\activate (Windows)

    Установите зависимости: pip install -r requirements.txt

    Запустите: python main.py
