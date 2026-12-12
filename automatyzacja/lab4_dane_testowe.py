"""LAB4 E5: powtarzalne utworzenie produktów testowych w roboczej bazie kopii LAB4.

Produkty są identyfikowane parą (partner TechShop, SKU), więc ponowne uruchomienie
nie tworzy duplikatów: istniejący produkt zostaje bez zmian albo dostaje cenę/stan
z tabeli poniżej. Istniejących produktów skrypt nie dotyka. Zamówień nie tworzy.
Zapis produktu aktualizuje indeks Whoosh (RealtimeSignalProcessor), więc produkty
pojawiają się w katalogu.

Uruchomienie (z katalogu C:\\lab4 ecommerce):
  "<venv LAB3>\\Scripts\\python.exe" automatyzacja\\lab4_dane_testowe.py
"""
import os
import sys
from decimal import Decimal
from pathlib import Path

SHOP = Path(__file__).resolve().parent.parent / "mini-shop"
sys.path.insert(0, str(SHOP))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mini_shop.settings")

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402
from oscar.core.loading import get_class, get_model  # noqa: E402

Product = get_model("catalogue", "Product")
ProductClass = get_model("catalogue", "ProductClass")
Partner = get_model("partner", "Partner")
StockRecord = get_model("partner", "StockRecord")
Selector = get_class("partner.strategy", "Selector")

PARTNER = "TechShop"
PRODUCT_CLASS = "Akcesoria komputerowe"
PRODUCTS = [
    # tytuł, SKU, cena PLN, stan magazynowy
    ("Mysz komputerowa", "LAB4-MOUSE-150", Decimal("150.00"), 20),
    ("Podkładka pod mysz", "LAB4-PAD-50", Decimal("50.00"), 20),
]


def ensure_products():
    partner = Partner.objects.get(name=PARTNER)  # tylko istniejący partner; brak = błąd
    with transaction.atomic():
        product_class, created = ProductClass.objects.get_or_create(
            name=PRODUCT_CLASS, defaults={"requires_shipping": True, "track_stock": True}
        )
        print(f"klasa produktu '{product_class.name}' (id={product_class.pk}): {'utworzono' if created else 'istnieje'}")
        for title, sku, price, stock in PRODUCTS:
            record = StockRecord.objects.select_related("product").filter(partner=partner, partner_sku=sku).first()
            if record is None:
                product = Product.objects.create(
                    title=title, product_class=product_class, structure=Product.STANDALONE, is_public=True
                )
                StockRecord.objects.create(
                    product=product, partner=partner, partner_sku=sku,
                    price_currency="PLN", price=price, num_in_stock=stock,
                )
                status = "utworzono"
            elif (record.price, record.num_in_stock, record.price_currency) != (price, stock, "PLN"):
                record.price, record.num_in_stock, record.price_currency = price, stock, "PLN"
                record.save()
                product, status = record.product, "zaktualizowano cenę/stan"
            else:
                product, status = record.product, "bez zmian"
            if status != "bez zmian":
                product.save()  # ponowna indeksacja z ceną i stanem ze stockrecordu
            print(f"{sku}: {status}")


def report():
    strategy = Selector().strategy()
    for title, sku, price, stock in PRODUCTS:
        records = StockRecord.objects.filter(partner__name=PARTNER, partner_sku=sku)
        assert records.count() == 1, f"{sku}: {records.count()} rekordów"
        record = records.get()
        product = record.product
        info = strategy.fetch_for_product(product)
        print(
            f"id={product.pk} | {product.title} | slug={product.slug} | klasa={product.product_class.name} | "
            f"public={product.is_public} | SKU={record.partner_sku} | cena={record.price} {record.price_currency} | "
            f"stan={record.num_in_stock} (zaalokowano {record.num_allocated}) | "
            f"strategia: excl_tax={info.price.excl_tax} incl_tax={info.price.incl_tax} "
            f"tax_known={info.price.is_tax_known} | do koszyka={info.availability.is_available_to_buy} | "
            f"url={product.get_absolute_url()}"
        )
        assert info.price.incl_tax == price and info.availability.is_available_to_buy


if __name__ == "__main__":
    before = Product.objects.count()
    ensure_products()
    print(f"liczba produktów: przed={before} po={Product.objects.count()}")
    report()
