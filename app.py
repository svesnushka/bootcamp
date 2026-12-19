from flask import Flask, render_template, jsonify, request
import storage

app = Flask(__name__)


# ---------- Страницы ----------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/courses")
def courses():
    return render_template("courses.html")


@app.route("/kanban")
def kanban():
    return render_template("kanban.html")


@app.route("/focus")
def focus():
    return render_template("focus.html")


@app.route("/pet")
def pet():
    return render_template("pet.html")


# ---------- API ----------

@app.get("/api/state")
def api_state():
    return jsonify(storage.load())


@app.post("/api/xp")
def api_xp():
    data = request.get_json(silent=True) or {}
    amount = int(data.get("amount", 0))
    pet = storage.add_xp(amount)
    return jsonify(pet)


@app.get("/api/tasks")
def api_tasks():
    return jsonify(storage.load()["tasks"])


@app.post("/api/tasks")
def api_add_task():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title required"}), 400
    column = data.get("column", "todo")
    task = storage.add_task(title, column)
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
    if to_column == "done":
        storage.add_xp(10)
    return jsonify(task)


@app.post("/api/focus/complete")
def api_focus_complete():
    data = request.get_json(silent=True) or {}
    minutes = int(data.get("minutes", 25))
    state = storage.load()
    state["focus"]["sessions"] += 1
    state["focus"]["minutes"] += minutes
    storage.save(state)
    pet = storage.add_xp(minutes // 5)
    return jsonify({"focus": state["focus"], "pet": pet})


@app.post("/api/lessons/complete")
def api_lesson_complete():
    data = request.get_json(silent=True) or {}
    course = data.get("course")
    lesson = data.get("lesson")
    if not course or not lesson:
        return jsonify({"error": "course and lesson required"}), 400
    state = storage.load()
    done = state["courses"].setdefault(course, [])
    if lesson not in done:
        done.append(lesson)
        storage.save(state)
        storage.add_xp(10)
    return jsonify({"course": course, "lessons": done})


if __name__ == "__main__":
    app.run(debug=True)