# E6 – Samodzielna modyfikacja progu darmowej dostawy

Data: 2026-12-12. Projekt: `C:\lab4 ecommerce\mini-shop`.
Interpreter: `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` (bez zmian, bez instalacji).
Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń i testów.

## 1. Opis samodzielnej modyfikacji

Oba obowiązkowe wymagania instrukcji wykładowcy są zrealizowane:

1. **Zmiana progu z 200 zł na 250 zł.** W `mini_shop/context_processors.py` zmieniła się wyłącznie wartość stałej `FREE_SHIPPING_THRESHOLD`. Logika `delivery_progress` pozostała bez zmian, nie doszły żadne parametry konfiguracyjne.
2. **Informacja o aktualnym progu w komunikacie.** `templates/oscar/basket/partials/free_shipping_progress.html` zaczyna się od pogrubionego „Darmowa dostawa od {{ free_shipping_threshold|floatformat:2 }} zł.”. Informacja jest widoczna zawsze, niezależnie od wartości koszyka. Próg pochodzi ze zmiennej kontekstu dostarczanej przez context processor, a wartość 250 nie jest wpisana w szablonie (`grep -c 250` w szablonie = 0).

Niezmienione: `basket.html`, `basket_content.html` (mechanizm jednego komunikatu i obsługa AJAX z E4), `settings.py`, `urls.py`, JavaScript Oscara, naliczanie dostawy, produkty, `.venv`, projekt LAB3.

## 2. Różnice w kodzie

### `mini_shop/context_processors.py`

```diff
@@ -1,6 +1,6 @@
 from decimal import Decimal
 
-FREE_SHIPPING_THRESHOLD = Decimal("200.00")
+FREE_SHIPPING_THRESHOLD = Decimal("250.00")
 
 
 def delivery_progress(request):
```

### `templates/oscar/basket/partials/free_shipping_progress.html`

```diff
@@ -1,4 +1,8 @@
 <div id="free-shipping-progress" class="alert alert-info">
+    <strong>
+        Darmowa dostawa od
+        {{ free_shipping_threshold|floatformat:2 }} zł.
+    </strong>
     {% if free_shipping_achieved %}
         Gratulacje! Przysługuje Ci darmowa dostawa.
     {% else %}
```

| Plik | SHA-256 przed (E4/E5) | SHA-256 po (E6) |
|---|---|---|
| `mini_shop/context_processors.py` | `f71b300d…c86e619` | `180563c6cc97fdd98f970798a21eb527b03b014dc0a5100ca0e68d20b73c3db7` |
| `templates/oscar/basket/partials/free_shipping_progress.html` | `5d00c8ae…5c6a4` | `d1b178a8d719006b24f804025844d9aa9d559a5a118947cf5c7abfce78b24e71` |

## 3. Pełna końcowa zawartość plików

### `mini_shop/context_processors.py`

```python
from decimal import Decimal

FREE_SHIPPING_THRESHOLD = Decimal("250.00")


def delivery_progress(request):
    basket = getattr(request, "basket", None)
    total = Decimal("0.00")
    if basket is not None:
        total = basket.total_incl_tax or Decimal("0.00")
    remaining = max(
        FREE_SHIPPING_THRESHOLD - total, Decimal("0.00")
    )

    return {
        "free_shipping_remaining": remaining,
        "free_shipping_achieved": total >= FREE_SHIPPING_THRESHOLD,
        "free_shipping_threshold": FREE_SHIPPING_THRESHOLD,
    }
```

### `templates/oscar/basket/partials/free_shipping_progress.html`

```django
<div id="free-shipping-progress" class="alert alert-info">
    <strong>
        Darmowa dostawa od
        {{ free_shipping_threshold|floatformat:2 }} zł.
    </strong>
    {% if free_shipping_achieved %}
        Gratulacje! Przysługuje Ci darmowa dostawa.
    {% else %}
        Dodaj jeszcze
        {{ free_shipping_remaining|floatformat:2 }} zł,
        aby otrzymać darmową dostawę.
    {% endif %}
</div>
```

## 4. Zmiany w testach

### 4.1 Zabezpieczenie stanu dla progu 200 zł (przed modyfikacją)

