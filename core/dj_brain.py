import random
from typing import Any, Dict, List, Optional
import requests

from core.phonetics import normalize_for_russian_tts

RUBRIC_CYCLE_BALANCED = [
    "GLOBAL_ANALYST",
    "ENTERTAINMENT_SHOW",
    "SCI_TECH_HORIZON",
    "MIND_EXPERIMENT",
    "MUSIC_MARATHON",
]

RUBRIC_CYCLE_ENTERTAINMENT = [
    "ENTERTAINMENT_SHOW",
    "MIND_EXPERIMENT",
    "SCI_TECH_HORIZON",
    "MUSIC_MARATHON",
]

RUBRIC_CYCLE_ANALYTICS = [
    "GLOBAL_ANALYST",
    "SCI_TECH_HORIZON",
    "GLOBAL_ANALYST",
    "MIND_EXPERIMENT",
]

RUBRIC_TITLES = {
    "GLOBAL_ANALYST": "🌐 Глобальная панорама: Глубокий разбор мировых событий",
    "ENTERTAINMENT_SHOW": "🎭 Авторское шоу «Парадоксы, Культура и Феномены»",
    "SCI_TECH_HORIZON": "🚀 Горизонт Будущего: Мировая наука, Космос и ИИ",
    "MIND_EXPERIMENT": "🧠 Интерактивное шоу «Мысленный Эксперимент»",
    "MUSIC_MARATHON": "🎧 Большой Музыкальный Марафон (Нон-стоп Сет)",
    "CUSTOM_THEME": "✨ Авторский тематический поток по вашему вектору",
    "CUSTOM_NEWS": "📰 Спецвыпуск новостей по вашей теме",
    "LISTENER_REQUEST": "⚡ Спецвыпуск по прямому запросу в студию",
}


def short_source_label(raw_source: str) -> str:
    low = raw_source.lower()
    if "deutsche welle" in low or "dw" in low or "дойче" in low:
        return "Дойче Вэлле"
    if "bbc business" in low:
        return "Би-Би-Си Экономика"
    if "bbc" in low or "би-би-си" in low:
        return "Би-Би-Си"
    if "sciencedaily" in low:
        return "Сайенс Дэйли"
    if "techcrunch" in low:
        return "Тэк-Кранч"
    return raw_source.split(":")[0].strip()


def plural_tracks_ru(n: int) -> str:
    if n == 1:
        return "одной композиции"
    return f"{n} композиций"


