import json
import random
import re
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional
import requests
import yt_dlp

from config import (
    FFMPEG_EXE,
    MUSIC_DIR,
    STARTER_TRACKS,
    TRACK_META_FILE,
    YOUTUBE_DISCOVERY_QUERIES,
)

# Restrict to single tracks (1:05 - 6:00) to avoid long mixes and full albums
MIN_TRACK_DURATION = 65
MAX_TRACK_DURATION = 360

NON_SINGLE_KEYWORDS = (
    "compilation", "dj set", "full album", "album", "playlist", "continuous mix",
    "megamix", "mashup mix", "1 hour", "2 hour", "3 hour", "4 hour", "10 hour",
    "1h", "2h", "3h", "4h", "10h", "hours", "hour", "loop", "extended",
    "tutorial", "how to", "fl studio", "preset", "sample pack", "remake",
    "podcast", "livestream", "24/7", "radio stream", "deconstructed", "scenemo mix",
)


def is_single_track(title: str, duration: int = 0) -> bool:
    low = title.lower()
    for kw in NON_SINGLE_KEYWORDS:
        if kw in low:
            return False
    if duration > 0 and (duration < MIN_TRACK_DURATION or duration > MAX_TRACK_DURATION):
        return False
    return True


def parse_youtube_title(raw_title: str, uploader: str = "") -> tuple[str, str]:
    clean = re.sub(
        r"[\(\[][^)\]]*(?:official|video|audio|lyric|hd|4k|hq|visualizer|clip|remaster|320kbps|1080p)[^)\]]*[\)\]]",
        "",
        raw_title,
        flags=re.IGNORECASE,
    ).strip()
    clean = re.sub(r"\s+", " ", clean)
    for sep in (" - ", " — ", " – ", " | ", ": "):
        if sep in clean:
            parts = clean.split(sep, 1)
            return parts[0].strip(" \"'«»"), parts[1].strip(" \"'«»")
    artist = re.sub(r"\s*-\s*Topic$", "", uploader or "YouTube Audio").strip()
    title = clean.strip(" \"'«»")
    if title.lower().startswith(artist.lower()):
        title = title[len(artist):].lstrip(" -—–:|")
    return artist, title or clean.strip(" \"'«»")


