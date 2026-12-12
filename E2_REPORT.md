# E2 – Rejestracja i integracja context processora

Data: 2026-12-12. Projekt: `C:\lab4 ecommerce\mini-shop`.
Interpreter: `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` (bez zmian, bez instalacji).
Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń.

## 1. Wykonana modyfikacja

W `mini_shop/settings.py`, w `TEMPLATES[0]['OPTIONS']['context_processors']`, dopisałem na końcu listy jeden wpis:
`'mini_shop.context_processors.delivery_progress'`. Pozostałe 7 wpisów i reszta konfiguracji nie zmieniły się.
Implementacja context processora jest identyczna jak w E1.

Weryfikacja jednokrotnej rejestracji (`manage.py shell`):

```
liczba processorow: 8
wystapienia delivery_progress: 1
zaladowane przez silnik: ['oscar.core.context_processors.metadata', 'mini_shop.context_processors.delivery_progress']
```

`grep -c "mini_shop.context_processors.delivery_progress" mini_shop/settings.py` → `1`.

## 2. Różnica w settings.py

```diff
--- mini_shop/settings.py (przed E2)
+++ mini_shop/settings.py (po E2)
@@ -116,6 +116,7 @@
                 'oscar.apps.checkout.context_processors.checkout',
                 'oscar.apps.communication.notifications.context_processors.notifications',
                 'oscar.core.context_processors.metadata',
+                'mini_shop.context_processors.delivery_progress',
             ],
         },
     },
```

Diff obejmuje tylko tę jedną dodaną linię (`diff -u` kopii zapasowej sprzed zmiany z plikiem po zmianie).

## 3. Kontrola konfiguracji

| Polecenie | Wynik | Kod wyjścia |
|---|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).` | 0 |
| `python manage.py makemigrations --check --dry-run` | `No changes detected` | 0 |
| `python manage.py test mini_shop -v 2` | `Ran 26 tests … OK` (10 jednostkowych z E1 + 16 integracyjnych) | 0 |

Bezpośrednio po zmianie w `settings.py`, przed dodaniem testów integracyjnych, `test mini_shop` dał `Ran 10 tests … OK`, czyli testy z E1 nie wykazały regresji.

## 4. Testy integracyjne – założenia

Plik: `mini-shop/mini_shop/test_integration.py` (uruchamiany razem z `tests.py` przez `manage.py test mini_shop`).

- Żądania wysyła klient testowy Django (`self.client`), więc przechodzą przez pełny stos `MIDDLEWARE`, w tym `oscar.apps.basket.middleware.BasketMiddleware`, oraz przez prawdziwe widoki Oscara i silnik szablonów Django.
- `response.context` to kontekst faktycznie wyrenderowanego szablonu, łącznie ze zmiennymi z context processorów.
- `TestCase` działa na bazie testowej Django (`file:memorydb_default?mode=memory&cache=shared`, tworzona przez migracje i niszczona po testach). Produkty testowe powstają wyłącznie w tej bazie.
- Izolacja Haystack/Whoosh: na czas testów odłączam `RealtimeSignalProcessor`, żeby produkty testowe nie trafiły do roboczego indeksu. `HAYSTACK_CONNECTIONS` przełączam na tymczasowy, pusty indeks, który po testach jest usuwany.
- Dowód, że zmienne dostarcza mechanizm context processorów, a nie widok: `test_variables_come_from_context_processor` renderuje ten sam widok koszyka z listą processorów **bez** `delivery_progress` i sprawdza, że zmiennych wtedy nie ma.

Mapowanie wymagań na testy:

| Wymaganie | Testy |
|---|---|
| import zarejestrowanego processora | `test_registered_exactly_once`, `test_all_registered_processors_import`, `test_template_engine_loaded_processor` |
| dostępność strony koszyka | `test_basket_page_available` (200, szablon `oscar/basket/basket.html`) |
| BasketMiddleware | `test_basket_middleware_attached_empty_basket` (`request.basket` pusty, `total_incl_tax = 0.00`) |
| trzy zmienne w kontekście | `test_rendered_context_contains_all_three_variables` |
| wartości dla pustego koszyka | `test_empty_basket_values` (200.00 / False / 200.00, typ `Decimal`) |
| przekazywanie przez mechanizm Django | `test_variables_come_from_context_processor`, dodatkowo `BasketWithProductTests` (rzeczywisty koszyk 150 zł → 50.00/False, 250 zł → 0.00/True) |
| pozostałe strony sklepu | `test_pages_available_and_have_variables` (katalog, oferty, logowanie, wyszukiwarka: 200 + zmienne), `test_homepage_redirects_to_catalogue`, `test_dashboard_requires_login` |
| brak regresji LAB3 | `test_product_page_uses_project_template` (szablon z `mini-shop/templates`), `test_product_attributes_section` („Informacje o produkcie” + atrybuty), `test_local_detail_modification_kept` („Mój  szablon details nadpisany”) |

## 5. Kod nowych testów

`mini-shop/mini_shop/test_integration.py`:

```python
"""LAB4 E2: testy integracyjne context processora delivery_progress.

Żądania przechodzą przez pełny stos middleware (w tym BasketMiddleware Oscara)
i prawdziwy silnik szablonów Django. TestCase działa na bazie testowej Django
(SQLite w pamięci), a robocza baza sklepu nie jest używana.
Uruchomienie: python manage.py test mini_shop -v 2
"""
import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.template import engines
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.module_loading import import_string
from haystack import connections as haystack_connections

