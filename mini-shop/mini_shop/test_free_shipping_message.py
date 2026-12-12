"""LAB4 E4/E6: testy komunikatu o darmowej dostawie w wyrenderowanym HTML.

E6: próg 250 zł i informacja o progu („Darmowa dostawa od … zł.”) w komunikacie.

Pełne strony i odpowiedzi AJAX przechodzą przez rzeczywiste widoki Oscara
(BasketAddView, BasketView), middleware i silnik szablonów, na bazie testowej Django.
Kwoty w oczekiwanym tekście formatuje ten sam filtr floatformat co szablon,
w aktywnym języku projektu (LANGUAGE_CODE), bez zmiany globalnych ustawień.
Uruchomienie: python manage.py test mini_shop -v 2
"""
import re
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.template.defaultfilters import floatformat
from django.urls import reverse
from django.utils.html import strip_tags

from mini_shop.test_integration import ShopTestCase

MESSAGE_ID = 'id="free-shipping-progress"'
MESSAGE_RE = re.compile(r'<div id="free-shipping-progress"[^>]*>(.*?)</div>', re.S)
STRONG_RE = re.compile(r"<strong>(.*?)</strong>", re.S)
AJAX_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
THRESHOLD = "250.00"


def threshold_info(threshold=THRESHOLD):
    return f"Darmowa dostawa od {floatformat(Decimal(threshold), 2)} zł."


def achieved(threshold=THRESHOLD):
    return f"{threshold_info(threshold)} Gratulacje! Przysługuje Ci darmowa dostawa."


def missing(amount, threshold=THRESHOLD):
    return f"{threshold_info(threshold)} Dodaj jeszcze {floatformat(Decimal(amount), 2)} zł, aby otrzymać darmową dostawę."


class FreeShippingMessageTestCase(ShopTestCase):
    def message(self, html):
        """Widoczny tekst jedynego komunikatu w HTML (bez znaczników, białe znaki zwinięte do spacji)."""
        self.assertEqual(html.count(MESSAGE_ID), 1, "komunikat musi wystąpić dokładnie raz")
        return " ".join(strip_tags(MESSAGE_RE.search(html).group(1)).split())

    def threshold_text(self, html):
        """Tekst pogrubionej informacji o progu wewnątrz komunikatu."""
        inner = MESSAGE_RE.search(html).group(1)
        return " ".join(STRONG_RE.search(inner).group(1).split())

    def add_to_basket(self, price, quantity=1):
        product = self.create_product(f"Produkt {price}", price)
        response = self.client.post(reverse("basket:add", kwargs={"pk": product.pk}), {"quantity": quantity})
        self.assertEqual(response.status_code, 302)

    def basket_page(self):
        response = self.client.get(reverse("basket:summary"))
        self.assertEqual(response.status_code, 200)
        return response

    def ajax_update(self, quantity=None, delete=False, quantities=None):
        """Wysyła formset koszyka tak jak oscar.basket.submitBasketForm i zwraca content_html.

        quantity – nowa ilość dla wszystkich linii; quantities – {tytuł produktu: ilość} dla wybranych linii.
        """
        formset = self.basket_page().context["formset"]
        data = {f"{formset.prefix}-{key}": value for key, value in formset.management_form.initial.items()}
        for form in formset:
            data[form.add_prefix("id")] = form.instance.pk
            new = form.instance.quantity if quantity is None else quantity
            data[form.add_prefix("quantity")] = (quantities or {}).get(form.instance.product.title, new)
            if delete:
                data[form.add_prefix("DELETE")] = "on"
        response = self.client.post(reverse("basket:summary"), data, headers=AJAX_HEADERS)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        content_html = response.json()["content_html"]
        self.assertNotIn("<html", content_html)  # tylko partial, nie cała strona
        return content_html


