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
from django.template.loader import get_template
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.module_loading import import_string
from haystack import connections as haystack_connections

from oscar.apps.catalogue.models import Product, ProductAttribute, ProductClass
from oscar.apps.partner.models import Partner, StockRecord

from mini_shop.context_processors import delivery_progress

PROCESSOR = "mini_shop.context_processors.delivery_progress"
KEYS = ("free_shipping_remaining", "free_shipping_achieved", "free_shipping_threshold")
LOCAL_BASKET_TEMPLATE = settings.BASE_DIR / "templates" / "oscar" / "basket" / "basket.html"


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


class BasketTemplateOverrideTests(SimpleTestCase):
    def test_loader_resolves_local_basket_template(self):
        template = get_template("oscar/basket/basket.html")
        self.assertEqual(Path(template.origin.name), LOCAL_BASKET_TEMPLATE)
        self.assertTrue(LOCAL_BASKET_TEMPLATE.is_file())


class EmptyBasketPageTests(ShopTestCase):
    def setUp(self):
        self.response = self.client.get(reverse("basket:summary"))

    def test_basket_page_available(self):
        self.assertEqual(self.response.status_code, 200)
        self.assertTemplateUsed(self.response, "oscar/basket/basket.html")

    def test_basket_page_renders_local_template(self):
        basket = next(t for t in self.response.templates if t.name == "oscar/basket/basket.html")
        self.assertEqual(Path(basket.origin.name), LOCAL_BASKET_TEMPLATE)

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
        self.assertEqual(context["free_shipping_remaining"], Decimal("250.00"))
        self.assertIsInstance(context["free_shipping_remaining"], Decimal)
        self.assertIs(context["free_shipping_achieved"], False)
        self.assertEqual(context["free_shipping_threshold"], Decimal("250.00"))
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
        self.assertEqual(context["free_shipping_remaining"], Decimal("100.00"))
        self.assertIs(context["free_shipping_achieved"], False)

    def test_basket_200_below_threshold(self):
        # E6: koszyk 200 zł osiągał próg 200 zł, przy progu 250 zł brakuje 50 zł
        context = self.add_and_get_context("200.00")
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
