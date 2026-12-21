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
