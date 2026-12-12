# E4 – Implementacja komunikatu o darmowej dostawie

Data: 2026-12-12. Projekt: `C:\lab4 ecommerce\mini-shop`.
Interpreter: `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` (bez zmian, bez instalacji).
Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń.

## 1. Opis implementacji

1. Nowy współdzielony szablon `templates/oscar/basket/partials/free_shipping_progress.html` z komunikatem (treść z instrukcji, z polskimi znakami).
2. `templates/oscar/basket/basket.html`: komunikat dołączany bezpośrednio po `{% block content %}`, a `basket_content.html` dołączany z parametrem `lab4_alert_rendered=True`.
3. `templates/oscar/basket/partials/basket_content.html`: lokalna kopia oryginału Oscara, SHA-256 sprawdzona przed modyfikacją. Po dyrektywach `{% load %}` dodałem warunkowe dołączenie komunikatu `{% if not lab4_alert_rendered %}`.
4. Nowe testy: `mini_shop/test_free_shipping_message.py` (13 testów na rzeczywiście wyrenderowanym HTML i rzeczywistych odpowiedziach AJAX).
5. Skrypt testu przeglądarkowego `automatyzacja/lab4_przegladarka.py` (Playwright z `.venv` LAB3, zainstalowany Google Chrome) oraz etap `-Etap E4` w `automatyzacja/lab4_zrzuty.ps1`.

Niezmienione: `settings.py`, `context_processors.py`, próg 200 zł, mechanizm dostawy, JavaScript Oscara (`ui.js`), `.venv`, projekt LAB3.

## 2. Pełna zawartość `free_shipping_progress.html`

`mini-shop/templates/oscar/basket/partials/free_shipping_progress.html` (UTF-8):

```django
<div id="free-shipping-progress" class="alert alert-info">
    {% if free_shipping_achieved %}
        Gratulacje! Przysługuje Ci darmowa dostawa.
    {% else %}
        Dodaj jeszcze
        {{ free_shipping_remaining|floatformat:2 }} zł,
        aby otrzymać darmową dostawę.
    {% endif %}
</div>
```

Zgodnie z poleceniem szablon nie zawiera jeszcze informacji o progu kwotowym (zakres E6).

## 3. Różnice w szablonach

### `basket.html` (względem kopii 1:1 z E3)

```diff
@@ -22,8 +22,9 @@
 {% endblock %}
 
 {% block content %}
+    {% include 'oscar/basket/partials/free_shipping_progress.html' %}
     {# Use a partial template so that AJAX can be used to re-render basket #}
-    {% include 'oscar/basket/partials/basket_content.html' %}
+    {% include 'oscar/basket/partials/basket_content.html' with lab4_alert_rendered=True %}
 {% endblock content %}
 
 {% block onbodyload %}
```

Pozostała zawartość pliku (linie 1–23 i 29–37) jest identyczna z oryginałem.

### `basket_content.html` (kopia oryginału → wersja zmodyfikowana)

Kopię wykonałem tym samym poleceniem co w E3, ze ścieżką partiala:

```
python -c "import oscar,pathlib,shutil; s=pathlib.Path(oscar.__file__).parent/'templates/oscar/basket/partials/basket_content.html'; d=pathlib.Path('templates/oscar/basket/partials/basket_content.html'); d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(s,d); print(s)"
C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Lib\site-packages\oscar\templates\oscar\basket\partials\basket_content.html
```

Zgodność przed modyfikacją:

| Plik | SHA-256 |
|---|---|
| oryginał (`.venv\...\oscar\templates\oscar\basket\partials\basket_content.html`) | `52fd3241773bc790331b7c27708c1b68e989d4e8257028b7ad8b710db86c2e32` |
| kopia (`templates\oscar\basket\partials\basket_content.html`) | `52fd3241773bc790331b7c27708c1b68e989d4e8257028b7ad8b710db86c2e32` |

`cmp`: pliki identyczne bajtowo (230 linii, 12 074 B).

Zmiana:

