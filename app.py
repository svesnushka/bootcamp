from flask import Flask, render_template, jsonify, request, abort
from datetime import date, timedelta
import storage
import content
import achievements

app = Flask(__name__)


# ---------- Страницы ----------

@app.route("/")
def index():
    state = storage.load()
    courses = content.COURSES

    total_lessons = sum(len(c["lessons"]) for c in courses)

    done = set(state["completed_lessons"])
    next_lesson = None
    for course in courses:
        for lesson in course["lessons"]:
            if f"{course['id']}:{lesson['id']}" not in done:
                next_lesson = (course, lesson)
                break
        if next_lesson:
            break

    today = date.today().isoformat()
    today_minutes = state.get("daily", {}).get(today, 0)

    streak = 0
    d = date.today()
    while state.get("daily", {}).get(d.isoformat(), 0) > 0:
        streak += 1
        d -= timedelta(days=1)

    summary = {"today": today_minutes, "streak": streak}

    return render_template(
        "index.html",
        user=state,
        summary=summary,
        courses=courses,
        total_lessons=total_lessons,
        next_lesson=next_lesson,
    )


@app.route("/courses")
def courses():
    state = storage.load()
    done = set(state["completed_lessons"])
    return render_template("courses.html", courses=content.COURSES, done=done)


@app.route("/courses/<course_id>")
def course_detail(course_id):
    course = next((c for c in content.COURSES if c["id"] == course_id), None)
    if not course:
        abort(404)
    state = storage.load()
    done = set(state["completed_lessons"])
    return render_template("course.html", course=course, done=done)


@app.route("/kanban")
def kanban():
    return render_template("kanban.html")


@app.route("/focus")
def focus():
    state = storage.load()
    return render_template("focus.html", user=state)


@app.route("/pet")
def pet():
    state = storage.load()
    return render_template("pet.html", user=state)


@app.route("/achievements")
def ach_page():
    return render_template("achievements.html", achievements=achievements.list_all())


@app.route("/insights")
def insights():
    # Простая заглушка: показывает награды
    return render_template("achievements.html", achievements=achievements.list_all())


# ---------- API ----------

@app.get("/api/state")
def api_state():
    return jsonify(storage.load())


@app.post("/api/xp")
def api_xp():
    data = request.get_json(silent=True) or {}
    pet = storage.add_xp(int(data.get("amount", 0)))
    return jsonify(pet)


@app.get("/api/tasks")
def api_tasks():
    return jsonify(storage.load()["kanban"])


@app.post("/api/tasks")
def api_add_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title required"}), 400
    task = storage.add_task(title, data.get("column", "todo"))
    return jsonify(task), 201


@app.post("/api/tasks/<int:task_id>/move")
def api_move_task(task_id: int):
    data = request.get_json(silent=True) or {}
    to_column = data.get("to")
    if to_column not in ("todo", "doing", "done"):
        return jsonify({"error": "invalid column"}), 400
    task = storage.move_task(task_id, to_column)
    if not task:
        return jsonify({"error": "task not found"}), 404
    new_achievements = achievements.check_and_award()
    return jsonify({"task": task, "new_achievements": new_achievements})


@app.post("/api/lessons/<course_id>/<int:lesson_id>/complete")
def api_complete_lesson(course_id: str, lesson_id: int):
    course = next((c for c in content.COURSES if c["id"] == course_id), None)
    if not course:
        return jsonify({"error": "course not found"}), 404
    lesson = next((l for l in course["lessons"] if l["id"] == lesson_id), None)
    if not lesson:
        return jsonify({"error": "lesson not found"}), 404
    storage.complete_lesson(course_id, lesson_id, lesson["minutes"])
    new_achievements = achievements.check_and_award()
    return jsonify({"ok": True, "new_achievements": new_achievements})


@app.post("/api/focus/complete")
def api_focus_complete():
    data = request.get_json(silent=True) or {}
    minutes = int(data.get("minutes", 25))
    storage.complete_pomodoro(minutes)
    new_achievements = achievements.check_and_award()
    return jsonify({"ok": True, "new_achievements": new_achievements})


@app.post("/api/pet/feed")
def api_feed():
    pet = storage.feed_pet()
    new_achievements = achievements.check_and_award()
    return jsonify({"pet": pet, "new_achievements": new_achievements})


@app.post("/api/pet/play")
def api_play():
    pet = storage.play_with_pet()
    new_achievements = achievements.check_and_award()
    return jsonify({"pet": pet, "new_achievements": new_achievements})


@app.post("/api/pet/rename")
def api_rename():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name required"}), 400
    state = storage.load()
    state["pet"]["name"] = name
    storage.save(state)
    return jsonify(state["pet"])


if __name__ == "__main__":
    app.run(debug=True)