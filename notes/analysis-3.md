# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약

(담당 서브에이전트의 분석 메모. 코드는 고치지 않았고, 계산은 코드와 seed 값을 읽어서 한 것이다.)

## 1. 읽은 것
`docs/request-3.md` · `docs/rules-3.md`(RP1~RP6 · 제약 1~3 · E1~E9) · `harness/CONTRACT-3.md` 「재현」(5경우 중 2개만 규칙과 같음, `harness/results/3/measure-repro.json`) · `notes/keep-3.md`(F-PICKUP-002 한 건).

## 2. 따라간 길
`reservations/urls.py:8` `new/` → `reservations/views.py:18 reservation_new` → 입력 해석 30-39 → 규칙 판단 47-70(elif 사슬, 순서 = 우선순위) → 저장 · 알림 78-84 → `templates/reservations/new.html` · `done.html`(표시만). 모델 `reservations/models.py`, 표시용 `reservations/status.py:daily_status`, seed `reservations/seeding.py`, 설정 `bakery/settings.py:59-76`(TIME_ZONE=Asia/Seoul, USE_TZ=True, 기본 한도 20).

## 3. 원인과 숫자 대조
**원인 A — 요일 번호 규칙 불일치 (`views.py:51`)**
`int(pickup_date.strftime("%w")) == setting.closed_weekday`. `%w`는 0=일요일 · 1=월요일, 저장값 `closed_weekday`는 0=월요일 … 6=일요일이다(`models.py:9,14,18`, seed `seeding.py:11-13` 본점=0).
- 월요일: %w=1, 본점 0 → 1==0 거짓 → 휴무 통과 → 「예약 완료」(측정과 일치).
- 일요일: %w=0 == 0 참 → `WEEKDAYS[0]`="월" → 「선택한 날(월요일)은 본점 휴무일입니다.」(측정과 일치. 문구를 저장값 인덱스로 만들어서 일요일에도 「월요일」이 나온다).
- 다른 매장도 어긋난다(seed 값으로 계산): 강남점 closed=6(일) → 토요일을 막고 일요일은 받음, 판교점 closed=1(화) → 월요일을 막음. 매장 하나가 아니라 비교식의 문제다.

**원인 B — 한도 집계 범위가 「같은 일시」 (`views.py:65-68`)**
`Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`. `pickup_at`은 날짜+시각이라 날짜가 같아도 시각이 다르면 합계에 들어오지 않는다. 한도 12(`seeding.py:23`, 조회 `views.py:63-64`).
- 11:00에 10개, 12:00에 3개 요청: already=0 → 3 ≤ 12 → 접수. 규칙은 10+3=13 > 12 → 「남은 수량 2개」(측정과 일치).
- 11:00에 10개 + 12:00에 10개: 12:00은 already=0 → 접수, 그날 합계 20(사용자가 본 「20개」와 일치). 같은 시각에 두 번 넣으면 거절되므로 「시각만 바꾸면」 통과한다는 관찰과도 맞다.
- 딱 채움(10+2=12)과 다른 날 예약은 규칙과 우연히 같다 → 측정 2/5와 정확히 맞는다.
- 주의: 저장은 UTC라 서울 08:00 예약은 UTC로 전날이다(`status.py:19-20`). 날짜 집계는 서울 기준이어야 한다.

**배제한 후보**: RP2~RP5 오류(측정 해당 없음, 코드 읽기에서도 이상 없음 `views.py:47-61`) · `status.py`(접수를 판단하지 않고 요일 `weekday()` · 서울 날짜 합계가 맞다) · seed/모델 값(모두 0=월로 일관, 틀린 것은 비교식).

## 4. 두 증상은 한 원인인가 → 아니다, 두 원인
| 구분 | 증상 | 코드 | 틀린 점 | 바꾸는 파일 |
|---|---|---|---|---|
| A | 월요일 접수 · 일요일 거절 | `views.py:51` | 요일 번호 체계(%w vs 0=월) | `reservations/views.py` |
| B | 한도 12개 상품이 20개까지 | `views.py:66` | 집계 범위(일시 vs 날짜) | `reservations/views.py` |

