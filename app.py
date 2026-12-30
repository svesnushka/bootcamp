from flask import Flask, render_template, jsonify, request, abort
from datetime import date, timedelta
import storage
import content
import achievements

app = Flask(__name__)


@app.context_processor
def inject_pet_xp():
    state = storage.load()
    pet = state.get("pet", {})
    return {
        "pet_xp": pet.get("xp", 0),
        "pet_study_xp": pet.get("study_xp", 0),
        "pet_game_xp": pet.get("game_xp", 0),
        "pet_level": pet.get("level", 1),
        "pet_xp_in_level": pet.get("xp_in_level", 0),
    }


def _courses_with_progress(done: set[str]) -> list[dict]:
    """Возвращает курсы с подсчётом пройденных уроков."""
    result = []
    for course in content.COURSES:
        lessons = []
        done_count = 0
        for lesson in course["lessons"]:
            key = f"{course['id']}:{lesson['id']}"
            is_done = key in done
            if is_done:
                done_count += 1
            lessons.append({**lesson, "done": is_done})
        result.append({
            **course,
            "lessons": lessons,
            "done_count": done_count,
            "total_count": len(course["lessons"]),
        })
    return result


# ---------- Страницы ----------

@app.route("/")
def index():
    state = storage.load()
    done_set = set(state["completed_lessons"])
    courses = _courses_with_progress(done_set)

    total_lessons = sum(c["total_count"] for c in courses)

    next_lesson = None
    for course in courses:
        for lesson in course["lessons"]:
            if not lesson["done"]:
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
    done_set = set(state["completed_lessons"])
    courses_view = _courses_with_progress(done_set)
    return render_template("courses.html", courses=courses_view, done=done_set)


@app.route("/courses/<course_id>")
def course_detail(course_id):
    state = storage.load()
    done_set = set(state["completed_lessons"])
    courses_view = _courses_with_progress(done_set)
    course = next((c for c in courses_view if c["id"] == course_id), None)
    if not course:
        abort(404)
    return render_template("course.html", course=course, done=done_set)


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
    return render_template("achievements.html", achievements=achievements.list_all())


# ---------- API ----------

@app.get("/api/state")
def api_state():
    return jsonify(storage.load())


@app.post("/api/xp")
def api_xp():
    data = request.get_json(silent=True) or {}
    amount = int(data.get("amount", 0))
    kind = data.get("kind", "study")
    if kind not in ("study", "game"):
        kind = "study"
    pet = storage.add_xp(amount, kind=kind)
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
    state = storage.load()
    return jsonify({
        "task": task,
        "pet": state["pet"],
        "new_achievements": new_achievements,
    })


@app.delete("/api/tasks/<int:task_id>")
def api_delete_task(task_id: int):
    ok = storage.delete_task(task_id)
    if not ok:
        return jsonify({"error": "task not found"}), 404
    return jsonify({"ok": True})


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
    state = storage.load()
    return jsonify({
        "ok": True,
        "pet": state["pet"],
        "new_achievements": new_achievements,
    })


@app.post("/api/focus/complete")
def api_focus_complete():
    data = request.get_json(silent=True) or {}
    minutes = int(data.get("minutes", 25))
    storage.complete_pomodoro(minutes)
    new_achievements = achievements.check_and_award()
    state = storage.load()
    return jsonify({
        "ok": True,
        "pet": state["pet"],
        "new_achievements": new_achievements,
    })


@app.post("/api/pet/feed")
def api_feed():
    storage.feed_pet()
    new_achievements = achievements.check_and_award()
    state = storage.load()
    return jsonify({
        "pet": state["pet"],
        "new_achievements": new_achievements,
    })


@app.post("/api/pet/play")
def api_play():
    storage.play_with_pet()
    new_achievements = achievements.check_and_award()
    state = storage.load()
    return jsonify({
        "pet": state["pet"],
        "new_achievements": new_achievements,
    })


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