from oscar.apps.catalogue.models import Product, ProductAttribute, ProductClass
from oscar.apps.partner.models import Partner, StockRecord

from mini_shop.context_processors import delivery_progress

PROCESSOR = "mini_shop.context_processors.delivery_progress"
KEYS = ("free_shipping_remaining", "free_shipping_achieved", "free_shipping_threshold")


class ShopTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Haystack (RealtimeSignalProcessor) zapisałby testowe produkty do roboczego indeksu Whoosh
        cls.signal_processor = apps.get_app_config("haystack").signal_processor
        cls.signal_processor.teardown()
        # katalog i wyszukiwarka czytają tymczasowy, pusty indeks zamiast roboczego whoosh_index
        cls.index_dir = tempfile.mkdtemp(prefix="lab4_whoosh_")
        cls.haystack_override = override_settings(HAYSTACK_CONNECTIONS={
            "default": dict(settings.HAYSTACK_CONNECTIONS["default"], PATH=cls.index_dir)
        })
        cls.haystack_override.enable()
        haystack_connections.reload("default")

    @classmethod
    def tearDownClass(cls):
        cls.haystack_override.disable()
        haystack_connections.reload("default")
        shutil.rmtree(cls.index_dir, ignore_errors=True)
        cls.signal_processor.setup()
        super().tearDownClass()

    @staticmethod
    def create_product(title, price, product_class=None):
        product_class = product_class or ProductClass.objects.create(name="Laptop", requires_shipping=True)
        product = Product.objects.create(title=title, product_class=product_class, structure=Product.STANDALONE)
        partner, _ = Partner.objects.get_or_create(name="TechShop")
        StockRecord.objects.create(
            product=product, partner=partner, partner_sku=f"SKU-{product.pk}",
            price_currency="PLN", price=Decimal(price), num_in_stock=10,
        )
        return product


class ContextProcessorRegistrationTests(TestCase):
    def test_registered_exactly_once(self):
        processors = settings.TEMPLATES[0]["OPTIONS"]["context_processors"]
        self.assertEqual(processors.count(PROCESSOR), 1)

    def test_all_registered_processors_import(self):
        for path in settings.TEMPLATES[0]["OPTIONS"]["context_processors"]:
            with self.subTest(path=path):
                self.assertTrue(callable(import_string(path)))
        self.assertIs(import_string(PROCESSOR), delivery_progress)

    def test_template_engine_loaded_processor(self):
        engine = engines["django"].engine
        self.assertEqual(engine.template_context_processors.count(delivery_progress), 1)