```diff
@@ -4,6 +4,10 @@
 {% load purchase_info_tags %}
 {% load widget_tweaks %}
 
+{% if not lab4_alert_rendered %}
+    {% include 'oscar/basket/partials/free_shipping_progress.html' %}
+{% endif %}
+
 {% if basket_warnings %}
     <h5>{% trans "Important messages about items in your basket" %}</h5>
     {% for warning in basket_warnings %}
```

Wstawka stoi po dyrektywach `{% load %}` (linie 1–5), a przed pierwszym warunkiem renderowania treści (`{% if basket_warnings %}`, a dalej `{% if not basket.is_empty %} … {% else %} emptybasket`). Dzięki temu komunikat jest renderowany niezależnie od tego, czy koszyk jest pusty.

## 4. Uzasadnienie współdzielonego partiala

- **Jedno źródło treści.** Komunikat może być renderowany przez dwa szablony: `basket.html` przy pełnej stronie i `basket_content.html` przy AJAX. Wspólny `free_shipping_progress.html` gwarantuje identyczny HTML w obu ścieżkach i jedno miejsce przyszłej zmiany (E6: informacja o progu).
- **Zgodność z instrukcją wykładowcy.** Komunikat stoi bezpośrednio po `{% block content %}` w `basket.html`.
- **Odporność na AJAX.** `BasketView.json_response()` renderuje wyłącznie `basket_content.html`, a `ui.js` podmienia całe `#content_inner` (ustalenie z E3). Komunikat wyłącznie w `basket.html` znikałby po aktualizacji.
- **Brak duplikatów.** Flaga `lab4_alert_rendered` przekazana przez `{% include … with … %}` istnieje tylko podczas pełnego renderowania strony. W odpowiedzi AJAX zmienna nie istnieje, więc `{% if not lab4_alert_rendered %}` jest prawdziwe.
- **Bez zmian w JavaScript i widokach Oscara.**

## 5. Zgodność z wymaganiami instrukcji

| Wymaganie | Realizacja | Dowód |
|---|---|---|
| komunikat na stronie koszyka bezpośrednio po `{% block content %}` w `basket.html` | linia 25 `basket.html` | zrzut 13, `test_message_rendered_by_basket_html_not_partial` (HTML: `<div id="content_inner">` → bezpośrednio `<div id="free-shipping-progress"`) |
| klasa `alert alert-info`, treść jak w instrukcji | `free_shipping_progress.html` | zrzut 12, zrzuty 15–17 |
| polskie znaki diakrytyczne | „Przysługuje”, „zł”, „otrzymać”, „darmową dostawę” | zrzuty 12, 15–17; asercje tekstu w testach |
| kwota `floatformat:2` | `{{ free_shipping_remaining\|floatformat:2 }}` | testy 0,00 / 150,00 / 199,99 |
| próg 200,00 zł | bez zmian (`context_processors.py`, `test_threshold_is_200`) | testy jednostkowe E1 |
| komunikat dokładnie raz | flaga `lab4_alert_rendered` | `self.message()` w każdym teście sprawdza `count == 1`, przeglądarka: `x1` |
| aktualność po AJAX i po usunięciu ostatniego produktu | include w lokalnym `basket_content.html` | testy AJAX, kroki 3–4 w przeglądarce, zrzut 17 |
| brak zmian w JS Oscara | `ui.js` nietknięty (`.venv` bez zmian) | — |

## 6. Przepływ danych

**Pełne renderowanie (GET `/basket/`):**

```
żądanie → BasketMiddleware (request.basket) → BasketView.get_context_data
→ render oscar/basket/basket.html (kopia lokalna) z RequestContext
   → context processor delivery_progress(request): free_shipping_remaining / achieved / threshold
→ {% block content %} (wewnątrz <div id="content_inner"> z layout.html)
   1) include free_shipping_progress.html            ← komunikat (jedyny)
   2) include basket_content.html with lab4_alert_rendered=True
        {% if not lab4_alert_rendered %} = False     ← partial NIE renderuje drugiego komunikatu
```

**AJAX (zmiana ilości lub usunięcie; POST `/basket/` z `X-Requested-With: XMLHttpRequest`):**

