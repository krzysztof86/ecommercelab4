# E5 – Testy funkcjonalne i materiał dowodowy

Data: 2026-12-12. Projekt: `C:\lab4 ecommerce\mini-shop`.
Interpreter: `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` (bez zmian, bez instalacji).
Próg darmowej dostawy: 200,00 zł (bez zmian). Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń i testów.

## 1. Przygotowanie danych testowych

### 1.1 Kopia zapasowa roboczej bazy (przed jakąkolwiek zmianą)

| | |
|---|---|
| Lokalizacja kopii | `C:\lab4 ecommerce\kopie_bazy\db_przed_E5.sqlite3` |
| Metoda | SQLite Online Backup API (`sqlite3.Connection.backup`), źródło otwarte w trybie `mode=ro` |
| Rozmiar | 1 724 416 B |
| `PRAGMA integrity_check` kopii | `ok` |
| Liczności (źródło = kopia) | `catalogue_product` 6 = 6, `partner_stockrecord` 5 = 5, `basket_basket` 8 = 8, `order_order` 2 = 2 |
| Porównanie wszystkich tabel wiersz po wierszu | brak różnic (kopia logicznie identyczna z bazą) |
| SHA-256 kopii | `5a781e7f904e867f67d35997401975c7b09674ea14138a8719bf0c99c27c3995` |

Backup API przepisuje strony bazy, więc plik kopii nie jest bajtowo identyczny z oryginałem: SHA-256 bazy przed E5 wynosiło `d624560c…`. Dane są jednak identyczne.
Przywrócenie stanu sprzed E5: zatrzymać serwer i skopiować `kopie_bazy\db_przed_E5.sqlite3` jako `mini-shop\db.sqlite3`. Indeks Whoosh należałoby wtedy przebudować (`manage.py rebuild_index`).

### 1.2 Skrypt `automatyzacja/lab4_dane_testowe.py`

```python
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
```

### 1.3 Wynik i idempotentność

Pierwsze uruchomienie:

```
klasa produktu 'Akcesoria komputerowe' (id=2): utworzono
LAB4-MOUSE-150: utworzono
LAB4-PAD-50: utworzono
liczba produktów: przed=6 po=8
id=7 | Mysz komputerowa | slug=mysz-komputerowa | klasa=Akcesoria komputerowe | public=True | SKU=LAB4-MOUSE-150 | cena=150.00 PLN | stan=20 (zaalokowano None) | strategia: excl_tax=150.00 incl_tax=150.00 tax_known=True | do koszyka=True | url=/catalogue/mysz-komputerowa_7/
id=8 | Podkładka pod mysz | slug=podku0142adka-pod-mysz | klasa=Akcesoria komputerowe | public=True | SKU=LAB4-PAD-50 | cena=50.00 PLN | stan=20 (zaalokowano None) | strategia: excl_tax=50.00 incl_tax=50.00 tax_known=True | do koszyka=True | url=/catalogue/podku0142adka-pod-mysz_8/
```

Drugie uruchomienie (sprawdzenie, czy skrypt nie duplikuje danych): `klasa … istnieje`, `LAB4-MOUSE-150: bez zmian`, `LAB4-PAD-50: bez zmian`, `liczba produktów: przed=8 po=8`.
MD5 bazy po pierwszym i po drugim uruchomieniu jest identyczne (`8641d8f85fe487e408da309803bf95cf`), więc ponowne uruchomienie niczego nie zapisało.

### 1.4 Produkty testowe

| ID | Produkt | Klasa | Partner | SKU | Cena (stockrecord) | Cena z podatkiem (strategia Oscara) | Stan | Zaalokowano | Publiczny | URL |
|---|---|---|---|---|---|---|---|---|---|---|
| 7 | Mysz komputerowa | Akcesoria komputerowe (id 2) | TechShop | LAB4-MOUSE-150 | 150.00 PLN | excl 150.00 / **incl 150.00** (podatek znany, 0) | 20 | — | tak | `/catalogue/mysz-komputerowa_7/` |
| 8 | Podkładka pod mysz | Akcesoria komputerowe (id 2) | TechShop | LAB4-PAD-50 | 50.00 PLN | excl 50.00 / **incl 50.00** (podatek znany, 0) | 20 | — | tak | `/catalogue/podku0142adka-pod-mysz_8/` |

