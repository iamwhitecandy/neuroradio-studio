import re
from typing import Dict, List, Optional
import pronouncing

EXACT_WORD_MAP: Dict[str, str] = {
    "nodpi": "ноу-ди-пи-ай",
    "goodbyedpi": "гудбай-ди-пи-ай",
    "dpi": "ди-пи-ай",
    "vpn": "ви-пи-эн",
    "dns": "ди-эн-эс",
    "api": "эй-пи-ай",
    "cpu": "си-пи-ю",
    "gpu": "джи-пи-ю",
    "npu": "эн-пи-ю",
    "tpu": "ти-пи-ю",
    "ssd": "эс-эс-ди",
    "hdd": "эйч-ди-ди",
    "usb": "ю-эс-би",
    "microsd": "майкро-эс-ди",
    "sd": "эс-ди",
    "hdmi": "эйч-ди-эм-ай",
    "wifi": "вай-фай",
    "wi-fi": "вай-фай",
    "lofi": "лоу-фай",
    "lo-fi": "лоу-фай",
    "scifi": "сай-фай",
    "sci-fi": "сай-фай",
    "hifi": "хай-фай",
    "hi-fi": "хай-фай",
    "http": "эйч-ти-ти-пи",
    "https": "эйч-ти-ти-пи-эс",
    "ssh": "эс-эс-эйч",
    "ssl": "эс-эс-эль",
    "tls": "ти-эль-эс",
    "tcp": "ти-си-пи",
    "udp": "ю-ди-пи",
    "ip": "ай-пи",
    "ai": "эй-ай",
    "of": "оф",
    "the": "зе",
    "a": "э",
    "agi": "эй-джи-ай",
    "gpt": "джи-пи-ти",
    "llm": "эл-эл-эм",
    "ui": "ю-ай",
    "ux": "ю-икс",
    "os": "оу-эс",
    "ios": "ай-оу-эс",
    "macos": "мак-оу-эс",
    "iphone": "айфон",
    "ipad": "айпад",
    "macbook": "макбук",
    "imac": "аймак",
    "airpods": "эйрподс",
    "vr": "ви-ар",
    "ar": "эй-ар",
    "xr": "икс-ар",
    "pc": "пи-си",
    "tv": "ти-ви",
    "id": "ай-ди",
    "sdk": "эс-ди-кей",
    "ide": "ай-ди-и",
    "cli": "си-эль-ай",
    "gui": "джи-ю-ай",
    "url": "ю-ар-эль",
    "sql": "эс-кью-эль",
    "html": "эйч-ти-эм-эль",
    "css": "си-эс-эс",
    "json": "джейсон",
    "xml": "икс-эм-эль",
    "fps": "эф-пи-эс",
    "rgb": "ар-джи-би",
    "oled": "оу-лед",
    "qled": "кью-лед",
    "lcd": "эль-си-ди",
    "led": "лед",
    "amd": "эй-эм-ди",
    "ibm": "ай-би-эм",
    "aws": "эй-дабл-ю-эс",
    "tsmc": "ти-эс-эм-си",
    "asml": "эй-эс-эм-эль",
    "fm": "эф-эм",
    "dj": "диджей",
    "mgmt": "эм-джи-эм-ти",
    "bbc": "би-би-си",
    "dw": "Дойче Вэлле",
    "deutsche": "Дойче",
    "welle": "Вэлле",
    "cnbc": "си-эн-би-си",
    "cnn": "си-эн-эн",
    "usa": "США",
    "uk": "Великобритания",
    "eu": "Евросоюз",
    "un": "ООН",
    "imf": "МВФ",
    "ecb": "ЕЦБ",
    "gdp": "ВВП",
    "ipo": "ай-пи-оу",
    "ceo": "си-и-оу",
    "cto": "си-ти-оу",
    "cfo": "си-эф-оу",
    "etf": "и-ти-эф",
    "nasa": "НАСА",
    "nato": "НАТО",
    "unesco": "ЮНЕСКО",
    "unicef": "ЮНИСЕФ",
    "opec": "ОПЕК",
    "brics": "БРИКС",
    "cern": "ЦЕРН",
    "openai": "Оупен-Эй-Ай",
    "deepseek": "Дип-Сик",
    "chatgpt": "Чат-Джи-Пи-Ти",
    "anthropic": "Антропик",
    "claude": "Клод",
    "gemini": "Джемини",
    "google": "Гугл",
    "apple": "Эппл",
    "microsoft": "Майкрософт",
    "nvidia": "Энвидиа",
    "samsung": "Самсунг",
    "tesla": "Тесла",
    "meta": "Мета",
    "amazon": "Амазон",
    "youtube": "Ютуб",
    "spotify": "Спотифай",
    "spacex": "Спейс-Икс",
    "starlink": "Старлинк",
    "techcrunch": "Тэк-Кранч",
    "sciencedaily": "Сайенс Дэйли",
    # Non-English artist names absent from CMUdict
    "röyksopp": "Ройксопп",
    "royksopp": "Ройксопп",
    "kiasmos": "Киасмос",
    "moderat": "Модэрат",
    "apparat": "Аппарат",
    "kavinsky": "Кавински",
    "daft": "Дафт",
    "veridis": "Веридис",
    "quo": "Кво",
    "depeche": "Дэпэш",
    "gorillaz": "Гориллаз",
    "bicep": "Байсеп",
    "tycho": "Тайко",
    "bonobo": "Бонобо",
    "kerala": "Керала",
    "khruangbin": "Круангбин",
    "jamiroquai": "Джамирокуай",
    "trentemøller": "Трентемёллер",
    "löffler": "Лёффлер",
    "ólafur": "Оулавюр",
    "arnalds": "Арнальдс",
    "saman": "Саман",
    "rüfüs": "Руфус",
    "rufus": "Руфус",
    "du": "дю",
    "sol": "соль",
    "femme": "фамм",
    "d'argent": "даржан",
    "argent": "аржан",
    "le": "ле",
    "la": "ля",
    "perv": "перв",
    "noir": "нуар",
    "st": "Сент",
    "germain": "Жермен",
    "rouge": "руж",
    "bohren": "Борен",
    "und": "унд",
    "der": "дер",
    "hopopono": "хопопоно",
    "maribou": "Марибу",
    "kalax": "Калакс",
    "lazerhawk": "Лэйзерхок",
    "timecop": "Таймкоп",
    "com": "Ком",
    "truise": "Труз",
    "modjo": "Моджо",
    "synthwave": "синтвейв",
    "retrowave": "ретровейв",
    "chillwave": "чиллвейв",
    "darkwave": "дарквейв",
    "vaporwave": "вейпорвейв",
    "chillhop": "чиллхоп",
    "feat": "при участии",
    "ft": "при участии",
    "official": "",
    "video": "",
    "audio": "",
    "lyrics": "",
    "lyric": "",
    "visualizer": "",
    "remastered": "",
    "original": "",
    "edit": "",
    "hd": "",
    "hq": "",
    "4k": "",
    "1080p": "",
}