```
ui.js submitBasketForm → $.post(basketURL, formset) → BasketView.formset_valid
→ zapis linii → request.basket przeładowany z bazy + oferty (Applicator)
→ json_response: render_to_string('oscar/basket/partials/basket_content.html', ctx, request=request)
   → context processory działają (request podany) → delivery_progress liczy NOWĄ sumę koszyka
   → lab4_alert_rendered nie istnieje → {% if not lab4_alert_rendered %} = True
   → include free_shipping_progress.html             ← komunikat (jedyny, aktualny)
→ JSON {"content_html": …} → ui.js: $('#content_inner').html(content_html)
```

Pusty koszyk po usunięciu ostatniego produktu: partial renderuje komunikat przed `{% if not basket.is_empty %}`, więc zostaje on razem z blokiem `emptybasket`.

## 7. Kod nowych testów

`mini-shop/mini_shop/test_free_shipping_message.py`. Wykorzystuje istniejącą klasę `ShopTestCase` z E2: bazę testową, izolację Whoosh i `create_product`.

```python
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
```

Pokrycie wymagań:

| Wymaganie | Test |
|---|---|
| 0,00 → brakuje 200,00 | `test_total_0_00` |
| 150,00 → brakuje 50,00 | `test_total_150_00` |
| 199,99 → brakuje 0,01 | `test_total_199_99` |
| 200,00 → darmowa dostawa | `test_total_200_00` |
| 250,00 → darmowa dostawa | `test_total_250_00` |
| dokładnie jeden `free-shipping-progress` | `message()` w każdym teście (pełna strona i `content_html`) |
| brak komunikatu w katalogu | `test_no_message_on_catalogue` |
| lokalna kopia `basket_content.html` | `test_local_basket_content_partial_used` |
| AJAX: poniżej → powyżej progu | `test_ajax_below_to_above_threshold` (150 → 300 zł) |
| AJAX: powyżej → poniżej progu | `test_ajax_above_to_below_threshold` (300 → 150 zł) |
| AJAX: usunięcie ostatniego produktu | `test_ajax_remove_last_product` |
| treść w rzeczywistym `content_html` JSON | wszystkie testy AJAX (`response.json()["content_html"]`, `Content-Type: application/json`) |
| brak duplikatów w AJAX | `message(content_html)` sprawdza `count == 1` |
| formatowanie liczb wg konfiguracji językowej | oczekiwany tekst budowany przez `floatformat` w aktywnym języku; `test_expected_text_uses_project_number_format` |

Testy AJAX wysyłają rzeczywisty POST do `BasketView` z nagłówkiem `X-Requested-With: XMLHttpRequest`. Dane formsetu (management form i pola `form-N-id`, `form-N-quantity`, `form-N-DELETE`) pochodzą z formsetu wyrenderowanego na stronie koszyka, tak jak w `ui.js`. Odpowiedź nie jest zastępowana atrapą.

**Formatowanie liczb:** projekt ma `LANGUAGE_CODE = 'en-us'` i nie używa `LocaleMiddleware`, więc `floatformat:2` daje `200.00` (kropka), a nie `200,00` jak w tabeli instrukcji. Testy liczą oczekiwaną kwotę tym samym filtrem w aktywnym języku. Ustawień językowych nie zmieniałem.

**Kontrola, czy testy wykrywają błędy** (każda zmiana była chwilowa i wycofana, a pliki przywrócone i sprawdzone sumą lub `cmp`):

| Celowo wprowadzony błąd | Wynik testów E4 |
|---|---|
| brak lokalnego `basket_content.html` (stan z E3) | `FAILED (failures=4)`: 3 testy AJAX `0 != 1 : komunikat musi wystąpić dokładnie raz` + `test_local_basket_content_partial_used` |
| `basket.html` bez `with lab4_alert_rendered=True` | `FAILED (failures=9)`: `2 != 1 : komunikat musi wystąpić dokładnie raz` na każdej pełnej stronie koszyka |

## 8. Wyniki wszystkich testów

`python manage.py test mini_shop -v 2`. Pominąłem linie `Applying …` tworzenia bazy testowej, a ostrzeżenie Whoosh opisałem w pkt 12.

