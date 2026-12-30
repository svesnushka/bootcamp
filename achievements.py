import content
import storage


def check_and_award() -> list[dict]:
    """Проверяет все достижения, выдаёт новые и начисляет XP из их описания."""
    state = storage.load()
    already = set(state.get("achievements", []))
    new_ones = []

    for ach in content.ACHIEVEMENTS:
        if ach["id"] in already:
            continue
        try:
            if ach["check"](state):
                state["achievements"].append(ach["id"])

                xp = int(ach.get("xp", 15))
                kind = ach.get("kind", "study")
                if kind not in ("study", "game"):
                    kind = "study"

                storage.add_xp_to_state(state, xp, kind=kind)

                new_ones.append({
                    "id": ach["id"],
                    "title": ach["title"],
                    "icon": ach.get("icon", "🏆"),
                    "description": ach.get("description", ""),
                    "xp": xp,
                    "kind": kind,
                })
        except (KeyError, TypeError):
            continue

    if new_ones:
        storage.save(state)
    return new_ones


def list_all() -> list[dict]:
    """Возвращает список всех достижений с отметкой получено/нет."""
    state = storage.load()
    earned = set(state.get("achievements", []))
    result = []
    for ach in content.ACHIEVEMENTS:
        result.append({
            "id": ach["id"],
            "title": ach["title"],
            "description": ach.get("description", ""),
            "icon": ach.get("icon", "🏆"),
            "xp": int(ach.get("xp", 15)),
            "kind": ach.get("kind", "study"),
            "earned": ach["id"] in earned,
        })
    return result