class MusicSelector:
    def __init__(self, state_store: Dict[str, Any]):
        self.state = state_store
        if "recent_tracks" not in self.state:
            self.state["recent_tracks"] = []
        if "blocked_yt_ids" not in self.state:
            self.state["blocked_yt_ids"] = []
        self._meta_lock = threading.Lock()
        self.tracks_meta: Dict[str, Dict[str, Any]] = self._load_tracks_meta()
        self.is_downloading = False
        self.last_yt_query = ""

    def _load_tracks_meta(self) -> Dict[str, Dict[str, Any]]:
        meta: Dict[str, Dict[str, Any]] = {}
        for item in STARTER_TRACKS:
            meta[item["filename"]] = dict(item)
        if TRACK_META_FILE.exists():
            try:
                with open(TRACK_META_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                meta.update(saved)
            except Exception:
                pass
        return meta

    def _save_tracks_meta(self) -> None:
        try:
            with open(TRACK_META_FILE, "w", encoding="utf-8") as f:
                json.dump(self.tracks_meta, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def delete_track(self, filename: str) -> bool:
        safe_name = Path(filename).name
        target_path = MUSIC_DIR / safe_name

        with self._meta_lock:
            meta = self.tracks_meta.pop(safe_name, None)
            if meta and meta.get("youtube_id"):
                yt_id = meta["youtube_id"]
                if yt_id not in self.state.get("blocked_yt_ids", []):
                    self.state.setdefault("blocked_yt_ids", []).append(yt_id)
            self._save_tracks_meta()

        if safe_name in self.state.get("recent_tracks", []):
            self.state["recent_tracks"] = [
                f for f in self.state["recent_tracks"] if f != safe_name
            ]

        if target_path.exists():
            try:
                target_path.unlink()
                return True
            except Exception:
                return False
        return meta is not None

    def ensure_starter_library(self) -> None:
        existing = self.list_available_files()
        if len(existing) < 2:
            for item in STARTER_TRACKS[:2]:
                self._download_starter_track(item)
        threading.Thread(target=self._background_warmup_youtube, daemon=True).start()

    def _download_starter_track(self, item: Dict[str, Any]) -> bool:
        target = MUSIC_DIR / item["filename"]
        if target.exists() and target.stat().st_size > 50_000:
            return True
        try:
            resp = requests.get(item["url"], timeout=15, stream=True)
            if resp.status_code == 200:
                tmp_path = target.with_suffix(".tmp")
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                if tmp_path.stat().st_size > 50_000:
                    tmp_path.replace(target)
                    return True
        except Exception:
            pass
        return False

    def _background_warmup_youtube(self) -> None:
        vibe = self.state.get("station_vibe", "auto")
        queries = self._get_uncached_queries(vibe)
        for q in queries[:2]:
            self.discover_from_youtube(q, vibe_tag=vibe)

    def _get_uncached_queries(self, vibe: str) -> List[str]:
        custom_vibe = (self.state.get("custom_vibe_query") or "").strip()
        if vibe == "custom" and custom_vibe:
            parts = [p.strip() for p in re.split(r"[,;/|]+", custom_vibe) if p.strip()]
            if not parts:
                parts = [custom_vibe]
            pool: List[str] = []
            suffixes = [
                "Official Audio",
                "Official Music Video",
                "Single Track",
                "Audio",
            ]
            for p in parts:
                for suf in suffixes:
                    pool.append(f"{p} {suf}")
        else:
            pool = list(YOUTUBE_DISCOVERY_QUERIES.get(vibe, YOUTUBE_DISCOVERY_QUERIES["auto"]))

        cached_queries = {
            m.get("query", "").lower()
            for m in self.tracks_meta.values()
            if (MUSIC_DIR / m.get("filename", "")).exists()
        }
        uncached = [q for q in pool if q.lower() not in cached_queries]
        random.shuffle(uncached)
        return uncached

    def discover_from_youtube(self, query: str, vibe_tag: str = "auto") -> Optional[Dict[str, Any]]:
        self.is_downloading = True
        self.last_yt_query = query
        blocked_ids = set(self.state.get("blocked_yt_ids", []))
        try:
            search_opts = {
                "quiet": True,
                "no_warnings": True,
                "extract_flat": True,
            }
            with yt_dlp.YoutubeDL(search_opts) as ydl:
                info = ydl.extract_info(f"ytsearch12:{query}", download=False)
                entries = info.get("entries") or []

            candidates = []
            for e in entries:
                if not e or not e.get("id"):
                    continue
                if e["id"] in blocked_ids:
                    continue
                title_val = e.get("title") or ""
                dur = e.get("duration") or 0
                if is_single_track(title_val, dur):
                    candidates.append(e)

            if not candidates:
                return None

            chosen_entry = candidates[0]
            vid = chosen_entry["id"]

            existing_files = [
                p
                for p in MUSIC_DIR.glob(f"yt_{vid}.*")
                if p.suffix.lower() in {".m4a", ".mp3", ".webm", ".ogg", ".opus"} and p.stat().st_size > 40_000
            ]

            if existing_files:
                final_file = existing_files[0]
            else:
                out_tmpl = str(MUSIC_DIR / f"yt_{vid}.%(ext)s")
                dl_opts = {
                    "format": "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio/best",
                    "outtmpl": out_tmpl,
                    "ffmpeg_location": FFMPEG_EXE,
                    "quiet": True,
                    "no_warnings": True,
                }
                with yt_dlp.YoutubeDL(dl_opts) as ydl:
                    ydl.download([f"https://www.youtube.com/watch?v={vid}"])

                downloaded = [
                    p
                    for p in MUSIC_DIR.glob(f"yt_{vid}.*")
                    if p.suffix.lower() not in {".tmp", ".part"} and p.stat().st_size > 40_000
                ]
                if not downloaded:
                    return None
                final_file = downloaded[0]

            file_size_mb = final_file.stat().st_size / (1024 * 1024)
            dur_sec = int(chosen_entry.get("duration") or 0)

            if file_size_mb > 22.0 or dur_sec > MAX_TRACK_DURATION or (dur_sec > 0 and dur_sec < MIN_TRACK_DURATION):
                try:
                    final_file.unlink()
                except Exception:
                    pass
                self.state.setdefault("blocked_yt_ids", []).append(vid)
                return None

            raw_title = chosen_entry.get("title") or query
            uploader = chosen_entry.get("uploader") or chosen_entry.get("channel") or "YouTube"
            artist, title = parse_youtube_title(raw_title, uploader)
            if not dur_sec:
                dur_sec = max(MIN_TRACK_DURATION, min(int(file_size_mb * 20), MAX_TRACK_DURATION))

            track_meta = {
                "filename": final_file.name,
                "title": title,
                "artist": artist,
                "genre": f"YouTube · {vibe_tag.upper()}",
                "energy": random.randint(5, 8),
                "moods": ["morning", "day", "evening", "night", vibe_tag, "youtube"],
                "youtube_id": vid,
                "youtube_url": f"https://www.youtube.com/watch?v={vid}",
                "duration": dur_sec,
                "source": "YouTube AI",
                "query": query,
            }

            with self._meta_lock:
                self.tracks_meta[final_file.name] = track_meta
                self._save_tracks_meta()

            return track_meta
        except Exception:
            return None
        finally:
            self.is_downloading = False

    def list_available_files(self) -> List[Path]:
        exts = {".mp3", ".m4a", ".wav", ".ogg", ".flac", ".webm", ".opus"}
        files = []
        for p in MUSIC_DIR.iterdir():
            if not p.is_file() or p.suffix.lower() not in exts:
                continue
            try:
                sz = p.stat().st_size
                if sz < 30_000 or sz > 22 * 1024 * 1024:
                    continue
            except Exception:
                continue

            meta = self.tracks_meta.get(p.name, {})
            dur = meta.get("duration", 0)
            if dur > MAX_TRACK_DURATION or (dur > 0 and dur < MIN_TRACK_DURATION):
                continue

            title_check = f"{meta.get('artist', '')} {meta.get('title', '')} {p.name}".lower()
            if not is_single_track(title_check, 0):
                continue

            files.append(p)
        return sorted(files, key=lambda x: x.stat().st_mtime, reverse=True)

    def get_catalog(self) -> List[Dict[str, Any]]:
        catalog: List[Dict[str, Any]] = []
        for file_path in self.list_available_files():
            fname = file_path.name
            if fname in self.tracks_meta:
                meta = dict(self.tracks_meta[fname])
                meta["size_mb"] = round(file_path.stat().st_size / (1024 * 1024), 2)
                meta["audio_url"] = f"/media/music/{fname}"
                catalog.append(meta)
            else:
                stem = file_path.stem.replace("_", " ")
                if " - " in stem:
                    artist, title = stem.split(" - ", 1)
                else:
                    artist, title = "NeuroRadio Audio", stem
                catalog.append(
                    {
                        "filename": fname,
                        "title": title.strip(),
                        "artist": artist.strip(),
                        "genre": "Local / Custom",
                        "energy": 6,
                        "moods": ["morning", "day", "evening", "night", "auto"],
                        "source": "Local Crate",
                        "size_mb": round(file_path.stat().st_size / (1024 * 1024), 2),
                        "audio_url": f"/media/music/{fname}",
                    }
                )
        return catalog

    def select_playlist(
        self,
        time_slot: str,
        station_vibe: str = "auto",
        playlist_size: int = 3,
        custom_yt_query: Optional[str] = None,
        allow_yt_fetch: bool = True,
    ) -> Dict[str, Any]:
        if playlist_size <= 0:
            return {
                "tracks": [],
                "decision_reason": "Серия информационных блоков подряд (0 треков) → переход сразу к следующей программе без музыкальной паузы",
            }

        newly_fetched: List[Dict[str, Any]] = []
        custom_vibe = (self.state.get("custom_vibe_query") or "").strip()

        if allow_yt_fetch:
            if custom_yt_query:
                yt_track = self.discover_from_youtube(custom_yt_query, vibe_tag=station_vibe)
                if yt_track:
                    newly_fetched.append(yt_track)
            else:
                uncached = self._get_uncached_queries(station_vibe)
                fetch_count = 2 if (station_vibe == "custom" and custom_vibe) else 1
                for q in uncached[:fetch_count]:
                    yt_track = self.discover_from_youtube(q, vibe_tag=station_vibe)
                    if yt_track:
                        newly_fetched.append(yt_track)

        catalog = self.get_catalog()
        if not catalog:
            self.ensure_starter_library()
            catalog = self.get_catalog()

        recent: List[str] = self.state.get("recent_tracks", [])
        max_blocked = max(1, min(len(catalog) - playlist_size, 8))
        blocked = set(recent[-max_blocked:]) if len(catalog) > playlist_size else set()

        playlist: List[Dict[str, Any]] = []
        used_filenames: set[str] = set()
        used_titles: set[str] = set()

        for nf in newly_fetched:
            if len(playlist) < playlist_size:
                playlist.append(nf)
                used_filenames.add(nf["filename"])
                used_titles.add(nf["title"].lower().strip())

        candidates = [
            t for t in catalog if t["filename"] not in used_filenames and t["filename"] not in blocked
        ]
        if len(candidates) < (playlist_size - len(playlist)):
            candidates = [t for t in catalog if t["filename"] not in used_filenames]

        scored: List[tuple[float, Dict[str, Any]]] = []
        custom_keywords = [
            kw.strip().lower()
            for kw in re.split(r"[,;/|\s]+", custom_vibe)
            if len(kw.strip()) >= 3
        ]
        for t in candidates:
            score = 15.0
            if t.get("source") == "YouTube AI":
                score += 25.0
            if station_vibe in t.get("moods", []):
                score += 30.0
            if station_vibe == "custom" and custom_keywords:
                haystack = f"{t.get('artist', '')} {t.get('title', '')} {t.get('query', '')}".lower()
                if any(kw in haystack for kw in custom_keywords):
                    score += 45.0
            score += random.uniform(0, 20)
            scored.append((score, t))

        scored.sort(key=lambda x: x[0], reverse=True)
        for _, tr in scored:
            if len(playlist) >= playlist_size:
                break
            norm_title = tr["title"].lower().strip()
            if norm_title in used_titles:
                continue
            playlist.append(tr)
            used_filenames.add(tr["filename"])
            used_titles.add(norm_title)

        for tr in playlist:
            recent.append(tr["filename"])
        if len(recent) > 45:
            recent = recent[-45:]
        self.state["recent_tracks"] = recent

        yt_count = sum(1 for t in playlist if t.get("source") == "YouTube AI")
        names_str = " → ".join(f"{t['artist']} — {t['title']}" for t in playlist)
        vibe_info = f" [Вектор: {custom_vibe}]" if (station_vibe == "custom" and custom_vibe) else ""
        reason = f"Сформирован сет из {len(playlist)} треков (из них {yt_count} с YouTube){vibe_info}: {names_str}"

        return {
            "tracks": playlist,
            "decision_reason": reason,
        }
