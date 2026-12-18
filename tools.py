from storage import load_data, save_data


def success(**data):
    return {"ok": True, "data": data}


def failure(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


def find(records, record_id):
    return next((record for record in records if record["id"] == record_id), None)


def valid_text(value):
    return isinstance(value, str) and bool(value.strip())


def get_character(character_id: str) -> dict:
    """캐릭터 레벨, HP, 포션 수량과 수락한 퀘스트를 조회한다."""
    if not valid_text(character_id):
        return failure("INVALID_INPUT", "캐릭터 ID를 입력해 주세요.")

    data = load_data()
    character = find(data["characters"], character_id)
    if character is None:
        return failure("NOT_FOUND", "캐릭터를 찾을 수 없습니다.")

    return success(character=character)


def accept_quest(character_id: str, quest_id: str) -> dict:
    """최소 레벨을 충족하는 캐릭터의 퀘스트를 수락한다."""
    if not valid_text(character_id) or not valid_text(quest_id):
        return failure("INVALID_INPUT", "캐릭터 ID와 퀘스트 ID를 입력해 주세요.")

    data = load_data()
    character = find(data["characters"], character_id)
    if character is None:
        return failure("NOT_FOUND", "캐릭터를 찾을 수 없습니다.")

    quest = find(data["quests"], quest_id)
    if quest is None:
        return failure("NOT_FOUND", "퀘스트를 찾을 수 없습니다.")

    if character["level"] < quest["min_level"]:
        return failure("NOT_ELIGIBLE", f"레벨 {quest['min_level']} 이상이어야 합니다.")

    if quest_id in character["accepted_quests"]:
        return failure("DUPLICATE", "이미 수락한 퀘스트입니다.")

    character["accepted_quests"].append(quest_id)
    save_data(data)
    return success(character_id=character_id, quest_id=quest_id, status="ACCEPTED")


def use_healing_potion(character_id: str) -> dict:
    """회복 포션 한 개를 사용해 캐릭터 HP를 회복한다."""
    if not valid_text(character_id):
        return failure("INVALID_INPUT", "캐릭터 ID를 입력해 주세요.")

    data = load_data()
    character = find(data["characters"], character_id)
    if character is None:
        return failure("NOT_FOUND", "캐릭터를 찾을 수 없습니다.")

    if character["potions"] <= 0:
        return failure("OUT_OF_STOCK", "회복 포션이 없습니다.")

    if character["hp"] >= character["max_hp"]:
        return failure("HP_FULL", "이미 HP가 최대입니다.")

    hp_before = character["hp"]
    potions_before = character["potions"]

    character["hp"] = min(hp_before + data["potion_heal"], character["max_hp"])
    character["potions"] = potions_before - 1
    save_data(data)
    return success(
        hp_before=hp_before,
        hp_after=character["hp"],
        potions_before=potions_before,
        potions_after=character["potions"],
    )


DOMAIN_TOOLS = (get_character, accept_quest, use_healing_potion)