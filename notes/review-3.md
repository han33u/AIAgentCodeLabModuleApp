# 문제 3 코드 리뷰 (review-diff · 비교 기준 fixed-2)

결론: 필수 수정 없음. 바뀐 줄은 원인 두 곳(휴무 요일 비교, 하루 한도 집계)뿐이고 테스트 값에 맞춘 분기나 상수는 없다.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 약속한 범위를 지켰나 | 지켰다 | `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. 앱 코드는 `reservations/views.py` 하나만 바뀌었고 CONTRACT-3 「수정 파일」과 같다. `docs/` · 테스트 · `harness/` · seed · `bakery/diagnostics.py`는 diff에 없다 |
| 기능이 그대로인가 | 그대로다 | `[회귀 테스트] 7개 중 7개 통과`(OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO). 제약 1~3 준수: 휴무 `elif`와 한도의 자리 · 안내 문구 · 숫자 · 저장 · 알림 코드는 diff에 없다 |
| 요청을 끝냈나 | 끝냈다 | `[재현 테스트] 2개 중 2개 통과`(C1 2건 중 2건, C2 3건 중 3건). 측정 `규칙과 같은 경우 5/5`(before 2/5). 월요일 거절 · 일요일 예약 완료 · 10+3은 「남은 수량 2개」 거절 |

- 휴무 비교 `reservations/views.py:51`: `pickup_date.weekday()`(0=월요일)와 저장값 `closed_weekday`(0=월요일)의 번호 기준이 같다.
- 한도 집계 `reservations/views.py:67`: `pickup_at__date=pickup_date`. `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`라 서울 날짜로 더한다. 예약 현황 표(`status.py:25`)와 같은 기준이다.

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | 작업 트리 | 고친 코드가 커밋 전이라 after 측정이 `fixed-2-dirty`다. 비교는 유효하다 | 커밋한 뒤 `check.py 3 --label after --base fixed-2`만 다시 돌리면 기록이 깔끔하다 |
| 참고 | 「영향 범위」 마지막 행 | 「예약 현황」 표의 한도 초과 표시를 읽는 테스트가 없다. 표는 `status.py`가 따로 계산하고 이번 수정이 바꾸지 않는다. 화면에서 직접 확인하지는 못했다(추측) | 표를 읽는 테스트를 더할지는 사람이 정한다 |
| 참고 | 줄 끝 | `LF will be replaced by CRLF` 경고. 기능과 무관 | 조치 불필요 |

---

# 두 번째 리뷰 (code-review 절차 · 범위 fixed-2 ... HEAD)

담당 서브에이전트의 보고를 옮겼다. 명세: `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 표준: `CLAUDE.md`(`CODING_STANDARDS.md` · `CONTRIBUTING.md` 없음). 두 축(Standards · Spec)은 섞거나 순위를 매기지 않았다. 담당은 읽기만 했고 `check.py`는 돌리지 않았다(코드와 설정을 읽고 따진 결론).

결론: 필수 수정 없음.

## Standards
- 문서 표준 위반: 없음. 앱 코드 변경은 `reservations/views.py` 한 파일 2곳(휴무 판단 51줄 · 하루 합계 67줄)이고 둘 다 원인 코드다. 테스트 값에 맞춘 분기나 상수는 없다.
- 냄새 후보(모두 판단 호출) — 필수 수정 없음, 참고 3건
  1. Primitive Obsession(경미): `WEEKDAYS = "월화수목금토일"` 문자열을 요일 번호로 색인한다(`views.py:15,52`). 번호 기준이 `weekday()` 하나로 맞춰져 지금은 일관되며, 이번 수정이 만든 냄새가 아니라 기존 구조다.
  2. Divergent Change(경미, 기존 구조): `reservation_new` 한 함수가 입력 해석 · 규칙 판단 · 저장을 모두 맡는다(`views.py:19`).
  3. Duplicated Code(경계): `status.py:25`는 `localtime(...).date()`로, views는 `pickup_at__date`로 날짜를 묶는다. 표현만 다르고 둘 다 서울 날짜라 값은 일치한다.

## Spec
- 빠지거나 부분인 요구: 없음. RP1: `pickup_date.weekday()`(0=월요일)와 `closed_weekday`(0=월요일)의 기준이 같고 안내 문구의 `WEEKDAYS` 색인도 맞다(E2 · E3). RP6: `pickup_at__date=pickup_date`로 그날 모든 시각을 더해 E8(10+3>12 거절, 남은 2개) · E9(10+2=12 통과)와 같다. 서울 날짜 집계는 `bakery/settings.py:59,61`(`Asia/Seoul` · `USE_TZ=True`)과 `make_aware`(`views.py:42`)로 기준이 같아 서울 08:00(UTC 전날)과 자정 경계도 서울 날짜로 센다.
  - 참고(추측): `__date`가 의도대로 동작하는 것은 SQLite 전제이고, 다른 DB는 시간대 지원 설정이 필요할 수 있다. 이 프로젝트 범위 밖이다.
- 요청하지 않은 동작: 없음. 제약 1(우선순위 RP5 → RP4 → RP1 → RP2 → RP3 → RP6) · 제약 2(저장과 알림) · 제약 3(문구와 숫자)이 그대로다.
- 구현됐지만 틀려 보이는 것 — 필수 수정 없음, 참고 1건: 한도 검사(`views.py:66-70`)는 확인과 저장 사이에 락이나 트랜잭션이 없어 동시 요청이 겹치면 한도를 넘을 수 있다. 명세가 다루지 않는 기존 구조로, 이번 수정의 범위 밖이다.

요약: Standards 필수 0 · 참고 3(가장 눈에 띄는 것은 `WEEKDAYS` 문자열 색인), Spec 필수 0 · 참고 2(가장 눈에 띄는 것은 한도 검사의 동시성 여지, 기존 구조 · 범위 밖).
