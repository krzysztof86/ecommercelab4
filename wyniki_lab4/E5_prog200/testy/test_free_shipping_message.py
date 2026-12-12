"""LAB4 E4: testy komunikatu o darmowej dostawie w wyrenderowanym HTML.

Pełne strony i odpowiedzi AJAX przechodzą przez rzeczywiste widoki Oscara
(BasketAddView, BasketView), middleware i silnik szablonów, na bazie testowej Django.
Kwoty w oczekiwanym tekście formatuje ten sam filtr floatformat co szablon,
w aktywnym języku projektu (LANGUAGE_CODE), bez zmiany globalnych ustawień.
Uruchomienie: python manage.py test mini_shop -v 2
"""
import re
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.template.defaultfilters import floatformat
from django.urls import reverse

from mini_shop.test_integration import ShopTestCase

MESSAGE_ID = 'id="free-shipping-progress"'
MESSAGE_RE = re.compile(r'<div id="free-shipping-progress"[^>]*>(.*?)</div>', re.S)
ACHIEVED = "Gratulacje! Przysługuje Ci darmowa dostawa."
AJAX_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


def missing(amount):
    return f"Dodaj jeszcze {floatformat(Decimal(amount), 2)} zł, aby otrzymać darmową dostawę."


class FreeShippingMessageTestCase(ShopTestCase):
    def message(self, html):
        """Tekst jedynego komunikatu w HTML (białe znaki zwinięte do spacji)."""
        self.assertEqual(html.count(MESSAGE_ID), 1, "komunikat musi wystąpić dokładnie raz")
        return " ".join(MESSAGE_RE.search(html).group(1).split())

    def add_to_basket(self, price, quantity=1):
        product = self.create_product(f"Produkt {price}", price)
        response = self.client.post(reverse("basket:add", kwargs={"pk": product.pk}), {"quantity": quantity})
        self.assertEqual(response.status_code, 302)

    def basket_page(self):
        response = self.client.get(reverse("basket:summary"))
        self.assertEqual(response.status_code, 200)
        return response

    def ajax_update(self, quantity=None, delete=False):
        """Wysyła formset koszyka tak jak oscar.basket.submitBasketForm i zwraca content_html."""
        formset = self.basket_page().context["formset"]
        data = {f"{formset.prefix}-{key}": value for key, value in formset.management_form.initial.items()}
        for form in formset:
            data[form.add_prefix("id")] = form.instance.pk
            data[form.add_prefix("quantity")] = form.instance.quantity if quantity is None else quantity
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
        self.assertPageMessage(missing("200.00"))

    def test_total_150_00(self):
        self.add_to_basket("150.00")
        self.assertPageMessage(missing("50.00"))

    def test_total_199_99(self):
        self.add_to_basket("199.99")
        self.assertPageMessage(missing("0.01"))

    def test_total_200_00(self):
        self.add_to_basket("200.00")
        self.assertPageMessage(ACHIEVED)

    def test_total_250_00(self):
        self.add_to_basket("250.00")
        self.assertPageMessage(ACHIEVED)

    def test_expected_text_uses_project_number_format(self):
        # en-us: separator dziesiętny "."; wartość wynika z LANGUAGE_CODE, nie jest wpisana na sztywno w szablonie
        self.assertEqual(settings.LANGUAGE_CODE, "en-us")
        self.assertEqual(missing("50.00"), "Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.")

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
        self.assertEqual(self.message(self.basket_page().content.decode()), missing("50.00"))
        content_html = self.ajax_update(quantity=2)  # 300.00 zł
        self.assertEqual(self.message(content_html), ACHIEVED)

    def test_ajax_above_to_below_threshold(self):
        self.add_to_basket("150.00", quantity=2)
        self.assertEqual(self.message(self.basket_page().content.decode()), ACHIEVED)
        content_html = self.ajax_update(quantity=1)  # 150.00 zł
        self.assertEqual(self.message(content_html), missing("50.00"))

    def test_ajax_remove_last_product(self):
        self.add_to_basket("250.00")
        content_html = self.ajax_update(delete=True)
        self.assertEqual(self.message(content_html), missing("200.00"))
        self.assertNotIn('id="basket_formset"', content_html)
        self.assertTrue(self.basket_page().wsgi_request.basket.is_empty)

    def test_full_page_after_ajax_shows_single_current_message(self):
        self.add_to_basket("150.00")
        self.ajax_update(quantity=2)
        self.assertEqual(self.message(self.basket_page().content.decode()), ACHIEVED)