```
Found 41 test(s).
test_ajax_above_to_below_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_above_to_below_threshold) ... ok
test_ajax_below_to_above_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_below_to_above_threshold) ... ok
test_ajax_remove_last_product (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_remove_last_product) ... ok
test_full_page_after_ajax_shows_single_current_message (mini_shop.test_free_shipping_message.AjaxMessageTests.test_full_page_after_ajax_shows_single_current_message) ... ok
test_expected_text_uses_project_number_format (mini_shop.test_free_shipping_message.FullPageMessageTests.test_expected_text_uses_project_number_format) ... ok
test_local_basket_content_partial_used (mini_shop.test_free_shipping_message.FullPageMessageTests.test_local_basket_content_partial_used) ... ok
test_message_rendered_by_basket_html_not_partial (mini_shop.test_free_shipping_message.FullPageMessageTests.test_message_rendered_by_basket_html_not_partial) ... ok
test_no_message_on_catalogue (mini_shop.test_free_shipping_message.FullPageMessageTests.test_no_message_on_catalogue) ... ok
test_total_0_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_0_00) ... ok
test_total_150_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_150_00) ... ok
test_total_199_99 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_199_99) ... ok
test_total_200_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_200_00) ... ok
test_total_250_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_250_00) ... ok
test_basket_150_below_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_150_below_threshold) ... ok
test_basket_250_above_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_250_above_threshold) ... ok
test_all_registered_processors_import (mini_shop.test_integration.ContextProcessorRegistrationTests.test_all_registered_processors_import) ... ok
test_registered_exactly_once (mini_shop.test_integration.ContextProcessorRegistrationTests.test_registered_exactly_once) ... ok
test_template_engine_loaded_processor (mini_shop.test_integration.ContextProcessorRegistrationTests.test_template_engine_loaded_processor) ... ok
test_basket_middleware_attached_empty_basket (mini_shop.test_integration.EmptyBasketPageTests.test_basket_middleware_attached_empty_basket) ... ok
test_basket_page_available (mini_shop.test_integration.EmptyBasketPageTests.test_basket_page_available) ... ok
test_basket_page_renders_local_template (mini_shop.test_integration.EmptyBasketPageTests.test_basket_page_renders_local_template) ... ok
test_empty_basket_values (mini_shop.test_integration.EmptyBasketPageTests.test_empty_basket_values) ... ok
test_rendered_context_contains_all_three_variables (mini_shop.test_integration.EmptyBasketPageTests.test_rendered_context_contains_all_three_variables) ... ok
test_variables_come_from_context_processor (mini_shop.test_integration.EmptyBasketPageTests.test_variables_come_from_context_processor) ... ok
test_local_detail_modification_kept (mini_shop.test_integration.Lab3RegressionTests.test_local_detail_modification_kept) ... ok
test_product_attributes_section (mini_shop.test_integration.Lab3RegressionTests.test_product_attributes_section) ... ok
test_product_page_uses_project_template (mini_shop.test_integration.Lab3RegressionTests.test_product_page_uses_project_template) ... ok
test_dashboard_requires_login (mini_shop.test_integration.ShopPagesTests.test_dashboard_requires_login) ... ok
test_homepage_redirects_to_catalogue (mini_shop.test_integration.ShopPagesTests.test_homepage_redirects_to_catalogue) ... ok
test_pages_available_and_have_variables (mini_shop.test_integration.ShopPagesTests.test_pages_available_and_have_variables) ... ok
test_loader_resolves_local_basket_template (mini_shop.test_integration.BasketTemplateOverrideTests.test_loader_resolves_local_basket_template) ... ok
test_no_basket (mini_shop.tests.DeliveryProgressTests.test_no_basket) ... ok
test_returns_exactly_three_keys (mini_shop.tests.DeliveryProgressTests.test_returns_exactly_three_keys) ... ok
test_threshold_is_200 (mini_shop.tests.DeliveryProgressTests.test_threshold_is_200) ... ok
test_total_0_00 (mini_shop.tests.DeliveryProgressTests.test_total_0_00) ... ok
test_total_150_00 (mini_shop.tests.DeliveryProgressTests.test_total_150_00) ... ok
test_total_199_99 (mini_shop.tests.DeliveryProgressTests.test_total_199_99) ... ok
test_total_200_00 (mini_shop.tests.DeliveryProgressTests.test_total_200_00) ... ok
test_total_250_00 (mini_shop.tests.DeliveryProgressTests.test_total_250_00) ... ok
test_total_2999_00 (mini_shop.tests.DeliveryProgressTests.test_total_2999_00) ... ok
test_total_incl_tax_none (mini_shop.tests.DeliveryProgressTests.test_total_incl_tax_none) ... ok

----------------------------------------------------------------------
Ran 41 tests in 0.861s

OK
```
(kod wyjścia 0; w wyjściu 0 wystąpień `FAIL:`/`ERROR:`). Wynik: 28 dotychczasowych testów plus 13 nowych. Przebieg na zrzucie 18: `Ran 41 tests in 0.628s`, `OK`.

