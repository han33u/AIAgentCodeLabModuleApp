"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다(골드 4,350원 → 3,910원, 15%면 3,690원).
"""

from django.core.cache import cache
from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class PricingProblem(TestCase):
    def setUp(self):
        cache.clear()
        # Given(공통): 호두 깜빠뉴 정가 4,350원
        self.product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="walnut-campagne")

    # 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")  # When: 골드, 2개를 담아 주문
        msg = f"상세 {seen['detail']} · 장바구니 단가 {seen['cart_unit']} · 장바구니 합계 {seen['cart_total']} · 주문 {seen['order_total']}"
        self.assertEqual(seen["cart_unit"], seen["detail"], "장바구니 단가가 상세 회원가와 다르다: " + msg)  # Then
        self.assertEqual(seen["cart_unit"], "3,910원", "규칙(4,350 × 90 ÷ 100 → 10원 미만 버림 3,910원)과 다르다: " + msg)
        self.assertEqual(seen["cart_total"], seen["order_total"], "장바구니 합계가 주문 금액과 다르다: " + msg)

    # 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_rate_setting_reaches_all_five_screens(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 테스트 안에서만 15%
            seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")  # When
        report = follow_report(seen)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))  # Then: 5/5 (3,690원 · 「골드 회원 15% 할인」)

    # 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_one_setting_and_no_hardcode(self):
        found = source_report()  # When: 앱 코드에서 설정 참조와 하드코딩을 찾는다
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조가 1곳이어야 한다: {found['setting_reads']}")  # Then
        self.assertEqual(found["literals"], [], f"화면 코드에 할인 숫자 · 문구가 없어야 한다: {found['literals']}")