KNOWN_ACRONYM_SUFFIXES = (
    "dpi", "api", "vpn", "dns", "usb", "cpu", "gpu", "npu", "tpu",
    "ssd", "hdd", "sdk", "ide", "cli", "gui", "url", "sql", "jwt",
    "llm", "gpt", "agi", "ios", "hdmi", "oled", "qled", "lcd", "rgb", "fps",
)

LETTER_NAMES = {
    "a": "эй", "b": "би", "c": "си", "d": "ди", "e": "и",
    "f": "эф", "g": "джи", "h": "эйч", "i": "ай", "j": "джей",
    "k": "кей", "l": "эль", "m": "эм", "n": "эн", "o": "оу",
    "p": "пи", "q": "кью", "r": "ар", "s": "эс", "t": "ти",
    "u": "ю", "v": "ви", "w": "дабл-ю", "x": "икс", "y": "уай", "z": "зет",
}

ARPABET_MAP = {
    "AA": "а",
    "AE": "э",
    "AH0": "а",
    "AH1": "а",
    "AH2": "а",
    "AO": "о",
    "AW": "ау",
    "AY": "ай",
    "B": "б",
    "CH": "ч",
    "D": "д",
    "DH": "з",
    "EH": "э",
    "ER0": "ер",
    "ER1": "ёр",
    "ER2": "ер",
    "EY": "эй",
    "F": "ф",
    "G": "г",
    "HH": "х",
    "IH": "и",
    "IY": "и",
    "JH": "дж",
    "K": "к",
    "L": "л",
    "M": "м",
    "N": "н",
    "NG": "нг",
    "OW": "оу",
    "OY": "ой",
    "P": "п",
    "R": "р",
    "S": "с",
    "SH": "ш",
    "T": "т",
    "TH": "с",
    "UH": "у",
    "UW": "у",
    "V": "в",
    "W": "у",
    "Y": "й",
    "Z": "з",
    "ZH": "ж",
}

