"""문제 1 상품 목록 — 지킬 기능(회귀 테스트). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-1.md · docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
확인하는 것은 화면에 보이는 글자와 주소뿐이다(쿼리 모양 · 함수 이름은 보지 않는다).
"""

import re

from django.core.cache import cache
from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count">\s*(.*?)\s*<', re.S)
CHIP = re.compile(r'<a href="/products/\?category=([^"]+)"[^>]*>\s*(.*?)\s*</a>', re.S)


def list_page(client, url="/products/"):
    response = client.get(url)
    assert response.status_code == 200, f"{url} → 응답 코드 {response.status_code}"
    return response.content.decode("utf-8")


def detail_rating(client, product):
    """상품 상세 화면의 리뷰 머리에 보이는 별점 글자."""
    html = client.get(f"/products/{product.slug}/").content.decode("utf-8")
    found = RATING_HEAD.search(html)
    return " ".join(found.group(1).split()) if found else None


class ProductListFeatures(TestCase):
    def setUp(self):
        cache.clear()  # 앞 테스트가 남긴 화면 저장이 섞이지 않게 한다
        self.cake = make_category("케이크", "cake", display_order=1)

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        for i in range(5):
            make_product(f"판매 상품 {i}", self.cake)
        make_product("판매 중지 상품", self.cake, is_active=False)
        html = list_page(self.client)
        rows = read_rows(html)
        self.assertEqual(len(rows), 5, f"판매 중 5개 + 판매 중지 1개 → 목록 {len(rows)}줄(5줄이어야 한다)")
        self.assertNotIn("판매 중지 상품", names(rows), "판매 중지 상품이 목록에 보인다")
        self.assertEqual(ROW_COUNT.search(html).group(1), "5개", "목록 머리의 상품 수가 판매 중인 5개가 아니다")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_sorted_by_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)  # 이름순으로는 케이크보다 앞이다
        make_product("호두 롤", self.cake)  # 등록 순서도, 이름순도 정답과 다르게 넣는다
        make_product("우유 식빵", bread)
        make_product("녹차 롤", self.cake)
        rows = read_rows(list_page(self.client))
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤", "우유 식빵"], f"나열 순서가 규칙과 다르다: {names(rows)}")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_and_limited_to_three(self):
        make_product("재료 3개", self.cake, ingredients=["호두", "밀가루", "버터"])  # 넣은 순서가 가나다순이 아니다
        make_product("재료 4개", self.cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 5개", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual(rows["재료 3개"]["ingredients"], "밀가루, 버터, 호두", "재료 3개 → 3개 모두 가나다순이어야 한다(「외 0개」도 안 붙는다)")
        self.assertEqual(rows["재료 4개"]["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 가나다순 3개 + 「외 1개」")
        self.assertEqual(rows["재료 5개"]["ingredients"], "달걀, 밀가루, 버터 외 2개", "재료 5개 → 가나다순 3개 + 「외 2개」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_counts_only_open_stores(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        make_product("재고 합산", self.cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[5, 4, (1, True)])
        make_product("휴업만", self.cake, stocks=[(suwon, 5)])
        make_product("딱 1개", self.cake, stocks=[(main, 1)])
        make_product("재고 0개", self.cake, stocks=[(main, 0)])
        make_product("재고 행 없음", self.cake)
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual(rows["재고 합산"]["stock"], "7개", "영업 3 + 4, 휴업 10 → 「7개」(휴업 매장은 빼야 한다)")
        self.assertEqual(rows["휴업만"]["stock"], "품절", "휴업 매장에만 5개 → 「품절」")
        self.assertEqual(rows["딱 1개"]["stock"], "1개", "영업 매장 1개 → 「1개」")
        self.assertEqual(rows["재고 0개"]["stock"], "품절", "영업 매장 0개 → 「품절」")
        self.assertEqual(rows["재고 행 없음"]["stock"], "품절", "재고 기록이 없으면 「품절」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_average_excludes_hidden_and_rounds_half_up(self):
        make_product("평균 4.25", self.cake, reviews=[4, 4, 5, 4, (1, True)])  # 17 ÷ 4 = 4.25 → 4.3
        make_product("평균 4.2", self.cake, reviews=[4, 4, 4, 4, 5])  # 21 ÷ 5 = 4.2
        make_product("리뷰 1개", self.cake, reviews=[5])
        make_product("리뷰 0개", self.cake)
        make_product("숨김만", self.cake, reviews=[(1, True)])
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual(rows["평균 4.25"]["rating"], "4.3 (4)", "보이는 리뷰 4 · 4 · 5 · 4 + 숨김 1 → 평균 4.25 → 「4.3 (4)」")
        self.assertEqual(rows["평균 4.2"]["rating"], "4.2 (5)", "리뷰 4 · 4 · 4 · 4 · 5 → 평균 4.2 → 「4.2 (5)」")
        self.assertEqual(rows["리뷰 1개"]["rating"], "5.0 (1)", "리뷰 1개(5점) → 「5.0 (1)」")
        self.assertEqual(rows["리뷰 0개"]["rating"], "리뷰 없음", "리뷰 0개 → 「리뷰 없음」")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음", "숨김 리뷰만 있으면 보이는 리뷰가 없다 → 「리뷰 없음」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_product_name_links_to_its_detail_page(self):
        first = make_product("호두 롤", self.cake, slug="cake-001")
        second = make_product("녹차 롤", self.cake, slug="cake-002")
        rows = by_name(read_rows(list_page(self.client)))
        for product in (first, second):
            href = rows[product.name]["href"]
            self.assertEqual(href, f"/products/{product.slug}/", f"「{product.name}」 링크가 {href}")
            page = self.client.get(href)
            self.assertEqual(page.status_code, 200)
            self.assertContains(page, f'<h1 id="product-name">{product.name}</h1>', html=False)

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("바뀌는 상품", self.cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        before = by_name(read_rows(list_page(self.client)))["바뀌는 상품"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "4.0 (1)"), "바꾸기 전 화면이 규칙과 다르다")
        Stock.objects.filter(product=product, store=main).update(quantity=8)  # 본점 3 → 8
        Review.objects.create(product=product, rating=5)  # 4, 5 → 평균 4.5
        after = by_name(read_rows(list_page(self.client)))["바뀌는 상품"]
        self.assertEqual(after["stock"], "12개", f"본점 3 → 8로 바꾼 뒤 새로 고침 → 「12개」(8 + 4)인데 「{after['stock']}」")
        self.assertEqual(after["rating"], "4.5 (2)", f"리뷰를 더한 뒤 새로 고침 → 「4.5 (2)」인데 「{after['rating']}」")

    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_list(self):
        with_reviews = make_product("리뷰 있는 상품", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        without = make_product("리뷰 없는 상품", self.cake)
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual(detail_rating(self.client, with_reviews), "4.3 (4)", "상세의 별점이 규칙값(4.3 (4))과 다르다")
        self.assertEqual(rows["리뷰 있는 상품"]["rating"], "4.3 (4)")
        self.assertEqual(detail_rating(self.client, without), "리뷰 없음", "상세의 별점이 「리뷰 없음」이 아니다")
        self.assertEqual(rows["리뷰 없는 상품"]["rating"], "리뷰 없음")

    # 종류를 고르면 그 종류의 판매 중 상품만 보이고, 종류 칩에 판매 중 상품 수가 보인다
    def test_r9_category_filter_and_chip_counts(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("단종 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)
        cake_html = list_page(self.client, "/products/?category=cake")
        self.assertEqual(names(read_rows(cake_html)), ["녹차 롤", "호두 롤"], "케이크만 보여야 한다(판매 중지 제외)")
        self.assertEqual(ROW_COUNT.search(cake_html).group(1), "2개")
        self.assertEqual(dict(CHIP.findall(cake_html)), {"cake": "케이크 (2)", "bread": "식빵 (1)"}, "종류 칩의 판매 중 상품 수가 다르다")
        self.assertEqual(names(read_rows(list_page(self.client, "/products/?category=bread"))), ["우유 식빵"])
        self.assertEqual(self.client.get("/products/?category=nothing").status_code, 404, "없는 종류는 404여야 한다")

    # 「종류」 칸과 「정가」 칸이 그 상품의 값으로 보인다
    def test_r10_category_and_price_columns(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("호두 롤", self.cake, price=4350)
        make_product("우유 식빵", bread, price=5000)
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual((rows["호두 롤"]["category"], rows["호두 롤"]["price"]), ("케이크", "4,350원"))
        self.assertEqual((rows["우유 식빵"]["category"], rows["우유 식빵"]["price"]), ("식빵", "5,000원"))

    # 골드 회원에게는 정가에서 계산한 회원가 칸이 보인다
    def test_r11_gold_member_price_column(self):
        make_product("호두 깜빠뉴", self.cake, price=4350)  # 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910
        make_product("우유 식빵", self.cake, price=5000)  # 4,500
        make_product("단팥빵", self.cake, price=2990)  # 2,691 → 2,690
        basic = by_name(read_rows(list_page(self.client)))
        self.assertNotIn("member_price", basic["호두 깜빠뉴"], "일반 등급 목록에는 회원가 칸이 없다")
        self.client.post("/member/tier/", {"tier": "gold"})
        rows = by_name(read_rows(list_page(self.client)))
        self.assertEqual(rows["호두 깜빠뉴"]["member_price"], "3,910원", "골드 4,350원 → 3,910원")
        self.assertEqual(rows["우유 식빵"]["member_price"], "4,500원", "골드 5,000원 → 4,500원")
        self.assertEqual(rows["단팥빵"]["member_price"], "2,690원", "골드 2,990원 → 2,690원")
        self.assertEqual(rows["호두 깜빠뉴"]["price"], "4,350원", "정가 칸은 그대로여야 한다")

    # 판매 중인 상품이 없으면 「판매 중인 상품이 없습니다.」가 보인다
    def test_r12_empty_list_message(self):
        make_product("단종 롤", self.cake, is_active=False)
        html = list_page(self.client)
        self.assertEqual(read_rows(html), [], "판매 중인 상품이 없는데 줄이 보인다")
        self.assertIn("판매 중인 상품이 없습니다.", html)
        self.assertEqual(ROW_COUNT.search(html).group(1), "0개")
