"""
NexLoad — Video Downloader Platform
Developer: @S_T_R_K_O
"""

import os, json, time, hashlib, secrets, threading, uuid
from datetime import datetime
from functools import wraps
from flask import (Flask, render_template, request, jsonify,
                   session, redirect, url_for, send_from_directory)
import yt_dlp

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

# ══════════════════════════════════════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════════════════════════════════════
# باسورد الأدمن — غيّره هنا فقط (مخزن كـ hash مش نص صريح)
ADMIN_PASSWORD_HASH = hashlib.sha256("Mahmoud123@".encode()).hexdigest()

DATA_FILE   = "data.json"
DL_FOLDER   = "downloads"
os.makedirs(DL_FOLDER, exist_ok=True)

TELEGRAM_CHANNEL = "https://t.me/+jgr-pT_aTkc4YWVk"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# ══════════════════════════════════════════════════════════════════════════════
#  DATA LAYER  (JSON file — no database needed)
# ══════════════════════════════════════════════════════════════════════════════
data_lock = threading.Lock()

def load_data() -> dict:
    if not os.path.exists(DATA_FILE):
        return {"users": {}, "messages": [], "downloads": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(d: dict):
    with data_lock:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)

def get_or_create_user(uid: str, ip: str, ua: str) -> dict:
    d = load_data()
    if uid not in d["users"]:
        d["users"][uid] = {
            "id":         uid,
            "ip":         ip,
            "ua":         ua,
            "first_seen": datetime.now().isoformat(),
            "last_seen":  datetime.now().isoformat(),
            "downloads":  0,
            "joined_tg":  False,
            "inbox":      [],        # رسائل الأدمن لهذا المستخدم
        }
    else:
        d["users"][uid]["last_seen"] = datetime.now().isoformat()
        d["users"][uid]["ip"]        = ip
    save_data(d)
    return d["users"][uid]

def record_download(uid: str, url: str, mode: str, title: str):
    d = load_data()
    if uid in d["users"]:
        d["users"][uid]["downloads"] += 1
    d["downloads"].append({
        "uid":   uid,
        "url":   url[:120],
        "mode":  mode,
        "title": title[:80],
        "time":  datetime.now().isoformat(),
    })
    save_data(d)

# ══════════════════════════════════════════════════════════════════════════════
#  AUTH
# ══════════════════════════════════════════════════════════════════════════════
def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin"):
            return redirect("/admin/login")
        return f(*args, **kwargs)
    return decorated

# ══════════════════════════════════════════════════════════════════════════════
#  USER ID  (cookie-based, no login needed)
# ══════════════════════════════════════════════════════════════════════════════
def get_uid() -> str:
    if "uid" not in session:
        session["uid"] = str(uuid.uuid4())[:16]
        session.permanent = True
    return session["uid"]

# ══════════════════════════════════════════════════════════════════════════════
#  ROUTES — Public
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    uid  = get_uid()
    ip   = request.remote_addr
    ua   = request.headers.get("User-Agent", "")
    user = get_or_create_user(uid, ip, ua)

    # رسائل غير مقروءة للمستخدم
    inbox = [m for m in user.get("inbox", []) if not m.get("read")]

    # رسائل عامة غير مقروءة
    d = load_data()
    broadcasts = [m for m in d.get("messages", [])
                  if m.get("type") == "broadcast" and uid not in m.get("seen", [])]

    return render_template("index.html",
                           uid=uid,
                           inbox=inbox,
                           broadcasts=broadcasts,
                           telegram_channel=TELEGRAM_CHANNEL,
                           show_tg_popup=not user.get("joined_tg", False))

@app.route("/api/join-tg", methods=["POST"])
def api_join_tg():
    uid = get_uid()
    d   = load_data()
    if uid in d["users"]:
        d["users"][uid]["joined_tg"] = True
        save_data(d)
    return jsonify({"ok": True})

@app.route("/api/mark-seen", methods=["POST"])
def api_mark_seen():
    """تسجيل قراءة رسالة broadcast"""
    uid    = get_uid()
    msg_id = request.json.get("msg_id")
    d      = load_data()
    for m in d["messages"]:
        if m.get("id") == msg_id:
            if uid not in m.get("seen", []):
                m.setdefault("seen", []).append(uid)
            break
    # رسائل inbox
    if uid in d["users"]:
        for m in d["users"][uid].get("inbox", []):
            if m.get("id") == msg_id:
                m["read"] = True
    save_data(d)
    return jsonify({"ok": True})

@app.route("/api/info", methods=["POST"])
def api_info():
    url = request.json.get("url", "").strip()
    if not url:
        return jsonify({"error": "رابط فارغ"}), 400
    try:
        opts = dict(quiet=True, no_warnings=True, skip_download=True,
                    http_headers=HEADERS, socket_timeout=20, retries=3)
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        return jsonify({
            "title":     info.get("title", "")[:80],
            "thumbnail": info.get("thumbnail", ""),
            "duration":  info.get("duration", 0),
            "uploader":  info.get("uploader") or info.get("channel", ""),
            "platform":  info.get("extractor_key", ""),
        })
    except Exception as ex:
        return jsonify({"error": str(ex)[:200]}), 400

