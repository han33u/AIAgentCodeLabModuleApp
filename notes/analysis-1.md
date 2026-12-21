# 문제 1 원인 분석 — 상품 목록이 상품 수에 비례해 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」과 직접 연 코드다.

## 1. 요청 경로 (주소 → 뷰 → 템플릿 → 모델)

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` |
| 뷰 | `catalog/views.py:27-40` | `Product.objects.filter(is_active=True).order_by("category__display_order", "name")`(R1·R2). `?category=`가 있으면 `get_object_or_404(Category)`로 종류를 찾아 거른다. `category_nav()`로 종류 칩 목록을 만든다. **`select_related` · `prefetch_related`가 없다** |
| 템플릿 | `templates/catalog/product_list.html:5` | `{{ products\|length }}` — 여기서 상품 쿼리가 한 번 나가고 결과가 캐시된다 |
| 템플릿 | 같은 파일 `:17-31` | 상품마다 `product.category.name`(:20), `product.ingredient_names`(:23), `product.stock_total`(:24), `product.rating_summary`(:27에서 두 번) 를 읽는다 |
| 모델 | `catalog/models.py:51-72` | `ingredient_names` · `stock_total` · `rating_summary`는 각각 `self.ingredients.order_by()` · `self.stocks.filter().aggregate()` · `self.reviews.filter().aggregate()`로 **호출할 때마다 DB에 새 쿼리**를 보낸다 |

## 2. 왜 느린가 — 쿼리 수 계산이 잰 숫자와 맞는다

상품마다 쿼리가 5번 나간다.

| 상품마다 나가는 쿼리 | 근거 |
|---|---|
| `product.category` 지연 로딩 1 | `product_list.html:20` (뷰에 `select_related("category")` 없음) |
| 재료 1 | `product_list.html:23` → `models.py:54` |
| 재고 합계 1 | `product_list.html:24` → `models.py:62` |
| 별점 2 | `product_list.html:27`이 `rating_summary`를 `{% if %}`와 본문에서 두 번 읽고, 매번 `models.py:68`이 새로 집계한다(프로퍼티라 캐시가 없다) |

고정 쿼리: 상품 목록 1(`|length`) + 종류 칩 `category_nav()` 1 = 2. `?category=`를 주면 종류 조회 1이 더해져 3이다.

| 화면 | 계산 | 계산값 | 잰 값 (`measure-repro.json`) |
|---|---|---|---|
| 케이크 | 5 × 20 + 3 | 103 | 103 |
| 식빵·하드빵 | 5 × 120 + 3 | 603 | 603 |
| 전체 | 5 × 600 + 2 | 3,002 | 3,002 |

세 화면 모두 계산값과 잰 값이 같다. 그래서 원인은 「상품마다 연결 데이터를 따로 조회하는 반복 쿼리(N+1)」다. 시간이 같은 비율로 늘어난 것(57ms → 325ms → 1,601ms)도 이와 맞는다. 로그인 세션을 DB에서 읽는 쿼리는 잰 숫자에 끼어 있지 않다(계산이 잰 값과 정확히 맞는다).

## 3. 어떻게 고칠까 — 두 방법

두 방법 모두 제약 1(한 화면에 모두 보인다) · 제약 2(화면 저장 없이 매 요청 계산)를 지킨다. 페이지 나누기 · 캐시는 쓰지 않는다.

| | 방법 A: 뷰에서 한 번에 모아 계산 | 방법 B: 모델 프로퍼티가 미리 불러온 데이터를 쓰게 |
|---|---|---|
| 바꾸는 파일 | `catalog/views.py` **1개** | `catalog/views.py` + `catalog/models.py` **2개** |
| 방법 | 뷰가 `select_related("category")`, 재료 `prefetch_related`, 재고 · 별점 `annotate`(조건부 `Sum`/`Count`)로 상품 + 연결 데이터를 몇 번에 읽고, 템플릿이 읽는 이름(`name` · `slug` · `price` · `category.name` · `ingredient_names` · `stock_total` · `rating_summary`)을 그대로 가진 행으로 넘긴다 | 뷰가 `select_related` · `prefetch_related`(재료, 재고+매장, 리뷰)를 하고, 모델 프로퍼티가 `.filter()` 대신 `.all()`을 파이썬에서 걸러 쓰게 바꾼다 |
| 템플릿 | 그대로 | 그대로 |
| 예상 쿼리 | 상품 목록 수와 무관하게 약 3~5개 | 약 5~6개 |
| 장점 | 파일 1개. 상품 상세 화면 · 홈은 코드가 그대로라 영향이 없다 | 규칙 R3·R4·R5 계산이 모델 한 곳에만 있다 |
| 위험 | R3·R4·R5(특히 R5의 「5 이상 올림」: `round()`는 4.25를 4.2로 만든다)의 계산을 뷰에 한 번 더 쓰게 된다. 모델과 뷰가 어긋날 수 있다 | `rating_summary`는 상품 상세(`product_detail.html:21`)도 읽는다 → 상세의 별점도 같이 영향권이다 |

**추천: 방법 A.** 화면에 보이는 값과 템플릿을 그대로 두고 바뀌는 파일이 1개로 가장 적다. 단 R5 반올림을 뷰에 다시 쓰므로, 「4.25 → 4.3」 경계를 테스트로 꼭 지켜야 한다. 이 경계를 모델과 뷰에 둘 다 두는 게 부담이면 방법 B가 대안이다(파일 2개, 상세 별점도 영향).

## 4. 영향 범위

바꿀 코드: `catalog/views.py`의 `product_list()` (방법 A 기준).

| 구분 | 내용 | 근거 |
|---|---|---|
| 수정 파일 | `catalog/views.py` | `views.py:27-40` |
| 건드리지 않을 파일 | `catalog/models.py` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/seeding.py` · `bakery/diagnostics.py` · 제공 테스트 도구 | 모델 프로퍼티는 상세 화면이 쓴다(`product_detail.html:21`). 회원가 필터는 `price`만 읽는다(`product_list.html:22`) |
| 함께 영향받는 화면 | 상품 목록 전체 `/products/`, 종류별 `/products/?category=<slug>`. 같은 함수가 그리는 화면이다 | `urls.py:9` |
| 영향 없음 확인 | 홈 `/`의 종류 칩(`category_nav()`는 안 바꾼다, `views.py:22`) · 상품 상세 `/products/<slug>/`(`shop_views.py:14-28`은 모델 프로퍼티와 별도 쿼리를 쓴다, `product_detail.html:21`의 `rating_summary`만 모델을 쓴다) | |