## 9. Kontrola Django

| Polecenie | Wynik | Kod wyjścia |
|---|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).` | 0 |
| `python manage.py test mini_shop -v 2` | `Ran 41 tests … OK` | 0 |
| `python manage.py makemigrations --check --dry-run` | `No changes detected` | 0 |

## 10. Testy przeglądarkowe

`runserver 127.0.0.1:8050 --noreload` z roboczą bazą sklepu. Skrypt `automatyzacja\lab4_przegladarka.py` (Playwright z `.venv` LAB3) sterował zainstalowanym Google Chrome w trybie z oknem (`channel="chrome"`, `headless=False`).
Klika te same elementy co użytkownik: „Add to basket”, pole ilości z „Update” i link „Remove”. Zbiera wyjątki JS (`pageerror`), błędy konsoli i nieudane żądania. Zrzuty to przechwycenia okna Chrome (Win32 `PrintWindow`).
Użyłem istniejącego produktu 1 „Laptop Lenovo ThinkBook” (2 999 PLN); nowych produktów nie tworzyłem.

Rzeczywisty wynik skryptu (kod wyjścia 0):

```
1. Pusty koszyk
  komunikat x1: 'Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.' -> OK
  zrzut: C:\lab4 ecommerce\zrzuty_lab4\15_koszyk_pusty_200.png
2. Dodanie istniejącego produktu 1 (2 999 PLN)
  komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.' -> OK
  suma: Cart Cart total PLN2,999.00 Shipping Free shipping PLN0.00 Order total PLN2,999.00
  zrzut: C:\lab4 ecommerce\zrzuty_lab4\16_koszyk_darmowa_dostawa.png
3. Zmiana ilości 1 -> 2 przez AJAX (przycisk Update)
  AJAX: POST http://127.0.0.1:8050/basket/ -> 200 application/json, X-Requested-With=XMLHttpRequest
  strona nieprzeładowana (znacznik JS zachowany), ilość: 2
  komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.' -> OK
  suma: Cart Cart total PLN5,998.00 Shipping Free shipping PLN0.00 Order total PLN5,998.00
  zrzut: C:\lab4 ecommerce\zrzuty_lab4\17_koszyk_po_ajax.png
4. Usunięcie produktu przez AJAX (link Remove)
  AJAX: POST http://127.0.0.1:8050/basket/ -> 200 application/json, X-Requested-With=XMLHttpRequest
  komunikat x1: 'Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.' -> OK
  formset obecny: False
5. Komunikat po pełnym przeładowaniu
  komunikat x1: 'Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.' -> OK
