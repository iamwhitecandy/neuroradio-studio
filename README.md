# NeuroRadio 24/7 — Autonomous Local AI Web Radio Studio

[English](#english) | [Русский](#русский)

## English

Self-hosted autonomous web radio studio with a background broadcast production pipeline: harvests news from international RSS feeds and encyclopedic topics from Wikipedia, compiles structured show scripts, synthesizes two distinct voice profiles via `edge-tts` with FFmpeg DSP mastering, and alternates talk segments with dynamic music sets sourced from the local library and YouTube (`yt-dlp`).

### Live Demo & Screenshots

- **Interactive Demo (GitHub Pages):** [Open NeuroRadio 24/7 Demo](https://iamwhitecandy.github.io/neuroradio-studio/) *(standalone browser demo with local `/api/*` emulation and procedural Web Audio synthesizer)*.

#### Web Studio Console & Broadcast Production Pipeline
![NeuroRadio Live Studio Console](docs/screenshots/01-live-console-en.png)

#### Local Track Cache Manager
![Track Cache Manager](docs/screenshots/02-track-cache-en.png)

### Features

- Background broadcast director continuously pre-rendering upcoming talk episodes and dynamic playlists into a lookahead queue.
- Four core programming formats: global news & economy analysis, science & technology briefings, knowledge features, and thought experiments — plus on-demand custom topics and topic-filtered news.
- Dedicated `Talk Only (No Music)` and `Music Only (No Talk)` stream modes.
- TTS phonetic normalization pipeline: CMUdict-based transcription (`pronouncing`) for English terms and loanwords, CamelCase and acronym expansion, currency and unit verbalization.
- Parallel speech synthesis (`edge-tts` with automatic `gTTS` fallback), procedural jingle and ambient bed generation (`numpy`), and broadcast loudness mastering through FFmpeg.
- Browser studio console featuring a Web Audio API orb visualizer, live teleprompter, AI pipeline decision log, direct YouTube track injection, and a local track cache manager (custom audio uploads and deletion with re-download blocklisting).

### Tech Stack

- **Backend**: Python 3.10+, Flask
- **Audio & TTS**: `edge-tts`, `gTTS`, `numpy`, `imageio-ffmpeg`, `yt-dlp`
- **Content & Phonetics**: `feedparser`, `requests`, `pronouncing`
- **Frontend**: HTML5, CSS, Vanilla JS (Canvas + Web Audio API)

### Project Structure

- `app.py` — Flask HTTP API and static/media file delivery.
- `config.py` — directory paths, synthetic voice profiles, default RSS feeds, seed tracks, and YouTube query pools.
- `core/radio_director.py` — background segment production loop, preload queue, and live station state.
- `core/info_harvester.py` — RSS feed harvesting and translation, full-paragraph extraction, and Wikipedia API topic loader.
- `core/dj_brain.py` — rubric rotation, dynamic set sizing, and script assembly (including listener requests).
- `core/phonetics.py` — phonetic adaptation of Latin terms, numbers, and acronyms for TTS.
- `core/audio_mixer.py` — procedural jingles, parallel TTS synthesis, and FFmpeg track mixing/mastering.
- `core/music_selector.py` — single-track search and download via `yt-dlp`, mix filtering, and local cache management.
- `static/index.html` — web studio UI and audio player.
- `start_radio.bat` — Windows quick-start launcher script.

### Setup & Run

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Once started, the studio console is available at `http://localhost:8080`. No paid API keys are required.

### Environment Variables

Optional configuration flags:
- `PORT` — HTTP server port (default: `8080`).
- `NO_BROWSER=1` — disable automatic browser launch on startup.
- `WIKI_USER_AGENT` — custom `User-Agent` header for Wikipedia API requests.

Generated segment caches (`cache/`) and downloaded audio tracks (`music/`) are created automatically on first run and excluded from Git.

---

## Русский

Локальная автономная веб-радиостанция с фоновым конвейером подготовки эфира: собирает новости из международных RSS-лент и познавательные темы из Википедии, формирует сценарии программ, озвучивает их двумя синтетическими профилями через `edge-tts` + DSP-обработку в FFmpeg и чередует разговорные выпуски с музыкальными сетами из локальной фонотеки и YouTube (`yt-dlp`).

### Интерактивное демо и скриншоты

- **Интерактивное демо (GitHub Pages):** [Открыть демо НейроРадио 24/7](https://iamwhitecandy.github.io/neuroradio-studio/?lang=ru) *(автономное демо с локальной эмуляцией API и Web Audio синтезатором)*.

#### Веб-студия и конвейер подготовки эфира
![Эфирная консоль НейроРадио](docs/screenshots/01-live-console.png)

#### Менеджер локального кэша треков
![Менеджер кэша треков](docs/screenshots/02-track-cache.png)

### Возможности

- Фоновый режиссёр эфира с предзагрузкой следующих выпусков и плейлистов в очередь.
- Четыре основных формата: разбор мировых новостей и экономики, наука и технологии, познавательные программы и мысленные эксперименты (плюс кастомные темы и новости по запросу).
- Режимы «Без музыки (только программы)» и «Только музыка».
- Нормализация текста для русского TTS: транскрипция английских слов по фонетическому словарю CMUdict (`pronouncing`), разбор CamelCase и аббревиатур, преобразование валют и единиц измерения.
- Параллельный синтез речи (`edge-tts` с fallback на `gTTS`), процедурная генерация джинглов и фоновой подложки (`numpy`), мастеринг через FFmpeg.
- Веб-интерфейс с Web Audio API визуализацией, телесуфлёром, логом решений конвейера, поиском треков на YouTube и менеджером локального кэша (загрузка своих аудиофайлов, удаление с блокировкой повторного скачивания).

### Стек

- Backend: Python 3.10+, Flask
- Аудио и TTS: `edge-tts`, `gTTS`, `numpy`, `imageio-ffmpeg`, `yt-dlp`
- Контент и фонетика: `feedparser`, `requests`, `pronouncing`
- Frontend: HTML5, CSS, Vanilla JS (Canvas + Web Audio API)

### Структура проекта

- `app.py` — HTTP API (Flask) и раздача статики/аудиофайлов.
- `config.py` — пути, голосовые профили, RSS-ленты по умолчанию, стартовые треки и пул запросов для YouTube.
- `core/radio_director.py` — фоновый цикл продюсирования сегментов, очередь предзагрузки и состояние станции.
- `core/info_harvester.py` — сбор и перевод RSS-новостей, извлечение полных абзацев статей, загрузка тем из Wikipedia API.
- `core/dj_brain.py` — ротация рубрик, расчёт размера музыкальных сетов и сборка сценариев (включая запросы слушателя).
- `core/phonetics.py` — фонетическая адаптация латиницы, чисел и терминов для русского TTS.
- `core/audio_mixer.py` — процедурные джинглы, параллельный TTS-синтез и сведение дорожек через FFmpeg.
- `core/music_selector.py` — поиск и загрузка синглов через `yt-dlp`, фильтрация миксов и управление кэшем.
- `static/index.html` — веб-студия и плеер.
- `start_radio.bat` — скрипт быстрого запуска под Windows.

### Установка и запуск

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

После запуска интерфейс откроется по адресу `http://localhost:8080`. Для работы не требуются платные API-ключи.

Опциональные переменные окружения:
- `PORT` — порт веб-сервера (по умолчанию `8080`).
- `NO_BROWSER=1` — не открывать браузер автоматически при старте.
- `WIKI_USER_AGENT` — пользовательский `User-Agent` для запросов к Wikipedia API.

Кэш сгенерированных сегментов (`cache/`) и загруженные аудиофайлы (`music/`) создаются автоматически при первом запуске и исключены из Git.
