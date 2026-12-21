from django.test import SimpleTestCase

from catalog.tests.ids import problems


class ReservationsIds(SimpleTestCase):
    # 기능 · 테스트 ID가 매핑(notes/FEATURE_MAP.md)과 reservations 테스트 주석에서 서로 어긋나지 않는다
    def test_ids_match_feature_map(self):
        found = problems("reservations")
        self.assertEqual(found, [], "ID가 어긋난 곳 " + f"{len(found)}곳:\n- " + "\n- ".join(found))
