
## 📄 `storage.py`

```python
import json
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "progress.json"

DEFAULT_STATE = {
    "pet": {"name": "Спарк", "xp": 0, "level": 1},
    "tasks": {"todo": [], "doing": [], "done": []},
    "focus": {"sessions": 0, "minutes": 0},
    "courses": {},
    "achievements": [],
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
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        state = json.loads(json.dumps(DEFAULT_STATE))
        save(state)
        return state


def save(state: dict) -> None:
    _ensure_dir()
    DATA_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def add_xp(amount: int) -> dict:
    state = load()
    pet = state["pet"]
    pet["xp"] = int(pet.get("xp", 0)) + int(amount)
    pet["level"] = pet["xp"] // 100 + 1
    save(state)
    return pet


def add_task(title: str, column: str = "todo") -> dict:
    state = load()
    if column not in state["tasks"]:
        column = "todo"
    task = {
        "id": _next_task_id(state),
        "title": title.strip(),
        "column": column,
    }
    state["tasks"][column].append(task)
    save(state)
    return task


def move_task(task_id: int, to_column: str) -> dict | None:
    state = load()
    if to_column not in state["tasks"]:
        return None
    for col in ("todo", "doing", "done"):
        for task in state["tasks"][col]:
            if task["id"] == task_id:
                state["tasks"][col].remove(task)
                task["column"] = to_column
                state["tasks"][to_column].append(task)
                save(state)
                return task
    return None


def _next_task_id(state: dict) -> int:
    ids = [
        t["id"]
        for col in state["tasks"].values()
        for t in col
    ]
    return max(ids, default=0) + 1