영향 요약: 파일 1개를 바꾸면 상품 목록(전체 · 종류별)의 재료 · 재고 · 별점 · 종류 칸과 정렬 · 판매 중지 걸러내기 · 회원가 칸이 영향을 받는다.

### 왜 이 파일인가 — 쓰는 곳 검색 결과

바꿀 후보 코드마다 그것을 쓰는 곳을 Grep으로 찾았다(앱 전체의 `.py` · `.html`).

| 검색어 | 쓰는 곳 | 뜻 |
|---|---|---|
| `product_list` (뷰 함수) | `catalog/urls.py:9`(주소 연결) 한 곳. `bakery/diagnostics.py:7`은 주석이다 | 목록 화면은 이 함수 하나가 그린다. 이 함수 안의 쿼리를 고치면 목록 화면만 바뀐다 |
| `catalog/product_list.html` | `catalog/views.py:40`의 `render` 한 곳 | 이 템플릿을 그리는 곳도 같은 함수뿐이다 |
| `url 'catalog:product_list'` | `base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5` · `product_list.html:7,9` | 모두 주소를 만드는 **링크**일 뿐, 함수 안을 읽지 않는다. 바꿔도 영향 없다 |
| `ingredient_names` · `stock_total` | `product_list.html:23,24`(읽음) · `models.py:52,60`(정의) | 목록만 읽는다 |
| `rating_summary` | `product_list.html:27` · **`product_detail.html:21`** · `models.py:66`(정의) | 모델 프로퍼티를 바꾸면 **상품 상세의 별점도 함께 바뀐다** |
| `category_nav` | `views.py:22`(홈) · `views.py:37`(목록) | 공용 함수라 바꾸면 홈의 종류 칩도 바뀐다 → 바꾸지 않는다 |
| `Product` 모델의 다른 사용 | `shop_views.py:15,42`, 주문 · 장바구니 | 모델 프로퍼티가 아니라 `product.stocks` · `product.reviews`를 직접 쿼리한다 |

