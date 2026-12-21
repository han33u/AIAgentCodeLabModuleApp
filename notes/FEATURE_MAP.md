# 기능 · 코드 · 테스트 매핑

기능 ID(F-…) · 그 기능을 실행하는 코드 · 그 기능을 지키는 테스트 ID(T-…)를 잇는 표다. 파일을 고칠 때 이 표에서 그 파일을 찾아, 영향을 받는 기능의 테스트만 먼저 돌린다(선별 규칙은 `CLAUDE.md` 「공통 규칙」의 「선별 실행」 · 「매핑 유지」).

- 읽는 법: 기능 한 줄 → 코드 칸에서 바꾼 파일을 찾는다 → 같은 줄의 테스트 라벨을 `manage.py test <라벨>`로 돌린다.
- 「공용」 = 모든 화면이 실행하는 파일이다. 공용 파일이 바뀌면 일부만 고르지 않고 테스트를 전부 돌린다.
- 셀 하나에 여럿을 적을 때는 ` · `로 구분한다. 공용 파일에는 「(공용)」을 붙인다.
- 이 표의 ID는 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 검사한다(형식 · 중복 · 기능 번호 일치 · 라벨이 가리키는 테스트 존재 · 테스트 주석의 ID).
- 문제 2 · 3의 기능은 테스트 스킬이 테스트를 만들 때 행을 더한다. 문제 2의 회원가 테스트는 F-PRICING-002의 T-PRICING-002-FUNC-002부터 이어 매긴다.

## 공용 코드 — 바뀌면 테스트 전부

| 파일 | 왜 공용인가 |
|---|---|
| `templates/base.html` | 모든 화면의 바탕 |
| `templates/partials/header_extra.html` | base.html이 모든 화면에 넣는다 |
| `templates/partials/nav_extra.html` | base.html이 모든 화면에 넣는다 |
| `catalog/context_processors.py:member` | settings의 context processor라서 모든 화면의 템플릿이 읽는다 |
| `bakery/settings.py` | 앱 전체 설정 |
| `bakery/urls.py` | 모든 주소의 시작 |
| `catalog/urls.py` | base.html이 `{% url 'catalog:…' %}`로 모든 화면에서 역참조한다 |

## 매핑 표

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r1_only_active_products_are_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-002-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r2_sorted_by_category_order_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/views.py:_ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r3_ingredients_sorted_and_limited_to_three | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/views.py:_stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r4_stock_counts_only_open_stores | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/views.py:_rating_summary` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-005-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r5_rating_average_excludes_hidden_and_rounds_half_up | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `catalog/views.py:_product_row` · `templates/catalog/product_list.html` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` | T-CATALOG-006-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r6_product_name_links_to_its_detail_page | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` · `catalog/views.py:_stock_total` · `catalog/views.py:_rating_summary` | T-CATALOG-007-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r7_changes_show_on_next_request | R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/views.py:_rating_summary` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_detail.html` · `catalog/models.py:Product.rating_summary` | T-CATALOG-008-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r8_detail_rating_matches_list | R8 |
| F-CATALOG-009 | 종류를 고르면 그 종류의 판매 중 상품만 보이고, 종류 칩에 판매 중 상품 수가 보인다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav` · `templates/catalog/product_list.html` | T-CATALOG-009-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r9_category_filter_and_chip_counts | R9 |
| F-CATALOG-010 | 「종류」 칸과 「정가」 칸이 그 상품의 값으로 보인다 | `catalog/views.py:_product_row` · `catalog/templatetags/bakery_format.py:won` · `templates/catalog/product_list.html` | T-CATALOG-010-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r10_category_and_price_columns | R10 |
| F-PRICING-002 | 골드 회원에게는 정가에서 계산한 회원가 칸이 보인다 (목록 · 상세 · 장바구니 · 주문 모두 정가에서 할인율만큼 깎고 10원 미만을 버린 값) | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/bakery_format.py:won` · `catalog/shop_views.py:set_tier` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/context_processors.py:member (공용)` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-002-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r11_gold_member_price_column · T-PRICING-002-FUNC-002 → catalog.tests.test_2_features.PricingFeatures.test_p2_gold_price_drops_under_ten_won | R11 · P2 |
| F-CATALOG-011 | 판매 중인 상품이 없으면 「판매 중인 상품이 없습니다.」가 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-011-FUNC-001 → catalog.tests.test_1_features.ProductListFeatures.test_r12_empty_list_message | R12 |
| F-CATALOG-012 | 목록을 여는 쿼리 수가 상품 수와 무관하다 (재현) | `catalog/views.py:product_list` · `templates/catalog/product_list.html` · `catalog/models.py:Product` | T-CATALOG-012-REG-001 → catalog.tests.test_1_problem.ProductListQueryCount.test_g1_query_count_does_not_grow_with_products | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` · `catalog/context_processors.py:member (공용)` | T-PRICING-001-FUNC-001 → catalog.tests.test_2_features.PricingFeatures.test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → catalog.tests.test_2_features.PricingFeatures.test_p3_line_amount_and_order_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html (공용)` · `catalog/context_processors.py:member (공용)` · `catalog/templatetags/member.py:discount_rate (새 함수)` | T-PRICING-004-FUNC-001 → catalog.tests.test_2_features.PricingFeatures.test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 (재현) | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `catalog/templatetags/member.py:member_price` · `templates/catalog/cart.html` | T-PRICING-005-REG-001 → catalog.tests.test_2_problem.PricingProblem.test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (재현) | `bakery/settings.py:MEMBER_DISCOUNT_RATES (공용)` · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py:member (공용)` · `templates/partials/header_extra.html (공용)` | T-PRICING-006-REG-001 → catalog.tests.test_2_problem.PricingProblem.test_g1_rate_setting_reaches_all_five_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (재현) | `catalog/templatetags/member.py:discount_rate (새 함수)` · `catalog/shop_views.py` · `templates/partials/header_extra.html (공용)` | T-PRICING-007-REG-001 → catalog.tests.test_2_problem.PricingProblem.test_g2_rate_read_from_one_setting_and_no_hardcode | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `reservations/models.py:Notification` · `templates/reservations/done.html` | T-PICKUP-001-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_ok_valid_reservation_saves_one_reservation_and_one_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-002-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_rp2_pickup_time_within_opening_hours_until_30_minutes_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py (공용)` | T-PICKUP-003-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_rp3_pickup_from_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py (공용)` | T-PICKUP-004-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py (공용)` | T-PICKUP-005-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` | T-PICKUP-006-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_rp6_same_time_over_daily_limit_is_refused_with_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → reservations.tests.test_3_features.PickupFeatures.test_prio_only_highest_priority_message_is_shown | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (재현) | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` | T-PICKUP-008-REG-001 → reservations.tests.test_3_problem.PickupProblems.test_c1_closed_weekday_is_refused_and_other_days_are_accepted · T-PICKUP-008-REG-002 → reservations.tests.test_3_problem.PickupProblems.test_c1_closed_weekday_priority_between_range_and_hours | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 (재현) | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `reservations/models.py:Reservation` | T-PICKUP-009-REG-001 → reservations.tests.test_3_problem.PickupProblems.test_c2_daily_limit_counts_all_times_of_the_day | C2 |