Domyślna strategia Oscara (`NoTax`) nie dolicza podatku, więc cena z podatkiem równa się cenie ze stockrecordu. Oba produkty mają `is_available_to_buy = True`.
W katalogu `/catalogue/` (zrzut 19) widać 5 wyników, w tym „Mysz komputerowa PLN150.00” i „Podkładka pod mysz PLN50.00” z przyciskiem „Add to cart”.

Integralność istniejących danych produktowych: porównałem wszystkie tabele `catalogue_*` i `partner_*` sprzed E5 (40 wierszy) z tabelami po E5.
**0 wierszy usuniętych lub zmienionych.** Dodane są wyłącznie: 1 × `catalogue_productclass`, 2 × `catalogue_product`, 2 × `partner_stockrecord`.
Istniejące produkty 1–6, ich ceny, stany, atrybuty (14 wartości), kategorie i zdjęcia pozostały bez zmian. Zamówień nie tworzyłem (`order_order` = 2, jak przed E5).

## 2. Testy funkcjonalne T01–T08

### 2.1 Metoda

- Sklep: `runserver 127.0.0.1:8051 --noreload` na roboczej bazie kopii LAB4.
- Przeglądarka: zainstalowany **Google Chrome** w trybie z oknem, sterowany przez **Playwright** z `.venv` LAB3. Skrypt to `automatyzacja\lab4_testy_funkcjonalne.py`.
- T01–T05: każdy przypadek w osobnym, czystym kontekście przeglądarki, czyli z nowym anonimowym koszykiem. Produkty dodawane są przyciskiem „Add to basket” na stronie produktu, a N sztuk to N kliknięć, bo pole ilości na stronie produktu Oscara jest ukryte i równe 1. Następnie otwierana jest strona `/basket/`.
- T06–T08: jeden kontekst, w koszyku 1 × mysz. Zmiana ilości odbywa się przez pole ilości i przycisk „Update”, a usunięcie przez link „Remove”. Obie operacje idą przez oryginalny AJAX Oscara (`ui.js`).
- Każdy wynik pochodzi z rzeczywistej strony:
  - zawartość koszyka: nazwa produktu z linii `.basket-items` i ilość z pola formularza;
  - wartość: „Cart total” z `#basket_totals` (pusty koszyk nie ma tabeli sum, więc 0.00);
  - komunikat: tekst i liczba elementów `#free-shipping-progress`.
- Błędy są zbierane osobno (decyzja architekta): odpowiedzi HTTP ≥ 500, wyjątki JavaScript (`pageerror` oraz `console.error` inne niż brak zasobu) oraz brakujące zasoby (404 miniatur, znany problem, nie wpływa na status).
- PASS wymaga zgodności zawartości, sumy i treści komunikatu, dokładnie jednego `#free-shipping-progress`, zera HTTP 500 i zera wyjątków JS.
  Dla AJAX dodatkowo wymagane są: odpowiedź 200, `Content-Type: application/json`, nagłówek żądania `X-Requested-With: XMLHttpRequest`, dokładnie 1 komunikat w `content_html` oraz brak pełnego przeładowania strony (znacznik JS `window.__lab4_bez_przeladowania` zachowany).
- Pełne wyniki maszynowe: `C:\lab4 ecommerce\wyniki_lab4\E5_testy_funkcjonalne.json`.

### 2.2 Tabela wyników (do sprawozdania)

Kwoty w formacie projektu (`LANGUAGE_CODE = 'en-us'`, separator dziesiętny – kropka, decyzja architekta).

