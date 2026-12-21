"""문제 1 상품 목록 — 문제를 재현하는 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다."""

from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


def queries_for_list(client):
    client.get("/products/")  # 첫 요청의 준비 비용은 빼고 센다
    with CaptureQueriesContext(connection) as captured:
        response = client.get("/products/")
    assert response.status_code == 200
    return len(captured.captured_queries), response.content.count(b"data-product=")


class ProductListQueryCount(TestCase):
    def setUp(self):
        cache.clear()

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        small, small_rows = queries_for_list(self.client)
        make_products(20, category, stores)
        large, large_rows = queries_for_list(self.client)
        self.assertEqual((small_rows, large_rows), (5, 25), f"화면의 상품 줄 수가 5개 · 25개가 아니다: {small_rows}개 · {large_rows}개")
        message = f"상품 {small_rows}개 → 쿼리 {small}개, 상품 {large_rows}개 → 쿼리 {large}개({large - small}개 증가)"
        self.assertEqual(large, small, message)
        self.assertLessEqual(large, 8, f"{message}: 쿼리가 8개를 넘는다")
