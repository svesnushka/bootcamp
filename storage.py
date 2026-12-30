import json
from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "progress.json"

DEFAULT_STATE = {
    "pet": {
        "name": "Кодик",
        "xp": 0,
        "study_xp": 0,
        "game_xp": 0,
        "xp_in_level": 0,
        "level": 1,
        "hunger": 50,
        "happiness": 50,
        "mood": "спокоен",
    },
    "kanban": {"todo": [], "doing": [], "done": []},
    "stats": {
        "lessons_done": 0,
        "pomodoros": 0,
        "total_minutes": 0,
        "tasks_done": 0,  # <-- ДОБАВЛЕНО
    },
    "completed_lessons": [],
    "achievements": [],
    "daily_goal": 30,
    "daily": {},
}


def _ensure_dir() -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)


def _compute_mood(xp: int, hunger: int, happiness: int) -> str:
    if hunger < 30 or happiness < 30:
        return "нужна забота"
    into_level = xp % 100
    if into_level < 30:
        return "спокоен"
    if into_level < 70:
        return "в тонусе"
    return "готов к новому уровню"


def _recompute_pet(state: dict) -> None:
    pet = state["pet"]
    pet["study_xp"] = int(pet.get("study_xp", 0))
    pet["game_xp"] = int(pet.get("game_xp", 0))
    pet["xp"] = pet["study_xp"] + pet["game_xp"]
    pet["level"] = pet["xp"] // 100 + 1
    pet["xp_in_level"] = pet["xp"] % 100
    pet["mood"] = _compute_mood(
        pet["xp"],
        pet.get("hunger", 50),
        pet.get("happiness", 50),
    )


def load() -> dict:
    _ensure_dir()
    if not DATA_FILE.exists():
        state = json.loads(json.dumps(DEFAULT_STATE))
        save(state)
        return state
    try:
        state = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        state = json.loads(json.dumps(DEFAULT_STATE))
        save(state)
        return state

    for key, value in DEFAULT_STATE.items():
        if key not in state:
            state[key] = json.loads(json.dumps(value))
    for key, value in DEFAULT_STATE["pet"].items():
        state["pet"].setdefault(key, value)
    for key, value in DEFAULT_STATE["stats"].items():
        state["stats"].setdefault(key, value)

    # Однократная миграция: разделяем XP и обнуляем старый счётчик
    if "study_xp" not in state["pet"] or "game_xp" not in state["pet"]:
        state["pet"]["study_xp"] = 0
        state["pet"]["game_xp"] = 0
        state["pet"]["xp"] = 0
        state["pet"]["level"] = 1
        state["pet"]["xp_in_level"] = 0

    # Защита от повторного начисления XP за задачи
    for col in ("todo", "doing", "done"):
        for t in state["kanban"].get(col, []):
            t.setdefault("xp_granted", False)

    _recompute_pet(state)
    return state


def save(state: dict) -> None:
    _ensure_dir()
    DATA_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _add_daily_minutes(state: dict, minutes: int) -> None:
    today = date.today().isoformat()
    state.setdefault("daily", {})
    state["daily"][today] = state["daily"].get(today, 0) + int(minutes)


def add_xp_to_state(state: dict, amount: int, kind: str = "study") -> None:
    pet = state["pet"]
    if kind == "game":
        pet["game_xp"] = int(pet.get("game_xp", 0)) + int(amount)
    else:
        pet["study_xp"] = int(pet.get("study_xp", 0)) + int(amount)
    _recompute_pet(state)


def add_xp(amount: int, kind: str = "study") -> dict:
    state = load()
    add_xp_to_state(state, amount, kind)
    save(state)
    return state["pet"]


def complete_lesson(course_id: str, lesson_id: int, minutes: int) -> dict:
    state = load()
    key = f"{course_id}:{lesson_id}"
    if key not in state["completed_lessons"]:
        state["completed_lessons"].append(key)
        state["stats"]["lessons_done"] += 1
        state["stats"]["total_minutes"] += int(minutes)
        _add_daily_minutes(state, minutes)
        state["pet"]["happiness"] = min(100, state["pet"].get("happiness", 50) + 5)
        add_xp_to_state(state, 20, kind="study")
        save(state)
    return state


def complete_pomodoro(minutes: int = 25) -> dict:
    state = load()
    state["stats"]["pomodoros"] += 1
    state["stats"]["total_minutes"] += int(minutes)
    _add_daily_minutes(state, minutes)
    state["pet"]["hunger"] = max(0, state["pet"].get("hunger", 50) - 5)
    add_xp_to_state(state, 25, kind="study")
    save(state)
    return state


def feed_pet() -> dict:
    state = load()
    state["pet"]["hunger"] = min(100, state["pet"].get("hunger", 50) + 20)
    add_xp_to_state(state, 5, kind="game")
    save(state)
    return state["pet"]


def play_with_pet() -> dict:
    state = load()
    state["pet"]["happiness"] = min(100, state["pet"].get("happiness", 50) + 20)
    state["pet"]["hunger"] = max(0, state["pet"].get("hunger", 50) - 5)
    add_xp_to_state(state, 5, kind="game")
    save(state)
    return state["pet"]


def add_task(title: str, column: str = "todo") -> dict:
    state = load()
    if column not in state["kanban"]:
        column = "todo"
    task = {
        "id": _next_task_id(state),
        "title": title.strip(),
        "column": column,
        "xp_granted": False,
    }
    state["kanban"][column].append(task)
    save(state)
    return task


def move_task(task_id: int, to_column: str) -> dict | None:
    state = load()
    if to_column not in state["kanban"]:
        return None
    for col in ("todo", "doing", "done"):
        for task in state["kanban"][col]:
            if task["id"] != task_id:
                continue

            if col == to_column:
                return task

            state["kanban"][col].remove(task)
            task["column"] = to_column
            state["kanban"][to_column].append(task)

            if to_column == "done" and not task.get("xp_granted"):
                task["xp_granted"] = True
                state["stats"]["tasks_done"] = state["stats"].get("tasks_done", 0) + 1  # <-- УВЕЛИЧЕНИЕ СЧЁТЧИКА
                add_xp_to_state(state, 10, kind="study")

            save(state)
            return task
    return None


def delete_task(task_id: int) -> bool:
    state = load()
    removed = False
    for col in ("todo", "doing", "done"):
        before = len(state["kanban"][col])
        state["kanban"][col] = [
            t for t in state["kanban"][col] if t["id"] != task_id
        ]
        if len(state["kanban"][col]) < before:
            removed = True
    if removed:
        save(state)
    return removed


def _next_task_id(state: dict) -> int:
    ids = [t["id"] for col in state["kanban"].values() for t in col]
    return max(ids, default=0) + 1