| ID | Dane wejściowe (zawartość koszyka) | Oczekiwana wartość | Oczekiwany komunikat | Rzeczywista zawartość | Rzeczywista wartość (Cart total) | Rzeczywisty komunikat | Liczba komunikatów | HTTP 500 | Wyjątki JS | Status | Zrzut |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T01 | pusty koszyk | 0.00 zł | Dodaj jeszcze 200.00 zł | pusty („Your cart is empty.”) | 0.00 | Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę. | 1 | 0 | 0 | **PASS** | 20 |
| T02 | 1 × Mysz komputerowa | 150.00 zł | Dodaj jeszcze 50.00 zł | Mysz komputerowa × 1 | PLN150.00 | Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę. | 1 | 0 | 0 | **PASS** | 21 |
| T03 | 1 × mysz + 1 × podkładka | 200.00 zł | Przysługuje darmowa dostawa | Mysz komputerowa × 1, Podkładka pod mysz × 1 | PLN200.00 | Gratulacje! Przysługuje Ci darmowa dostawa. | 1 | 0 | 0 | **PASS** | 22 |
| T04 | 1 × mysz + 2 × podkładka | 250.00 zł | Przysługuje darmowa dostawa | Mysz komputerowa × 1, Podkładka pod mysz × 2 | PLN250.00 | Gratulacje! Przysługuje Ci darmowa dostawa. | 1 | 0 | 0 | **PASS** | 23 |
| T05 | 2 × mysz | 300.00 zł | Przysługuje darmowa dostawa | Mysz komputerowa × 2 | PLN300.00 | Gratulacje! Przysługuje Ci darmowa dostawa. | 1 | 0 | 0 | **PASS** | — (zrzut niewymagany) |
| T06 | AJAX: mysz 1 → 2 (Update) | 150.00 → 300.00 zł | osiągnięcie progu | Mysz komputerowa × 2 | PLN300.00 | Gratulacje! Przysługuje Ci darmowa dostawa. | 1 | 0 | 0 | **PASS** | 24 |
| T07 | AJAX: mysz 2 → 1 (Update) | 300.00 → 150.00 zł | Dodaj jeszcze 50.00 zł | Mysz komputerowa × 1 | PLN150.00 | Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę. | 1 | 0 | 0 | **PASS** | 25 |
| T08 | AJAX: usunięcie ostatniego produktu (Remove) | 150.00 → 0.00 zł | Dodaj jeszcze 200.00 zł | pusty („Your cart is empty.”) | 0.00 | Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę. | 1 | 0 | 0 | **PASS** | 26 |

**Wynik: 8/8 PASS.** Rzeczywiste wyjście skryptu (kod wyjścia 0):

```
katalog: {'Mysz komputerowa': 1, 'Podkładka pod mysz': 1} | LAB3: {'naglowek_LAB3': True, 'sekcja_atrybutow': True, 'atrybuty': ['Model', 'Okres gwarancji', 'Producent', 'Kraj produkcji']} | HTTP500=[] | JS=[]
T01: PASS | koszyk=[] | suma=0.00 | komunikat x1: 'Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.'
T02: PASS | koszyk=[['Mysz komputerowa', 1]] | suma=150.00 | komunikat x1: 'Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.'
T03: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 1]] | suma=200.00 | komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.'
T04: PASS | koszyk=[['Mysz komputerowa', 1], ['Podkładka pod mysz', 2]] | suma=250.00 | komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.'
T05: PASS | koszyk=[['Mysz komputerowa', 2]] | suma=300.00 | komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.'
  AJAX T06: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=150.00
T06: PASS | koszyk=[['Mysz komputerowa', 2]] | suma=300.00 | komunikat x1: 'Gratulacje! Przysługuje Ci darmowa dostawa.'
  AJAX T07: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=300.00
T07: PASS | koszyk=[['Mysz komputerowa', 1]] | suma=150.00 | komunikat x1: 'Dodaj jeszcze 50.00 zł, aby otrzymać darmową dostawę.'
  AJAX T08: {'status': 200, 'json': True, 'xhr': True, 'message_count_in_json': 1}, bez przeładowania=True, przed=150.00
T08: PASS | koszyk=[] | suma=0.00 | komunikat x1: 'Dodaj jeszcze 200.00 zł, aby otrzymać darmową dostawę.'
PASS 8/8; wyniki: C:\lab4 ecommerce\wyniki_lab4\E5_testy_funkcjonalne.json
```

### 2.3 Testy dynamiczne AJAX – szczegóły

| ID | Stan przed (odczytany ze strony) | Żądanie | Odpowiedź | `X-Requested-With` | Komunikaty w `content_html` | Pełne przeładowanie | Stan po | Status |
|---|---|---|---|---|---|---|---|---|
| T06 | Mysz × 1, 150.00 | POST `/basket/` (formset, ilość 2) | 200, `application/json` | XMLHttpRequest | 1 | nie | Mysz × 2, 300.00, „Gratulacje!…” | PASS |
| T07 | Mysz × 2, 300.00 | POST `/basket/` (formset, ilość 1) | 200, `application/json` | XMLHttpRequest | 1 | nie | Mysz × 1, 150.00, „Dodaj jeszcze 50.00 zł…” | PASS |
| T08 | Mysz × 1, 150.00 | POST `/basket/` (formset, `DELETE`) | 200, `application/json` | XMLHttpRequest | 1 | nie | pusty, 0.00, „Dodaj jeszcze 200.00 zł…” | PASS |

