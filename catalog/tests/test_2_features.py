"""문제 2 골드 회원가 — 지킬 기능(회귀 테스트). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
확인하는 것은 화면에 보이는 금액 글자뿐이다(함수 이름 · 계산 방식은 보지 않는다).
장바구니 단가는 지금 규칙과 다른 알려진 버그(C1)라서 여기서는 읽지 않는다 — 재현 테스트가 맡는다.
"""

from django.core.cache import cache
from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class PricingFeatures(TestCase):
    def setUp(self):
        cache.clear()  # 앞 테스트가 남긴 화면 저장이 섞이지 않게 한다

    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        # 정답 데이터셋: (정가, 등급, 수량, 기대 단가, 기대 줄 금액, 기대 배너)
        rows = [
            (4350, "basic", 2, "4,350원", "8,700원", ""),
            (4350, "gold", 2, "3,910원", "7,820원", "골드 회원 10% 할인"),
            (2995, "basic", 3, "2,995원", "8,985원", ""),
        ]
        for price, tier, quantity, unit, line, banner in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                product = make_product("호두 깜빠뉴", make_category(), price=price)  # Given: 정가가 있는 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 목록 → 주문까지
                want = f"{tier} {price:,}원 × {quantity}개 → 단가 {unit} · 줄 금액 {line} · 배너 「{banner}」"
                self.assertEqual(seen["list"], unit, want)  # Then: 목록 · 상세 · 주문 단가
                self.assertEqual(seen["detail"], unit, want)
                self.assertEqual(seen["order_unit"], unit, want)
                self.assertEqual(seen["order_total"], line, want)
                self.assertEqual(seen["banner"], banner, want)
                if tier == "basic":  # 일반 등급은 장바구니도 정가다(골드 장바구니 단가는 C1이 본다)
                    self.assertEqual(seen["cart_unit"], unit, want)
                    self.assertEqual(seen["cart_line"], line, want)
                    self.assertEqual(seen["cart_total"], line, want)

    # 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-002
    def test_p2_gold_price_drops_under_ten_won(self):
        # 정답 데이터셋: 4,350 × 90 ÷ 100 = 3,915 → 3,910 / 5,000 × 90 ÷ 100 = 4,500
        for price, want in [(4350, "3,910원"), (5000, "4,500원")]:
            with self.subTest(price=price):
                product = make_product("호두 깜빠뉴", make_category(), price=price)  # Given: 정가가 다른 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드 회원이 주문까지 간다
                msg = f"골드 {price:,}원 → {want}"
                self.assertEqual(seen["list"], want, msg)  # Then: 목록 · 상세 · 주문에 보이는 회원가
                self.assertEqual(seen["detail"], want, msg)
                self.assertEqual(seen["order_unit"], want, msg)

    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_order_total(self):
        # 정답 데이터셋: 3,910 × 2 = 7,820 / 3,910 × 2 + 4,500 × 1 = 12,320
        for lines, want_lines, want_total in [
            ([(4350, 2)], ["7,820원"], "7,820원"),
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),
        ]:
            with self.subTest(lines=lines):
                category = make_category()
                set_tier(self.client, "gold")  # Given: 골드 회원이 상품을 담는다
                self.client.post("/cart/clear/")
                for price, quantity in lines:
                    product = make_product("호두 깜빠뉴", category, price=price)
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                page = self.client.post("/order/", follow=True).content.decode("utf-8")  # When: 주문한다
                got = [row["line_total"] for row in _rows(page, "data-line")]  # Then: 주문 완료의 줄 금액 · 주문 금액
                msg = f"골드 주문 {lines} → 줄 금액 {want_lines} · 주문 금액 {want_total}"
                self.assertEqual(got, want_lines, msg)
                self.assertEqual(_text(page, "order-total"), want_total, msg)

    # 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # 정답 데이터셋: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」 (10%는 지금 설정값이다)
        for rate, want in [(10, "골드 회원 10% 할인")]:
            with self.subTest(rate=rate):
                product = make_product("호두 깜빠뉴", make_category(), price=4350)  # Given: 상품과 골드 등급
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 상세를 연다
                self.assertEqual(seen["banner"], want, f"할인율 {rate}% 골드 → 「{want}」")  # Then: 헤더 배너 문구
                self.assertEqual(seen["detail"], "3,910원", f"배너 {rate}%가 실제 회원가(3,910원)와 맞아야 한다")
