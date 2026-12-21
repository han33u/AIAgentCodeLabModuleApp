# 문제 2 코드 리뷰 (review-diff · 베이스라인 baseline-2)

결론: 필수 수정 없음. 범위 · 기능 유지 · 요청 완료 모두 확인됨.

## 확인한 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 약속한 범위를 지켰나 | 지켰다 | 바뀐 파일 4개(`catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`)가 CONTRACT-2 「수정 파일」과 같다. `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. `bakery/settings.py`의 할인율 값(제약 3)은 diff에 없다 |
| 기능이 그대로인가 | 그대로다 | `[회귀 테스트] 4개 중 4개 통과`(P1~P4 모두 ★). 영향 범위 7곳 중 테스트 없는 곳 0개. 템플릿 diff는 배너 문구 한 줄이라 금액 형식 · 화면 구성(제약 4)이 그대로다. `member.py`의 `if rate == 0: return price`는 P1(일반 정가)을 위한 일반 분기이고 테스트 값에 맞춘 분기가 아니다 |
| 요청을 끝냈나 | 끝냈다 | C1 통과(장바구니 단가 3,910원 = 상세 3,910원), G1 5/5(전 2/5), G2 설정 참조 1곳 · 하드코딩 0곳(전 2곳 · 3곳), 15%로 바꿀 곳 4곳 → 1곳. 제약 1 · 2 충족 |

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | 검사 출력 `[알림]` | before · after 측정이 모두 커밋하지 않은 상태(`-dirty`)에서 이뤄졌다. 비교는 유효하다고 출력됨 | 커밋한 뒤 `check.py 2 --label after`만 다시 돌리면 기록이 깔끔하다 |
| 참고 | `catalog/templatetags/member.py:15` | `discount_rate`가 `MEMBER_DISCOUNT_RATES[tier]`를 그대로 읽어, 설정에 없는 등급이 세션에 있으면 `KeyError`. 수정 전 상세 · 목록도 같은 동작이라 이번 수정이 만든 문제는 아니다. 이제 컨텍스트 프로세서를 거쳐 모든 화면이 영향을 받는지는 추측(세션 등급 검증은 열어 보지 않았다) | 필수 아님. 세션에 쓰는 `set_tier`가 `TIERS`로 이미 막고 있어 실제 발생 가능성은 낮다 |

---

# 두 번째 리뷰 (code-review 절차 · 범위 baseline-2 ... fixed-2)

담당 서브에이전트의 보고를 옮겼다. 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 표준: `CLAUDE.md`(`CODING_STANDARDS.md` · `CONTRIBUTING.md` 없음). 두 축(Standards · Spec)은 섞거나 순위를 매기지 않았다. 담당이 직접 확인한 것: `git diff`, `check.py 2`(회귀 4/4 · 재현 3/3 · `test_2_ids` 1/1).

결론: 필수 수정 없음.

## Standards
- 문서 표준 위반: 없음. 앱 코드 변경은 수정 파일 4개 안뿐이고, `bakery/settings.py` · `harness/` · `catalog/tests/` · seed · `bakery/diagnostics.py`는 diff에 없다.
- 냄새 후보(모두 판단 호출) — 필수 수정 없음, 참고 3건
  1. Divergent Change / Middle Man 성격의 배치: 가격 계산(`member_price` · `discount_rate`)이 템플릿 필터 모듈 `catalog/templatetags/member.py:13-24`에 있고 뷰와 컨텍스트 프로세서가 거기서 가져다 쓴다. 원인 분석 추천안(방법 B)이 정한 배치이고 수정 파일을 4개로 묶는 선택이라 문서 표준과 충돌하지 않는다.
  2. Primitive Obsession: 등급이 문자열이고 `member.py:20`의 `if rate == 0: return price`가 「할인율 0 = 정가」를 숫자 0에 얹는다. 이 분기가 없으면 정가 2,995원이 2,990원으로 깎여 P1이 깨진다. 이유 주석이 있어 허용 범위다.
  3. Speculative Generality: `discount_rate`는 설정을 감싸는 한 줄 함수지만 호출처가 둘(`member_price` · 컨텍스트 프로세서)이라 정당화된다.

## Spec
- 빠지거나 부분인 요구: 없음. 완료 조건 1 · 2 모두 구현됨(상세 · 장바구니 · 주문 · 목록이 `member_price` 하나를 지나고, 설정 참조는 `member.py:15` 한 곳, 배너는 `member_discount_rate`를 출력, G1 5/5).
- 요청하지 않은 동작: 없음. 제약 3(설정값 그대로) · 제약 4(배너 한 줄 외 화면 변경 없음) 지킴.
- 구현됐지만 틀려 보이는 것 — 필수 수정 없음, 참고 2건
  1. 설정에 없는 등급이 세션에 있으면 `KeyError`(`member.py:15`). `set_tier`가 `TIERS`로 검증해 저장하고 상세 화면은 수정 전에도 같았다. 세션 조작 외 재현 경로가 없다(추측).
  2. P2 「10원 미만 버림」은 `discounted - discounted % 10`으로 구현되어 4,350 → 3,910, 5,000 → 4,500, 2,990 → 2,690과 일치한다.

요약: Standards 필수 0 · 참고 3(가장 눈에 띄는 것은 가격 로직이 템플릿 필터 모듈에 있는 배치), Spec 필수 0 · 참고 2(가장 눈에 띄는 것은 알 수 없는 등급의 `KeyError`이나 도달 경로 없음).