class FullPageMessageTests(FreeShippingMessageTestCase):
    def assertPageMessage(self, expected):
        self.assertEqual(self.message(self.basket_page().content.decode()), expected)

    def test_total_0_00(self):
        self.assertPageMessage(missing("250.00"))

    def test_total_150_00(self):
        self.add_to_basket("150.00")
        self.assertPageMessage(missing("100.00"))

    def test_total_199_99(self):
        self.add_to_basket("199.99")
        self.assertPageMessage(missing("50.01"))

    def test_total_200_00(self):
        # przy progu 200 zł: darmowa dostawa; po E6 brakuje 50 zł
        self.add_to_basket("200.00")
        self.assertPageMessage(missing("50.00"))

    def test_total_249_99(self):
        self.add_to_basket("249.99")
        self.assertPageMessage(missing("0.01"))

    def test_total_250_00(self):
        self.add_to_basket("250.00")
        self.assertPageMessage(achieved())

    def test_total_250_01(self):
        self.add_to_basket("250.01")
        self.assertPageMessage(achieved())

    def test_total_300_00(self):
        self.add_to_basket("300.00")
        self.assertPageMessage(achieved())

    def test_threshold_visible_in_empty_basket(self):
        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")

    def test_threshold_visible_below_threshold(self):
        self.add_to_basket("150.00")
        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")

    def test_threshold_visible_after_reaching_threshold(self):
        self.add_to_basket("300.00")
        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")

    def test_threshold_value_comes_from_context_processor(self):
        # chwilowa zmiana stałej w context processorze zmienia próg widoczny w szablonie (brak 250 na sztywno)
        with mock.patch("mini_shop.context_processors.FREE_SHIPPING_THRESHOLD", Decimal("123.45")):
            html = self.basket_page().content.decode()
            self.assertEqual(self.message(html), missing("123.45", threshold="123.45"))
            self.add_to_basket("100.00")
            html = self.basket_page().content.decode()
            self.assertEqual(self.message(html), missing("23.45", threshold="123.45"))
            self.assertNotIn("250", self.message(html))
        # po wyjściu z patcha wraca rzeczywisty próg 250 zł
        self.assertEqual(self.message(self.basket_page().content.decode()), missing("150.00"))

    def test_expected_text_uses_project_number_format(self):
        # en-us: separator dziesiętny "."; wartość wynika z LANGUAGE_CODE, nie jest wpisana na sztywno w szablonie
        self.assertEqual(settings.LANGUAGE_CODE, "en-us")
        self.assertEqual(
            missing("50.00"),
            "Darmowa dostawa od 250.00 zł. Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.",
        )

    def test_message_rendered_by_basket_html_not_partial(self):
        response = self.basket_page()
        html = response.content.decode()
        self.message(html)
        # komunikat stoi bezpośrednio na początku #content_inner, przed treścią partiala
        self.assertRegex(html, r'<div id="content_inner">\s*<div id="free-shipping-progress"')

    def test_local_basket_content_partial_used(self):
        response = self.basket_page()
        partial = next(t for t in response.templates if t.name == "oscar/basket/partials/basket_content.html")
        self.assertEqual(
            Path(partial.origin.name),
            settings.BASE_DIR / "templates" / "oscar" / "basket" / "partials" / "basket_content.html",
        )
        self.assertTemplateUsed(response, "oscar/basket/partials/free_shipping_progress.html")

    def test_no_message_on_catalogue(self):
        response = self.client.get(reverse("catalogue:index"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "free-shipping-progress")
        self.assertNotContains(response, "darmow")


class AjaxMessageTests(FreeShippingMessageTestCase):
    def test_ajax_below_to_above_threshold(self):
        self.add_to_basket("150.00")
        self.assertEqual(self.message(self.basket_page().content.decode()), missing("100.00"))
        content_html = self.ajax_update(quantity=2)  # 300.00 zł
        self.assertEqual(self.message(content_html), achieved())

    def test_ajax_above_to_below_threshold(self):
        self.add_to_basket("150.00", quantity=2)
        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
        content_html = self.ajax_update(quantity=1)  # 150.00 zł
        self.assertEqual(self.message(content_html), missing("100.00"))

    def test_ajax_200_to_250_reaches_threshold(self):
        self.add_to_basket("150.00")
        self.add_to_basket("50.00")
        self.assertEqual(self.message(self.basket_page().content.decode()), missing("50.00"))
        content_html = self.ajax_update(quantities={"Produkt 50.00": 2})  # 150 + 2 × 50 = 250.00 zł
        self.assertEqual(self.message(content_html), achieved())
        self.assertEqual(self.threshold_text(content_html), "Darmowa dostawa od 250.00 zł.")

    def test_ajax_250_to_200_falls_below_threshold(self):
        self.add_to_basket("150.00")
        self.add_to_basket("50.00", quantity=2)
        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
        content_html = self.ajax_update(quantities={"Produkt 50.00": 1})  # 200.00 zł
        self.assertEqual(self.message(content_html), missing("50.00"))

    def test_ajax_remove_last_product(self):
        self.add_to_basket("250.00")
        content_html = self.ajax_update(delete=True)
        self.assertEqual(self.message(content_html), missing("250.00"))
        self.assertNotIn('id="basket_formset"', content_html)
        self.assertTrue(self.basket_page().wsgi_request.basket.is_empty)

    def test_full_page_after_ajax_shows_single_current_message(self):
        self.add_to_basket("150.00")
        self.ajax_update(quantity=2)
        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
