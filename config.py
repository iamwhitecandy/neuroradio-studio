from pathlib import Path
import imageio_ffmpeg

BASE_DIR = Path(__file__).resolve().parent
MUSIC_DIR = BASE_DIR / "music"
CACHE_DIR = BASE_DIR / "cache"
SEGMENTS_DIR = CACHE_DIR / "segments"
JINGLES_DIR = CACHE_DIR / "jingles"
STATIC_DIR = BASE_DIR / "static"
STATE_FILE = CACHE_DIR / "state.json"
TRACK_META_FILE = CACHE_DIR / "tracks_meta.json"

for d in (MUSIC_DIR, CACHE_DIR, SEGMENTS_DIR, JINGLES_DIR, STATIC_DIR):
    d.mkdir(parents=True, exist_ok=True)

FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()

VOICES = {
    "aura": {
        "id": "ru-RU-SvetlanaNeural",
        "name": "СФЕРА АУРА",
        "role": "Основное ИИ-ядро",
        "rate": "+6%",
        "pitch": "+0Hz",
        "dsp_mode": "aura_crystal",
    },
    "orion": {
        "id": "ru-RU-SvetlanaNeural",
        "name": "СФЕРА ОРИОН",
        "role": "Глубокий синтетический модуль",
        "rate": "+12%",
        "pitch": "+0Hz",
        "dsp_mode": "orion_deep",
    },
}

DEFAULT_RSS_FEEDS = [
    {
        "id": "bbc_business_global",
        "name": "BBC Global Business: Мировая Экономика и Рынки",
        "category": "economy",
        "lang": "en",
        "url": "https://feeds.bbci.co.uk/news/business/rss.xml",
        "enabled": True,
    },
    {
        "id": "dw_world_global",
        "name": "Deutsche Welle International: Глобальная панорама",
        "category": "world",
        "lang": "en",
        "url": "https://rss.dw.com/xml/rss-en-world",
        "enabled": True,
    },
    {
        "id": "bbc_world_global",
        "name": "BBC World International: События планеты",
        "category": "world",
        "lang": "en",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "enabled": True,
    },
    {
        "id": "sciencedaily_global",
        "name": "ScienceDaily: Мировая Наука, Космос и Нейробиология",
        "category": "science",
        "lang": "en",
        "url": "https://www.sciencedaily.com/rss/all.xml",
        "enabled": True,
    },
    {
        "id": "techcrunch_global",
        "name": "TechCrunch Global: Искусственный интеллект и Технологии",
        "category": "science",
        "lang": "en",
        "url": "https://techcrunch.com/feed/",
        "enabled": True,
    },
]