Na zrzutach 24–26 widać oryginalne komunikaty Oscara z odpowiedzi AJAX („Your cart total is now PLN300.00” / „PLN150.00” / „Your cart is now empty”) oraz pod nimi jeden, aktualny komunikat o darmowej dostawie.
Log serwera zawiera dokładnie 3 żądania `POST /basket/ … 200`, po jednym dla T06, T07 i T08.

### 2.4 Błędy HTTP i JavaScript

| Kategoria | Wynik |
|---|---|
| HTTP 500 (Playwright, wszystkie strony) | 0 |
| HTTP 5xx / `Traceback` / `Exception` w logu serwera | 0 |
| Wyjątki JavaScript (`pageerror`) i inne `console.error` | 0 |
| Brakujące zasoby (404) | wyłącznie `/media/cache/…jpg` – miniatury produktów; w logu serwera 54 × 404, **wszystkie** dotyczą `/media/` (znany problem, decyzja architekta: nie naprawiać). Licznik w JSON dla T06–T08 sumuje się w obrębie jednej strony. |
| Statusy w logu serwera | GET 200 × 82, GET 302 × 1, GET 404 × 54 (media), POST 302 × 9 (`/basket/add/7/` × 6, `/basket/add/8/` × 3), POST 200 × 3 (AJAX) |

### 2.5 LAB1–LAB3 w przeglądarce

Strona istniejącego produktu `/catalogue/laptop-lenovo-thinkbook_1/` pokazuje napis „Mój  szablon details nadpisany” (LAB3) i sekcję „Informacje o produkcie” z atrybutami Model, Okres gwarancji, Producent i Kraj produkcji.
Katalog zwraca 200 i pokazuje dotychczasowe produkty (ThinkBook, Lenovo ThinkPad X1 Carbon, Laptop Lenovo ThinkBook) razem z nowymi. Nie wystąpiły HTTP 500 ani wyjątki JS.

## 3. Kontrola regresji

### 3.1 Testy automatyczne

`python manage.py test mini_shop -v 2`: `Found 41 test(s)`, `Ran 41 tests in 0.682s`, `OK`, kod wyjścia 0, 0 × `FAIL:`/`ERROR:`.
Wszystkie 41 dotychczasowych testów (10 jednostkowych E1, 18 integracyjnych E2/E3, 13 testów komunikatu E4) przechodzą. Testy działają na bazie testowej Django, więc nowe produkty w roboczej bazie nie mają na nie wpływu.
Przebieg na zrzucie 27: `Ran 41 tests in 0.648s`, `OK`.

### 3.2 Kontrola Django

