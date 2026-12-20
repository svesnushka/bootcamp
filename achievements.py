import content
import storage


def check_and_award() -> list[dict]:
    """Проверяет все достижения, выдаёт новые, возвращает список новых."""
    state = storage.load()
    already = set(state.get("achievements", []))
    new_ones = []
    for ach in content.ACHIEVEMENTS:
        if ach["id"] in already:
            continue
        try:
            if ach["check"](state):
                state["achievements"].append(ach["id"])
                state["pet"]["xp"] += 15
                state["pet"]["level"] = state["pet"]["xp"] // 100 + 1
                new_ones.append({
                    "id": ach["id"],
                    "title": ach["title"],
                    "icon": ach["icon"],
                    "description": ach["description"],
                })
        except (KeyError, TypeError):
            continue
    if new_ones:
        storage.save(state)
    return new_ones


def list_all() -> list[dict]:
    state = storage.load()
    earned = set(state.get("achievements", []))
    result = []
    for ach in content.ACHIEVEMENTS:
        result.append({
            "id": ach["id"],
            "title": ach["title"],
            "description": ach["description"],
            "icon": ach["icon"],
            "earned": ach["id"] in earned,
        })
    return result