YOUTUBE_DISCOVERY_QUERIES = {
    "auto": [
        "M83 Midnight City Official Audio",
        "Kavinsky Nightcall Official Audio",
        "Röyksopp Monument The Inevitable End Audio",
        "Daft Punk Veridis Quo Audio",
        "Bonobo Kerala Official Audio",
        "Tycho Awake Official Audio",
        "Tame Impala Let It Happen Audio",
        "Massive Attack Teardrop Official Audio",
        "Air La Femme d'Argent Audio",
        "Moderat Bad Kingdom Official Audio",
        "The Midnight Sunset Official Audio",
        "Kiasmos Looped Official Audio",
        "Depeche Mode Enjoy The Silence Audio",
        "Gorillaz On Melancholy Hill Audio",
        "Bicep Glue Official Audio",
        "Röyksopp What Else Is There Audio",
        "Daft Punk Something About Us Audio",
        "Justice Genesis Audio",
        "LCD Soundsystem Someone Great Audio",
        "MGMT Little Dark Age Audio",
        "Empire of the Sun Walking On A Dream Audio",
        "Foals Spanish Sahara Audio",
        "Alt-J Breezeblocks Audio",
        "Glass Animals Heat Waves Audio",
        "Nils Frahm Says Audio",
        "Christian Löffler Haul Audio",
        "Apparat Goodbye Audio",
        "Trentemøller Miss You Audio",
        "Booka Shade In White Rooms Audio",
        "Rüfüs Du Sol Underwater Audio",
    ],
    "synthwave": [
        "The Midnight Days of Thunder Audio",
        "Timecop1983 On the Run Audio",
        "FM-84 Running in the Night Audio",
        "Kavinsky Odd Look Audio",
        "Gunship Tech Noir Audio",
        "Home Resonance Audio",
        "Com Truise Brokendate Audio",
        "NINA Automatic Call Audio",
        "Carpenter Brut Le Perv Audio",
        "Miami Nights 1984 Ocean Drive Audio",
        "Kalax Take Me Back Audio",
        "Lazerhawk Overdrive Audio",
    ],
    "chill": [
        "Bonobo Cirrus Audio",
        "Tycho Montana Audio",
        "Emancipator Soon It Will Be Cold Enough Audio",
        "Zero 7 In the Waiting Line Audio",
        "Air Alone in Kyoto Audio",
        "Nils Frahm Says Audio",
        "Ólafur Arnalds Saman Audio",
        "Khruangbin Time You and I Audio",
        "Boards of Canada Dayvan Cowboy Audio",
        "Helios Halving the Compass Audio",
        "Maribou State Midas Audio",
        "Nightmares on Wax You Wish Audio",
    ],
    "upbeat": [
        "Daft Punk Instant Crush Audio",
        "Justice Safe and Sound Audio",
        "Parcels Tieduprightnow Audio",
        "Disclosure Latch Audio",
        "Empire of the Sun Walking On A Dream Audio",
        "MGMT Electric Feel Audio",
        "Rüfüs Du Sol Innerbloom Radio Edit Audio",
        "Jamiroquai Virtual Insanity Audio",
        "Modjo Lady Hear Me Tonight Audio",
        "Roosevelt Montreal Audio",
        "Miami Horror Sometimes Audio",
    ],
    "jazz": [
        "St Germain Rose Rouge Audio",
        "Kamasi Washington Truth Audio",
        "BadBadNotGood Time Moves Slow Audio",
        "Chet Baker Almost Blue Audio",
        "Alfa Mist Keep On Audio",
        "Koop Island Blues Audio",
        "Bohren und der Club of Gore Prowler Audio",
        "Portico Quartet Knee-Deep in the North Sea Audio",
        "GoGo Penguin Hopopono Audio",
    ],
}

# Royalty-free fallback tracks for cold start before YouTube cache fills
STARTER_TRACKS = [
    {
        "filename": "late_night_radio.mp3",
        "title": "Late Night Radio",
        "artist": "Kevin MacLeod",
        "genre": "Smooth Lounge / FM Groove",
        "energy": 4,
        "moods": ["chill", "lounge", "auto"],
        "url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Late%20Night%20Radio.mp3",
        "source": "Starter Crate",
    },
    {
        "filename": "night_owl.mp3",
        "title": "Night Owl",
        "artist": "Broke For Free",
        "genre": "Electronic / Indie Chill",
        "energy": 7,
        "moods": ["synthwave", "upbeat", "auto"],
        "url": "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/WFMU/Broke_For_Free/Directionless_EP/Broke_For_Free_-_01_-_Night_Owl.mp3",
        "source": "Starter Crate",
    },
    {
        "filename": "chill_wave.mp3",
        "title": "Chill Wave",
        "artist": "Kevin MacLeod",
        "genre": "Synthwave / Retrowave",
        "energy": 5,
        "moods": ["synthwave", "chill", "auto"],
        "url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Chill%20Wave.mp3",
        "source": "Starter Crate",
    },
    {
        "filename": "space_jazz.mp3",
        "title": "Space Jazz",
        "artist": "Kevin MacLeod",
        "genre": "Nu-Jazz / Cosmic Lounge",
        "energy": 3,
        "moods": ["chill", "jazz", "auto"],
        "url": "https://incompetech.com/music/royalty-free/mp3-royaltyfree/Space%20Jazz.mp3",
        "source": "Starter Crate",
    },
]