Błędy JavaScript: brak
Brakujące zasoby (HTTP 4xx/5xx): 5
   console.error: Failed to load resource: the server responded with a status of 404 (Not Found) [http://127.0.0.1:8050/media/cache/10/2d/102d21fe37af4d06ade83c2a4580c0e9.jpg]
   console.error: Failed to load resource: the server responded with a status of 404 (Not Found) [http://127.0.0.1:8050/media/cache/ea/a7/eaa77a5060158b03a373b2412c4078fa.jpg]
   (… 3 kolejne wystąpienia tych samych dwóch miniatur)
```

| Scenariusz | Wynik |
|---|---|
| pusty koszyk | komunikat „Dodaj jeszcze 200.00 zł…” (1×), zrzut 15 |
| koszyk z istniejącym produktem | „Gratulacje! Przysługuje Ci darmowa dostawa.” (1×), suma 2 999 PLN, zrzut 16 |
| zmiana ilości przez AJAX | POST JSON z `X-Requested-With`, strona nieprzeładowana (znacznik JS zachowany), suma 5 998 PLN, komunikat aktualny (1×), zrzut 17 z komunikatem Oscara „Your cart total is now PLN5,998.00” |
| usunięcie produktu przez AJAX | komunikat zmienił się na „Dodaj jeszcze 200.00 zł…” (1×), formset zniknął |
| zachowanie komunikatu po aktualizacji | komunikat obecny po każdej aktualizacji AJAX i po pełnym przeładowaniu |
| błędy JavaScript | **brak** wyjątków JS (`pageerror`) i błędów skryptów; jedyne błędy konsoli to 404 miniatur z `/media/` (pkt 12) |
| log serwera | 0 linii `Traceback`/`Exception`/` 500 ` |

Uwaga: przy zmianie ilości z 1 na 2 suma rośnie z 2 999 do 5 998 PLN, więc stan komunikatu pozostaje „osiągnięty”. Przejścia przez próg (150 ↔ 300 zł) i wartości graniczne sprawdziłem w bazie testowej, zgodnie z poleceniem.

## 11. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `mini-shop/templates/oscar/basket/partials/free_shipping_progress.html` | utworzony |
| `mini-shop/templates/oscar/basket/partials/basket_content.html` | utworzony (kopia oryginału, SHA-256 zgodne) i zmodyfikowany (+4 linie) |
| `mini-shop/templates/oscar/basket/basket.html` | zmodyfikowany (+1 linia include, `with lab4_alert_rendered=True`) |
| `mini-shop/mini_shop/test_free_shipping_message.py` | utworzony (13 testów) |
| `automatyzacja/lab4_przegladarka.py` | utworzony (test przeglądarkowy + zrzuty 15–17) |
| `automatyzacja/lab4_zrzuty.ps1` | zmodyfikowany (etap `E4`: zrzuty 12–14 i 18) |
| `zrzuty_lab4/12…18_*.png` | utworzone (7 plików) |
| `E4_REPORT.md` | utworzony |
| `mini-shop/db.sqlite3` | zmieniony przez test przeglądarkowy, szczegóły w pkt 12 |

Niezmienione: `settings.py`, `context_processors.py`, `tests.py`, `test_integration.py`, `media/`, `whoosh_index/`, `.venv`, projekt LAB3 (MD5 wszystkich plików i `git status` identyczne jak przed E1). Zrzuty 01–11 zachowane bez zmian.

## 12. Materiał dowodowy

Wszystkie zrzuty obejrzałem i są czytelne.

| Plik | Zawartość | Źródło |
|---|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\12_komunikat_kod.png` | `free_shipping_progress.html`, linie 1–9 | okno konsoli, `lab4_zrzuty.ps1 -Etap E4` |
| `C:\lab4 ecommerce\zrzuty_lab4\13_basket_html.png` | `basket.html` linie 20–30, nowe linie 25 i 27 na zielono | okno konsoli |
| `C:\lab4 ecommerce\zrzuty_lab4\14_basket_content_ajax.png` | `basket_content.html` linie 1–20, wstawka 7–9 na zielono | okno konsoli |
| `C:\lab4 ecommerce\zrzuty_lab4\15_koszyk_pusty_200.png` | Chrome, `/basket/`: pusty koszyk + „Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.” | okno Chrome, `lab4_przegladarka.py` |
| `C:\lab4 ecommerce\zrzuty_lab4\16_koszyk_darmowa_dostawa.png` | Chrome: koszyk z Laptop Lenovo ThinkBook (2 999 PLN) + „Gratulacje! Przysługuje Ci darmowa dostawa.” | okno Chrome |
| `C:\lab4 ecommerce\zrzuty_lab4\17_koszyk_po_ajax.png` | Chrome po AJAX: ilość 2, 5 998 PLN, komunikat Oscara + jeden komunikat o darmowej dostawie | okno Chrome |
| `C:\lab4 ecommerce\zrzuty_lab4\18_testy_regresji_E4.png` | `manage.py test mini_shop -v 2`: 41 testów `ok`, `Ran 41 tests`, `OK` (wyjście przefiltrowane `findstr` z linii `Applying … OK`) | okno konsoli |

## 13. Wykryte problemy

1. **Format liczb `200.00` zamiast `200,00`.** Wynika z konfiguracji projektu (`LANGUAGE_CODE = 'en-us'`, brak `LocaleMiddleware`), a nie z szablonu. Zgodnie z poleceniem nie zmieniałem ustawień języka. Testy wyznaczają oczekiwany format z aktywnej konfiguracji. Jeśli sprawozdanie ma pokazywać `200,00 zł`, potrzebna jest decyzja architekta (np. `pl` w `LANGUAGE_CODE` lub filtr formatujący).
2. **404 miniatur produktu (`/media/cache/…jpg`) w przeglądarce.** Pliki istnieją w `mini-shop/media/cache`, ale `mini_shop/urls.py` nie serwuje `MEDIA_URL` w trybie deweloperskim. Problem występuje od LAB3 (`server_c.log` z LAB3 zawiera 56 takich 404) i nie wynika z E4. Na zrzutach 16–17 widać zastępczy tekst obrazka. Nie naprawiałem go, bo wykracza poza zakres E4.
3. **Zapisy w roboczej bazie podczas testu przeglądarkowego** (wymagany test z istniejącym produktem): 2 nowe, puste, anonimowe koszyki `basket_basket` id 7 i 8 o statusie Open. Linie dodane i usunięte w teście, liczniki `basket_line` 3 → 5. Analityka produktu 1: wyświetlenia 22 → 26, dodania do koszyka 4 → 6. Produkty, ceny i stany magazynowe są bez zmian (stockrecord 1: 2999 / 10 / 5). Dwa koszyki powstały, bo skrypt uruchomiłem dwa razy; pierwszy przebieg dał czarne zrzuty (pkt 4).
4. **Pierwsze zrzuty Chrome były czarne.** `ImageGrab.grab(window=…)` z Pillow wywołuje `PrintWindow` bez flagi `PW_RENDERFULLCONTENT`, wymaganej dla okien Chrome renderowanych przez GPU. Zastąpiłem to własnym wywołaniem `PrintWindow(…, 2)` przez ctypes i powtórzyłem przebieg. Wyniki funkcjonalne obu przebiegów były identyczne.
5. **Pierwszy zrzut 18 nie pokazywał jednego testu.** Wyjście testu `test_ajax_above_to_below_threshold` sklejało się w jednej linii z ostatnią linią `Applying …`, którą usuwał filtr. Zawęziłem filtr do linii kończących się na ` OK` i powtórzyłem zrzut; teraz widać wszystkie 41 testów.
6. Ostrzeżenie `Whoosh does not handle query faceting.` jest znane i nieszkodliwe.
7. Problemy z poprzednich etapów nadal obowiązują: interpreter jest współdzielony z LAB3, a ceny w roboczej bazie (min. 2 999 PLN) są wyższe niż próg 200 zł, więc w działającym sklepie stan „brakuje X zł” widać tylko dla pustego koszyka.

## 14. Gotowość do E5

**Gotowy.** Komunikat działa przy pełnym renderowaniu i po aktualizacjach AJAX (zmiana ilości, usunięcie ostatniego produktu). Występuje zawsze dokładnie raz i jest liczony z aktualnej wartości koszyka.
Wszystkie 41 testów przechodzi (28 dotychczasowych i 13 nowych), a kontrola `check`/`makemigrations` jest czysta. W przeglądarce nie wystąpiły błędy JavaScript.
Do decyzji architekta przed kolejnymi etapami: format liczb (pkt 13.1) oraz ewentualne serwowanie plików `media` w trybie deweloperskim (pkt 13.2).
