"""본사 화면: 홈과 상품 목록. 상품 상세·회원 등급·장바구니·주문 화면은 shop_views.py에 있다."""

from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

from django.db.models import Count, Prefetch, Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Ingredient, Product, Review, Stock, Store


def category_nav():
    """종류 필터에 보여 줄 종류와 판매 중인 상품 수(쿼리 1번)."""
    return Category.objects.annotate(active_count=Count("products", filter=Q(products__is_active=True))).order_by(
        "display_order"
    )


def home(request):
    context = {
        "product_count": Product.objects.filter(is_active=True).count(),
        "store_count": Store.objects.count(),
        "open_store_count": Store.objects.filter(is_open=True).count(),
        "review_count": Review.objects.count(),
        "categories": category_nav(),
    }
    return render(request, "catalog/home.html", context)


def _ingredient_names(ingredients):
    """재료 이름을 가나다순으로 최대 3개, 나머지는 '외 N개'로 줄인다. (R3 — 넘겨받는 재료는 이미 가나다순이다)"""
    names = [ingredient.name for ingredient in ingredients]
    if len(names) <= 3:
        return ", ".join(names)
    return f"{', '.join(names[:3])} 외 {len(names) - 3}개"


def _stock_total(open_stocks):
    """영업 중인 매장의 재고만 더한다. (R4 — 넘겨받는 재고는 이미 영업 매장 것만이다)"""
    return sum(stock.quantity for stock in open_stocks)


def _rating_summary(visible_reviews):
    """숨김 리뷰를 뺀 평균 별점을 소수 첫째 자리까지(둘째 자리에서 반올림) 보여 준다. (R5 — 넘겨받는 리뷰는 이미 숨김을 뺀 것이다)"""
    if not visible_reviews:
        return "리뷰 없음"
    average = (Decimal(sum(r.rating for r in visible_reviews)) / Decimal(len(visible_reviews))).quantize(
        Decimal("0.1"), rounding=ROUND_HALF_UP
    )
    return f"{average} ({len(visible_reviews)})"


def _product_row(product):
    """목록 한 줄에 보일 값. 템플릿이 읽는 이름(slug · name · price · category · 재료 · 재고 · 별점)을 그대로 가진다."""
    return SimpleNamespace(
        slug=product.slug,
        name=product.name,
        price=product.price,
        category=product.category,
        ingredient_names=_ingredient_names(product.sorted_ingredients),
        stock_total=_stock_total(product.open_stocks),
        rating_summary=_rating_summary(product.visible_reviews),
    )


def product_list(request):
    """본사 상품 목록. ?category=<slug>로 종류를 고른다. 판매 중지 상품은 보여 주지 않는다(R1)."""
    # 종류 · 재료 · 영업 매장 재고 · 보이는 리뷰를 상품마다 따로 읽지 않고 한꺼번에 읽는다(쿼리 수가 상품 수와 무관하다).
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related(
            Prefetch("ingredients", queryset=Ingredient.objects.order_by("name"), to_attr="sorted_ingredients"),
            Prefetch("stocks", queryset=Stock.objects.filter(store__is_open=True), to_attr="open_stocks"),
            Prefetch("reviews", queryset=Review.objects.filter(is_hidden=False), to_attr="visible_reviews"),
        )
        .order_by("category__display_order", "name")
    )
    selected = None
    slug = request.GET.get("category")
    if slug:
        selected = get_object_or_404(Category, slug=slug)
        products = products.filter(category=selected)
    context = {
        "products": [_product_row(product) for product in products],
        "categories": category_nav(),
        "selected": selected,
    }
    return render(request, "catalog/product_list.html", context)
