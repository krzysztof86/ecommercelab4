"""LAB4 E1: testy jednostkowe context processora delivery_progress.

Koszyk zastępuje prosty obiekt testowy (SimpleNamespace), a SimpleTestCase blokuje
dostęp do bazy, więc testy nie tworzą ani nie zmieniają żadnych rekordów.
Uruchomienie: python manage.py test mini_shop -v 2
"""
from decimal import Decimal
from types import SimpleNamespace

from django.test import RequestFactory, SimpleTestCase

from mini_shop.context_processors import FREE_SHIPPING_THRESHOLD, delivery_progress


def request_with_basket(total):
    request = RequestFactory().get("/basket/")
    request.basket = SimpleNamespace(total_incl_tax=total)
    return request


class DeliveryProgressTests(SimpleTestCase):
    def assertProgress(self, context, remaining, achieved):
        self.assertEqual(context["free_shipping_remaining"], Decimal(remaining))
        self.assertIsInstance(context["free_shipping_remaining"], Decimal)
        self.assertIs(context["free_shipping_achieved"], achieved)
        self.assertEqual(context["free_shipping_threshold"], Decimal("200.00"))

    def test_threshold_is_200(self):
        self.assertEqual(FREE_SHIPPING_THRESHOLD, Decimal("200.00"))

    def test_returns_exactly_three_keys(self):
        context = delivery_progress(request_with_basket(Decimal("0.00")))
        self.assertEqual(
            set(context),
            {"free_shipping_remaining", "free_shipping_achieved", "free_shipping_threshold"},
        )

    def test_no_basket(self):
        request = RequestFactory().get("/basket/")
        self.assertFalse(hasattr(request, "basket"))
        self.assertProgress(delivery_progress(request), "200.00", False)

    def check_total(self, total, remaining, achieved):
        context = delivery_progress(request_with_basket(Decimal(total)))
        self.assertProgress(context, remaining, achieved)

    def test_total_0_00(self):
        self.check_total("0.00", "200.00", False)

    def test_total_150_00(self):
        self.check_total("150.00", "50.00", False)

    def test_total_199_99(self):
        self.check_total("199.99", "0.01", False)

    def test_total_200_00(self):
        self.check_total("200.00", "0.00", True)

    def test_total_250_00(self):
        self.check_total("250.00", "0.00", True)

    def test_total_2999_00(self):
        self.check_total("2999.00", "0.00", True)

    def test_total_incl_tax_none(self):
        self.assertProgress(delivery_progress(request_with_basket(None)), "200.00", False)
