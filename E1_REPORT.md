# E1 – Izolacja projektu i implementacja context processora

Data: 2026-12-12. Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń.

## 1. Lokalizacje

| | Ścieżka |
|---|---|
| Projekt źródłowy (LAB3) | `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3` |
| Projekt docelowy (LAB4) | `C:\lab4 ecommerce` |
| Projekt Django | `C:\lab4 ecommerce\mini-shop` |
| Interpreter (istniejący, bez zmian) | `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` |

## 2. Sposób wykonania kopii

```powershell
robocopy "C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3" "C:\lab4 ecommerce" /E /XD .git .venv /COPY:DAT /DCOPY:T /R:0 /W:0
```

- Wynik: `Files: 122 / Copied: 122 / FAILED: 0`, `Extras: 1` (istniejący `E0_REPORT.md`). Robocopy zwrócił kod 3, czyli „pliki skopiowane i w katalogu docelowym jest plik dodatkowy”; to nie jest błąd. Bez opcji `/MIR` robocopy nie usuwa ani nie nadpisuje plików dodatkowych, więc `E0_REPORT.md` pozostał bez zmian.
- Skopiowano aktualny stan plików roboczych, łącznie ze zmianami niezatwierdzonymi w Git (`db.sqlite3`, `detail.html`).
  Linia 69 `templates/oscar/catalogue/detail.html` w kopii: `<h4>Mój  szablon details nadpisany</h4>`. Napis jest widoczny na `/catalogue/laptop-lenovo-thinkbook_1/` razem z sekcją „Informacje o produkcie” z LAB3.
- Pominięto `.git`: kopia nie jest repozytorium i nie ma skonfigurowanego remote.
- Pominięto `.venv`: venv na Windows ma ścieżki zapisane na sztywno, więc po skopiowaniu nie byłby przenośny. Kopia korzysta z interpretera istniejącego `.venv` przez pełną ścieżkę, bez instalowania czegokolwiek.
- Weryfikacja: sumy MD5 wszystkich 122 plików w źródle i w kopii były identyczne bezpośrednio po kopiowaniu (`diff` bez różnic).
- Źródło nienaruszone: na koniec E1 MD5 wszystkich plików źródła (poza `.git`/`.venv`) i `git status --porcelain` są identyczne ze stanem sprzed kopiowania.

## 3. Izolacja bazy danych, indeksu i mediów

Ścieżki odczytane z działającej konfiguracji kopii (`manage.py shell`):

```
mini_shop pkg : C:\lab4 ecommerce\mini-shop\mini_shop\__init__.py
BASE_DIR      : C:\lab4 ecommerce\mini-shop
DATABASE NAME : C:\lab4 ecommerce\mini-shop\db.sqlite3
WHOOSH PATH   : C:\lab4 ecommerce\mini-shop\whoosh_index
MEDIA_ROOT    : C:\lab4 ecommerce\mini-shop\media
TEMPLATES DIRS: [WindowsPath('C:/lab4 ecommerce/mini-shop/templates')]
interpreter   : C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe
Django 6.1.2 Oscar 4.2.1
lab3 path in sys.path: []
```

Wszystkie ścieżki w `settings.py` są wyznaczane względem `BASE_DIR`, więc kopia automatycznie używa własnej bazy, własnego indeksu i własnych mediów, bez zmian w `settings.py` (MD5 `settings.py` w kopii i w źródle: `07e7373923e908bc000e6f6cdbbb1cba`).

Integralność skopiowanej bazy (odczyt w trybie `mode=ro`):

```
PRAGMA integrity_check: ok
tabele: 96
produkty: 6 stockrecords: 5
MD5 kopii po skopiowaniu = MD5 źródła = 3c280bdfbfade6274e6236313f3bd720
```

Dowód izolacji w praktyce: po uruchomieniu kopii i wejściu na stronę produktu MD5 bazy kopii zmieniło się na `4ddeec70edda1aff8d9af7d585ae305e`,
a baza źródła pozostała `3c280bdf…`. Porównanie tabela po tabeli pokazuje jedyną różnicę: `analytics_productrecord` (licznik wyświetleń produktu 1: 18 → 20).
To standardowa analityka Oscara, która zlicza każde wyświetlenie strony produktu. Zmiana dotyczy wyłącznie bazy kopii i nie jest migracją ani zmianą produktów.
Testy jednostkowe bazy nie dotykają (MD5 przed i po testach: `4ddeec70…`).

## 4. Kontrola kopii projektu

### `python manage.py check`
```
System check identified no issues (0 silenced).
```
(kod wyjścia 0)

### `python manage.py showmigrations`
Kod wyjścia 0, `[X]` = 157, `[ ]` = 0. Lista jest identyczna z E0: wszystkie migracje są zastosowane.

### Uruchomienie (`runserver 127.0.0.1:8048 --noreload`, potem zatrzymany)

| URL | Kod |
|---|---|
| `/` | 302 |
| `/catalogue/` | 200 |
| `/basket/` | 200 |
| `/catalogue/laptop-lenovo-thinkbook_1/` | 200 (widoczne „Mój  szablon details nadpisany” i „Informacje o produkcie”) |
| `/dashboard/` | 302 (logowanie) |