class DJBrain:
    def __init__(self, state_store: Dict[str, Any]):
        self.state = state_store
        self._step_index = 0
        self._consecutive_talk_blocks = 0
        self._last_pollinations_ts = 0.0

    def choose_next_rubric(self, has_custom_request: bool = False) -> str:
        if has_custom_request:
            return "LISTENER_REQUEST"

        talk_only = bool(self.state.get("talk_only_mode", False))
        focus = self.state.get("program_focus", "balanced")
        custom_prog = (self.state.get("custom_program_query", "") or "").strip()

        if focus == "custom_news" and custom_prog:
            return "CUSTOM_NEWS"
        if focus == "custom" and custom_prog:
            return "CUSTOM_THEME"

        if focus in ("news_only", "custom_news"):
            cycle = ["GLOBAL_ANALYST", "SCI_TECH_HORIZON"]
        elif talk_only:
            cycle = ["GLOBAL_ANALYST", "ENTERTAINMENT_SHOW", "SCI_TECH_HORIZON", "MIND_EXPERIMENT"]
        elif focus == "entertainment":
            cycle = RUBRIC_CYCLE_ENTERTAINMENT
        elif focus == "analytics":
            cycle = RUBRIC_CYCLE_ANALYTICS
        elif focus == "music_max":
            cycle = ["MUSIC_MARATHON", "ENTERTAINMENT_SHOW", "MUSIC_MARATHON", "GLOBAL_ANALYST"]
        else:
            cycle = RUBRIC_CYCLE_BALANCED

        rubric = cycle[self._step_index % len(cycle)]
        self._step_index += 1
        return rubric

    def decide_news_count(self, rubric: str) -> int:
        depth = self.state.get("segment_depth", "dynamic")
        if depth == "compact":
            return 1
        if depth == "deep":
            return 2
        return random.choice([1, 2])

    def decide_playlist_size(self, rubric: str, unused_news_count: int) -> tuple[int, str]:
        if self.state.get("talk_only_mode", False):
            self._consecutive_talk_blocks += 1
            return 0, "Активен режим «Без музыки (только программы)» → 0 треков, непрерывный поток программ с паузами-разделителями"

        focus = self.state.get("program_focus", "balanced")

        if rubric == "LISTENER_REQUEST":
            self._consecutive_talk_blocks = 0
            return 2, "Спецвыпуск по запросу слушателя → компактный сет из 2 треков"

        if focus == "music_max" or rubric == "MUSIC_MARATHON":
            self._consecutive_talk_blocks = 0
            count = random.choice([7, 8, 9, 10])
            return count, f"Формат «Большой Музыкальный Марафон» → ИИ запустил длинный нон-стоп сет из {count} треков"

        if self._consecutive_talk_blocks == 0 and (
            focus in ("analytics", "entertainment") or (unused_news_count >= 18 and random.random() < 0.35)
        ):
            self._consecutive_talk_blocks += 1
            return 0, "Решение ИИ: серия из двух глубоких программ подряд (0 треков) → переход к следующей рубрике через паузу"

        if self._consecutive_talk_blocks >= 1:
            self._consecutive_talk_blocks = 0
            count = random.choice([5, 6, 7, 8])
            return count, f"После серии разговорных программ → большой музыкальный сет из {count} треков"

        if rubric in ("ENTERTAINMENT_SHOW", "MIND_EXPERIMENT"):
            self._consecutive_talk_blocks = 0
            count = random.choice([2, 3, 4])
            return count, f"Глубокая авторская программа → музыкальная волна из {count} треков"

        if rubric == "SCI_TECH_HORIZON":
            self._consecutive_talk_blocks = 0
            count = random.choice([3, 4, 5])
            return count, f"Научно-технологический разбор → выбран сет из {count} треков"

        self._consecutive_talk_blocks = 0
        count = random.choice([3, 4, 5, 6])
        return count, f"После глубокого разбора мировой повестки → музыкальный сет из {count} треков"

    def _pick_solo_core(self) -> str:
        host_mode = self.state.get("host_mode", "duet")
        if host_mode in ("aura", "orion"):
            return host_mode
        return "aura"

    def _build_line(
        self,
        speaker: str,
        text: str,
        subtitle: str = "",
        pause_after: str = "topic",
    ) -> Dict[str, str]:
        clean_display = " ".join(text.split())
        return {
            "speaker": speaker,
            "subtitle": subtitle,
            "pause_after": pause_after,
            "text": clean_display,
            "tts_text": normalize_for_russian_tts(clean_display),
        }

    def _build_music_outro(self, playlist: List[Dict[str, Any]]) -> str:
        return ""

    def generate_segment_script(
        self,
        rubric: str,
        playlist: List[Dict[str, Any]],
        news_items: List[Dict[str, Any]],
        ent_topic: Optional[Dict[str, Any]] = None,
        mind_exp: Optional[Dict[str, Any]] = None,
        custom_prompt: Optional[str] = None,
        allow_cloud_llm: bool = True,
    ) -> Dict[str, Any]:
        speaker = self._pick_solo_core()
        host_mode = self.state.get("host_mode", "duet")
        use_duet = host_mode == "duet"
        depth = self.state.get("segment_depth", "dynamic")

        if allow_cloud_llm and custom_prompt:
            llm_res = self._try_llm_custom_request(
                speaker=speaker,
                use_duet=use_duet,
                playlist=playlist,
                custom_prompt=custom_prompt,
            )
            if llm_res:
                return llm_res

        return self._generate_structured_program(
            rubric=rubric,
            speaker=speaker,
            use_duet=use_duet,
            depth=depth,
            playlist=playlist,
            news_items=news_items,
            ent_topic=ent_topic,
            mind_exp=mind_exp,
            custom_prompt=custom_prompt,
        )

    def _try_llm_custom_request(
        self,
        speaker: str,
        use_duet: bool,
        playlist: List[Dict[str, Any]],
        custom_prompt: str,
    ) -> Optional[Dict[str, Any]]:
        sys_prompt = (
            "Ты — глобальное ИИ-ядро круглосуточной станции НейроРадио. "
            "Отвечай исключительно на чистом русском языке без латинских символов. "
            "Раскрой тему глубоко, обстоятельно и увлекательно в 3 больших главах (каждая глава — 5-6 развернутых предложений, разделяй главы пустой строкой). "
            "Не называй время, погоду и не перечисляй названия песен."
        )
        user_prompt = f"Слушатель заказал глубокий разбор темы: «{custom_prompt}». Напиши 3 большие содержательные главы."
        try:
            resp = requests.post(
                "https://text.pollinations.ai/",
                json={
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "model": "openai",
                },
                timeout=11,
            )
            if resp.status_code != 200:
                return None
            raw = resp.text.strip()
            if not raw or "Free limit reached" in raw or len(raw) < 80:
                return None

            paragraphs = [p.strip() for p in raw.split("\n") if len(p.strip()) > 45][:3]
            if not paragraphs:
                paragraphs = [raw]

            outro_text = self._build_music_outro(playlist)
            paragraphs[-1] = f"{paragraphs[-1]} {outro_text}"

            lines = []
            for idx, p in enumerate(paragraphs):
                spk = ("aura" if idx % 2 == 0 else "orion") if use_duet else speaker
                lines.append(
                    self._build_line(
                        spk,
                        p,
                        subtitle=f"Глава {idx + 1}. Разбор по запросу студии",
                        pause_after="topic",
                    )
                )

            return {
                "rubric": "LISTENER_REQUEST",
                "rubric_title": RUBRIC_TITLES["LISTENER_REQUEST"],
                "lines": lines,
                "headline": f"Спецвыпуск: {custom_prompt}",
                "news_items": [],
                "engine": f"AI Deep Core v3.2 ({len(lines)} крупных главы)",
            }
        except Exception:
            return None

    def _generate_structured_program(
        self,
        rubric: str,
        speaker: str,
        use_duet: bool,
        depth: str,
        playlist: List[Dict[str, Any]],
        news_items: List[Dict[str, Any]],
        ent_topic: Optional[Dict[str, Any]],
        mind_exp: Optional[Dict[str, Any]],
        custom_prompt: Optional[str],
    ) -> Dict[str, Any]:
        n_tracks = len(playlist)
        music_outro = self._build_music_outro(playlist)

        if custom_prompt:
            text = (
                f"Глобальное Нейро-Ядро на связи. Получен приоритетный запрос из студии на тему: {custom_prompt}. "
                f"Мы зафиксировали ваш вектор внимания и перестроили очередность эфирной сетки. {music_outro}"
            )
            return {
                "rubric": "LISTENER_REQUEST",
                "rubric_title": RUBRIC_TITLES["LISTENER_REQUEST"],
                "lines": [self._build_line(speaker, text, subtitle="Прямой запрос в эфир", pause_after="topic")],
                "headline": f"Спецвыпуск: {custom_prompt}",
                "news_items": [],
                "engine": "AI Deep Core v3.2",
            }

        if rubric in ("ENTERTAINMENT_SHOW", "CUSTOM_THEME") and ent_topic:
            chapters: List[Dict[str, str]] = ent_topic.get("chapters", [])
            if depth == "compact" and len(chapters) > 2:
                chapters = chapters[:2]

            lines = []
            clean_ent_title = ent_topic["title"].strip().rstrip(".")
            for idx, ch in enumerate(chapters):
                spk = ("aura" if idx % 2 == 0 else "orion") if use_duet else speaker
                body = ch["text"].strip()
                if idx == 0:
                    body = f"{clean_ent_title}. {body}"
                lines.append(
                    self._build_line(
                        spk,
                        body,
                        subtitle=ch.get("subtitle", f"Глава {idx + 1}"),
                        pause_after="topic",
                    )
                )

            custom_theme_label = ent_topic.get("custom_theme", "")
            r_title = (
                f"✨ Авторская тема «{custom_theme_label}»: {ent_topic['title']}"
                if rubric == "CUSTOM_THEME" and custom_theme_label
                else RUBRIC_TITLES.get(rubric, RUBRIC_TITLES["ENTERTAINMENT_SHOW"])
            )
            return {
                "rubric": rubric,
                "rubric_title": r_title,
                "lines": lines,
                "headline": f"{r_title}",
                "news_items": [],
                "engine": f"AI Custom Theme Deep v3.2 ({len(lines)} главы)",
            }

        if rubric == "MIND_EXPERIMENT" and mind_exp:
            chapters = mind_exp.get("chapters", [])
            if depth == "compact" and len(chapters) > 2:
                chapters = chapters[:2]

            lines = []
            clean_mind_title = mind_exp["title"].strip().rstrip(".")
            for idx, ch in enumerate(chapters):
                spk = ("aura" if idx % 2 == 0 else "orion") if use_duet else speaker
                body = ch["text"].strip()
                if idx == 0:
                    body = f"{clean_mind_title}. {body}"
                lines.append(
                    self._build_line(
                        spk,
                        body,
                        subtitle=ch.get("subtitle", f"Глава {idx + 1}"),
                        pause_after="topic",
                    )
                )

            return {
                "rubric": rubric,
                "rubric_title": RUBRIC_TITLES[rubric],
                "lines": lines,
                "headline": f"Мысленный эксперимент: {mind_exp['title']}",
                "news_items": [],
                "engine": f"AI Cognitive Deep v3.2 ({len(lines)} главы)",
            }

        if rubric == "MUSIC_MARATHON":
            intro_text = f"Музыкальный марафон в эфире — непрерывный сет из {plural_tracks_ru(n_tracks)}."
            return {
                "rubric": rubric,
                "rubric_title": RUBRIC_TITLES[rubric],
                "lines": [self._build_line(speaker, intro_text, subtitle="Музыкальный марафон", pause_after="topic")],
                "headline": f"Большой музыкальный марафон ({n_tracks} треков подряд)",
                "news_items": [],
                "engine": "AI Music Marathon v3.2",
            }

        lines: List[Dict[str, str]] = []
        total_topics = len(news_items)

        for t_idx, n in enumerate(news_items):
            src = short_source_label(n.get("source", "Глобальная лента"))
            clean_title = n.get("title", "").strip().rstrip(".")
            deep_parts: List[str] = n.get("deep_parts") or [n.get("summary", "")]
            deep_parts = [p.strip() for p in deep_parts if p and len(p.strip()) > 15]

            topic_lead = (
                f"По материалам «{src}». {clean_title}."
                if n.get("speak_source", True)
                else f"{clean_title}."
            )

            if len(deep_parts) >= 2:
                spk1 = ("aura" if len(lines) % 2 == 0 else "orion") if use_duet else speaker
                lines.append(
                    self._build_line(
                        spk1,
                        f"{topic_lead} {deep_parts[0]}",
                        subtitle=f"Тема {t_idx + 1} (Часть 1 · Суть и факты) — {src}: {clean_title[:65]}",
                        pause_after="chapter",
                    )
                )
                spk2 = ("aura" if len(lines) % 2 == 0 else "orion") if use_duet else speaker
                lines.append(
                    self._build_line(
                        spk2,
                        deep_parts[1],
                        subtitle=f"Тема {t_idx + 1} (Часть 2 · Детали и контекст) — {src}",
                        pause_after="topic",
                    )
                )
            else:
                spk = ("aura" if len(lines) % 2 == 0 else "orion") if use_duet else speaker
                single_body = deep_parts[0] if deep_parts else ""
                full_text = f"{topic_lead} {single_body}".strip()
                lines.append(
                    self._build_line(
                        spk,
                        full_text,
                        subtitle=f"Тема {t_idx + 1} — {src}: {clean_title[:70]}",
                        pause_after="topic",
                    )
                )

        if not lines:
            lines.append(
                self._build_line(
                    speaker,
                    f"Глобальный аналитический контур НейроРадио активен. {music_outro}",
                    subtitle="Эфир Нейро-Сферы",
                    pause_after="topic",
                )
            )

        headline = (
            " | ".join(n["title"] for n in news_items[:2])
            if news_items
            else RUBRIC_TITLES.get(rubric, "Глобальный эфир")
        )
        custom_prog_label = (self.state.get("custom_program_query", "") or "").strip()
        final_r_title = (
            f"📰 Новости по теме «{custom_prog_label}»"
            if rubric == "CUSTOM_NEWS" and custom_prog_label
            else RUBRIC_TITLES.get(rubric, "Глобальный обзор")
        )
        return {
            "rubric": rubric,
            "rubric_title": final_r_title,
            "lines": lines,
            "headline": headline,
            "news_items": news_items,
            "engine": f"AI Deep Analyst v3.2 ({total_topics} тем · {len(lines)} крупных блока)",
        }