`C:\lab4 ecommerce\wyniki_lab4\E5_prog200\` zawiera:
- `testy\tests.py`, `testy\test_integration.py`, `testy\test_free_shipping_message.py` – kod testów dla progu 200 zł;
- `kod\context_processors.py`, `kod\free_shipping_progress.html` – kod przed modyfikacją;
- `wynik_testow_prog200.txt` – rzeczywisty przebieg `manage.py test mini_shop -v 2` przed zmianą: `Found 41 test(s)`, `Ran 41 tests in 1.048s`, `OK`;
- `SHA256SUMS.txt` – sumy kontrolne kopii.

### 4.2 Audyt asercji związanych z poprzednim progiem

Po zmianie stałej i szablonu, a przed aktualizacją testów, uruchomiłem stary zestaw. Wynik: `FAILED (failures=20)` przy 41 testach. Testy wykryły zmianę progu we wszystkich trzech modułach:

| Moduł | Testy z asercjami zależnymi od progu 200 zł (nie przeszły) |
|---|---|
| `tests.py` (jednostkowe) | wszystkie 10 testów wartości: `assertProgress` sprawdzał próg `200.00`, a `test_threshold_is_200` stałą |
| `test_integration.py` | `test_empty_basket_values` (200.00/200.00), `test_basket_150_below_threshold` (50.00) |
| `test_free_shipping_message.py` | `test_total_0_00/150_00/199_99/200_00/250_00` i 4 testy AJAX: oczekiwany tekst bez informacji o progu i kwoty liczone od 200 zł |

Przejrzałem też wszystkie wystąpienia `200`, `50.00`, `0.01`, `threshold`, `achieved` i `missing(` w testach. Pozostałe wystąpienia `200` to kody odpowiedzi HTTP i nie dotyczą progu.
Asercji nie usunąłem, tylko zaktualizowałem ich oczekiwane wartości. Wszystkie dotychczasowe scenariusze zostały; dodałem nowe.

### 4.3 Podsumowanie zmian

| Moduł | Zmiana | Liczba testów |
|---|---|---|
| `tests.py` | oczekiwane wartości wg tabeli E6; `test_threshold_is_200` → `test_threshold_is_250`; **nowe:** `test_total_249_99`, `test_total_250_01`, `test_total_300_00` | 10 → 13 |
| `test_integration.py` | `test_empty_basket_values` → 250.00/250.00; `test_basket_150_below_threshold` → 100.00; **nowy:** `test_basket_200_below_threshold` (200 zł → brakuje 50.00, `achieved=False`) | 18 → 19 |
| `test_free_shipping_message.py` | oczekiwany tekst zawiera „Darmowa dostawa od 250.00 zł.”; kwoty wg progu 250; `message()` porównuje widoczny tekst (`strip_tags`); `ajax_update(quantities=…)` zmienia ilość wybranej linii; **nowe:** `test_total_249_99`, `test_total_250_01`, `test_total_300_00`, `test_threshold_visible_in_empty_basket`, `test_threshold_visible_below_threshold`, `test_threshold_visible_after_reaching_threshold`, `test_threshold_value_comes_from_context_processor`, `test_ajax_200_to_250_reaches_threshold`, `test_ajax_250_to_200_falls_below_threshold` | 13 → 22 |
| **Razem** | | **41 → 54** |

### 4.4 Pokrycie tabeli wymagań

| Wartość koszyka | Pozostała kwota | Osiągnięty próg | Test jednostkowy (`tests.py`) | Test wyrenderowanego HTML |
|---|---|---|---|---|
| brak koszyka | 250.00 | False | `test_no_basket` | — |
| 0.00 | 250.00 | False | `test_total_0_00` | `test_total_0_00`, `test_threshold_visible_in_empty_basket` |
| 150.00 | 100.00 | False | `test_total_150_00` | `test_total_150_00`, `test_threshold_visible_below_threshold` |
| 199.99 | 50.01 | False | `test_total_199_99` | `test_total_199_99` |
| 200.00 | 50.00 | False | `test_total_200_00` | `test_total_200_00`, `test_basket_200_below_threshold` (kontekst) |
| 249.99 | 0.01 | False | `test_total_249_99` | `test_total_249_99` |
| 250.00 | 0.00 | True | `test_total_250_00` | `test_total_250_00` |
| 250.01 | 0.00 | True | `test_total_250_01` | `test_total_250_01` |
| 300.00 | 0.00 | True | `test_total_300_00` | `test_total_300_00`, `test_threshold_visible_after_reaching_threshold` |
| 2999.00 | 0.00 | True | `test_total_2999_00` | — |
| None | 250.00 | False | `test_total_incl_tax_none` | — |

Dodatkowe wymagania:
- **Dynamiczna wartość progu:** `test_threshold_value_comes_from_context_processor` w izolowanym teście podmienia stałą przez `mock.patch("mini_shop.context_processors.FREE_SHIPPING_THRESHOLD", Decimal("123.45"))`. Wyrenderowana strona pokazuje wtedy „Darmowa dostawa od 123.45 zł. Dodaj jeszcze 123.45 zł…”, a po dodaniu produktu za 100 zł „…Dodaj jeszcze 23.45 zł…”. Po wyjściu z patcha wraca próg 250.00.
- **AJAX:** testy 150 ↔ 300, 200 → 250, 250 → 200, usunięcie ostatniego produktu (→ brakuje 250.00) oraz jeden komunikat w `content_html`.

**Kontrola, czy test dynamiczny wykrywa błąd:** chwilowo wpisałem `250.00` na sztywno w szablonie zamiast `{{ free_shipping_threshold|floatformat:2 }}`. Wynik: `FAIL: test_threshold_value_comes_from_context_processor`, `Ran 22 tests`, `FAILED (failures=1)`. Szablon przywróciłem, a SHA-256 potwierdziło identyczność z wersją sprzed próby.

## 5. Kod nowych i zmodyfikowanych testów

### 5.1 `mini_shop/tests.py` (pełna zawartość końcowa)

```python
"""LAB4: testy jednostkowe context processora delivery_progress.

E1: próg 200 zł. E6: próg 250 zł (samodzielna modyfikacja) – oczekiwane wartości zaktualizowane,
dodane przypadki graniczne 249.99 / 250.01 oraz 300.00.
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
        self.assertEqual(context["free_shipping_threshold"], Decimal("250.00"))

    def test_threshold_is_250(self):
        self.assertEqual(FREE_SHIPPING_THRESHOLD, Decimal("250.00"))

    def test_returns_exactly_three_keys(self):
        context = delivery_progress(request_with_basket(Decimal("0.00")))
        self.assertEqual(
            set(context),
            {"free_shipping_remaining", "free_shipping_achieved", "free_shipping_threshold"},
        )

    def test_no_basket(self):
        request = RequestFactory().get("/basket/")
        self.assertFalse(hasattr(request, "basket"))
        self.assertProgress(delivery_progress(request), "250.00", False)

    def check_total(self, total, remaining, achieved):
        context = delivery_progress(request_with_basket(Decimal(total)))
        self.assertProgress(context, remaining, achieved)

    def test_total_0_00(self):
        self.check_total("0.00", "250.00", False)

    def test_total_150_00(self):
        self.check_total("150.00", "100.00", False)

    def test_total_199_99(self):
        self.check_total("199.99", "50.01", False)

    def test_total_200_00(self):
        # przy progu 200 zł: 0.00 / True; po E6 brakuje 50 zł
        self.check_total("200.00", "50.00", False)

    def test_total_249_99(self):
        self.check_total("249.99", "0.01", False)

    def test_total_250_00(self):
        self.check_total("250.00", "0.00", True)

    def test_total_250_01(self):
        self.check_total("250.01", "0.00", True)

    def test_total_300_00(self):
        self.check_total("300.00", "0.00", True)

    def test_total_2999_00(self):
        self.check_total("2999.00", "0.00", True)

    def test_total_incl_tax_none(self):
        self.assertProgress(delivery_progress(request_with_basket(None)), "250.00", False)
```

### 5.2 `mini_shop/test_integration.py` (diff względem wersji dla progu 200 zł)

```diff
@@ -111,10 +111,10 @@
     def test_empty_basket_values(self):
         context = self.response.context
-        self.assertEqual(context["free_shipping_remaining"], Decimal("200.00"))
+        self.assertEqual(context["free_shipping_remaining"], Decimal("250.00"))
         self.assertIsInstance(context["free_shipping_remaining"], Decimal)
         self.assertIs(context["free_shipping_achieved"], False)
-        self.assertEqual(context["free_shipping_threshold"], Decimal("200.00"))
+        self.assertEqual(context["free_shipping_threshold"], Decimal("250.00"))
         self.assertIsInstance(context["free_shipping_threshold"], Decimal)
@@ -144,6 +144,12 @@
     def test_basket_150_below_threshold(self):
         context = self.add_and_get_context("150.00")
+        self.assertEqual(context["free_shipping_remaining"], Decimal("100.00"))
+        self.assertIs(context["free_shipping_achieved"], False)
+
+    def test_basket_200_below_threshold(self):
+        # E6: koszyk 200 zł osiągał próg 200 zł, przy progu 250 zł brakuje 50 zł
+        context = self.add_and_get_context("200.00")
         self.assertEqual(context["free_shipping_remaining"], Decimal("50.00"))
         self.assertIs(context["free_shipping_achieved"], False)
```

### 5.3 `mini_shop/test_free_shipping_message.py` (diff względem wersji dla progu 200 zł)

```diff
@@ -1,4 +1,6 @@
-"""LAB4 E4: testy komunikatu o darmowej dostawie w wyrenderowanym HTML.
+"""LAB4 E4/E6: testy komunikatu o darmowej dostawie w wyrenderowanym HTML.
+
+E6: próg 250 zł i informacja o progu („Darmowa dostawa od … zł.”) w komunikacie.
@@ -9,28 +11,44 @@
 import re
 from decimal import Decimal
 from pathlib import Path
+from unittest import mock
 
 from django.conf import settings
 from django.template.defaultfilters import floatformat
 from django.urls import reverse
+from django.utils.html import strip_tags
 
 from mini_shop.test_integration import ShopTestCase
 
 MESSAGE_ID = 'id="free-shipping-progress"'
 MESSAGE_RE = re.compile(r'<div id="free-shipping-progress"[^>]*>(.*?)</div>', re.S)
-ACHIEVED = "Gratulacje! Przysługuje Ci darmowa dostawa."
+STRONG_RE = re.compile(r"<strong>(.*?)</strong>", re.S)
 AJAX_HEADERS = {"X-Requested-With": "XMLHttpRequest"}
+THRESHOLD = "250.00"
+
+
+def threshold_info(threshold=THRESHOLD):
+    return f"Darmowa dostawa od {floatformat(Decimal(threshold), 2)} zł."
+
 
+def achieved(threshold=THRESHOLD):
+    return f"{threshold_info(threshold)} Gratulacje! Przysługuje Ci darmowa dostawa."
 
-def missing(amount):
-    return f"Dodaj jeszcze {floatformat(Decimal(amount), 2)} zł, aby otrzymać darmową dostawę."
+
+def missing(amount, threshold=THRESHOLD):
+    return f"{threshold_info(threshold)} Dodaj jeszcze {floatformat(Decimal(amount), 2)} zł, aby otrzymać darmową dostawę."
 
 
 class FreeShippingMessageTestCase(ShopTestCase):
     def message(self, html):
-        """Tekst jedynego komunikatu w HTML (białe znaki zwinięte do spacji)."""
+        """Widoczny tekst jedynego komunikatu w HTML (bez znaczników, białe znaki zwinięte do spacji)."""
         self.assertEqual(html.count(MESSAGE_ID), 1, "komunikat musi wystąpić dokładnie raz")
-        return " ".join(MESSAGE_RE.search(html).group(1).split())
+        return " ".join(strip_tags(MESSAGE_RE.search(html).group(1)).split())
+
+    def threshold_text(self, html):
+        """Tekst pogrubionej informacji o progu wewnątrz komunikatu."""
+        inner = MESSAGE_RE.search(html).group(1)
+        return " ".join(STRONG_RE.search(inner).group(1).split())
@@ -42,13 +60,17 @@
-    def ajax_update(self, quantity=None, delete=False):
-        """Wysyła formset koszyka tak jak oscar.basket.submitBasketForm i zwraca content_html."""
+    def ajax_update(self, quantity=None, delete=False, quantities=None):
+        """Wysyła formset koszyka tak jak oscar.basket.submitBasketForm i zwraca content_html.
+
+        quantity – nowa ilość dla wszystkich linii; quantities – {tytuł produktu: ilość} dla wybranych linii.
+        """
         formset = self.basket_page().context["formset"]
         data = {f"{formset.prefix}-{key}": value for key, value in formset.management_form.initial.items()}
         for form in formset:
             data[form.add_prefix("id")] = form.instance.pk
-            data[form.add_prefix("quantity")] = form.instance.quantity if quantity is None else quantity
+            new = form.instance.quantity if quantity is None else quantity
+            data[form.add_prefix("quantity")] = (quantities or {}).get(form.instance.product.title, new)
@@ -64,28 +86,67 @@
     def test_total_0_00(self):
-        self.assertPageMessage(missing("200.00"))
+        self.assertPageMessage(missing("250.00"))
 
     def test_total_150_00(self):
         self.add_to_basket("150.00")
-        self.assertPageMessage(missing("50.00"))
+        self.assertPageMessage(missing("100.00"))
 
     def test_total_199_99(self):
         self.add_to_basket("199.99")
-        self.assertPageMessage(missing("0.01"))
+        self.assertPageMessage(missing("50.01"))
 
     def test_total_200_00(self):
+        # przy progu 200 zł: darmowa dostawa; po E6 brakuje 50 zł
         self.add_to_basket("200.00")
-        self.assertPageMessage(ACHIEVED)
+        self.assertPageMessage(missing("50.00"))
+
+    def test_total_249_99(self):
+        self.add_to_basket("249.99")
+        self.assertPageMessage(missing("0.01"))
 
     def test_total_250_00(self):
         self.add_to_basket("250.00")
-        self.assertPageMessage(ACHIEVED)
+        self.assertPageMessage(achieved())
+
+    def test_total_250_01(self):
+        self.add_to_basket("250.01")
+        self.assertPageMessage(achieved())
+
+    def test_total_300_00(self):
+        self.add_to_basket("300.00")
+        self.assertPageMessage(achieved())
+
+    def test_threshold_visible_in_empty_basket(self):
+        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")
+
+    def test_threshold_visible_below_threshold(self):
+        self.add_to_basket("150.00")
+        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")
+
+    def test_threshold_visible_after_reaching_threshold(self):
+        self.add_to_basket("300.00")
+        self.assertEqual(self.threshold_text(self.basket_page().content.decode()), "Darmowa dostawa od 250.00 zł.")
+
+    def test_threshold_value_comes_from_context_processor(self):
+        # chwilowa zmiana stałej w context processorze zmienia próg widoczny w szablonie (brak 250 na sztywno)
+        with mock.patch("mini_shop.context_processors.FREE_SHIPPING_THRESHOLD", Decimal("123.45")):
+            html = self.basket_page().content.decode()
+            self.assertEqual(self.message(html), missing("123.45", threshold="123.45"))
+            self.add_to_basket("100.00")
+            html = self.basket_page().content.decode()
+            self.assertEqual(self.message(html), missing("23.45", threshold="123.45"))
+            self.assertNotIn("250", self.message(html))
+        # po wyjściu z patcha wraca rzeczywisty próg 250 zł
+        self.assertEqual(self.message(self.basket_page().content.decode()), missing("150.00"))
 
     def test_expected_text_uses_project_number_format(self):
         # en-us: separator dziesiętny "."; wartość wynika z LANGUAGE_CODE, nie jest wpisana na sztywno w szablonie
         self.assertEqual(settings.LANGUAGE_CODE, "en-us")
-        self.assertEqual(missing("50.00"), "Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.")
+        self.assertEqual(
+            missing("50.00"),
+            "Darmowa dostawa od 250.00 zł. Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.",
+        )
@@ -113,24 +174,39 @@
 class AjaxMessageTests(FreeShippingMessageTestCase):
     def test_ajax_below_to_above_threshold(self):
         self.add_to_basket("150.00")
-        self.assertEqual(self.message(self.basket_page().content.decode()), missing("50.00"))
+        self.assertEqual(self.message(self.basket_page().content.decode()), missing("100.00"))
         content_html = self.ajax_update(quantity=2)  # 300.00 zł
-        self.assertEqual(self.message(content_html), ACHIEVED)
+        self.assertEqual(self.message(content_html), achieved())
 
     def test_ajax_above_to_below_threshold(self):
         self.add_to_basket("150.00", quantity=2)
-        self.assertEqual(self.message(self.basket_page().content.decode()), ACHIEVED)
+        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
         content_html = self.ajax_update(quantity=1)  # 150.00 zł
+        self.assertEqual(self.message(content_html), missing("100.00"))
+
+    def test_ajax_200_to_250_reaches_threshold(self):
+        self.add_to_basket("150.00")
+        self.add_to_basket("50.00")
+        self.assertEqual(self.message(self.basket_page().content.decode()), missing("50.00"))
+        content_html = self.ajax_update(quantities={"Produkt 50.00": 2})  # 150 + 2 × 50 = 250.00 zł
+        self.assertEqual(self.message(content_html), achieved())
+        self.assertEqual(self.threshold_text(content_html), "Darmowa dostawa od 250.00 zł.")
+
+    def test_ajax_250_to_200_falls_below_threshold(self):
+        self.add_to_basket("150.00")
+        self.add_to_basket("50.00", quantity=2)
+        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
+        content_html = self.ajax_update(quantities={"Produkt 50.00": 1})  # 200.00 zł
         self.assertEqual(self.message(content_html), missing("50.00"))
 
     def test_ajax_remove_last_product(self):
         self.add_to_basket("250.00")
         content_html = self.ajax_update(delete=True)
-        self.assertEqual(self.message(content_html), missing("200.00"))
+        self.assertEqual(self.message(content_html), missing("250.00"))
         self.assertNotIn('id="basket_formset"', content_html)
         self.assertTrue(self.basket_page().wsgi_request.basket.is_empty)
 
     def test_full_page_after_ajax_shows_single_current_message(self):
         self.add_to_basket("150.00")
         self.ajax_update(quantity=2)
-        self.assertEqual(self.message(self.basket_page().content.decode()), ACHIEVED)
+        self.assertEqual(self.message(self.basket_page().content.decode()), achieved())
```

## 6. Wyniki wszystkich testów automatycznych

`python manage.py test mini_shop -v 2`. Pełny przebieg jest w `wyniki_lab4\E6_wynik_testow.txt`; poniżej pominąłem linie tworzenia bazy testowej i ostrzeżenie Whoosh.

```
Found 54 test(s).
test_ajax_200_to_250_reaches_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_200_to_250_reaches_threshold) ... ok
test_ajax_250_to_200_falls_below_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_250_to_200_falls_below_threshold) ... ok
test_ajax_above_to_below_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_above_to_below_threshold) ... ok
test_ajax_below_to_above_threshold (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_below_to_above_threshold) ... ok
test_ajax_remove_last_product (mini_shop.test_free_shipping_message.AjaxMessageTests.test_ajax_remove_last_product) ... ok
test_full_page_after_ajax_shows_single_current_message (mini_shop.test_free_shipping_message.AjaxMessageTests.test_full_page_after_ajax_shows_single_current_message) ... ok
test_expected_text_uses_project_number_format (mini_shop.test_free_shipping_message.FullPageMessageTests.test_expected_text_uses_project_number_format) ... ok
test_local_basket_content_partial_used (mini_shop.test_free_shipping_message.FullPageMessageTests.test_local_basket_content_partial_used) ... ok
test_message_rendered_by_basket_html_not_partial (mini_shop.test_free_shipping_message.FullPageMessageTests.test_message_rendered_by_basket_html_not_partial) ... ok
test_no_message_on_catalogue (mini_shop.test_free_shipping_message.FullPageMessageTests.test_no_message_on_catalogue) ... ok
test_threshold_value_comes_from_context_processor (mini_shop.test_free_shipping_message.FullPageMessageTests.test_threshold_value_comes_from_context_processor) ... ok
test_threshold_visible_after_reaching_threshold (mini_shop.test_free_shipping_message.FullPageMessageTests.test_threshold_visible_after_reaching_threshold) ... ok
test_threshold_visible_below_threshold (mini_shop.test_free_shipping_message.FullPageMessageTests.test_threshold_visible_below_threshold) ... ok
test_threshold_visible_in_empty_basket (mini_shop.test_free_shipping_message.FullPageMessageTests.test_threshold_visible_in_empty_basket) ... ok
test_total_0_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_0_00) ... ok
test_total_150_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_150_00) ... ok
test_total_199_99 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_199_99) ... ok
test_total_200_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_200_00) ... ok
test_total_249_99 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_249_99) ... ok
test_total_250_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_250_00) ... ok
test_total_250_01 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_250_01) ... ok
test_total_300_00 (mini_shop.test_free_shipping_message.FullPageMessageTests.test_total_300_00) ... ok
test_basket_150_below_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_150_below_threshold) ... ok
test_basket_200_below_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_200_below_threshold) ... ok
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
test_threshold_is_250 (mini_shop.tests.DeliveryProgressTests.test_threshold_is_250) ... ok
test_total_0_00 (mini_shop.tests.DeliveryProgressTests.test_total_0_00) ... ok
test_total_150_00 (mini_shop.tests.DeliveryProgressTests.test_total_150_00) ... ok
test_total_199_99 (mini_shop.tests.DeliveryProgressTests.test_total_199_99) ... ok
test_total_200_00 (mini_shop.tests.DeliveryProgressTests.test_total_200_00) ... ok
test_total_249_99 (mini_shop.tests.DeliveryProgressTests.test_total_249_99) ... ok
test_total_250_00 (mini_shop.tests.DeliveryProgressTests.test_total_250_00) ... ok
test_total_250_01 (mini_shop.tests.DeliveryProgressTests.test_total_250_01) ... ok
test_total_2999_00 (mini_shop.tests.DeliveryProgressTests.test_total_2999_00) ... ok
test_total_300_00 (mini_shop.tests.DeliveryProgressTests.test_total_300_00) ... ok
test_total_incl_tax_none (mini_shop.tests.DeliveryProgressTests.test_total_incl_tax_none) ... ok

----------------------------------------------------------------------
Ran 54 tests in 2.906s

OK
```
(kod wyjścia 0, 0 × `FAIL:`/`ERROR:`). Przebieg na zrzucie 38: `Ran 54 tests in 0.956s`, `OK`.

## 7. Testy funkcjonalne T09–T19 w przeglądarce

### 7.1 Metoda

- Osobny skrypt: `automatyzacja\lab4_testy_funkcjonalne_E6.py`. Korzysta z funkcji skryptu E5 bez ich zmiany; skrypt E5, jego wyniki JSON i zrzuty 19–28 mają niezmienione sumy SHA-256.
- Sklep: `runserver 127.0.0.1:8052 --noreload` na roboczej bazie. Przeglądarka: zainstalowany Google Chrome z oknem, sterowany przez Playwright z `.venv` LAB3.
- Produkty: istniejące „Mysz komputerowa” (id 7, 150 zł) i „Podkładka pod mysz” (id 8, 50 zł), bez zmian i bez nowych produktów.
- Każdy przypadek sprawdza: zawartość koszyka (nazwy i ilości z formularza), „Cart total” z `#basket_totals`, pełny widoczny tekst `#free-shipping-progress`, tekst `<strong>` równy „Darmowa dostawa od 250.00 zł.”, dokładnie 1 komunikat, 0 × HTTP ≥ 500 i 0 wyjątków JavaScript.
- AJAX dodatkowo sprawdza: odpowiedź 200, `application/json`, nagłówek `X-Requested-With: XMLHttpRequest`, 1 komunikat w `content_html` oraz brak pełnego przeładowania (zachowany znacznik JS).
- Wyniki maszynowe: `C:\lab4 ecommerce\wyniki_lab4\E6_testy_funkcjonalne.json`.

### 7.2 Tabela T09–T19 (do sprawozdania)

Kwoty w formacie projektu (`en-us`, kropka dziesiętna).

| ID | Dane wejściowe | Oczekiwany rezultat | Rzeczywista zawartość | Rzeczywista wartość | Rzeczywisty komunikat | Próg widoczny | Liczba kom. | HTTP 500 | Wyjątki JS | AJAX | Status | Zrzut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T09 | pusty koszyk | brakuje 250 zł | pusty | 0.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 250.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | — | **PASS** | 31 |
| T10 | 1 × podkładka | brakuje 200 zł | Podkładka pod mysz × 1 | PLN50.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | — | **PASS** | — |
| T11 | 1 × mysz | brakuje 100 zł | Mysz komputerowa × 1 | PLN150.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 100.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | — | **PASS** | 32 |
| T12 | 1 × mysz + 1 × podkładka | brakuje 50 zł | Mysz × 1, Podkładka × 1 | PLN200.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | — | **PASS** | 33 |
| T13 | 1 × mysz + 2 × podkładka | darmowa dostawa | Mysz × 1, Podkładka × 2 | PLN250.00 | **Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa. | tak | 1 | 0 | 0 | — | **PASS** | 34 |
| T14 | 2 × mysz | darmowa dostawa | Mysz × 2 | PLN300.00 | **Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa. | tak | 1 | 0 | 0 | — | **PASS** | 35 |
| T15 | AJAX: mysz 1 → 2 (Update) | 150 → 300 zł, osiągnięcie progu | Mysz × 2 | PLN300.00 | **Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa. | tak | 1 | 0 | 0 | 200, JSON, XHR, bez przeładowania | **PASS** | — |
| T16 | AJAX: mysz 2 → 1 (Update) | 300 → 150 zł, brakuje 100 zł | Mysz × 1 | PLN150.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 100.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | 200, JSON, XHR, bez przeładowania | **PASS** | — |
| T17 | AJAX: usunięcie myszy (Remove) | 150 → 0 zł, brakuje 250 zł | pusty | 0.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 250.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | 200, JSON, XHR, bez przeładowania | **PASS** | — |
| T18 | AJAX: podkładka 1 → 2 (Update) | 200 → 250 zł, osiągnięcie progu | Mysz × 1, Podkładka × 2 | PLN250.00 | **Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa. | tak | 1 | 0 | 0 | 200, JSON, XHR, bez przeładowania | **PASS** | 36 |
| T19 | AJAX: podkładka 2 → 1 (Update) | 250 → 200 zł, brakuje 50 zł | Mysz × 1, Podkładka × 1 | PLN200.00 | **Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę. | tak | 1 | 0 | 0 | 200, JSON, XHR, bez przeładowania | **PASS** | 37 |

**Wynik: 11/11 PASS.** Rzeczywiste wyjście skryptu (kod wyjścia 0):

```
LAB3: {'status': 200, 'naglowek_LAB3': True, 'sekcja_atrybutow': True, 'atrybuty': ['Model', 'Okres gwarancji', 'Producent', 'Kraj produkcji'], 'komunikat_poza_koszykiem': 0, 'http500': [], 'js_errors': [], 'katalog_komunikat': 0}
T09: PASS | koszyk=[] | suma=0.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 250.00 zł, aby otrzymać darmową dostawę.'
T10: PASS | koszyk=[['Podkładka pod mysz', 1]] | suma=50.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.'
T11: PASS | koszyk=[['Mysz komputerowa', 1]] | suma=150.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 100.00 zł, aby otrzymać darmową dostawę.'
T12: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 1]] | suma=200.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.'
T13: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 2]] | suma=250.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Gratulacje! Przysługuje Ci darmowa dostawa.'
T14: PASS | koszyk=[['Mysz komputerowa', 2]] | suma=300.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Gratulacje! Przysługuje Ci darmowa dostawa.'
  AJAX T15: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=150.00
T15: PASS | koszyk=[['Mysz komputerowa', 2]] | suma=300.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Gratulacje! Przysługuje Ci darmowa dostawa.'
  AJAX T16: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=300.00
T16: PASS | koszyk=[['Mysz komputerowa', 1]] | suma=150.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 100.00 zł, aby otrzymać darmową dostawę.'
  AJAX T17: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=150.00
T17: PASS | koszyk=[] | suma=0.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 250.00 zł, aby otrzymać darmową dostawę.'
  AJAX T18: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=200.00
T18: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 2]] | suma=250.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Gratulacje! Przysługuje Ci darmowa dostawa.'
  AJAX T19: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=250.00
T19: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 1]] | suma=200.00 | komunikat x1: 'Darmowa dostawa od 250.00 zł. Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.'
PASS 11/11; wyniki: C:\lab4 ecommerce\wyniki_lab4\E6_testy_funkcjonalne.json
```

Log serwera: 0 odpowiedzi 5xx, 0 `Traceback`/`Exception`. `POST /basket/ 200` × 5 (T15–T19, AJAX), `POST /basket/add/7/` × 7 i `/basket/add/8/` × 5 (302). Wszystkie 64 odpowiedzi 404 dotyczą `/media/cache/…` (miniatury, znany problem, decyzja architekta: nie naprawiać).

## 8. Porównanie E5 (próg 200 zł) i E6 (próg 250 zł)

Na podstawie rzeczywistych wyników z `E5_testy_funkcjonalne.json` (T01–T05) i `E6_testy_funkcjonalne.json` (T09, T11–T14). W obu etapach ten sam koszyk i te same produkty.

| Wartość koszyka | Zawartość | Wynik E5 – próg 200 zł | Wynik E6 – próg 250 zł |
|---|---|---|---|
| 0 zł | pusty | „Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.” (T01 PASS) | „**Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 250.00 zł, aby otrzymać darmową dostawę.” (T09 PASS) |
| 150 zł | 1 × mysz | „Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.” (T02 PASS) | „**Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 100.00 zł, aby otrzymać darmową dostawę.” (T11 PASS) |
| **200 zł** | 1 × mysz + 1 × podkładka | **„Gratulacje! Przysługuje Ci darmowa dostawa.”** (T03 PASS) | **„Darmowa dostawa od 250.00 zł. Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.”** (T12 PASS) |
| 250 zł | 1 × mysz + 2 × podkładka | „Gratulacje! Przysługuje Ci darmowa dostawa.” (T04 PASS) | „**Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa.” (T13 PASS) |
| 300 zł | 2 × mysz | „Gratulacje! Przysługuje Ci darmowa dostawa.” (T05 PASS) | „**Darmowa dostawa od 250.00 zł.** Gratulacje! Przysługuje Ci darmowa dostawa.” (T14 PASS) |

**Kluczowy przypadek 200 zł:** przy progu 200 zł koszyk za 200 zł osiągał próg (T03, zrzut 22). Po samodzielnej modyfikacji ten sam koszyk wymaga dokupienia produktów za 50.00 zł (T12, zrzut 33). Dodanie drugiej podkładki (T18, AJAX 200 → 250, zrzut 36) daje darmową dostawę, a jej usunięcie (T19, 250 → 200, zrzut 37) przywraca komunikat „Dodaj jeszcze 50.00 zł”.

## 9. Końcowa kontrola techniczna

Pełny zapis: `wyniki_lab4\E6_kontrola_django.txt`.

| Polecenie / kontrola | Wynik |
|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).`, exit 0 |
| `python manage.py test mini_shop -v 2` | `Ran 54 tests … OK`, exit 0 |
| `python manage.py makemigrations --check --dry-run` | `No changes detected`, exit 0 |
| `python manage.py showmigrations --plan` | exit 0; 157 pozycji, zastosowane `[X]` 157, niezastosowane `[ ]` **0** |
| końcowy próg | `FREE_SHIPPING_THRESHOLD = Decimal("250.00")` (zrzuty 29 i 39) |
| `settings.py`, `urls.py` | SHA-256 bez zmian (`ade22d8f…`, `9b6be9ef…`) |
| `basket.html`, `basket_content.html`, `detail.html` | SHA-256 bez zmian względem E4 (`344981ba…`, `602ead6c…`, `e3df1c3a…`) |
| obsługa AJAX | testy automatyczne (6 testów AJAX) i przeglądarkowe T15–T19: 200/JSON/XHR, bez przeładowania, 1 komunikat |
| istniejące produkty | tabele `catalogue_*` i `partner_*` identyczne przed E6 i po E6 (8 produktów, 7 stockrecordów, ceny i stany bez zmian) |
| projekt źródłowy LAB3 | MD5 wszystkich plików i `git status` identyczne ze stanem sprzed E1 |
| materiały E1–E5 | zrzuty 01–28, `E5_testy_funkcjonalne.json` i skrypt E5 bez zmian (SHA-256); raporty E0–E5 zachowane |

## 10. Regresja LAB1–LAB3

| Kontrola | Wynik |
|---|---|
| Testy automatyczne `Lab3RegressionTests` (szablon `detail.html` z projektu, sekcja atrybutów, napis LAB3) | 3/3 ok |
| `ShopPagesTests` (katalog, oferty, logowanie, wyszukiwarka 200; strona główna → katalog; dashboard wymaga logowania) | 3/3 ok |
| Przeglądarka: `/catalogue/laptop-lenovo-thinkbook_1/` | 200; „Mój  szablon details nadpisany”; „Informacje o produkcie” z atrybutami Model, Okres gwarancji, Producent, Kraj produkcji; 0 × HTTP 500, 0 wyjątków JS |
| Przeglądarka: komunikat poza koszykiem | strona produktu: 0 × `#free-shipping-progress`; katalog: 0 |
| Testy rejestracji context processora i nadpisania szablonu koszyka (E2/E3) | wszystkie ok |

## 11. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `mini-shop/mini_shop/context_processors.py` | zmodyfikowany: stała 200.00 → 250.00 |
| `mini-shop/templates/oscar/basket/partials/free_shipping_progress.html` | zmodyfikowany: +4 linie (informacja o progu) |
| `mini-shop/mini_shop/tests.py` | zmodyfikowany: oczekiwane wartości dla 250, +3 testy |
| `mini-shop/mini_shop/test_integration.py` | zmodyfikowany: oczekiwane wartości dla 250, +1 test |
| `mini-shop/mini_shop/test_free_shipping_message.py` | zmodyfikowany: tekst z progiem, wartości dla 250, +9 testów |
| `automatyzacja/lab4_testy_funkcjonalne_E6.py` | utworzony (T09–T19, zrzuty 31–37) |
| `automatyzacja/lab4_zrzuty.ps1` | zmodyfikowany: etap `E6` (zrzuty 29, 30, 38, 39); podgląd plików przeniesiony do części wspólnej (E4 i E6) |
| `wyniki_lab4/E5_prog200/` | utworzony: kopia testów, kodu i wyników dla progu 200 zł |
| `wyniki_lab4/E6_testy_funkcjonalne.json` | utworzony |
| `wyniki_lab4/E6_wynik_testow.txt`, `wyniki_lab4/E6_kontrola_django.txt` | utworzone (pełne wyjścia poleceń) |
| `zrzuty_lab4/29…39_*.png` | utworzone (11 plików) |
| `mini-shop/db.sqlite3` | zmieniony przez testy w przeglądarce (pkt 13) |
| `E6_REPORT.md` | utworzony |

Niezmienione: `settings.py`, `urls.py`, `basket.html`, `basket_content.html`, `detail.html`, JavaScript Oscara, produkty, `.venv`, projekt LAB3, raporty E0–E5, zrzuty 01–28, wyniki i skrypt E5.

## 12. Materiał dowodowy

Wszystkie zrzuty obejrzałem i są czytelne. Zrzuty 29, 30, 38 i 39 to okna konsoli, a 31–37 to okno Chrome (Win32 `PrintWindow`).

| Plik | Zawartość |
|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\29_context_processor_250.png` | `context_processors.py` linie 1–19, linia 3 `FREE_SHIPPING_THRESHOLD = Decimal("250.00")` wyróżniona |
| `C:\lab4 ecommerce\zrzuty_lab4\30_komunikat_z_progiem.png` | `free_shipping_progress.html` linie 1–13, blok `<strong>` z `{{ free_shipping_threshold\|floatformat:2 }}` wyróżniony |
| `C:\lab4 ecommerce\zrzuty_lab4\31_koszyk_0_prog250.png` | T09: pusty koszyk, „**Darmowa dostawa od 250.00 zł.** Dodaj jeszcze 250.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\32_koszyk_150_prog250.png` | T11: Mysz × 1, Cart total PLN150.00, „…Dodaj jeszcze 100.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\33_koszyk_200_prog250.png` | T12: Mysz × 1 + Podkładka × 1, PLN200.00, „…Dodaj jeszcze 50.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\34_koszyk_250_prog250.png` | T13: Mysz × 1 + Podkładka × 2, PLN250.00, „…Gratulacje! Przysługuje Ci darmowa dostawa.” |
| `C:\lab4 ecommerce\zrzuty_lab4\35_koszyk_300_prog250.png` | T14: Mysz × 2, PLN300.00, „…Gratulacje!…” |
| `C:\lab4 ecommerce\zrzuty_lab4\36_ajax_200_250.png` | T18: po AJAX „Your cart total is now PLN250.00”, Podkładka × 2, „…Gratulacje!…” |
| `C:\lab4 ecommerce\zrzuty_lab4\37_ajax_250_200.png` | T19: po AJAX „Your cart total is now PLN200.00”, Podkładka × 1, „…Dodaj jeszcze 50.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\38_testy_regresji_E6.png` | wszystkie 54 testy `ok` od „Found 54 test(s)”, `Ran 54 tests in 0.956s`, `OK` |
| `C:\lab4 ecommerce\zrzuty_lab4\39_kontrola_django_E6.png` | `check` (exit 0), `makemigrations --check --dry-run` → `No changes detected`, `showmigrations --plan`: 157/157 zastosowanych, 0 niezastosowanych; linia stałej z wartością 250.00 |

## 13. Zmiany w roboczej bazie danych podczas E6

Testy w przeglądarce dodały 7 anonimowych koszyków Open (id 14–20): T10–T14 oraz dwie sekwencje AJAX (T15–T17 i T18–T19). T09 nie tworzy koszyka.
Zmieniły się też liczniki analityki Oscara: produkt 1 – 29 wyświetleń (kontrola LAB3), produkty 7 i 8 – wyświetlenia i dodania do koszyka (27/13 i 16/8).
Produkty, stockrecordy (ceny i stany: 150/20 i 50/20, istniejące bez zmian), atrybuty i zamówienia (2) pozostały bez zmian. Nowych produktów nie tworzyłem.

## 14. Znane ograniczenia

1. **Format liczb `250.00`** (kropka) wynika z `LANGUAGE_CODE = 'en-us'`; zgodnie z decyzją architekta pozostaje bez zmian.
2. **404 miniatur `/media/cache/…`** – istniejący problem (`urls.py` nie serwuje mediów), którego zgodnie z decyzją architekta nie naprawiałem. Raportuję go osobno od błędów funkcjonalnych.
3. **Mechanizm naliczania dostawy Oscara jest niezmieniony** (`Free shipping`, PLN0.00 przy każdej wartości koszyka). Komunikat ma charakter informacyjny: próg 250 zł steruje komunikatem, a nie kosztem dostawy. Taki jest zakres instrukcji.
4. **Próg jest stałą w kodzie**, zgodnie z poleceniem bez parametrów konfiguracyjnych. Jego zmiana wymaga edycji `context_processors.py`; szablon pobiera wartość automatycznie, co potwierdza test dynamiczny.
5. **Zrzut 38** wymagał czcionki konsoli 14 px (ustawionej w samym oknie przez `SetCurrentConsoleFontEx`), aby w jednym kadrze zmieściły się wszystkie 54 testy. Pierwsza wersja z czcionką 16 px ucinała 3 górne testy; została zastąpiona. Wyjście jest przefiltrowane wyłącznie z linii `Applying … OK` tworzenia bazy testowej, tak jak w E4/E5.
6. **Końce linii:** wszystkie pliki projektu mają CRLF. Podczas edycji `test_free_shipping_message.py` chwilowo zapisałem go z LF i przywróciłem CRLF; SHA-256 jest identyczne z wersją, dla której wykonano testy i zrzuty. Diffy w raporcie wygenerowano z `--strip-trailing-cr`.
7. Interpreter jest współdzielony z projektem LAB3; slug „podku0142adka-pod-mysz” (brak `unidecode`) jest kosmetyczny (z E5).
8. Ostrzeżenie `Whoosh does not handle query faceting.` jest zaakceptowanym ograniczeniem.

## 15. Ocena gotowości do końcowego sprawozdania

**Gotowy.** Oba wymagania samodzielnej modyfikacji są zrealizowane: próg wynosi 250 zł, a komunikat zawiera informację „Darmowa dostawa od 250.00 zł.” pobieraną dynamicznie ze zmiennej `free_shipping_threshold`.
- Testy automatyczne: 54/54 (41 zaktualizowanych dotychczasowych + 13 nowych); audyt wykazał 20 asercji zależnych od starego progu, wszystkie zaktualizowane.
- Testy w przeglądarce: T09–T19 11/11 PASS, w tym AJAX 200 ↔ 250 zł.
- Kontrola Django: bez błędów, bez wymaganych i bez niezastosowanych migracji.
- LAB1–LAB3, produkty i projekt źródłowy: nienaruszone.

Materiały do sprawozdania: raporty `E0_REPORT.md`–`E6_REPORT.md`, zrzuty `zrzuty_lab4/01–39`, wyniki maszynowe `wyniki_lab4/` (E5, E6, kopia dla progu 200 zł) oraz tabele T01–T08 (E5), T09–T19 i porównanie E5/E6 (ten raport).
Zgodnie z ograniczeniami nie przygotowałem sprawozdania DOCX i nie rozpoczynałem E7.
