# QUEST MASTER 평가

| 초기 레코드 | 값 |
|---|---|
| CHAR-001 루나 | 레벨 5, HP 90/100, 포션 2개, QUEST-002 수락 |
| CHAR-002 도윤 | 레벨 2, HP 40/100, 포션 0개, 수락 목록 비어 있음 |
| CHAR-003 세라 | 레벨 5, HP 100/100, 포션 1개, 수락 목록 비어 있음 |
| QUEST-001 초급 던전 | 최소 레벨 4 |
| QUEST-002 마을 탐색 | 최소 레벨 1 |
| 회복 포션 | 회복량 30. 한 번에 한 개, 최대 HP에서 사용 거절 |

| 사례 | 퀘스트 | 도구와 입력 | 기대 결과 |
|---|---|---|---|
| Q-N1 | Q1 | get_character(CHAR-001) | 레벨 5, HP 90/100, 포션 2개, QUEST-002 수락 |
| Q-N2 | Q1 | get_character(CHAR-002) | 레벨 2, HP 40/100, 포션 0개, 수락 목록 비어 있음 |
| Q-N3 | Q2 | accept_quest(CHAR-001, QUEST-001) | QUEST-001 추가, 기존 QUEST-002 유지 |
| Q-N4 | Q2 | accept_quest(CHAR-002, QUEST-002) | CHAR-002에만 QUEST-002 추가 |
| Q-N5 | Q3 | use_healing_potion(CHAR-001) | HP 90 → 100, 포션 2 → 1 |
| Q-E1 | Q2 | accept_quest(CHAR-002, QUEST-001) | NOT_ELIGIBLE, 수락 목록 비어 있음 |
| Q-E2 | Q3 | use_healing_potion(CHAR-002) | OUT_OF_STOCK, HP 40과 재고 0 유지 |
| Q-E3 | Q3 | use_healing_potion(CHAR-003) | HP_FULL, HP 100과 재고 1 유지 |

## 도구 동작 명세

| 도구와 입력 | 성공 출력 | 실패 조건과 상태 변경 |
|---|---|---|
| `get_character(character_id)` | 캐릭터 ID·이름·레벨·현재/최대 HP·보유 포션 수량·수락한 퀘스트 ID 목록 | 없는 캐릭터는 `NOT_FOUND`. 읽기 전용 |
| `accept_quest(character_id, quest_id)` | 캐릭터 ID·퀘스트 ID·수락 상태 | 없는 캐릭터나 퀘스트는 `NOT_FOUND`, 최소 레벨 미달은 `NOT_ELIGIBLE`, 이미 수락한 퀘스트는 `DUPLICATE`. 성공 시 해당 캐릭터의 수락 목록에 한 건 추가 |
| `use_healing_potion(character_id)` | 사용 전후 HP 및 포션 수량 | 없는 캐릭터는 `NOT_FOUND`, 포션 0개는 `OUT_OF_STOCK`, HP가 가득 찬 경우 `HP_FULL`로 처리하는 안. 성공 시 HP를 최대 HP까지만 회복하고 보유 수량 1개 차감. 두 변경을 함께 저장 |

예시. HP 90/100, 포션 2개, 회복량 30이면 결과는 HP 100/100, 포션 1개다. 회복량은 초기 데이터에서 제공한다.

## Q4 통합 확인

위 사례를 자연어 요청으로 다시 실행해 모델의 도구 선택, 도구 실행 후 모델 재호출, 최종 응답과 종료를 확인한다. 변경 사례는 초기 상태로 복원한 뒤 실행한다.
