"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-3.md RP1 · RP6)으로 계산한 값이다. 지금 화면 값(월요일 예약 완료 등)을 베끼지 않았다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다. 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴 하루 한도 12개.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
CLOSED_MSG = "선택한 날(월요일)은 본점 휴무일입니다."
LIMIT_MSG = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."
HOURS_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
LEAD_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
RANGE_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
QTY_MSG = "한 번에 1~10개까지 예약할 수 있습니다."
DONE = "예약 완료"


class PickupProblems(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # Given: 본점 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # 하루 한도 12개

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_is_refused_and_other_days_are_accepted(self):
        # 정답 데이터셋(규칙 RP1 · E2 · E3): 월요일 거절 · 일요일 받음, 그 밖의 요일도 받음
        rows = [
            ("2026-12-07", CLOSED_MSG),  # 월요일(휴무)
            ("2026-12-06", DONE),  # 일요일
            ("2026-12-05", DONE),  # 토요일
            ("2026-12-02", DONE),  # 수요일
        ]
        for date, want in rows:
            with self.subTest(date=date, want=want):
                before = saved_counts()  # Given: 본점은 월요일 휴무
                with frozen_now(NOW):  # When: 11:00에 2개 예약
                    result = reserve(self.client, self.store, SLUG, 2, date, "11:00")
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"{date} 11:00 2개 → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"{date} → 저장 {1 if want == DONE else 0}건")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 — 휴무는 수량 · 날짜 범위 다음, 영업시간 앞 순서다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_closed_weekday_priority_between_range_and_hours(self):
        # 정답 데이터셋(제약 1): (날짜, 시각, 수량, 정답)
        rows = [
            ("2026-12-14", "07:00", 2, RANGE_MSG),  # 월요일이지만 날짜 범위 밖 → 날짜 범위가 먼저
            ("2026-12-07", "11:00", 11, QTY_MSG),  # 월요일 + 수량 초과 → 수량이 먼저
            ("2026-12-07", "07:00", 2, CLOSED_MSG),  # 월요일 + 영업시간 밖 → 휴무가 먼저
            ("2026-12-07", "11:00", 2, CLOSED_MSG),  # 월요일만 어김 → 휴무
        ]
        for date, time, qty, want in rows:
            with self.subTest(date=date, time=time, qty=qty, want=want):
                before = saved_counts()  # Given
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, qty, date, time)
                self.assertEqual(result["message"], want, f"{date} {time} {qty}개 → {want}")  # Then
                self.assertEqual(saved_counts(), before, "거절하면 아무것도 저장하지 않는다")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        # 정답 데이터셋(규칙 RP6 · E8 · E9): 11:00에 10개가 이미 있을 때 12:00에 qty개 — 한도 12
        rows = [
            ("2026-12-02", 3, LIMIT_MSG.format(left=2)),  # 10 + 3 = 13, 1개 초과
            ("2026-12-03", 2, DONE),  # 10 + 2 = 12, 딱 채움
        ]
        for date, qty, want in rows:
            with self.subTest(date=date, qty=qty, want=want):
                with frozen_now(NOW):  # Given: 그날 11:00에 10개가 이미 있다
                    reserve(self.client, self.store, SLUG, 10, date, "11:00")
                before = saved_counts()
                with frozen_now(NOW):  # When: 12:00에 qty개를 예약한다
                    result = reserve(self.client, self.store, SLUG, qty, date, "12:00")
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"{date} 11:00에 10개, 12:00 {qty}개(한도 12) → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"저장 {1 if want == DONE else 0}건")
