from datetime import date, time
from decimal import Decimal

from django.test import SimpleTestCase

from dashboard.templatetags.sls_format import (
    sls_date,
    sls_decimal,
    sls_money,
    sls_percent,
    sls_time,
)


class SLSFormattingTests(SimpleTestCase):
    def test_money_removes_decimal_tail(self):
        self.assertEqual(sls_money(Decimal("4632.4800000000")), "4\xa0632,48\xa0грн")

    def test_money_hides_zero_kopecks(self):
        self.assertEqual(sls_money(Decimal("12000.00")), "12\xa0000\xa0грн")
        self.assertEqual(sls_money(Decimal("0.00")), "0\xa0грн")

    def test_percent_is_compact(self):
        self.assertEqual(sls_percent(Decimal("89.0000")), "89\xa0%")
        self.assertEqual(sls_percent(Decimal("10.50")), "10,5\xa0%")

    def test_time_never_has_seconds(self):
        self.assertEqual(sls_time(time(11, 30, 47)), "11:30")
        self.assertEqual(sls_time("09:05:59"), "09:05")

    def test_date_is_ukrainian_numeric(self):
        self.assertEqual(sls_date(date(2026, 7, 12)), "12.07.2026")

    def test_general_decimal(self):
        self.assertEqual(sls_decimal("22.000000"), "22")
        self.assertEqual(sls_decimal("236.50"), "236,5")