DIGRAPH_RULES = [
    ("night", "найт"),
    ("light", "лайт"),
    ("right", "райт"),
    ("fight", "файт"),
    ("sight", "сайт"),
    ("ight", "айт"),
    ("tion", "шн"),
    ("sion", "жн"),
    ("ture", "чер"),
    ("sure", "жер"),
    ("tsch", "ч"),
    ("sch", "ш"),
    ("all", "олл"),
    ("ing", "инг"),
    ("sh", "ш"),
    ("ch", "ч"),
    ("th", "с"),
    ("ph", "ф"),
    ("gh", ""),
    ("ck", "к"),
    ("qu", "кв"),
    ("ce", "се"),
    ("ci", "си"),
    ("cy", "сай"),
    ("ea", "и"),
    ("ee", "и"),
    ("oo", "у"),
    ("ou", "ау"),
    ("ow", "оу"),
    ("aw", "о"),
    ("ay", "эй"),
    ("ai", "эй"),
    ("ei", "ай"),
    ("ie", "и"),
    ("eu", "ой"),
    ("äu", "ой"),
    ("tz", "ц"),
    ("wr", "р"),
    ("kn", "н"),
    ("ng", "нг"),
]

CHAR_MAP = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е",
    "f": "ф", "g": "г", "h": "х", "i": "и", "j": "дж",
    "k": "к", "l": "л", "m": "м", "n": "н", "o": "о",
    "p": "п", "q": "к", "r": "р", "s": "с", "t": "т",
    "u": "у", "v": "в", "w": "в", "x": "кс", "y": "и",
    "z": "з", "ä": "э", "ö": "ё", "ü": "ю", "ß": "сс",
}


