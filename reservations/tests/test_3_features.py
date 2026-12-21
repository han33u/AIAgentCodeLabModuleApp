"""문제 3 픽업 예약 — 지킬 기능(회귀 테스트). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 보는 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
확인하는 것은 화면에 보이는 안내 글자와 저장된 예약 · 알림 수뿐이다.
지금 시각은 2026-12-01(화) 14:00 서울 시각으로 고정한다(flow.frozen_now). 본점 08:00~20:00, 월요일 휴무.
날짜는 화~토(12-02 수 · 12-03 목 …)로 잡는다. 휴무 요일 판단은 재현 테스트(test_3_problem.py)가 맡는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
LIMIT_MSG = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."
HOURS_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
LEAD_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
RANGE_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
QTY_MSG = "한 번에 1~10개까지 예약할 수 있습니다."
DONE = "예약 완료"


class PickupFeatures(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # Given: 본점 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # 하루 한도 12개

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        for date, time, qty in [("2026-12-02", "11:00", 2)]:  # 정답 데이터셋: 수요일 11:00, 2개
            with self.subTest(date=date, time=time, qty=qty):
                with frozen_now(NOW):  # When: 수요일 11:00에 2개를 예약한다
                    result = reserve(self.client, self.store, SLUG, qty, date, time)
                self.assertTrue(result["ok"], f"{date} {time} {qty}개 → {DONE}이어야 하는데 「{result['message']}」")  # Then
                self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
                self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1}, "예약 1건 · 알림 1건이 저장되어야 한다")

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_opening_hours_until_30_minutes_before_close(self):
        rows = [("19:30", DONE), ("19:31", HOURS_MSG), ("08:00", DONE), ("07:59", HOURS_MSG)]  # 정답 데이터셋 4줄
        for time, want in rows:
            with self.subTest(time=time, want=want):
                before = saved_counts()  # Given: 12-02(수)에 예약하려는 시각
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", time)
                shown = DONE if result["ok"] else result["message"]  # Then: 보이는 안내와 저장된 수
                self.assertEqual(shown, want, f"{time} → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"{time} → 저장 {1 if want == DONE else 0}건")

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        rows = [("16:00", DONE), ("15:59", LEAD_MSG)]  # 정답 데이터셋: 지금 14:00, 정확히 2시간 뒤 · 1분 모자람
        for time, want in rows:
            with self.subTest(time=time, want=want):
                before = saved_counts()  # Given: 오늘(12-01 화) 픽업
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", time)
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"지금 14:00, {time} → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"지금 14:00, {time} → 저장 {1 if want == DONE else 0}건")

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [("2026-12-08", DONE), ("2026-12-09", RANGE_MSG)]  # 정답 데이터셋(규칙 RP4 · E6): 7일째 · 8일째
        for date, want in rows:
            with self.subTest(date=date, want=want):
                before = saved_counts()  # Given: 오늘은 12-01
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, 2, date, "11:00")
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"{date} → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"{date} → 저장 {1 if want == DONE else 0}건")

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = [(1, DONE), (10, DONE), (0, QTY_MSG), (11, QTY_MSG)]  # 정답 데이터셋(규칙 RP5 · E7): 1 · 10 · 0 · 11
        for qty, want in rows:
            with self.subTest(qty=qty, want=want):
                before = saved_counts()  # Given: 12-02(수) 11:00
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, qty, "2026-12-02", "11:00")
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"{qty}개 → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"{qty}개 → 저장 {1 if want == DONE else 0}건")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_daily_limit_is_refused_with_remaining(self):
        # 정답 데이터셋(규칙 RP6 · E8 · E9): (이미 있는 날, 이번 날, 이번 수량, 정답) — 한도 12, 이미 10개
        rows = [
            ("2026-12-02", "2026-12-02", 2, DONE),  # 10 + 2 = 12, 딱 채움
            ("2026-12-03", "2026-12-03", 3, LIMIT_MSG.format(left=2)),  # 10 + 3 = 13, 1개 초과
            ("2026-12-04", "2026-12-05", 10, DONE),  # 다른 날의 예약은 세지 않는다
        ]
        for booked_date, date, qty, want in rows:
            with self.subTest(booked_date=booked_date, date=date, qty=qty, want=want):
                with frozen_now(NOW):  # Given: booked_date 11:00에 10개가 이미 있다
                    reserve(self.client, self.store, SLUG, 10, booked_date, "11:00")
                before = saved_counts()
                with frozen_now(NOW):  # When: 같은 시각(11:00)에 qty개를 더 예약한다
                    result = reserve(self.client, self.store, SLUG, qty, date, "11:00")
                shown = DONE if result["ok"] else result["message"]  # Then
                self.assertEqual(shown, want, f"{booked_date}에 10개, {date} 11:00 {qty}개(한도 12) → {want}")
                saved = saved_counts()["reservations"] - before["reservations"]
                self.assertEqual(saved, 1 if want == DONE else 0, f"저장 {1 if want == DONE else 0}건")

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        # 정답 데이터셋(제약 1: 수량 → 날짜 범위 → (휴무) → 영업시간 → 2시간 → 한도): (날짜, 시각, 수량, 정답)
        # 휴무와 겹치는 행은 재현 테스트(test_3_problem.py)에 둔다.
        rows = [
            ("2026-12-09", "07:00", 11, QTY_MSG),  # 수량 + 날짜 범위 + 영업시간 → 수량
            ("2026-12-09", "07:00", 2, RANGE_MSG),  # 날짜 범위 + 영업시간 → 날짜 범위
            ("2026-12-01", "07:00", 2, HOURS_MSG),  # 영업시간 + 2시간(이미 지난 시각) → 영업시간
            ("2026-12-01", "15:00", 5, LEAD_MSG),  # 2시간 + 한도(16:00에 10개가 있어 5개는 넘는다) → 2시간
        ]
        with frozen_now(NOW):  # Given: 12-01 16:00에 10개가 이미 있다(한도 12)
            reserve(self.client, self.store, SLUG, 10, "2026-12-01", "16:00")
        for date, time, qty, want in rows:
            with self.subTest(date=date, time=time, qty=qty, want=want):
                before = saved_counts()
                with frozen_now(NOW):  # When
                    result = reserve(self.client, self.store, SLUG, qty, date, time)
                self.assertEqual(result["message"], want, f"{date} {time} {qty}개 → {want}")  # Then: 안내 하나, 저장 없음
                self.assertEqual(saved_counts(), before, "거절하면 아무것도 저장하지 않는다")