| Polecenie | Wynik | Kod wyjścia |
|---|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).` | 0 |
| `python manage.py makemigrations --check --dry-run` | `No changes detected` | 0 |
| `python manage.py showmigrations --plan` – niezastosowane | 0 | 0 |

### 3.3 Brak zmian w kodzie i szablonach (względem zatwierdzonego E4)

SHA-256 siedmiu plików zapisane przed E5 są identyczne po E5:

| Plik | SHA-256 |
|---|---|
| `mini_shop/context_processors.py` | `f71b300d8c94dc916b4d57e6d2eca05520f1d6bb0ed22ba2047d8ac12856e619` |
| `mini_shop/settings.py` | `ade22d8f633d42dde1b4b649b3f852fd9fa5dfd8bf27e3e2c93ae76c3ec98e6f` |
| `mini_shop/urls.py` | `9b6be9ef6a5f50ec4284835cf4d8ec34e4b6cb8b37aa2995674c0407b4890cad` |
| `templates/oscar/basket/basket.html` | `344981ba35b6f211182ea526c08ae0d4271cb0a1d1c028f722af0112abf8e102` |
| `templates/oscar/basket/partials/basket_content.html` | `602ead6c35d2f3657e0f8203509d49d40ffaed867574811758ffba4469a3fac3` |
| `templates/oscar/basket/partials/free_shipping_progress.html` | `5d00c8ae26743f62509c352eab48ab96465d2873ed3d4bf3b9b95bd82764a6a4` |
| `templates/oscar/catalogue/detail.html` | `e3df1c3aec15f63411c020839beb32e00f0f1bd4731a8beb1e5e7af186c551d9` |

Projekt źródłowy LAB3 jest nienaruszony: MD5 wszystkich plików (bez `.git`/`.venv`) i `git status --porcelain` są identyczne ze stanem sprzed E1. `.venv` nie był modyfikowany, a pakietów nie instalowałem.

## 4. Zmiany w roboczej bazie danych

Porównanie wszystkich tabel: kopia `kopie_bazy\db_przed_E5.sqlite3` → `mini-shop\db.sqlite3` po E5.

| Tabela | Zmiana | Przyczyna |
|---|---|---|
| `catalogue_productclass` | +1 (id 2 „Akcesoria komputerowe”) | skrypt danych testowych |
| `catalogue_product` | +2 (id 7, 8) | skrypt danych testowych |
| `partner_stockrecord` | +2 (id 6 LAB4-MOUSE-150, id 7 LAB4-PAD-50) | skrypt danych testowych |
| `basket_basket` | +5 anonimowych koszyków Open (id 9–13), po jednym na T02, T03, T04, T05 i scenariusz AJAX T06–T08 | testy w przeglądarce (T01 nie tworzy koszyka w bazie) |
| `basket_line` | linie w koszykach 9–12 (stan końcowy T02–T05); linia koszyka 13 usunięta w T08 | testy w przeglądarce |
| `analytics_productrecord` | produkt 1: wyświetlenia 26 → 28 (kontrola LAB3, 2 przebiegi); nowe rekordy dla produktów 7 (13 wyświetleń, 6 dodań do koszyka) i 8 (6 wyświetleń, 3 dodania) | analityka Oscara |

Bez zmian: wszystkie istniejące produkty, stockrecordy (w tym 1: 2999 PLN / 10 / 5), atrybuty, kategorie, zdjęcia, zamówienia (2), użytkownicy.
Katalog `media/` jest bez zmian (MD5). Indeks `whoosh_index/` zaktualizował się przy zapisie nowych produktów (nowe segmenty `MAIN_*.seg`, `_MAIN_12.toc`); dzięki temu produkty są widoczne w katalogu.

## 5. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `kopie_bazy/db_przed_E5.sqlite3` | utworzony (kopia zapasowa, Backup API) |
| `automatyzacja/lab4_dane_testowe.py` | utworzony (powtarzalne dane testowe) |
| `automatyzacja/lab4_testy_funkcjonalne.py` | utworzony (testy T01–T08 w Chrome, zrzuty 19–26) |
| `automatyzacja/lab4_zrzuty.ps1` | zmodyfikowany (etap `E5`: zrzuty 27–28) |
| `wyniki_lab4/E5_testy_funkcjonalne.json` | utworzony (pełne wyniki T01–T08) |
| `zrzuty_lab4/19…28_*.png` | utworzone (10 plików) |
| `mini-shop/db.sqlite3`, `mini-shop/whoosh_index/` | zmienione (pkt 4) |
| `E5_REPORT.md` | utworzony |

Niezmienione: `settings.py`, `urls.py`, `context_processors.py`, wszystkie szablony, wszystkie testy, `.venv`, projekt LAB3. Zrzuty 01–18 z E1–E4 zachowane (daty modyfikacji sprzed E5).

## 6. Materiał dowodowy

Wszystkie zrzuty obejrzałem. Są czytelne i pokazują rzeczywisty stan aplikacji. Zrzuty 19–26 to przechwycenia okna Chrome (Win32 `PrintWindow`), a 27–28 to okna konsoli.

| Plik | Zawartość |
|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\19_produkty_testowe.png` | `/catalogue/`: „Mysz komputerowa PLN150.00”, „Podkładka pod mysz PLN50.00”, In stock, Add to cart; filtr Type z nową klasą |
| `C:\lab4 ecommerce\zrzuty_lab4\20_test_koszyk_0.png` | T01: pusty koszyk + „Dodaj jeszcze 200.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\21_test_koszyk_150.png` | T02: Mysz × 1, Cart total PLN150.00 + „Dodaj jeszcze 50.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\22_test_koszyk_200.png` | T03: Mysz × 1 + Podkładka × 1, Cart total PLN200.00 + „Gratulacje!…” |
| `C:\lab4 ecommerce\zrzuty_lab4\23_test_koszyk_250.png` | T04: Mysz × 1 + Podkładka × 2, Cart total PLN250.00 + „Gratulacje!…” |
| `C:\lab4 ecommerce\zrzuty_lab4\24_test_ajax_150_300.png` | T06: po AJAX „Your cart total is now PLN300.00”, Mysz × 2, PLN300.00 + „Gratulacje!…” |
| `C:\lab4 ecommerce\zrzuty_lab4\25_test_ajax_300_150.png` | T07: po AJAX „Your cart total is now PLN150.00”, Mysz × 1 + „Dodaj jeszcze 50.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\26_test_ajax_usuniecie.png` | T08: po AJAX „Your cart is now empty” + „Dodaj jeszcze 200.00 zł…” |
| `C:\lab4 ecommerce\zrzuty_lab4\27_testy_regresji_E5.png` | 41 testów `ok`, `Ran 41 tests in 0.648s`, `OK` |
| `C:\lab4 ecommerce\zrzuty_lab4\28_kontrola_django_E5.png` | `check` (exit 0), `makemigrations --check --dry-run` → `No changes detected` (exit 0), 0 niezastosowanych migracji |

Zrzuty koszyka (21–25) pokazują w jednym kadrze komunikat, linie produktów i sekcję Totals (Cart total, Free shipping, Order total). Okno było jedynie przewinięte do nagłówka strony; treści nie modyfikowałem.

## 7. Wykryte problemy

1. **Slug „podku0142adka-pod-mysz”.** Oscar bez pakietu `unidecode` zamienia „ł” na `u0142` w slugu. URL działa (200), a tytuł produktu ma poprawną pisownię. Problem jest kosmetyczny; nie zmieniałem tego, bo wymagałoby to instalacji pakietu lub ręcznego sluga.
2. **Pole ilości na stronie produktu jest ukryte** (Oscar zawsze dodaje 1 sztukę). Wiele sztuk w T04/T05 dodałem kolejnymi kliknięciami „Add to basket”, czyli tak, jak zrobiłby to użytkownik.
3. **Pierwsze uruchomienie skryptu testów zatrzymało się** na próbie wpisania ilości w to ukryte pole (timeout Playwright). Zdążył wykonać kontrolę katalogu/LAB3 i T01, ale nie dodał nic do koszyka. Po poprawce (N kliknięć) cały zestaw wykonał się ponownie; raportowane są wyniki tego drugiego, pełnego przebiegu. Przed nim błąd importu przy `python -I` (brak katalogu skryptu w `sys.path`) przerwał skrypt jeszcze przed uruchomieniem przeglądarki; dodałem jawny wpis do `sys.path`.
4. **404 miniatur `/media/cache/…`.** Znany problem, którego zgodnie z decyzją architekta nie naprawiałem. Raportuję go osobno od błędów funkcjonalnych.
5. **5 anonimowych koszyków (Open) w roboczej bazie** to nieunikniony efekt testów w działającym sklepie. Nie są zamówieniami i nie zmieniają stanów magazynowych (`num_allocated` produktów testowych = brak).
6. Ostrzeżenie `Whoosh does not handle query faceting.` jest zaakceptowanym ograniczeniem.
7. Interpreter jest nadal współdzielony z projektem LAB3.

## 8. Gotowość do E6

**Gotowy.** Dane testowe są w roboczej bazie kopii LAB4 (produkty 7 i 8). Skrypt można bezpiecznie uruchamiać ponownie, a kopia zapasowa sprzed E5 jest w `kopie_bazy\`.
Wszystkie obowiązkowe testy T01–T05 i dynamiczne T06–T08 dały wynik **PASS (8/8)** w rzeczywistym sklepie i w Chrome, bez HTTP 500 i bez wyjątków JS.
Regresja jest czysta: 41/41 testów, `check` i `makemigrations` bez uwag, kod i szablony identyczne z E4, LAB3 nienaruszony.
Zgodnie z ograniczeniami nie dodałem informacji o aktualnym progu i nie rozpoczynałem E6.