def arpabet_to_russian(phones_str: str) -> str:
    tokens = phones_str.split()
    out: List[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        base = re.sub(r"\d", "", tok)

        # Y + UW/UH -> ю / ью (music -> мьюзик, you -> ю)
        if base == "Y" and i + 1 < len(tokens) and re.sub(r"\d", "", tokens[i + 1]) in ("UW", "UH"):
            out.append("ю" if i == 0 else "ью")
            i += 2
            continue

        # W + AO/AA -> уо (what -> уот, water -> уотер)
        if base == "W" and i + 1 < len(tokens) and tokens[i + 1] in ("AO1", "AO2", "AA1"):
            out.append("уо")
            i += 2
            continue

        ru_sound = ARPABET_MAP[tok] if tok in ARPABET_MAP else ARPABET_MAP.get(base, "")

        if out and out[-1] == ru_sound and ru_sound not in ("а", "и", "о", "у", "э"):
            i += 1
            continue

        out.append(ru_sound)
        i += 1

    return "".join(out)


def lookup_cmu_russian(word_low: str) -> Optional[str]:
    if word_low in EXACT_WORD_MAP:
        return EXACT_WORD_MAP[word_low]
    phones = pronouncing.phones_for_word(word_low)
    if phones:
        return arpabet_to_russian(phones[0])
    return None


def split_compound_english_word(word_low: str) -> Optional[List[str]]:
    for suf in KNOWN_ACRONYM_SUFFIXES:
        if word_low.endswith(suf) and len(word_low) > len(suf) + 1:
            prefix = word_low[: -len(suf)]
            if prefix in EXACT_WORD_MAP or pronouncing.phones_for_word(prefix):
                return [prefix, suf]

    n = len(word_low)
    for i in range(n - 2, 2, -1):
        left = word_low[:i]
        right = word_low[i:]
        if left in EXACT_WORD_MAP or pronouncing.phones_for_word(left):
            if right in EXACT_WORD_MAP or pronouncing.phones_for_word(right):
                return [left, right]
            sub_right = split_compound_english_word(right)
            if sub_right:
                return [left] + sub_right
    return None


def fallback_rule_transliterate(word_low: str) -> str:
    res = word_low
    res = re.sub(r"a([bcdfghjklmnpqrstvwxz])e$", r"эй\1", res)
    res = re.sub(r"i([bcdfghjklmnpqrstvwxz])e$", r"ай\1", res)
    res = re.sub(r"o([bcdfghjklmnpqrstvwxz])e$", r"оу\1", res)
    res = re.sub(r"u([bcdfghjklmnpqrstvwxz])e$", r"ью\1", res)
    res = re.sub(r"nce$", "нс", res)
    res = re.sub(r"ce$", "с", res)
    res = re.sub(r"se$", "з", res)
    res = re.sub(r"ve$", "в", res)
    res = re.sub(r"le$", "л", res)

    for src, dst in DIGRAPH_RULES:
        res = res.replace(src, dst)

    return "".join(CHAR_MAP.get(ch, ch) for ch in res)


def transliterate_latin_word(word: str) -> str:
    if word == "IT":
        return "ай-ти"
    low = word.lower()
    if low in EXACT_WORD_MAP:
        return EXACT_WORD_MAP[low]

    vowels = set("aeiouy")
    if word.isupper() and 2 <= len(word) <= 4:
        if not any(ch in vowels for ch in low) or len(word) <= 3 or not pronouncing.phones_for_word(low):
            return "-".join(LETTER_NAMES.get(ch, ch) for ch in low)

    cmu_res = lookup_cmu_russian(low)
    if cmu_res is not None:
        return cmu_res.capitalize() if word[0].isupper() and cmu_res else cmu_res

    parts = split_compound_english_word(low)
    if parts:
        rendered_parts = []
        for p in parts:
            r = lookup_cmu_russian(p) or fallback_rule_transliterate(p)
            if r:
                rendered_parts.append(r)
        joined = " ".join(rendered_parts)
        return joined.capitalize() if word[0].isupper() and joined else joined

    result = fallback_rule_transliterate(low)
    if word[0].isupper() and result:
        result = result.capitalize()
    return result


def normalize_for_russian_tts(text: str) -> str:
    if not text:
        return ""

    text = re.sub(r"Deutsche\s+Welle", "Дойче Вэлле", text, flags=re.IGNORECASE)
    text = re.sub(r"Дойче\s+Велле", "Дойче Вэлле", text, flags=re.IGNORECASE)
    text = re.sub(r"Дойч\s+Велл", "Дойче Вэлле", text, flags=re.IGNORECASE)

    # Split CamelCase and attached acronyms (NoDPI -> No DPI, OpenAI -> Open AI)
    text = re.sub(r"([a-zа-яё])([A-ZА-ЯЁ])", r"\1 \2", text)
    text = re.sub(r"([A-Z]{2,})([A-Z][a-z])", r"\1 \2", text)

    text = re.sub(
        r"[\(\[][^)\]]*(?:official|video|audio|lyric|hd|4k|hq|visualizer|clip|remaster|320kbps|1080p)[^)\]]*[\)\]]",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(r"([A-Za-z])(\d)", r"\1 \2", text)
    text = re.sub(r"(\d)([A-Za-z])", r"\1 \2", text)
    text = re.sub(r"(\d)\.(\d)", r"\1,\2", text)

    text = re.sub(r"\$\s*(\d[\d\s,.]*(?:млрд|млн|тыс)?\.?)", r"\1 долларов ", text, flags=re.IGNORECASE)
    text = re.sub(r"€\s*(\d[\d\s,.]*(?:млрд|млн|тыс)?\.?)", r"\1 евро ", text, flags=re.IGNORECASE)
    text = re.sub(r"£\s*(\d[\d\s,.]*(?:млрд|млн|тыс)?\.?)", r"\1 фунтов ", text, flags=re.IGNORECASE)

    text = text.replace("°C", " градусов Цельсия ")
    text = text.replace("°", " градусов ")
    text = text.replace("%", " процентов ")
    text = text.replace("€", " евро ")
    text = text.replace("$", " долларов ")
    text = text.replace("£", " фунтов ")
    text = text.replace("&", " и ")
    text = text.replace("+", " плюс ")
    text = text.replace("№", " номер ")
    text = re.sub(r"\bкм/ч\b", "километров в час", text, flags=re.IGNORECASE)
    text = re.sub(r"\bмлрд\b\.?", "миллиардов", text, flags=re.IGNORECASE)
    text = re.sub(r"\bмлн\b\.?", "миллионов", text, flags=re.IGNORECASE)
    text = re.sub(r"\bтыс\b\.?", "тысяч", text, flags=re.IGNORECASE)

    text = re.sub(r"[*_`#~>|/\\]", " ", text)
    text = re.sub(r"[A-Za-zÄÖÜäöüß]{2,}", lambda m: transliterate_latin_word(m.group(0)), text)
    text = re.sub(r"\b[A-Za-z]\b", lambda m: LETTER_NAMES.get(m.group(0).lower(), ""), text)

    text = re.sub(r"[^\w\s.,!?:;—\-«»\"'()А-Яа-яЁё0-9]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,!?:;])", r"\1", text)
    return text
