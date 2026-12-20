import json
from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "progress.json"

DEFAULT_STATE = {
    "pet": {
        "name": "Кодик",
        "xp": 0,
        "level": 1,
        "hunger": 50,
        "happiness": 50,
    },
    "kanban": {"todo": [], "doing": [], "done": []},
    "stats": {
        "lessons_done": 0,
        "pomodoros": 0,
        "total_minutes": 0,
    },
    "completed_lessons": [],
    "achievements": [],
    "daily_goal": 30,
    "daily": {},
}


def _ensure_dir() -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)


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
    # мягкая миграция: добавляем недостающие ключи
    for key, value in DEFAULT_STATE.items():
        if key not in state:
            state[key] = json.loads(json.dumps(value))
    for key, value in DEFAULT_STATE["pet"].items():
        state["pet"].setdefault(key, value)
    for key, value in DEFAULT_STATE["stats"].items():
        state["stats"].setdefault(key, value)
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


def add_xp(amount: int) -> dict:
    state = load()
    pet = state["pet"]
    pet["xp"] = int(pet.get("xp", 0)) + int(amount)
    pet["level"] = pet["xp"] // 100 + 1
    save(state)
    return pet


def complete_lesson(course_id: str, lesson_id: int, minutes: int) -> dict:
    state = load()
    key = f"{course_id}:{lesson_id}"
    if key not in state["completed_lessons"]:
        state["completed_lessons"].append(key)
        state["stats"]["lessons_done"] += 1
        state["stats"]["total_minutes"] += int(minutes)
        _add_daily_minutes(state, minutes)
        pet = state["pet"]
        pet["xp"] += 20
        pet["level"] = pet["xp"] // 100 + 1
        pet["happiness"] = min(100, pet["happiness"] + 5)
        save(state)
    return state


def complete_pomodoro(minutes: int = 25) -> dict:
    state = load()
    state["stats"]["pomodoros"] += 1
    state["stats"]["total_minutes"] += int(minutes)
    _add_daily_minutes(state, minutes)
    pet = state["pet"]
    pet["xp"] += 25
    pet["level"] = pet["xp"] // 100 + 1
    pet["hunger"] = max(0, pet["hunger"] - 5)
    save(state)
    return state


def feed_pet() -> dict:
    state = load()
    state["pet"]["hunger"] = min(100, state["pet"]["hunger"] + 20)
    save(state)
    return state["pet"]


def play_with_pet() -> dict:
    state = load()
    state["pet"]["happiness"] = min(100, state["pet"]["happiness"] + 20)
    state["pet"]["hunger"] = max(0, state["pet"]["hunger"] - 5)
    save(state)
    return state["pet"]


def add_task(title: str, column: str = "todo") -> dict:
    state = load()
    if column not in state["kanban"]:
        column = "todo"
    task = {"id": _next_task_id(state), "title": title.strip(), "column": column}
    state["kanban"][column].append(task)
    save(state)
    return task


def move_task(task_id: int, to_column: str) -> dict | None:
    state = load()
    if to_column not in state["kanban"]:
        return None
    for col in ("todo", "doing", "done"):
        for task in state["kanban"][col]:
            if task["id"] == task_id:
                state["kanban"][col].remove(task)
                task["column"] = to_column
                state["kanban"][to_column].append(task)
                if to_column == "done":
                    state["pet"]["xp"] += 10
                    state["pet"]["level"] = state["pet"]["xp"] // 100 + 1
                save(state)
                return task
    return None


def _next_task_id(state: dict) -> int:
    ids = [t["id"] for col in state["kanban"].values() for t in col]
    return max(ids, default=0) + 1