이 결과로 정한 것:

- **`catalog/views.py`를 고친다.** 목록을 그리는 쿼리가 있는 곳이고, `product_list` 함수는 `urls.py:9` 한 곳에서만 불려 영향이 목록 화면에 머문다. 반복 쿼리의 원인(미리 읽기 없음)이 바로 이 함수의 쿼리(`views.py:29`)에 있다.
- **`catalog/models.py`는 건드리지 않는다.** 프로퍼티(`rating_summary`)를 `product_detail.html:21`이 함께 읽어서, 바꾸면 상세 화면의 별점까지 영향권이 넓어진다(방법 B가 파일 2개 · 영향 2개 화면인 까닭).
- **`product_list.html`은 건드리지 않는다.** 뷰가 템플릿이 읽는 이름을 그대로 넘기면 템플릿을 바꿀 까닭이 없다. 이 템플릿은 `views.py:40` 한 곳에서만 그려진다.
- 주의: 이 검색은 바꿀 코드의 「쓰는 곳」이다. 방법 A에서 뷰가 넘기는 행이 템플릿 이름(`name` · `slug` · `price` · `category.name` · `ingredient_names` · `stock_total` · `rating_summary`)을 모두 가져야 한다. 하나라도 빠지면 템플릿이 조용히 빈 칸을 그린다(Django 템플릿은 없는 이름을 오류 없이 빈 문자열로 본다).

### 지킬 기능 후보 (`notes/keep-1.md`와 견줌)

`notes/keep-1.md`에는 예시 한 줄(재고 「품절」)뿐이다. 아래 기능은 체크리스트에 **아직 없다**. 이 기능들도 테스트로 지켜야 하니 체크리스트에 더해야 한다.

- ★ 판매 중지 상품은 목록에 보이지 않는다 (R1)
- ★ 종류 표시 순서대로, 같은 종류 안에서는 상품명 가나다순이다 (R2)
- ★ 주요 재료는 가나다순 3개까지, 더 있으면 「외 N개」 (R3 — 3개와 4개의 경계)
- ★ 재고는 영업 중인 매장만 더하고 0이면 「품절」 (R4 — 휴업 매장 재고가 끼는 경우)
- ★ 별점은 숨김 리뷰를 뺀 평균(5 이상 올림)과 리뷰 수, 없으면 「리뷰 없음」 (R5 — 4.25 → 4.3, 숨김 리뷰만 있는 경우)
- 상품명을 누르면 상세 화면으로 간다 (R6)
- ★ 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7)
- 종류 필터: `?category=`로 그 종류만, 칩에 판매 중 상품 수 (새 기능 — 업무 규칙에 번호가 없다)
- 회원가 칸: 골드 회원일 때 정가에서 계산한 회원가가 보인다 (요청 2의 영역. 이번에 고치지 않지만 같은 템플릿 칸이라 뷰가 `price`를 그대로 넘겨야 한다)
- 상품이 없으면 「판매 중인 상품이 없습니다.」

## 5. 확인하지 못한 것 (추측)

- 쿼리 5개의 세부(별점 2번 읽기)는 템플릿 읽기와 계산이 잰 값과 맞아서 내린 결론이다. 서버 로그의 쿼리 원문은 열어 보지 않았다.
- 방법 A의 예상 쿼리 수는 계획일 뿐, 구현 전이라 재 보지 않았다.