@app.route("/api/download", methods=["POST"])
def api_download():
    uid  = get_uid()
    data = request.json or {}
    url  = data.get("url", "").strip()
    mode = data.get("mode", "video")   # "video" | "audio"

    if not url:
        return jsonify({"error": "رابط فارغ"}), 400

    out_dir = os.path.join(DL_FOLDER, uid)
    os.makedirs(out_dir, exist_ok=True)

    if mode == "audio":
        fmt      = "bestaudio/best"
        postproc = [{"key": "FFmpegExtractAudio",
                     "preferredcodec": "mp3", "preferredquality": "192"}]
        merge    = None
    else:
        fmt      = "bestvideo+bestaudio/best"
        postproc = []
        merge    = "mp4"

    opts = dict(
        format           = fmt,
        outtmpl          = os.path.join(out_dir, "%(title).60s.%(ext)s"),
        quiet            = True,
        no_warnings      = True,
        http_headers     = HEADERS,
        postprocessors   = postproc,
        socket_timeout   = 60,
        retries          = 5,
        fragment_retries = 5,
    )
    if merge:
        opts["merge_output_format"] = merge

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)

        title = info.get("title", "video")[:60]
        ext   = "mp3" if mode == "audio" else info.get("ext", "mp4")

        # إيجاد الملف
        found = None
        for fn in os.listdir(out_dir):
            if fn.endswith(f".{ext}"):
                found = fn; break

        if not found:
            return jsonify({"error": "لم يُعثر على الملف"}), 500

        record_download(uid, url, mode, title)
        return jsonify({
            "ok":       True,
            "filename": found,
            "uid":      uid,
            "title":    title,
        })
    except Exception as ex:
        return jsonify({"error": str(ex)[:200]}), 500

@app.route("/api/file/<uid>/<filename>")
def serve_file(uid, filename):
    # أمان: الـ uid لازم يطابق الـ session
    if uid != get_uid():
        return "Unauthorized", 403
    path = os.path.join(DL_FOLDER, uid)
    resp = send_from_directory(path, filename, as_attachment=True)
    # حذف الملف بعد الإرسال
    @resp.call_on_close
    def cleanup():
        try: os.remove(os.path.join(path, filename))
        except: pass
    return resp

# ══════════════════════════════════════════════════════════════════════════════
#  ROUTES — Admin
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        pw = request.form.get("password", "")
        if hashlib.sha256(pw.encode()).hexdigest() == ADMIN_PASSWORD_HASH:
            session["admin"] = True
            return redirect("/admin")
        error = "كلمة المرور غير صحيحة"
    return render_template("admin_login.html", error=error)

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin/login")

@app.route("/admin")
@admin_required
def admin_dashboard():
    d       = load_data()
    users   = list(d["users"].values())
    msgs    = d.get("messages", [])
    dls     = d.get("downloads", [])

    stats = {
        "total_users":     len(users),
        "total_downloads": len(dls),
        "total_messages":  len(msgs),
        "active_today":    sum(
            1 for u in users
            if u.get("last_seen", "")[:10] == datetime.now().strftime("%Y-%m-%d")
        ),
    }
    return render_template("admin.html",
                           users=users, messages=msgs,
                           downloads=dls, stats=stats)

@app.route("/admin/send-broadcast", methods=["POST"])
@admin_required
def admin_broadcast():
    text    = request.form.get("text", "").strip()
    link    = request.form.get("link", "").strip()
    if not text:
        return redirect("/admin")
    d       = load_data()
    msg_id  = str(uuid.uuid4())[:12]
    d.setdefault("messages", []).append({
        "id":      msg_id,
        "type":    "broadcast",
        "text":    text,
        "link":    link,
        "time":    datetime.now().isoformat(),
        "seen":    [],
    })
    save_data(d)
    return redirect("/admin")

@app.route("/admin/send-dm", methods=["POST"])
@admin_required
def admin_dm():
    uid  = request.form.get("uid", "").strip()
    text = request.form.get("text", "").strip()
    link = request.form.get("link", "").strip()
    d    = load_data()
    if uid in d["users"] and text:
        msg_id = str(uuid.uuid4())[:12]
        d["users"][uid].setdefault("inbox", []).append({
            "id":   msg_id,
            "text": text,
            "link": link,
            "time": datetime.now().isoformat(),
            "read": False,
        })
        save_data(d)
    return redirect("/admin")

@app.route("/admin/delete-message", methods=["POST"])
@admin_required
def admin_delete_msg():
    msg_id = request.form.get("msg_id", "")
    d      = load_data()
    d["messages"] = [m for m in d.get("messages", []) if m.get("id") != msg_id]
    save_data(d)
    return redirect("/admin")

@app.route("/admin/api/stats")
@admin_required
def admin_api_stats():
    d = load_data()
    return jsonify({
        "users":     len(d["users"]),
        "downloads": len(d["downloads"]),
        "messages":  len(d["messages"]),
    })

# ══════════════════════════════════════════════════════════════════════════════
#  RUN
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
