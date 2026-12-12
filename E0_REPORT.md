# E0 – Audyt środowiska i istniejącego projektu (LAB4: darmowa dostawa)

Data audytu: 2026-12-12. Wszystkie wyniki poniżej pochodzą z faktycznie wykonanych poleceń.
Audyt był tylko do odczytu: nie zmieniono kodu, pakietów, `.venv` ani bazy (suma MD5 `db.sqlite3`
przed i po audycie identyczna: `3c280bdfbfade6274e6236313f3bd720`).

## 1. Środowisko

| Pozycja | Wartość |
|---|---|
| System | Windows 11 Home 10.0.26200 |
| Katalog roboczy sesji | `C:\lab4 ecommerce` (pusty, bez repozytorium Git – zawiera tylko ten raport) |
| **Projekt bazowy (wybrany)** | `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3` |
| Projekt Django | `...\ecommercelab3\mini-shop` (pakiet ustawień `mini_shop`) |
| Środowisko wirtualne | `...\ecommercelab3\.venv` (bazowy Python: `C:\Users\krzysztof\AppData\Local\Programs\Python\Python314`) |
| Baza danych | SQLite: `...\ecommercelab3\mini-shop\db.sqlite3` (1 724 416 B), `ATOMIC_REQUESTS = True` |
| Wyszukiwarka | Haystack + Whoosh, indeks `mini-shop\whoosh_index` |

### Znalezione kopie projektu

| Lokalizacja | Zawartość | Ostatni commit |
|---|---|---|
| `C:\Users\krzysztof\django-oscar-lab` | LAB1 | `8d147a8 LAB1 Django Oscar mini-sklep` |
| `C:\Users\krzysztof\django-oscar-lab2` | LAB2 | `375d059 LAB2: ...` |
| `C:\Users\krzysztof\Desktop\ecommerce lab2\lab2` | LAB2 + sprawozdanie | `6e18aa7 Sprawozdanie LAB2 ...` |
| **`C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3`** | **LAB1→LAB3, najnowszy** | `4689d70 Konfiguracja pod PythonAnywhere` |

Wybrano ostatnią pozycję: zawiera pełną historię (LAB2 → LAB3 → PythonAnywhere), szablon z LAB3
i własny `.venv`. Pozostałe kopie są starsze i nie były dalej audytowane.

## 2. Wersje komponentów

Z `.venv\Scripts\python.exe` (`sys.version`, `django.get_version()`, `oscar.get_version()`):

| Komponent | Wersja |
|---|---|
| Python | 3.14.5 (64-bit) |
| Django | 6.1.2 |
| django-oscar | 4.2.1 |
| django-haystack / Whoosh | 3.4.0 / 2.7.4 |
| sorl-thumbnail | 12.11.0 |
| django-treebeard | 7.0.3 |
| django-tables2 | 2.7.0 |
| django-widget-tweaks | 1.6.0 |
| Pillow | 13.0.0 |

`requirements.txt`: `django-oscar[sorl-thumbnail]==4.2.1`, `Django==6.1.2`, `whoosh==2.7.4`, `pycountry` – zgodne z zainstalowanymi.
W `.venv` są też pakiety pomocnicze z poprzednich laboratoriów (playwright, pymupdf, numpy, onnxruntime, Faker) – nie są wymagane przez sklep.

## 3. Struktura projektu

```
ecommercelab3/
  .git/                 repo: origin https://github.com/krzysztof86/ecommercelab3.git, gałąź main
  .venv/
  README.md, requirements.txt, .gitignore
  Sprawozdanie_LAB2_Django_Oscar.docx, Sprawozdanie_LAB3_Django_Oscar.docx
  analiza/ api_przyklady/ symulacje/ docs/ zrzuty_lab2/   materiały LAB2
  zrzuty/                                                  zrzuty LAB3
  automatyzacja/        lab1_oscar_auto.py, lab2_*.py, lab3_oscar_auto.py
  db_przed_lab3.sqlite3 kopia bazy sprzed LAB3
  mini-shop/
    manage.py
    db.sqlite3
    media/  whoosh_index/
    mini_shop/          settings.py, urls.py, wsgi.py, asgi.py
    inventory_api/      LAB2: model Reservation + widok create_reservation (migracja 0001)
    templates/oscar/catalogue/detail.html   LAB3: nadpisany szablon produktu
```

## 4. Stan repozytorium Git

```
On branch main
Your branch is up to date with 'origin/main'.
Changes not staged for commit:
	modified:   mini-shop/db.sqlite3
	modified:   mini-shop/templates/oscar/catalogue/detail.html
```

Historia: `375d059` LAB2 → `6e18aa7` sprawozdanie LAB2 → `d4b318f` LAB3 (atrybuty, `detail.html`) → `4689d70` PythonAnywhere.
Niezatwierdzona zmiana w `detail.html` (wcześniejsza niż ten audyt):

```diff
             <h1>{{ product.get_title }}</h1>
+            <h4>Mój  szablon details nadpisany</h4>
```

## 5. Konfiguracja aplikacji

**manage.py** – standardowy, `DJANGO_SETTINGS_MODULE = 'mini_shop.settings'`.