class EmptyBasketPageTests(ShopTestCase):
    def setUp(self):
        self.response = self.client.get(reverse("basket:summary"))

    def test_basket_page_available(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTemplateUsed(self.response, "oscar/basket/basket.html")

    def test_basket_middleware_attached_empty_basket(self):
        basket = self.response.wsgi_request.basket
        self.assertTrue(basket.is_empty)
        self.assertEqual(basket.total_incl_tax, Decimal("0.00"))

    def test_rendered_context_contains_all_three_variables(self):
        for key in KEYS:
            with self.subTest(key=key):
                self.assertIn(key, self.response.context)

    def test_empty_basket_values(self):
        context = self.response.context
        self.assertEqual(context["free_shipping_remaining"], Decimal("200.00"))
        self.assertIsInstance(context["free_shipping_remaining"], Decimal)
        self.assertIs(context["free_shipping_achieved"], False)
        self.assertEqual(context["free_shipping_threshold"], Decimal("200.00"))
        self.assertIsInstance(context["free_shipping_threshold"], Decimal)

    def test_variables_come_from_context_processor(self):
        # Ten sam widok bez zarejestrowanego processora nie dostaje zmiennych,
        # więc pochodzą one z mechanizmu context processorów, a nie z widoku koszyka.
        options = dict(settings.TEMPLATES[0]["OPTIONS"])
        options["context_processors"] = [p for p in options["context_processors"] if p != PROCESSOR]
        templates = [dict(settings.TEMPLATES[0], OPTIONS=options)]
        with override_settings(TEMPLATES=templates):
            response = self.client.get(reverse("basket:summary"))
        self.assertEqual(response.status_code, 200)
        for key in KEYS:
            self.assertNotIn(key, response.context)


class BasketWithProductTests(ShopTestCase):
    """Rzeczywiste dodanie produktu do koszyka (tylko baza testowa)."""

    def add_and_get_context(self, price):
        product = self.create_product(f"Produkt testowy {price}", price)
        response = self.client.post(reverse("basket:add", kwargs={"pk": product.pk}), {"quantity": 1})
        self.assertEqual(response.status_code, 302)
        response = self.client.get(reverse("basket:summary"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.wsgi_request.basket.total_incl_tax, Decimal(price))
        return response.context

    def test_basket_150_below_threshold(self):
        context = self.add_and_get_context("150.00")
        self.assertEqual(context["free_shipping_remaining"], Decimal("50.00"))
        self.assertIs(context["free_shipping_achieved"], False)

    def test_basket_250_above_threshold(self):
        context = self.add_and_get_context("250.00")
        self.assertEqual(context["free_shipping_remaining"], Decimal("0.00"))
        self.assertIs(context["free_shipping_achieved"], True)


class ShopPagesTests(ShopTestCase):
    def test_pages_available_and_have_variables(self):
        for name in ("catalogue:index", "offer:list", "customer:login", "search:search"):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                for key in KEYS:
                    self.assertIn(key, response.context)

    def test_homepage_redirects_to_catalogue(self):
        response = self.client.get("/")
        self.assertRedirects(response, reverse("catalogue:index"), fetch_redirect_response=False)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:index"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("dashboard:login"), response["Location"])


class Lab3RegressionTests(ShopTestCase):
    def setUp(self):
        laptop = ProductClass.objects.create(name="Laptop", requires_shipping=True)
        for name, code in (("Producent", "producent"), ("Okres gwarancji", "okres_gwarancji")):
            ProductAttribute.objects.create(product_class=laptop, name=name, code=code, type=ProductAttribute.TEXT)
        self.product = self.create_product("Laptop testowy", "2999.00", laptop)
        self.product.attr.producent = "Lenovo"
        self.product.attr.okres_gwarancji = "24 miesiące"
        self.product.save()
        self.response = self.client.get(self.product.get_absolute_url())

    def test_product_page_uses_project_template(self):
        self.assertEqual(self.response.status_code, 200)
        detail = next(t for t in self.response.templates if t.name == "oscar/catalogue/detail.html")
        self.assertEqual(Path(detail.origin.name), settings.BASE_DIR / "templates" / "oscar" / "catalogue" / "detail.html")

    def test_product_attributes_section(self):
        self.assertContains(self.response, "Informacje o produkcie")
        for text in ("Producent", "Lenovo", "Okres gwarancji", "24 miesiące"):
            self.assertContains(self.response, text)

    def test_local_detail_modification_kept(self):
        self.assertContains(self.response, "Mój  szablon details nadpisany")
```

Testy jednostkowe z E1 (`mini_shop/tests.py`) pozostały bez zmian.

## 6. Rzeczywiste wyniki wszystkich testów

`python manage.py test mini_shop -v 2`. Pominąłem około 150 linii `Applying …` z tworzenia bazy testowej oraz ostrzeżenie Whoosh opisane w pkt 9.

```
Found 26 test(s).
Creating test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
...
test_basket_150_below_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_150_below_threshold) ... ok
test_basket_250_above_threshold (mini_shop.test_integration.BasketWithProductTests.test_basket_250_above_threshold) ... ok
test_all_registered_processors_import (mini_shop.test_integration.ContextProcessorRegistrationTests.test_all_registered_processors_import) ... ok
test_registered_exactly_once (mini_shop.test_integration.ContextProcessorRegistrationTests.test_registered_exactly_once) ... ok
test_template_engine_loaded_processor (mini_shop.test_integration.ContextProcessorRegistrationTests.test_template_engine_loaded_processor) ... ok
test_basket_middleware_attached_empty_basket (mini_shop.test_integration.EmptyBasketPageTests.test_basket_middleware_attached_empty_basket) ... ok
test_basket_page_available (mini_shop.test_integration.EmptyBasketPageTests.test_basket_page_available) ... ok
test_empty_basket_values (mini_shop.test_integration.EmptyBasketPageTests.test_empty_basket_values) ... ok
test_rendered_context_contains_all_three_variables (mini_shop.test_integration.EmptyBasketPageTests.test_rendered_context_contains_all_three_variables) ... ok
test_variables_come_from_context_processor (mini_shop.test_integration.EmptyBasketPageTests.test_variables_come_from_context_processor) ... ok
test_local_detail_modification_kept (mini_shop.test_integration.Lab3RegressionTests.test_local_detail_modification_kept) ... ok
test_product_attributes_section (mini_shop.test_integration.Lab3RegressionTests.test_product_attributes_section) ... ok
test_product_page_uses_project_template (mini_shop.test_integration.Lab3RegressionTests.test_product_page_uses_project_template) ... ok
test_dashboard_requires_login (mini_shop.test_integration.ShopPagesTests.test_dashboard_requires_login) ... ok
test_homepage_redirects_to_catalogue (mini_shop.test_integration.ShopPagesTests.test_homepage_redirects_to_catalogue) ... ok
test_pages_available_and_have_variables (mini_shop.test_integration.ShopPagesTests.test_pages_available_and_have_variables) ... ok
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
Ran 26 tests in 0.471s

OK
Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
```
(kod wyjścia 0)

Osobny przebieg na potrzeby zrzutu 05: `python manage.py test mini_shop.test_integration -v 2` → `Ran 16 tests in 0.310s`, `OK`.

## 7. Potwierdzenie dostępności zmiennych w kontekście szablonu

Kontekst wyrenderowanego `oscar/basket/basket.html` dla pustego koszyka (żądanie GET `/basket/` przez middleware i silnik szablonów), sprawdzony w `test_empty_basket_values`:

| Zmienna | Wartość | Typ |
|---|---|---|
| `free_shipping_remaining` | `Decimal("200.00")` | `Decimal` |
| `free_shipping_achieved` | `False` | `bool` |
| `free_shipping_threshold` | `Decimal("200.00")` | `Decimal` |

Zmienne są też dostępne na stronach katalogu, ofert, logowania i wyszukiwarki, bo context processor działa globalnie.
Po wyłączeniu processora zmiennych w kontekście nie ma (`test_variables_come_from_context_processor`).
Rzeczywisty koszyk z produktem 150 zł daje `50.00 / False`, a z produktem 250 zł `0.00 / True`.

## 8. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `mini-shop/mini_shop/settings.py` | zmodyfikowany: +1 linia w `context_processors` |
| `mini-shop/mini_shop/test_integration.py` | utworzony: 16 testów integracyjnych |
| `automatyzacja/lab4_zrzuty.ps1` | zmodyfikowany: parametr `-Etap E1/E2` i zrzuty 04–06 (zrzuty E1 bez zmian) |
| `zrzuty_lab4/04_settings_context_processor.png`, `05_testy_integracyjne.png`, `06_kontrola_konfiguracji.png` | utworzone |
| `E2_REPORT.md` | utworzony |

Niezmienione: `context_processors.py`, `tests.py`, szablon koszyka, mechanizm dostawy, robocza baza `db.sqlite3`, `media/`, `whoosh_index/`.
Dla bazy, `media/` i `whoosh_index/` porównałem sumy MD5 31 plików przed i po wszystkich testach i zrzutach: brak różnic.
Projekt LAB3 też jest nienaruszony (MD5 wszystkich plików oraz `git status` identyczne jak przed E1).

## 9. Materiał dowodowy

Rzeczywiste przechwycenia okien konsoli. Wykonuje je `powershell -ExecutionPolicy Bypass -File automatyzacja\lab4_zrzuty.ps1 -Etap E2`: skrypt otwiera okno conhost z PowerShell, uruchamia w nim polecenie i zapisuje okno przez Win32 `PrintWindow`.
Wszystkie trzy pliki obejrzałem i są czytelne.

| Plik | Zawartość |
|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\04_settings_context_processor.png` | linie 105–123 `settings.py` z numerami; wpis `delivery_progress` (linia 119) wyróżniony na zielono; liczba wystąpień = 1 |
| `C:\lab4 ecommerce\zrzuty_lab4\05_testy_integracyjne.png` | `manage.py test mini_shop.test_integration -v 2`: 16 testów `ok`, `Ran 16 tests in 0.310s`, `OK` |
| `C:\lab4 ecommerce\zrzuty_lab4\06_kontrola_konfiguracji.png` | `manage.py check` i `makemigrations --check --dry-run`, oba z `exit code: 0` |

Zrzuty 01–03 z E1 zostały zachowane bez zmian (daty modyfikacji 09:06).

## 10. Wykryte problemy

1. **Pierwsza wersja testów czytała roboczy indeks Whoosh.** Strony katalogu i wyszukiwarki odpytywały `mini-shop/whoosh_index`, co dawało komunikaty `Object could not be found in database for SearchResult … pk='1'/'2'/'6'`. Samo przełączenie `connections_info` nie pomogło, bo silnik haystack odczytuje `PATH` bezpośrednio z `settings.HAYSTACK_CONNECTIONS`. Poprawiłem to przez `override_settings(HAYSTACK_CONNECTIONS=…)` na tymczasowy indeks i komunikaty zniknęły. Indeks był wtedy tylko odczytywany, a sumy MD5 potwierdzają, że się nie zmienił.
2. **Ostrzeżenie `Warning: Whoosh does not handle query faceting.`** pojawia się w testach stron katalogu i wyszukiwarki. To znane, nieszkodliwe ograniczenie backendu Whoosh, widoczne już w LAB1.
3. Długie nazwy testów w zrzucie 05 zawijają się w oknie konsoli, ale pozostają czytelne.
4. Problemy z E1 nadal obowiązują: interpreter jest współdzielony z LAB3, a ceny produktów w roboczej bazie (min. 2 999 PLN) przekraczają próg 200 zł. W działającym sklepie każdy niepusty koszyk osiąga próg od razu. Stan „brakuje X zł” został pokazany tylko w bazie testowej (`test_basket_150_below_threshold`).

## 11. Gotowość do E3

**Gotowy.** Processor jest zarejestrowany dokładnie raz. `check` i `makemigrations --check` są czyste, a wszystkie 26 testów przechodzi (10 jednostkowych bez regresji, 16 integracyjnych).
Zmienne `free_shipping_remaining`, `free_shipping_achieved` i `free_shipping_threshold` są dostępne w kontekście szablonu koszyka z poprawnymi wartościami.
Zgodnie z ograniczeniami E2 nie modyfikowałem szablonu koszyka, nie zmieniałem mechanizmu dostawy i nie zaczynałem E3.
