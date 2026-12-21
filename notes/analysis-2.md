# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

(담당 서브에이전트의 분석 메모. 코드는 고치지 않았고, 계산은 코드를 읽어서 한 것이며 테스트로 돌려 확인하지는 않았다.)

## 1. 읽은 곳
`docs/request-2.md` · `docs/rules-2.md`(P1~P4 · 제약 1~4) · `harness/CONTRACT-2.md` 「재현」(상세 3,910 / 장바구니 3,920 · 7,840 / 주문 7,820 / 배너 10%) · `notes/keep-2.md`. 코드: `catalog/shop_views.py` 전체 · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` · `cart.html` · `order_complete.html` · `product_detail.html` · `product_list.html` · `bakery/settings.py:69`.

## 2. 원인
골드 회원가 계산이 네 곳에 따로 있고, 장바구니만 끝자리를 「반올림」으로 처리한다.

정가 호두 깜빠뉴 4,350원(`catalog/seeding.py:35`), 설정 `MEMBER_DISCOUNT_RATES = {"basic": 0, "gold": 10}`(`bakery/settings.py:69`).

| 화면 | 코드 | 계산 | 결과 |
|---|---|---|---|
| 상세 | `shop_views.py:17-19` | 4,350 × (100−10) // 100 = 3,915 → 3,915 − 3,915 % 10 | 3,910원 |
| 목록 | `templatetags/member.py:16-18` | 상세와 같은 식 | 3,910원 |
| 장바구니 | `shop_views.py:68-70` | 설정을 읽지 않고 `0.9`를 적음. 4,350 × 0.9 = 3,915.0 → 10원 단위 `ROUND_HALF_UP` | 단가 3,920원, 2개 7,840원 |
| 주문 | `shop_views.py:91-92` | 설정을 읽지 않고 `0.9`를 적음. int(4,350 × 0.9) // 10 × 10 | 단가 3,910원, 2개 7,820원 |
| 배너 | `header_extra.html:11` | 「골드 회원 10% 할인」을 직접 적음 | 10% |

- 규칙 P2는 「10원 미만 버림」이라 장바구니의 3,915 → 3,920(반올림)이 어긋난 곳이다. 합계는 3,920 × 2 = 7,840으로 +20원.
- 주문 7,820은 규칙과 같지만 `0.9`를 직접 적어서 우연히 같을 뿐이다.
- 설정을 읽는 곳은 상세(`shop_views.py:17`)와 목록(`member.py:16`) 둘뿐이라, 15%로 바꾸면 장바구니 · 주문 · 배너가 따라가지 않는다(검증 기준의 설정 반영 2/5와 맞는다).
- 제약 1 · 2 위반: 할인 숫자가 `shop_views.py:70,92`, 문구 「10%」가 `header_extra.html:11`, 끝자리 처리 규칙이 4곳에 중복.
- 거른 후보: 상세 · 목록 계산 오류(3,910이 규칙값과 같다).

## 3. 할인율을 15%로 바꾸려면 몇 곳인가 → 4곳
| 구분 | 위치 | 15%로 바꾸면 |
|---|---|---|
| 설정(운영팀) | `bakery/settings.py:69` | 1곳 |
| 하드코딩 | `catalog/shop_views.py:70` (`0.9`) | 장바구니가 안 따라감 |
| 하드코딩 | `catalog/shop_views.py:92` (`0.9`) | 주문이 안 따라감 |
| 하드코딩 | `templates/partials/header_extra.html:11` (「10%」) | 배너가 안 따라감 |

같은 줄 주석의 「10%」(`shop_views.py:69,92`)까지 문구로 세면 5줄. 개발이 고치는 곳은 3곳이다. 15%일 때 기대값은 4,350 × 85 // 100 = 3,697 → 3,690원, 배너 「골드 회원 15% 할인」.

## 4. 두 방법 견줌
| 구분 | 방법 A: 새 `catalog/pricing.py`에 모은다 | 방법 B(추천): `catalog/templatetags/member.py`에 모은다 |
|---|---|---|
| 바꾸는 파일 | `pricing.py`(새) · `shop_views.py` · `member.py` · `context_processors.py` · `header_extra.html` (5개) | `member.py` · `shop_views.py` · `context_processors.py` · `header_extra.html` (4개) |
| 방법 | 새 파일에 `discount_rate` · `member_price`를 두고 다섯 곳이 부른다 | 있는 `member_price`는 두고 `discount_rate(tier)`만 더한다. 장바구니 · 주문 · 상세는 `member_price`를, 배너는 컨텍스트가 넘긴 할인율을 쓴다 |
| 장점 | 계산 자리가 분명하다 | 파일이 적고 설정 참조가 1곳(G2) |
| 위험 | 파일이 늘고 필터를 옮겨야 한다 | 계산 함수가 템플릿 태그 모듈에 있는 것이 어색하다. 장바구니 단가만 3,920 → 3,910원으로 바뀐다 |

둘 다 제약 1~4를 지킨다. 파일이 적은 B를 추천한다.

## 5. 범위 근거
- 목록 필터 `member_price`: `product_list.html:22`에서만 쓴다(정의 `member.py:14`).
- 상세 `shop_views.py:17-19` → `product_detail.html:9`. 장바구니 `shop_views.py:59-75` → `cart.html:13,15,20`. 주문 `shop_views.py:78-101` → `order_complete.html:12,14,19`(`order_complete` `:104-106`은 저장값을 읽는다).
- 배너 `header_extra.html:11`은 `base.html`이 모든 화면에 넣고, `context_processors.py:6-13`은 모든 화면에서 실행된다(둘 다 「공용」).
- 수정 파일: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`(할인율은 운영팀이 바꾼다) · `catalog/models.py` · `catalog/templatetags/bakery_format.py` · `templates/catalog/` 템플릿 4개 · `templates/base.html` · `catalog/urls.py` · `catalog/seeding.py` · `bakery/diagnostics.py` · `harness/` · `catalog/tests/`

## 6. keep-2 대조
keep-2에는 F-PRICING-001(일반 등급 정가)뿐이다. 체크리스트에 더할 기능: 골드 회원가(P2, 경계 정가 4,350 → 3,910 · 5,000 → 4,500 · 2,990 → 2,690), 줄 금액 · 합계(P3), 배너 할인율(P4), 할인율 설정 반영과 화면 코드의 숫자(G1 · G2는 재현 테스트).

## 7. 추측(직접 확인하지 못함)
- 4,350 × 0.9가 float로 정확히 3,915.0인지는 계산만 했다(잰 3,920과는 맞는다).
- 방법 B 뒤 설정 참조가 1곳이 되는지는 `harness/check.py 2`로 확인해야 한다.
- `base.html`이 `header_extra.html`을 포함한다는 것은 CLAUDE.md · FEATURE_MAP의 공용 표를 근거로 했고 base.html을 열어 보지 않았다.