**settings.py** (`mini-shop/mini_shop/settings.py`):
- Linia 1: `from oscar.defaults import *`.
- `SECRET_KEY`/`DEBUG` z env (`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, domyślnie `DEBUG=True`); `ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '.pythonanywhere.com']`.
- **INSTALLED_APPS**: aplikacje `django.contrib` (w tym `sites`, `flatpages`), `oscar.config.Shop` i wszystkie aplikacje Oscara w wersji oryginalnej (**żadna nie jest forkowana**, w tym `basket` i `shipping`), `widget_tweaks`, `haystack`, `treebeard`, `sorl.thumbnail`, `django_tables2`, `inventory_api`.
- **MIDDLEWARE**: standardowe Django + `oscar.apps.basket.middleware.BasketMiddleware` + `FlatpageFallbackMiddleware`.
- **TEMPLATES** (linie 105–122): `DIRS = [BASE_DIR / 'templates']`, `APP_DIRS = True` – lokalne szablony mają pierwszeństwo przed szablonami Oscara.
- **Context processory** (wszystkie wbudowane, brak własnych):
  - `django.template.context_processors.request`
  - `django.contrib.auth.context_processors.auth`
  - `django.contrib.messages.context_processors.messages`
  - `oscar.apps.search.context_processors.search_form`
  - `oscar.apps.checkout.context_processors.checkout`
  - `oscar.apps.communication.notifications.context_processors.notifications`
  - `oscar.core.context_processors.metadata`
- `OSCAR_DEFAULT_CURRENCY = 'PLN'`, `LANGUAGE_CODE = 'en-us'`, `TIME_ZONE = 'UTC'`.
- Brak ustawień własnych dotyczących dostawy / progu darmowej dostawy.

**urls.py**: `admin/`, `inventory/reservations` (LAB2), reszta – `apps.get_app_config('oscar').urls[0]`.

## 6. Pliki istotne dla LAB4

| Plik | Stan |
|---|---|
| Oryginalny szablon koszyka | `.venv\Lib\site-packages\oscar\templates\oscar\basket\basket.html` (36 linii; dziedziczy `oscar/layout.html`, w `{% block content %}` dołącza `oscar/basket/partials/basket_content.html`) |
| Partial treści koszyka | `...\oscar\templates\oscar\basket\partials\basket_content.html` (blok `baskettotals` dołącza `basket_totals.html`, także przy odświeżaniu AJAX) |
| Partial sum koszyka | `...\oscar\templates\oscar\basket\partials\basket_totals.html` (bloki `basket_total`, `shipping_totals`) |
| **Lokalna kopia `oscar/basket/basket.html`** | **brak** – w `mini-shop/templates/` jest tylko `oscar/catalogue/detail.html` |
| Miejsce na kopię | `mini-shop\templates\oscar\basket\basket.html` (katalog objęty `TEMPLATES['DIRS']`) |
| Ustawienia | `mini-shop\mini_shop\settings.py` (TEMPLATES, context processory) |
| Domyślne metody dostawy | `...\oscar\apps\shipping\repository.py`: `methods = (Free(),)` – Oscar domyślnie zwraca wyłącznie „Free shipping” |
| Context processory Oscara (wzorzec) | `...\oscar\core\context_processors.py`, `...\oscar\apps\checkout\context_processors.py` |

Modyfikacje z poprzednich laboratoriów (zachowane, nienaruszone):
- LAB1: sklep, partner TechShop, produkty, zamówienia, konfiguracja Haystack/Whoosh, statusy zamówień, waluta PLN.
- LAB2: aplikacja `inventory_api` + URL `inventory/reservations`, materiały analizy.
- LAB3: `TEMPLATES['DIRS']`, nadpisany `detail.html` z sekcją „Informacje o produkcie”, atrybuty klasy Laptop.
- Po LAB3: konfiguracja PythonAnywhere w `settings.py`.

## 7. Wyniki poleceń

Polecenia uruchomione w `mini-shop\` interpreterem `..\.venv\Scripts\python.exe`.

### `python manage.py check`
```
System check identified no issues (0 silenced).
```
(kod wyjścia 0)

### `python manage.py showmigrations`
Kod wyjścia 0. Wszystkie migracje zastosowane, liczba `[ ]` w `showmigrations --plan`: **0**.
Aplikacje i ostatnie migracje (skrót):

| Aplikacja | Ostatnia migracja | Aplikacja | Ostatnia migracja |
|---|---|---|---|
| address | 0007_useraddress_code | order | 0021_billingaddress_code_shippingaddress_code |
| admin | 0003_logentry_add_action_flag_choices | partner | 0007_partneraddress_code |
| analytics | 0003_auto_20200801_0817 | payment | 0005_auto_20200801_0817 |
| auth | 0012_alter_user_first_name_max_length | reviews | 0005_productreview_code |
| basket | 0012_line_code | sessions | 0001_initial |
| catalogue | 0032_category_exclude_from_menu_category_long_description | shipping | 0003_auto_20181115_1953 |
| communication | 0004_auto_20200801_0817 | sites | 0002_alter_domain_unique |
| contenttypes | 0002_remove_content_type_name | thumbnail | 0001_initial |
| customer | 0008_assign_permissions_to_staff | voucher | 0010_auto_20210224_0712 |
| flatpages | 0001_initial | wishlists | 0004_auto_20220328_0939 |
| inventory_api | 0001_initial | offer | 0013_range_excluded_categories |

### Uruchomienie sklepu
`python manage.py runserver 127.0.0.1:8047 --noreload` (uruchomiony na czas testu, potem zatrzymany):

| URL | Wynik |
|---|---|
| `/` | 302 (przekierowanie do katalogu) |
| `/catalogue/` | 200, 15 088 B, widoczne ceny w PLN |
| **`/basket/`** | **200, 5 997 B** – strona „Cart”, komunikat „Your cart is empty.” |
| `/dashboard/` | 302 (wymaga logowania) |
| `/static/oscar/css/styles.css` | 200 |

Log serwera bez błędów; jedynie ostrzeżenie `Warning: Whoosh does not handle query faceting.` przy katalogu.

## 8. Produkty i ceny (odczyt bazy w trybie read-only)

Partner: **TechShop**, klasa produktu **Laptop** (`requires_shipping=1`, `track_stock=1`), waluta PLN.

| ID | Produkt | Typ | SKU | Cena | Stan / zaalokowane | Do koszyka |
|---|---|---|---|---|---|---|
| 1 | Laptop Lenovo ThinkBook | standalone | TB-001 | 2 999,00 PLN | 10 / 5 | tak |
| 2 | ThinkBook | parent | – | – | – | nie (rodzic wariantów) |
| 3 | ThinkBook 16 GB / 512 GB | child | TB-16-512 | 3 299,00 PLN | 5 / – | tak |
| 4 | ThinkBook 16 GB / 1 TB | child | TB-16-1TB | 3 599,00 PLN | 4 / – | tak |
| 5 | ThinkBook 32 GB / 1 TB | child | TB-32-1TB | 4 199,00 PLN | 3 / – | tak |
| 6 | Lenovo ThinkPad X1 Carbon | standalone | TP-X1C | 6 999,00 PLN | 2 / – | tak |

Inne dane: koszyki 6 (3 Open, 2 Submitted, 1 Merged), linie koszyka 3, zamówienia 2, użytkownicy 2 (w tym `admin` – superuser),
oferty (`offer_conditionaloffer`) 0, vouchery 0, metody dostawy w bazie (`shipping_orderanditemcharges`, `shipping_weightbased`) 0,
`django_site`: `example.com`.

Uwaga do testów: najtańszy produkt kosztuje 2 999 PLN, więc każdy koszyk z produktem ma wartość ≥ 2 999 PLN.
Próg darmowej dostawy w E1 trzeba dobrać tak, aby dało się go nie osiągnąć jedną sztuką i przekroczyć kilkoma
(np. próg między 2 999 a 6 999 PLN).

## 9. Wykryte problemy i uwagi

1. **Kilka kopii projektu** (LAB1, dwie LAB2, LAB3). Do LAB4 przyjęto `Desktop\ecommerce lab3\ecommercelab3`. Katalog sesji `C:\lab4 ecommerce` jest pusty – **architekt powinien zdecydować**, czy LAB4 realizujemy w repozytorium LAB3, czy w kopii w `C:\lab4 ecommerce`.
2. **Niezatwierdzone zmiany w Git**: `detail.html` (napis kontrolny „Mój  szablon details nadpisany”, prawdopodobnie pozostałość testu z LAB3) oraz `db.sqlite3`. Audyt ich nie ruszał.
3. **Dostawa zawsze darmowa**: domyślne `Repository.methods = (Free(),)` – koszyk i checkout już teraz pokazują „Free shipping” niezależnie od kwoty. Komunikat o darmowej dostawie w LAB4 trzeba oprzeć na progu kwotowym, a nie na aktualnej metodzie dostawy.
4. **Brak lokalnej kopii szablonu koszyka i brak własnych context processorów** – oba elementy powstaną dopiero w LAB4.
5. Sumy koszyka są w partialu `basket_totals.html`, odświeżanym przez AJAX przy zmianie ilości; komunikat wstawiony tylko w `basket.html` nie odświeży się bez przeładowania strony.
6. Produkt 1: 5 z 10 sztuk zaalokowanych (dostępne 5) – wystarczające do testów.
7. Interfejs po angielsku (`LANGUAGE_CODE = 'en-us'`), koszyk wyświetla się jako „Cart”.
8. Ostrzeżenie Whoosh o facetach – nieszkodliwe, znane z LAB1.

## 10. Gotowość do E1

**Gotowy.** Środowisko działa: `check` bez błędów, wszystkie migracje zastosowane, sklep startuje, `/basket/` zwraca 200,
`TEMPLATES['DIRS']` jest skonfigurowane, a w bazie są produkty z cenami w PLN.
Przed E1 potrzebna decyzja architekta w sprawie pkt 1 (lokalizacja prac LAB4) oraz pkt 2 (co zrobić z niezatwierdzoną zmianą w `detail.html`).
