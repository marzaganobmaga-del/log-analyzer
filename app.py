import os
import re
from collections import Counter, defaultdict
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-me"

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)
ALLOWED_EXT = {"log", "txt"}
MAX_SIZE = 5 * 1024 * 1024  # 5 MB

# ---------- Парсинг логов ----------
LEVEL_RE = re.compile(r"\b(DEBUG|INFO|WARNING|WARN|ERROR|CRITICAL|FATAL)\b", re.I)
DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})")


def parse_log_line(line: str):
    """Извлекает уровень, дату, сообщение."""
    level_match = LEVEL_RE.search(line)
    level = (level_match.group(1).upper() if level_match else "UNKNOWN")
    if level == "WARN":
        level = "WARNING"
    if level == "FATAL":
        level = "CRITICAL"

    date_match = DATE_RE.search(line)
    date = date_match.group(1) if date_match else ""

    message = line.strip()
    if level_match:
        message = line[level_match.end():].strip(" -|:")
    return {"raw": line.rstrip("\n"), "level": level, "date": date, "message": message}


def read_log(filename: str):
    path = os.path.join(LOG_DIR, secure_filename(filename))
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [parse_log_line(l) for l in f if l.strip()]


def analyze(entries):
    levels = Counter(e["level"] for e in entries)
    by_hour = defaultdict(int)
    for e in entries:
        if e["date"]:
            try:
                dt = datetime.fromisoformat(e["date"].replace(" ", "T"))
                by_hour[dt.strftime("%Y-%m-%d %H:00")] += 1
            except ValueError:
                pass

    # Топ слов в сообщениях
    words = Counter()
    for e in entries:
        for w in re.findall(r"[A-Za-zА-Яа-я]{3,}", e["message"].lower()):
            words[w] += 1

    errors = [e for e in entries if e["level"] in ("ERROR", "CRITICAL")]
    return {
        "total": len(entries),
        "levels": dict(levels),
        "by_hour": dict(sorted(by_hour.items())),
        "top_words": words.most_common(10),
        "errors": errors[:50],
    }


def list_logs():
    return sorted(
        [f for f in os.listdir(LOG_DIR) if f.endswith((".log", ".txt"))],
        reverse=True,
    )


# ---------- Маршруты ----------
@app.route("/")
def index():
    return render_template("index.html", logs=list_logs())


@app.route("/upload", methods=["POST"])
def upload():
    file = request.files.get("logfile")
    if not file or file.filename == "":
        flash("Файл не выбран", "error")
        return redirect(url_for("index"))

    if not file.filename.lower().endswith((".log", ".txt")):
        flash("Допустимы только .log и .txt", "error")
        return redirect(url_for("index"))

    file.seek(0, os.SEEK_END)
    size = file.tell()
    file.seek(0)
    if size > MAX_SIZE:
        flash("Файл больше 5 МБ", "error")
        return redirect(url_for("index"))

    filename = secure_filename(file.filename)
    file.save(os.path.join(LOG_DIR, filename))
    flash(f"Файл «{filename}» загружен", "success")
    return redirect(url_for("view", filename=filename))


@app.route("/view/<filename>")
def view(filename):
    entries = read_log(filename)
    if not entries:
        flash("Лог пуст или не найден", "error")
        return redirect(url_for("index"))

    # Фильтры
    level = request.args.get("level", "").upper()
    query = request.args.get("q", "").strip().lower()

    filtered = entries
    if level:
        filtered = [e for e in filtered if e["level"] == level]
    if query:
        filtered = [e for e in filtered if query in e["raw"].lower()]

    stats = analyze(entries)

    # Пагинация
    page = max(1, int(request.args.get("page", 1)))
    per_page = 50
    total_pages = max(1, (len(filtered) + per_page - 1) // per_page)
    page = min(page, total_pages)
    start = (page - 1) * per_page
    page_entries = filtered[start:start + per_page]

    return render_template(
        "view.html",
        filename=filename,
        entries=page_entries,
        stats=stats,
        level=level,
        query=query,
        page=page,
        total_pages=total_pages,
        filtered_count=len(filtered),
    )


@app.route("/delete/<filename>", methods=["POST"])
def delete(filename):
    path = os.path.join(LOG_DIR, secure_filename(filename))
    if os.path.isfile(path):
        os.remove(path)
        flash(f"Файл «{filename}» удалён", "success")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)