공통 변수가 없다(A는 `closed_weekday` · 요일 번호, B는 `pickup_at` · 합계 필터). 한쪽을 고쳐도 다른 쪽은 그대로다(재현 C1 · C2가 독립). 수정 파일은 같은 함수 · 같은 파일의 다른 줄(51 / 66)이다.

## 5. 두 방법 견줌
**원인 A**
| 구분 | 방법 1 (추천) | 방법 2 |
|---|---|---|
| 바꾸는 파일 | `reservations/views.py` | `views.py` + models · seed · 데이터 |
| 방법 | `pickup_date.weekday()`(0=월)로 비교 | 저장값을 0=일 체계로 바꾸고 모델 · label · seed · 문구를 맞춘다 |
| 위험 | 거의 없음. 모델 · seed · 규칙 RP1(0=월요일)과 일치 | seed(수정 금지) · migration · 기존 데이터 변경. 규칙 문서와 어긋나 탈락 |

**원인 B**
| 구분 | 방법 1 (추천) | 방법 2 |
|---|---|---|
| 바꾸는 파일 | `reservations/views.py` | `reservations/views.py` |
| 방법 | `filter(..., pickup_at__date=pickup_date)` (USE_TZ=True라 서울 날짜로 변환) | 서울 자정~다음 자정 `pickup_at__gte/lt` 범위 |
| 위험 | 08:00 서울 = UTC 전날 경계를 테스트로 확인 | 코드가 길고 시간대 실수 여지 |

둘 다 안내 문구 · 숫자 · 우선순위는 그대로(제약 1~3).

## 6. 범위 근거
- 수정 파일: `reservations/views.py`(51줄 · 66줄).
- 검색: `reservation_new`는 `reservations/urls.py:8`에서만 쓴다. `closed_weekday` 사용처: `models.py:14,18` · `seeding.py:34,43` · `views.py:51,52` · `tests/flow.py:5,42`(제공 도구) · 마이그레이션. `daily_status`는 `views.py:26,38,74,84`가 부르고 판단은 하지 않는다.
- 건드리지 않을 파일: `reservations/models.py` · `status.py` · `urls.py` · `seeding.py` · `bakery/settings.py` · `templates/reservations/*` · `catalog/` 전체 · `reservations/tests/` · `harness/` · `docs/`
- 함께 영향받는 화면: 없음(같은 주소의 접수 결과 외). 「예약 현황」 표는 코드 변경이 없고, 한도 초과 표시가 접수 규칙과 같은 기준이 된다.

## 7. keep-3 대조
keep-3에는 F-PICKUP-002(영업시간)뿐이다. 체크리스트에 더할 기능: 정상 예약 저장 + 알림(OK) · 2시간 뒤(RP3) · 7일 이내(RP4) · 1~10개(RP5) · 하루 한도(RP6) · 우선순위(PRIO) · 휴무 요일(C1) · 하루 합계(C2) · 예약 현황 표(새 기능 후보). 정답 데이터셋은 rules-3의 E1~E9를 쓰고, 규칙 계산과 다르면 고치지 말고 알린다(지금 대조한 바로는 모순 없음).

## 8. 추측 · 사람이 판단할 것
- `pickup_at__date`가 USE_TZ=True에서 서울 날짜로 변환된다는 것은 Django 동작 지식이며 실행으로 확인하지 않았다(수정 뒤 테스트가 확인).
- 예약 현황 표(`status.py:daily_status`)를 새 기능으로 지킬지(CONTRACT 「지킬 기능」 표에 없어 매핑에는 아직 넣지 않았다).
- 「RP6 같은 시각에 몰린 예약이 하루 한도를…」 문구의 「같은 시각」은 규칙 RP6(그날 하루 합계)과 어긋나 증상을 오해시킬 수 있다.
