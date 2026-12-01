import json
import threading
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from config import DEFAULT_RSS_FEEDS, STATE_FILE
from core.audio_mixer import AudioMixer
from core.dj_brain import DJBrain
from core.info_harvester import InfoHarvester
from core.music_selector import MusicSelector


class RadioDirector:
    MAX_QUEUE_SIZE = 2

    def __init__(self):
        self._lock = threading.Lock()
        self.state = self._load_state()

        self.harvester = InfoHarvester(self.state)
        self.music_selector = MusicSelector(self.state)
        self.brain = DJBrain(self.state)
        self.mixer = AudioMixer()

        self.current_segment: Optional[Dict[str, Any]] = None
        self.ready_queue: List[Dict[str, Any]] = []
        self.custom_requests: List[Dict[str, Optional[str]]] = []
        self.history: List[Dict[str, Any]] = []

        self.pipeline_status: Dict[str, Any] = {
            "stage": "BOOTING",
            "step": 0,
            "label": "Инициализация глобального Нейро-Ядра...",
            "detail": "Подключение мировых лент, развлекательных программ и YouTube-куратора",
            "updated_at": datetime.now().strftime("%H:%M:%S"),
            "active_decisions": {},
        }

        self._running = False
        self._worker_thread: Optional[threading.Thread] = None

    def _load_state(self) -> Dict[str, Any]:
        default_state = {
            "station_vibe": "auto",
            "custom_vibe_query": "",
            "host_mode": "duet",
            "program_focus": "balanced",
            "custom_program_query": "",
            "segment_depth": "dynamic",
            "talk_only_mode": False,
            "music_only_mode": False,
            "rss_feeds": DEFAULT_RSS_FEEDS,
            "used_news_ids": [],
            "used_ent_ids": [],
            "used_mind_ids": [],
            "used_custom_topic_ids": [],
            "recent_tracks": [],
            "blocked_yt_ids": [],
        }
        if STATE_FILE.exists():
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                default_state.update(data)
            except Exception:
                pass
        if default_state.get("host_mode") not in ("duet", "aura", "orion"):
            default_state["host_mode"] = "duet"
        if default_state.get("program_focus") not in (
            "balanced", "entertainment", "analytics", "music_max", "custom", "news_only", "custom_news"
        ):
            default_state["program_focus"] = "balanced"
        return default_state

    def save_state(self) -> None:
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _update_pipeline(
        self,
        stage: str,
        step: int,
        label: str,
        detail: str,
        decisions: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.pipeline_status = {
            "stage": stage,
            "step": step,
            "label": label,
            "detail": detail,
            "updated_at": datetime.now().strftime("%H:%M:%S"),
            "active_decisions": (
                decisions
                if decisions is not None
                else self.pipeline_status.get("active_decisions", {})
            ),
        }

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._update_pipeline(
            "BOOTING",
            1,
            "Подготовка фонотеки и YouTube-поиска...",
            "Инициализация аудио-ядра",
        )
        self.music_selector.ensure_starter_library()
        self._worker_thread = threading.Thread(target=self._producer_loop, daemon=True)
        self._worker_thread.start()

    def _producer_loop(self) -> None:
        is_first_segment = True
        while self._running:
            try:
                has_priority_req = len(self.custom_requests) > 0
                need_more = (
                    self.current_segment is None
                    or len(self.ready_queue) < self.MAX_QUEUE_SIZE
                    or has_priority_req
                )

                if need_more:
                    req_obj = None
                    with self._lock:
                        if self.custom_requests:
                            req_obj = self.custom_requests.pop(0)

                    custom_prompt = req_obj.get("prompt") if req_obj else None
                    custom_yt = req_obj.get("yt_query") if req_obj else None

                    seg = self._produce_one_segment(
                        custom_prompt=custom_prompt,
                        custom_yt_query=custom_yt,
                        fast_boot=is_first_segment,
                    )
                    is_first_segment = False

                    with self._lock:
                        if self.current_segment is None:
                            self.current_segment = seg
                        elif req_obj:
                            self.ready_queue.insert(0, seg)
                        else:
                            self.ready_queue.append(seg)

                        self._cleanup_files_locked()
                        self.save_state()
                else:
                    self._update_pipeline(
                        "IDLE_READY",
                        5,
                        "Буфер предзагрузки полон — Нейро-Ядро в режиме ожидания",
                        f"Готово выпусков и плейлистов в очереди: {len(self.ready_queue)}/{self.MAX_QUEUE_SIZE}",
                    )
                    time.sleep(1.5)
            except Exception as e:
                self._update_pipeline("ERROR", 0, "Пауза конвейера", str(e))
                time.sleep(3.0)

    def _produce_one_segment(
        self,
        custom_prompt: Optional[str] = None,
        custom_yt_query: Optional[str] = None,
        fast_boot: bool = False,
    ) -> Dict[str, Any]:
        seg_id = uuid.uuid4().hex[:8]
        decisions: Dict[str, str] = {}

        if self.state.get("music_only_mode", False) and not custom_prompt:
            playlist_size = 8
            self._update_pipeline(
                "SELECTING_MUSIC",
                2,
                f"Режим «Только музыка»: подбор непрерывного сета ({playlist_size} треков)",
                "Разговорные программы отключены — идет прямой поток треков...",
                decisions,
            )
            playlist_data = self.music_selector.select_playlist(
                time_slot="auto",
                station_vibe=self.state.get("station_vibe", "auto"),
                playlist_size=playlist_size,
                custom_yt_query=custom_yt_query,
                allow_yt_fetch=(not fast_boot or bool(custom_yt_query)),
            )
            playlist_tracks = playlist_data["tracks"]
            for t in playlist_tracks:
                t["audio_url"] = f"/media/music/{t['filename']}"

            decisions["info_decision"] = "Активен режим «Только музыка (без программ)» — голосовые выпуски отключены"
            decisions["music_decision"] = (
                f"Непрерывный музыкальный сет ({len(playlist_tracks)} треков) | {playlist_data['decision_reason']}"
            )
            decisions["script_decision"] = "Без голосового сценария (Non-Stop Music Stream)"
            decisions["audio_decision"] = f"Прямой аудио-поток из {len(playlist_tracks)} треков подряд"

            segment = {
                "id": seg_id,
                "created_at": datetime.now().strftime("%H:%M:%S"),
                "show_name": "🎵 Нон-стоп Музыкальный Поток (Только музыка)",
                "rubric": "MUSIC_ONLY",
                "rubric_title": "🎵 Только музыка (Без программ и ведущего)",
                "headline": f"Непрерывный музыкальный сет ({len(playlist_tracks)} треков)",
                "news_items": [],
                "engine": "AI Non-Stop Music Stream",
                "lines": [],
                "music_only": True,
                "dj_audio_url": "",
                "dj_filename": "",
                "dj_duration": 0.0,
                "playlist": playlist_tracks,
                "playlist_size": len(playlist_tracks),
                "track": playlist_tracks[0] if playlist_tracks else {},
                "track_audio_url": playlist_tracks[0]["audio_url"] if playlist_tracks else "",
                "decisions": decisions,
            }
            self._update_pipeline(
                "IDLE_READY",
                5,
                "Непрерывный музыкальный сет готов к эфиру",
                f"Только музыка: {len(playlist_tracks)} треков подряд без голосовых вставок",
                decisions,
            )
            return segment

        self._update_pipeline(
            "HARVESTING_INFO",
            1,
            "Шаг 1/4: Выбор рубрики и сбор материала (Аналитика / Шоу / Наука)",
            "Оценка пула новостей и выбор формата следующего эфирного выхода...",
            decisions,
        )
        rubric = self.brain.choose_next_rubric(has_custom_request=bool(custom_prompt))
        unused_news_count = self.harvester.get_unused_news_count()

        news_items: List[Dict[str, Any]] = []
        ent_topic: Optional[Dict[str, str]] = None
        mind_exp: Optional[Dict[str, str]] = None

        if custom_prompt:
            decisions["info_decision"] = f"Спецвыпуск по прямому запросу: «{custom_prompt}»"
        elif rubric == "CUSTOM_NEWS":
            custom_q = self.state.get("custom_program_query", "")
            n_count = self.brain.decide_news_count(rubric)
            news_items = self.harvester.pick_custom_news_bundle(custom_q, count=n_count)
            titles = ", ".join(n["title"][:50] for n in news_items)
            decisions["info_decision"] = (
                f"Новости по теме «{custom_q}» ({len(news_items)} развернутых блока): {titles}"
            )
        elif rubric == "CUSTOM_THEME":
            custom_q = self.state.get("custom_program_query", "")
            ent_topic = self.harvester.pick_custom_theme_topic(custom_q)
            decisions["info_decision"] = (
                f"Кастомный тематический вектор «{custom_q}»: разбор темы «{ent_topic['title']}»"
            )
        elif rubric == "ENTERTAINMENT_SHOW":
            ent_topic = self.harvester.pick_entertainment_topic()
            decisions["info_decision"] = (
                f"Выбрана развлекательная программа «Парадоксы и Культура»: тема «{ent_topic['title']}»"
            )
        elif rubric == "MIND_EXPERIMENT":
            mind_exp = self.harvester.pick_mind_experiment()
            decisions["info_decision"] = (
                f"Выбрано интерактивное шоу «Мысленный Эксперимент»: «{mind_exp['title']}»"
            )
        elif rubric == "MUSIC_MARATHON":
            decisions["info_decision"] = (
                "Выбран формат «Большой Музыкальный Марафон»: минимум речи, максимум музыки подряд"
            )
        elif rubric == "SCI_TECH_HORIZON":
            n_count = self.brain.decide_news_count(rubric)
            news_items = self.harvester.pick_global_news_bundle(categories=["science", "tech"], count=n_count)
            titles = ", ".join(n["title"][:50] for n in news_items)
            decisions["info_decision"] = f"Наука, Космос и ИИ ({len(news_items)} развернутых блока): {titles}"
        else:
            n_count = self.brain.decide_news_count(rubric)
            news_items = self.harvester.pick_global_news_bundle(categories=["economy", "world"], count=n_count)
            titles = ", ".join(n["title"][:50] for n in news_items)
            decisions["info_decision"] = f"Глобальная экономика и мир ({len(news_items)} развернутых блока): {titles}"

        playlist_size, size_reason = self.brain.decide_playlist_size(
            rubric=rubric,
            unused_news_count=unused_news_count,
        )
        self._update_pipeline(
            "SELECTING_MUSIC",
            2,
            f"Шаг 2/4: Динамический подбор плейлиста ({playlist_size} трека)",
            f"{size_reason}",
            decisions,
        )
        playlist_data = self.music_selector.select_playlist(
            time_slot="auto",
            station_vibe=self.state.get("station_vibe", "auto"),
            playlist_size=playlist_size,
            custom_yt_query=custom_yt_query,
            allow_yt_fetch=(not fast_boot or bool(custom_yt_query)),
        )
        playlist_tracks = playlist_data["tracks"]
        for t in playlist_tracks:
            t["audio_url"] = f"/media/music/{t['filename']}"

        decisions["music_decision"] = f"{size_reason} | {playlist_data['decision_reason']}"

        self._update_pipeline(
            "WRITING_SCRIPT",
            3,
            "Шаг 3/4: Написание сценария программы и фонетическая нормализация",
            f"Сборка текста рубрики «{rubric}» и транскрипция иностранных слов...",
            decisions,
        )
        script_data = self.brain.generate_segment_script(
            rubric=rubric,
            playlist=playlist_tracks,
            news_items=news_items,
            ent_topic=ent_topic,
            mind_exp=mind_exp,
            custom_prompt=custom_prompt,
            allow_cloud_llm=(not fast_boot),
        )
        cores_str = ", ".join(
            "Сфера Аура" if l["speaker"] == "aura" else "Сфера Орион"
            for l in script_data["lines"]
        )
        decisions["script_decision"] = (
            f"Рубрика: {script_data['rubric_title']} | Модули: {cores_str} ({len(script_data['lines'])} ч.)"
        )

        self._update_pipeline(
            "MIXING_AUDIO",
            4,
            "Шаг 4/4: Параллельный синтез Нейро-Сферы и DSP-мастеринг (FFmpeg)",
            "Синтез речи в памяти + гармонический фильтр сферы + сведение с подложкой...",
            decisions,
        )
        mix_info = self.mixer.render_dj_segment(script_data["lines"], seg_id)
        decisions["audio_decision"] = (
            f"Готов мастер-выпуск {mix_info['filename']} ({mix_info['duration']} сек) + Плейлист ({len(playlist_tracks)} трека)"
        )

        segment = {
            "id": seg_id,
            "created_at": datetime.now().strftime("%H:%M:%S"),
            "show_name": script_data["rubric_title"],
            "rubric": script_data["rubric"],
            "rubric_title": script_data["rubric_title"],
            "headline": script_data["headline"],
            "news_items": script_data.get("news_items", []),
            "engine": script_data["engine"],
            "lines": script_data["lines"],
            "dj_audio_url": f"/media/segments/{mix_info['filename']}",
            "dj_filename": mix_info["filename"],
            "dj_duration": mix_info["duration"],
            "playlist": playlist_tracks,
            "playlist_size": len(playlist_tracks),
            "track": playlist_tracks[0] if playlist_tracks else {},
            "track_audio_url": playlist_tracks[0]["audio_url"] if playlist_tracks else "",
            "decisions": decisions,
        }

        self._update_pipeline(
            "IDLE_READY",
            5,
            "Выпуск и динамический плейлист готовы к эфиру",
            f"{script_data['rubric_title']} ({mix_info['duration']} с) + {len(playlist_tracks)} трека",
            decisions,
        )
        return segment

    def advance_to_next(self) -> Optional[Dict[str, Any]]:
        with self._lock:
            if self.current_segment:
                self.history.insert(0, self.current_segment)
                if len(self.history) > 10:
                    self.history = self.history[:10]

            if self.ready_queue:
                self.current_segment = self.ready_queue.pop(0)
            else:
                self.current_segment = None

            self._cleanup_files_locked()
            return self.current_segment

    def add_custom_request(self, prompt: Optional[str] = None, yt_query: Optional[str] = None) -> None:
        clean_p = (prompt or "").strip()[:260]
        clean_yt = (yt_query or "").strip()[:120]
        if clean_p or clean_yt:
            with self._lock:
                self.custom_requests.append(
                    {
                        "prompt": clean_p or None,
                        "yt_query": clean_yt or None,
                    }
                )

    def trigger_youtube_search(self, query: str) -> Optional[Dict[str, Any]]:
        clean_q = query.strip()
        if not clean_q:
            return None
        track = self.music_selector.discover_from_youtube(
            clean_q,
            vibe_tag=self.state.get("station_vibe", "auto"),
        )
        if track:
            track["audio_url"] = f"/media/music/{track['filename']}"
            with self._lock:
                if self.current_segment and "playlist" in self.current_segment:
                    self.current_segment["playlist"].append(track)
        return track

    def delete_track(self, filename: str) -> bool:
        ok = self.music_selector.delete_track(filename)
        with self._lock:
            if self.current_segment and "playlist" in self.current_segment:
                self.current_segment["playlist"] = [
                    t for t in self.current_segment["playlist"] if t.get("filename") != filename
                ]
            for seg in self.ready_queue:
                if "playlist" in seg:
                    seg["playlist"] = [
                        t for t in seg["playlist"] if t.get("filename") != filename
                    ]
            self.save_state()
        return ok

    def update_settings(
        self,
        station_vibe: Optional[str] = None,
        custom_vibe_query: Optional[str] = None,
        host_mode: Optional[str] = None,
        program_focus: Optional[str] = None,
        custom_program_query: Optional[str] = None,
        segment_depth: Optional[str] = None,
        talk_only_mode: Optional[bool] = None,
        music_only_mode: Optional[bool] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            old_talk = bool(self.state.get("talk_only_mode", False))
            old_music = bool(self.state.get("music_only_mode", False))
            old_focus = self.state.get("program_focus", "balanced")
            old_custom_prog = self.state.get("custom_program_query", "")

            if station_vibe in ("auto", "chill", "synthwave", "upbeat", "jazz", "custom"):
                self.state["station_vibe"] = station_vibe
            if custom_vibe_query is not None:
                self.state["custom_vibe_query"] = custom_vibe_query.strip()[:160]
                if self.state["custom_vibe_query"] and station_vibe is None:
                    self.state["station_vibe"] = "custom"
            if host_mode in ("duet", "aura", "orion"):
                self.state["host_mode"] = host_mode
            if program_focus in (
                "balanced", "entertainment", "analytics", "music_max", "custom", "news_only", "custom_news"
            ):
                self.state["program_focus"] = program_focus
            if custom_program_query is not None:
                self.state["custom_program_query"] = custom_program_query.strip()[:160]
                if self.state["custom_program_query"] and program_focus is None:
                    self.state["program_focus"] = "custom"
            if segment_depth in ("dynamic", "deep", "compact"):
                self.state["segment_depth"] = segment_depth
            if talk_only_mode is not None:
                self.state["talk_only_mode"] = bool(talk_only_mode)
                if self.state["talk_only_mode"]:
                    self.state["music_only_mode"] = False
            if music_only_mode is not None:
                self.state["music_only_mode"] = bool(music_only_mode)
                if self.state["music_only_mode"]:
                    self.state["talk_only_mode"] = False

            if (
                bool(self.state.get("talk_only_mode", False)) != old_talk
                or bool(self.state.get("music_only_mode", False)) != old_music
                or self.state.get("program_focus") != old_focus
                or self.state.get("custom_program_query", "") != old_custom_prog
            ):
                self.ready_queue.clear()

            self.save_state()
            return {
                "station_vibe": self.state["station_vibe"],
                "custom_vibe_query": self.state.get("custom_vibe_query", ""),
                "host_mode": self.state["host_mode"],
                "program_focus": self.state["program_focus"],
                "custom_program_query": self.state.get("custom_program_query", ""),
                "segment_depth": self.state.get("segment_depth", "dynamic"),
                "talk_only_mode": bool(self.state.get("talk_only_mode", False)),
                "music_only_mode": bool(self.state.get("music_only_mode", False)),
            }

    def add_rss_feed(self, name: str, url: str, category: str = "world", lang: str = "ru") -> List[Dict[str, Any]]:
        with self._lock:
            feed_id = "custom_" + uuid.uuid4().hex[:6]
            detected_lang = "de" if ".at" in url or ".de" in url else lang
            self.state.setdefault("rss_feeds", []).append(
                {
                    "id": feed_id,
                    "name": name.strip(),
                    "category": category.strip() or "world",
                    "lang": detected_lang,
                    "url": url.strip(),
                    "enabled": True,
                }
            )
            self.save_state()
        self.harvester.refresh_news(force=True)
        return self.state["rss_feeds"]

    def toggle_rss_feed(self, feed_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            for f in self.state.get("rss_feeds", []):
                if f["id"] == feed_id:
                    f["enabled"] = not f.get("enabled", True)
            self.save_state()
        return self.state["rss_feeds"]

    def _cleanup_files_locked(self) -> None:
        keep: set[str] = set()
        if self.current_segment:
            keep.add(self.current_segment.get("dj_filename", ""))
        for seg in self.ready_queue:
            keep.add(seg.get("dj_filename", ""))
        for seg in self.history[:3]:
            keep.add(seg.get("dj_filename", ""))
        self.mixer.cleanup_old_segments(keep)

    def get_status_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "now_playing": self.current_segment,
                "up_next": self.ready_queue,
                "pipeline": self.pipeline_status,
                "history": self.history[:6],
                "custom_requests_pending": list(self.custom_requests),
                "settings": {
                    "station_vibe": self.state.get("station_vibe", "auto"),
                    "custom_vibe_query": self.state.get("custom_vibe_query", ""),
                    "host_mode": self.state.get("host_mode", "duet"),
                    "program_focus": self.state.get("program_focus", "balanced"),
                    "custom_program_query": self.state.get("custom_program_query", ""),
                    "segment_depth": self.state.get("segment_depth", "dynamic"),
                    "talk_only_mode": bool(self.state.get("talk_only_mode", False)),
                    "music_only_mode": bool(self.state.get("music_only_mode", False)),
                    "rss_feeds": self.state.get("rss_feeds", []),
                },
                "catalog": self.music_selector.get_catalog(),
                "is_downloading_music": self.music_selector.is_downloading,
                "last_yt_query": self.music_selector.last_yt_query,
            }
