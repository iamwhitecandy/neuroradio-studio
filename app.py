import os
import re
import webbrowser
from threading import Timer
from flask import Flask, jsonify, request, send_from_directory

from config import STATIC_DIR, SEGMENTS_DIR, MUSIC_DIR
from core.radio_director import RadioDirector

app = Flask(__name__, static_folder=str(STATIC_DIR))
director = RadioDirector()


@app.route("/")
def index():
    return send_from_directory(str(STATIC_DIR), "index.html")


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify(director.get_status_snapshot())


@app.route("/api/next", methods=["POST"])
def api_next():
    director.advance_to_next()
    return jsonify(director.get_status_snapshot())


@app.route("/api/request", methods=["POST"])
def api_request():
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "")
    yt_query = data.get("yt_query", "")
    director.add_custom_request(prompt=prompt, yt_query=yt_query)
    return jsonify({"ok": True, "pending": director.custom_requests})


@app.route("/api/youtube/search", methods=["POST"])
def api_youtube_search():
    data = request.get_json(silent=True) or {}
    query = data.get("query", "").strip()
    if not query:
        return jsonify({"ok": False, "error": "Empty query"}), 400
    track = director.trigger_youtube_search(query)
    if not track:
        return jsonify({"ok": False, "error": "Nothing found"}), 404
    return jsonify({"ok": True, "track": track})


@app.route("/api/settings", methods=["POST"])
def api_settings():
    data = request.get_json(silent=True) or {}
    updated = director.update_settings(
        station_vibe=data.get("station_vibe"),
        custom_vibe_query=data.get("custom_vibe_query"),
        host_mode=data.get("host_mode"),
        program_focus=data.get("program_focus"),
        custom_program_query=data.get("custom_program_query"),
        segment_depth=data.get("segment_depth"),
        talk_only_mode=data.get("talk_only_mode"),
        music_only_mode=data.get("music_only_mode"),
    )
    return jsonify({"ok": True, "settings": updated})


@app.route("/api/rss/add", methods=["POST"])
def api_rss_add():
    data = request.get_json(silent=True) or {}
    name = data.get("name", "")
    url = data.get("url", "")
    category = data.get("category", "world")
    if not name or not url:
        return jsonify({"ok": False, "error": "Name and URL required"}), 400
    feeds = director.add_rss_feed(name=name, url=url, category=category)
    return jsonify({"ok": True, "rss_feeds": feeds})


@app.route("/api/rss/toggle", methods=["POST"])
def api_rss_toggle():
    data = request.get_json(silent=True) or {}
    feed_id = data.get("id", "")
    feeds = director.toggle_rss_feed(feed_id)
    return jsonify({"ok": True, "rss_feeds": feeds})


@app.route("/api/music/delete", methods=["POST"])
def api_music_delete():
    data = request.get_json(silent=True) or {}
    filename = data.get("filename", "").strip()
    if not filename:
        return jsonify({"ok": False, "error": "Filename required"}), 400
    ok = director.delete_track(filename)
    return jsonify({"ok": ok, "catalog": director.music_selector.get_catalog()})


@app.route("/api/music/upload", methods=["POST"])
def api_music_upload():
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "No file"}), 400
    f = request.files["file"]
    if not f.filename:
        return jsonify({"ok": False, "error": "Empty filename"}), 400

    safe_name = re.sub(r"[^\w\s.\-А-Яа-яЁё]", "_", f.filename).strip()
    if not safe_name.lower().endswith((".mp3", ".m4a", ".wav", ".ogg", ".flac")):
        safe_name += ".mp3"

    dest = MUSIC_DIR / safe_name
    f.save(str(dest))
    return jsonify({"ok": True, "filename": safe_name})


@app.route("/media/segments/<path:filename>")
def serve_segment(filename: str):
    return send_from_directory(str(SEGMENTS_DIR), filename, conditional=True)


@app.route("/media/music/<path:filename>")
def serve_music(filename: str):
    return send_from_directory(str(MUSIC_DIR), filename, conditional=True)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"NeuroRadio 24/7 listening on http://localhost:{port}")
    director.start()

    if os.environ.get("NO_BROWSER") != "1":
        Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()

    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