## 5. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `mini-shop/mini_shop/context_processors.py` | utworzony – context processor `delivery_progress` |
| `mini-shop/mini_shop/tests.py` | utworzony – 10 testów jednostkowych |
| `automatyzacja/lab4_zrzuty.ps1` | utworzony – skrypt wykonujący zrzuty okien konsoli |
| `zrzuty_lab4/01_context_processors_kod.png`, `02_manage_check.png`, `03_testy_jednostkowe.png` | utworzone – zrzuty ekranu |
| `E1_REPORT.md` | utworzony – ten raport |
| `mini-shop/db.sqlite3` (kopia) | zmieniony wyłącznie licznik `analytics_productrecord` (patrz pkt 3) |

Niezmienione: `settings.py` (context processor nie jest jeszcze zarejestrowany), szablony koszyka, mechanizm dostawy, `E0_REPORT.md`, projekt LAB3, `.venv`.

## 6. Kod context processora

`mini-shop/mini_shop/context_processors.py` – kod 1:1 z instrukcji, próg 200,00 zł:

```python
from decimal import Decimal

FREE_SHIPPING_THRESHOLD = Decimal("200.00")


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

## 7. Kod testów jednostkowych

`mini-shop/mini_shop/tests.py`: koszyk zastępuje obiekt testowy `SimpleNamespace(total_incl_tax=...)`, a żądanie powstaje przez `RequestFactory`.
`SimpleTestCase` blokuje dostęp do bazy, a Django nie tworzy nawet bazy testowej („Skipping setup of unused database(s): default”).

```python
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
```

Pokrycie tabeli z instrukcji:

| Wartość koszyka | Oczekiwane: pozostało / próg | Test | Wynik |
|---|---|---|---|
| brak koszyka | 200,00 / False | `test_no_basket` | ok |
| 0,00 | 200,00 / False | `test_total_0_00` | ok |
| 150,00 | 50,00 / False | `test_total_150_00` | ok |
| 199,99 | 0,01 / False | `test_total_199_99` | ok |
| 200,00 | 0,00 / True | `test_total_200_00` | ok |
| 250,00 | 0,00 / True | `test_total_250_00` | ok |
| 2999,00 | 0,00 / True | `test_total_2999_00` | ok |
| `total_incl_tax = None` | 200,00 / False | `test_total_incl_tax_none` | ok |

## 8. Rzeczywiste wyniki testów

`python manage.py test mini_shop -v 2` (w `C:\lab4 ecommerce\mini-shop`):

```
Found 10 test(s).
Skipping setup of unused database(s): default.
System check identified no issues (0 silenced).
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
Ran 10 tests in 0.001s

OK
```
(kod wyjścia 0)

## 9. Materiał dowodowy

Zrzuty są rzeczywistymi przechwyceniami okien konsoli (conhost + PowerShell), w których faktycznie wykonano polecenia.
Skrypt `automatyzacja/lab4_zrzuty.ps1` otwiera okno, uruchamia w nim polecenie i zapisuje zawartość okna do PNG przez Win32 `PrintWindow`.

| Plik | Zawartość |
|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\01_context_processors_kod.png` | `Get-Content mini_shop\context_processors.py` |
| `C:\lab4 ecommerce\zrzuty_lab4\02_manage_check.png` | `manage.py check` → „System check identified no issues (0 silenced).” |
| `C:\lab4 ecommerce\zrzuty_lab4\03_testy_jednostkowe.png` | `manage.py test mini_shop -v 2` → „Ran 10 tests … OK” |

Linia nagłówka w oknach to echo `PS> python manage.py …`. Faktycznie wywoływany jest interpreter `...\ecommercelab3\.venv\Scripts\python.exe` podany pełną ścieżką.

## 10. Wykryte problemy

1. **Interpreter współdzielony z LAB3.** Kopia nie ma własnego `.venv`, zgodnie z zakazem instalowania pakietów. Działa wyłącznie z interpreterem `...\ecommercelab3\.venv\Scripts\python.exe` podanym pełną ścieżką. Usunięcie lub przeniesienie projektu LAB3 uniemożliwi uruchomienie LAB4.
2. **Analityka Oscara zapisuje do bazy przy każdym wyświetleniu produktu** (`analytics_productrecord`). Baza kopii nie jest więc bitowo identyczna ze źródłową. To normalne działanie sklepu, ograniczone do kopii.
3. **Próg 200 zł a ceny produktów.** Najtańszy produkt kosztuje 2 999 PLN, więc w działającym sklepie każdy niepusty koszyk od razu osiąga próg. Przypadku „brakuje X zł” nie da się pokazać na istniejących produktach. Zgodnie z poleceniem próg i produkty pozostawiono bez zmian; ten przypadek trzeba będzie rozwiązać w kolejnym etapie.
4. **Pliki `__pycache__` z LAB3 zostały skopiowane.** Są to tylko pliki `.pyc`, nieszkodliwe, odbudowywane automatycznie.
5. Pierwsza próba zrzutów nie znalazła okna konsoli (tytuł pojawił się po ponad 10 s), a okno o szerokości 1400 px zostało zwinięte przez konsolę. Poprawiono wyszukiwanie okna i szerokość, a ostateczne zrzuty zweryfikowano wizualnie.

## 11. Gotowość do E2

**Gotowy.** Kopia jest odizolowana (własna baza, Whoosh i media; źródło nienaruszone), przechodzi `check` i ma wszystkie migracje.
Context processor jest zaimplementowany zgodnie z instrukcją, a 10 testów jednostkowych przechodzi.
Do zrobienia w E2 (zgodnie z ograniczeniami E1 nie wykonano): rejestracja `mini_shop.context_processors.delivery_progress` w `TEMPLATES['OPTIONS']['context_processors']` oraz wykorzystanie zmiennych w szablonie koszyka.
