# E3 – Kopia i weryfikacja szablonu koszyka

Data: 2026-12-12. Projekt: `C:\lab4 ecommerce\mini-shop`.
Interpreter: `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe` (bez zmian, bez instalacji).
Wszystkie wyniki pochodzą z faktycznie wykonanych poleceń.

## 1. Ścieżki szablonu

| | Ścieżka |
|---|---|
| Źródło (oryginał Oscara 4.2.1) | `C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Lib\site-packages\oscar\templates\oscar\basket\basket.html` |
| Cel (kopia lokalna) | `C:\lab4 ecommerce\mini-shop\templates\oscar\basket\basket.html` |

## 2. Wykonane polecenie kopiowania

Polecenie z instrukcji uruchomiłem w katalogu `C:\lab4 ecommerce\mini-shop`, z pełną ścieżką do interpretera, w oknie konsoli nagranym na zrzucie 07:

```powershell
& 'C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe' -c "import oscar,pathlib,shutil; s=pathlib.Path(oscar.__file__).parent/'templates/oscar/basket/basket.html'; d=pathlib.Path('templates/oscar/basket/basket.html'); d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(s,d); print(s)"
```

Wynik (wypisana ścieżka źródłowa):

```
C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Lib\site-packages\oscar\templates\oscar\basket\basket.html
```

Polecenie utworzyło katalog `templates/oscar/basket/`. `shutil.copy2` zachował też datę modyfikacji oryginału (2026-11-29 09:18:42, 1029 B).

## 3. Sumy SHA-256

| Plik | SHA-256 |
|---|---|
| oryginał | `172a2597137b59e57147a9d958dfcabb08360987b96207f2cc5d71a3f9255d0e` |
| kopia | `172a2597137b59e57147a9d958dfcabb08360987b96207f2cc5d71a3f9255d0e` |

Zgodność sprawdziłem trzema niezależnymi metodami: `Get-FileHash -Algorithm SHA256` (zrzut 07, „SHA-256 ZGODNE”), `sha256sum` i porównanie bajtowe `cmp` („identyczne bajtowo”).
Po wszystkich testach i zrzutach SHA-256 kopii jest nadal taka sama: zawartość szablonu nie została zmieniona.

## 4. Pełna zawartość skopiowanego szablonu

`mini-shop/templates/oscar/basket/basket.html` (36 linii + końcowy znak nowej linii):

```django
{% extends "oscar/layout.html" %}
{% load i18n %}

{% block title %}
    {% trans "Basket" %} | {{ block.super }}
{% endblock %}

{% block breadcrumbs %}
    <nav aria-label="breadcrumb">
        <ol class="breadcrumb">
            <li class="breadcrumb-item"><a href="{{ homepage_url }}">{% trans "Home" %}</a></li>
            <li class="breadcrumb-item active" aria-current="page">{% trans "Basket" %}</li>
        </ol>
    </nav>
{% endblock %}

{# Hide mini-basket so we don't have two baskets to keep in sync #}
{% block mini_basket %}{% endblock %}

{% block headertext %}
    {% trans "Basket" %}
{% endblock %}

{% block content %}
    {# Use a partial template so that AJAX can be used to re-render basket #}
    {% include 'oscar/basket/partials/basket_content.html' %}
{% endblock content %}

{% block onbodyload %}
    {{ block.super }}
    {# We pass in the URL to send AJAX requests to #}
    var options = {
        'basketURL': '{% url 'basket:summary' %}'
    };
    oscar.basket.init(options);
{% endblock %}
```

## 5. Analiza struktury szablonu

### 5.1 Dziedziczenie i źródło poszczególnych szablonów

Lokalizacje odczytane przez `get_template(...).origin.name`:

```
oscar/basket/basket.html                    -> C:\lab4 ecommerce\mini-shop\templates\oscar\basket\basket.html   (kopia lokalna)
oscar/basket/partials/basket_content.html   -> ...\.venv\Lib\site-packages\oscar\templates\oscar\basket\partials\basket_content.html
oscar/basket/partials/basket_totals.html    -> ...\.venv\Lib\site-packages\oscar\templates\oscar\basket\partials\basket_totals.html
oscar/layout.html                           -> ...\.venv\Lib\site-packages\oscar\templates\oscar\layout.html
oscar/base.html                             -> ...\.venv\Lib\site-packages\oscar\templates\oscar\base.html
```

Łańcuch dziedziczenia i dołączania:

```
oscar/base.html                       (szkielet HTML, bloki title, onbodyload…)
 └─ oscar/layout.html                 (nagłówek, nawigacja, <div id="content_inner">{% block content %}</div>)
     └─ oscar/basket/basket.html      ← KOPIA LOKALNA (nadpisuje bloki title, breadcrumbs, mini_basket, headertext, content, onbodyload)
         └─ {% include %} oscar/basket/partials/basket_content.html     (oryginał z .venv)
             └─ {% include %} oscar/basket/partials/basket_totals.html  (oryginał z .venv, with editable=1)
```

Kopia nadpisuje wyłącznie `basket.html`. Partiale nadal pochodzą z pakietu Oscara, bo `TEMPLATES['DIRS']` ma pierwszeństwo przed `APP_DIRS` tylko dla plików, które istnieją lokalnie.

### 5.2 Blok `{% block content %}` (linie 24–27)

```django
24: {% block content %}
25:     {# Use a partial template so that AJAX can be used to re-render basket #}
26:     {% include 'oscar/basket/partials/basket_content.html' %}
27: {% endblock content %}
```

W `oscar/layout.html` ten blok jest owinięty elementem `<div id="content_inner">{% block content %}{% endblock %}</div>`.
To zdanie wyjaśnia późniejszy problem z AJAX (pkt 7).

### 5.3 Dołączanie `basket_content.html`

Linia 26 dołącza partial przez `{% include %}` bez `with` ani `only`, więc partial dziedziczy cały kontekst strony, łącznie ze zmiennymi z context processorów.
Partial (oryginał, 230 linii) zawiera m.in. bloki `basket_form_headers`, `basket_form_main` (formset linii koszyka `#basket_formset`), `vouchers`, `baskettotals`, `formactions` („Proceed to checkout”), `emptybasket` („Your cart is empty.”) i `savedbasket`.

### 5.4 Renderowanie `basket_totals.html`

`basket_content.html`, linie 145–152:

```django
{% block baskettotals %}
    <div class="col-sm-6">
        <div class="sub-header"><h2>{% trans "Totals" %}</h2></div>
        {% include 'oscar/basket/partials/basket_totals.html' with editable=1 %}
    </div>
{% endblock baskettotals %}
```

`basket_totals.html` renderuje `<div id="basket_totals">` z tabelą sum: rabaty, `basket_total` oraz `shipping_totals` (metoda i koszt dostawy z kontekstu widoku: `shipping_method`, `shipping_charge`).
Wartości dostawy pochodzą z `BasketView.get_context_data()`, a nie z naszego context processora.
Domyślne `Repository.methods = (Free(),)` powoduje, że Oscar zawsze pokazuje „Free shipping” (ustalenie z E0).

### 5.5 Mechanizm aktualizacji przez AJAX

1. `basket.html`, linie 29–36: `oscar.basket.init({'basketURL': '/basket/'})`.
2. `oscar/static/oscar/js/oscar/ui.js`, `o.basket.init`: delegowane zdarzenia na `#content_inner`. Wysłanie `#basket_formset` (zmiana ilości i „Update”) oraz linki remove/save (`checkAndSubmit` → `form.submit()`) trafiają do `submitBasketForm`.
3. `submitBasketForm`: `$.post(o.basket.url, payload, o.basket.submitFormSuccess, 'json')`. jQuery dodaje nagłówek `X-Requested-With: XMLHttpRequest`, który `oscar.core.utils.is_ajax` rozpoznaje.
4. Serwer, `BasketView.formset_valid` (oscar/apps/basket/views.py, linie 194–222): przy żądaniu AJAX przeładowuje `request.basket` z bazy, ponownie stosuje oferty i wywołuje `json_response()`.
5. `json_response()` (linie 225–234) renderuje **wyłącznie** `oscar/basket/partials/basket_content.html` przez `render_to_string(..., request=self.request)` i zwraca JSON `{"content_html": …, "messages": …}`.
6. Klient, `submitFormSuccess`: `$('#content_inner').html(data.content_html);`, czyli **cała** zawartość `#content_inner` zostaje zastąpiona wyrenderowanym partialem.

## 6. Miejsce wstawienia komunikatu w E4

Nie mam treści instrukcji wykładowcy, a tylko polecenia etapów E0–E3. Wskazanie wynika z polecenia E3: komunikat ma trafić do lokalnej kopii `basket.html`, a jedynym blokiem z treścią koszyka jest `{% block content %}`.

**Plik:** `mini-shop/templates/oscar/basket/basket.html`
**Miejsce:** wewnątrz `{% block content %}`, bezpośrednio po linii 24, przed komentarzem z linii 25 i `include` z linii 26:

```django
24: {% block content %}
        ← tu komunikat (nowe linie 25…), oparty na free_shipping_achieved / free_shipping_remaining / free_shipping_threshold
25:     {# Use a partial template so that AJAX can be used to re-render basket #}
26:     {% include 'oscar/basket/partials/basket_content.html' %}
27: {% endblock content %}
```

Uzasadnienie:
- To jedyny blok `basket.html` z treścią koszyka. Komunikat będzie widoczny nad formularzem i nad sumami.
- Zmienne z context processora są dostępne w tym miejscu, co potwierdził test `test_rendered_context_contains_all_three_variables` z E2.
- Komentarz z linii 25 pozostaje przy `include`, którego dotyczy.

## 7. Ograniczenia aktualizacji AJAX – wymagane dodatkowe odświeżanie

**Tak, aktualizacja ilości przez AJAX będzie wymagała dodatkowego odświeżenia komunikatu.** Problem jest poważniejszy niż nieaktualna kwota:

- Komunikat wstawiony w `basket.html` w miejscu z pkt 6 znajdzie się wewnątrz `<div id="content_inner">`.
- Po AJAX-owej zmianie ilości lub usunięciu linii `submitFormSuccess` wykona `$('#content_inner').html(data.content_html)`, a `content_html` zawiera tylko wyrenderowany `basket_content.html`.
- **Komunikat zniknie ze strony** i pojawi się ponownie dopiero po pełnym przeładowaniu `/basket/`.
- Gdyby umieścić go poza `#content_inner` (np. w bloku `header`), nie zniknie, ale pokaże **nieaktualną** kwotę, bo AJAX nie aktualizuje niczego poza `#content_inner`.

Okoliczność ułatwiająca rozwiązanie: `json_response()` renderuje partial z `request=self.request`, więc context processory działają także dla odpowiedzi AJAX. `request.basket` jest przy tym wcześniej przeładowany z bazy, więc `delivery_progress` policzyłby aktualną sumę.
Komunikat w lokalnej kopii `oscar/basket/partials/basket_content.html` odświeżałby się więc automatycznie, bez zmian w JavaScript. Druga możliwość to własny kod JS po `submitFormSuccess`.
Zgodnie z ograniczeniami E3 **nie zaimplementowałem** żadnego rozwiązania; decyzja należy do architekta (E4/E5).

Uwaga dla testu ręcznego: w roboczej bazie najtańszy produkt kosztuje 2 999 PLN. Każda zmiana ilości utrzymuje więc stan „próg osiągnięty”, a zmianę stanu komunikatu przez AJAX da się pokazać tylko na produkcie poniżej 200 zł.

## 8. Weryfikacja mechanizmu nadpisywania

```
PS> python manage.py shell -c "from django.template.loader import get_template; template = get_template('oscar/basket/basket.html'); print(template.origin.name)"
C:\lab4 ecommerce\mini-shop\templates\oscar\basket\basket.html
```

Loader: `django.template.loaders.filesystem.Loader` (z `TEMPLATES['DIRS']`). Wynik jest zgodny z oczekiwaną lokalizacją (zrzut 09).

## 9. Kod nowych testów

Do `mini-shop/mini_shop/test_integration.py` dodałem import, stałą i dwa testy. Istniejące 26 testów pozostało bez zmian.

```python
from django.template.loader import get_template
from django.test import SimpleTestCase, TestCase, override_settings   # dodano SimpleTestCase

LOCAL_BASKET_TEMPLATE = settings.BASE_DIR / "templates" / "oscar" / "basket" / "basket.html"


class BasketTemplateOverrideTests(SimpleTestCase):
    def test_loader_resolves_local_basket_template(self):
        template = get_template("oscar/basket/basket.html")
        self.assertEqual(Path(template.origin.name), LOCAL_BASKET_TEMPLATE)
        self.assertTrue(LOCAL_BASKET_TEMPLATE.is_file())


class EmptyBasketPageTests(ShopTestCase):
    # ... (istniejące testy bez zmian)

    def test_basket_page_renders_local_template(self):
        basket = next(t for t in self.response.templates if t.name == "oscar/basket/basket.html")
        self.assertEqual(Path(basket.origin.name), LOCAL_BASKET_TEMPLATE)
```

- `test_loader_resolves_local_basket_template` sprawdza, który plik wybiera loader szablonów.
- `test_basket_page_renders_local_template` sprawdza szablon **rzeczywiście wyrenderowany** przy żądaniu GET `/basket/`, przechodzącym przez middleware i `BasketView` (`response.templates`).

**Kontrola, czy testy rozróżniają oba stany:** testy dodałem **przed** skopiowaniem szablonu i uruchomiłem. Oba nie przeszły:

```
FAIL: test_basket_page_renders_local_template (...)
AssertionError: WindowsPath('C:/Users/krzysztof/Desktop/ecommerce lab3/ec[73 chars]tml') != WindowsPath('C:/lab4 ecommerce/mini-shop/templates/oscar/[15 chars]tml')
FAIL: test_loader_resolves_local_basket_template (...)
AssertionError: WindowsPath('C:/Users/krzysztof/Desktop/ecommerce lab3/ec[73 chars]tml') != WindowsPath('C:/lab4 ecommerce/mini-shop/templates/oscar/[15 chars]tml')
Ran 2 tests in 0.060s
FAILED (failures=2)
```

Po skopiowaniu szablonu oba przechodzą.

## 10. Wyniki wszystkich testów

`python manage.py test mini_shop -v 2`. Pominąłem linie `Applying …` tworzenia bazy testowej, ostrzeżenie Whoosh (pkt 13) przeniosłem w osobne miejsce, a wiersze wyrównałem.

```
Found 28 test(s).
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
Ran 28 tests in 0.363s

OK
```
(kod wyjścia 0). Przebieg na zrzucie 11: `Ran 28 tests in 0.311s`, `OK`. Wynik: 26 dotychczasowych testów plus 2 nowe, wszystkie przechodzą.

## 11. Kontrola Django i uruchomienie sklepu

| Polecenie | Wynik | Kod wyjścia |
|---|---|---|
| `python manage.py check` | `System check identified no issues (0 silenced).` | 0 |
| `python manage.py test mini_shop -v 2` | `Ran 28 tests … OK` | 0 |
| `python manage.py makemigrations --check --dry-run` | `No changes detected` | 0 |

Sklep uruchomiony poleceniem `runserver 127.0.0.1:8049 --noreload` (po testach zatrzymany):

| Sprawdzenie | Wynik |
|---|---|
| `/` | 302 → katalog |
| `/catalogue/` (katalog) | 200, 15 088 B, ceny PLN 2,999.00 / 4,199.00 / 6,999.00 |
| `/basket/` (koszyk) | 200, **5 997 B, tyle samo co w E0 z oryginalnym szablonem**; „Your cart is empty.”, `id="content_inner"`, `oscar.basket.init(options)` |
| błędy renderowania | 0 wystąpień `TemplateSyntaxError`/`Traceback`/`VariableDoesNotExist` w HTML; 0 linii `error/traceback/exception` w logu serwera |
| LAB3 – `/catalogue/laptop-lenovo-thinkbook_1/` | 200; „Mój  szablon details nadpisany”, „Informacje o produkcie”, atrybuty Producent, Model, Okres gwarancji, Kraj produkcji |
| przeglądarka (Chrome) | strona koszyka załadowana razem ze statykami (`styles.css`, `ui.js`, `bootstrap.bundle.min.js`, fonty – wszystkie 200), zrzut 10 |

## 12. Utworzone i zmodyfikowane pliki

| Plik | Operacja |
|---|---|
| `mini-shop/templates/oscar/basket/basket.html` | utworzony (kopia 1:1 oryginału, bez zmian treści) |
| `mini-shop/templates/oscar/basket/` | katalog utworzony przez polecenie kopiowania |
| `mini-shop/mini_shop/test_integration.py` | zmodyfikowany: +2 testy, +1 stała, +2 importy |
| `automatyzacja/lab4_zrzuty.ps1` | zmodyfikowany: etapy `E3-kopia` i `E3`, zrzut okna przeglądarki, 2 s pauzy przed poleceniem w oknie konsoli, dopasowanie tytułu okna wzorcem |
| `zrzuty_lab4/07…11_*.png` | utworzone (5 plików) |
| `E3_REPORT.md` | utworzony |
| `mini-shop/db.sqlite3` | zmieniony wyłącznie licznik `analytics_productrecord` (wyświetlenia produktu 1: 20 → 22) przez dwa żądania GET strony produktu przy kontroli LAB3 (pkt 13) |

Niezmienione: `settings.py`, `context_processors.py`, `tests.py`, próg 200 zł, mechanizm dostawy i AJAX, `media/`, `whoosh_index/` (MD5 bez zmian), projekt LAB3 (MD5 wszystkich plików i `git status` bez zmian), `.venv`.
Zrzuty 01–06 z E1/E2 są zachowane.

## 13. Materiał dowodowy

Rzeczywiste przechwycenia okien (Win32 `PrintWindow`) wykonane przez `automatyzacja\lab4_zrzuty.ps1 -Etap E3-kopia` oraz `-Etap E3`. Wszystkie obejrzałem i są czytelne.

| Plik | Zawartość |
|---|---|
| `C:\lab4 ecommerce\zrzuty_lab4\07_kopia_szablonu_koszyka.png` | wykonanie polecenia kopiowania w konsoli, wypisana ścieżka źródłowa, SHA-256 obu plików, „SHA-256 ZGODNE” |
| `C:\lab4 ecommerce\zrzuty_lab4\08_struktura_szablonu_koszyka.png` | lokalny `basket.html` z numerami linii 1–36 |
| `C:\lab4 ecommerce\zrzuty_lab4\09_lokalizacja_szablonu.png` | `get_template(...).origin.name` → `C:\lab4 ecommerce\mini-shop\templates\oscar\basket\basket.html` |
| `C:\lab4 ecommerce\zrzuty_lab4\10_koszyk_przed_modyfikacja.png` | okno Google Chrome: `127.0.0.1:8049/basket/`, pusty koszyk „Your cart is empty.” |
| `C:\lab4 ecommerce\zrzuty_lab4\11_testy_regresji_E3.png` | `manage.py test mini_shop -v 2`: 28 testów `ok`, `Ran 28 tests in 0.311s`, `OK` |

## 14. Wykryte problemy

1. **AJAX usuwa komunikat** umieszczony w `basket.html` (pkt 7). To najważniejsze ryzyko dla E4. Do decyzji architekta: lokalna kopia partiala `basket_content.html` albo kod JS.
2. **Zrzut przeglądarki, pierwsza próba (Edge):** świeży profil Edge wyświetlił okno dialogowe, które przyciemniło stronę, a `PrintWindow` go nie uchwycił. Przeszedłem na Google Chrome z tymczasowym profilem (`--no-first-run --disable-search-engine-choice-screen`). Profil tymczasowy został usunięty po zrzucie, a profil przeglądarki użytkownika nie był używany. W prawym górnym rogu Chrome widać plakietkę profilu „Wymagane działanie” dotyczącą konta przeglądarki, niezwiązaną ze sklepem.
3. **Zrzuty konsoli:** przy pierwszym podejściu okno przeszło w tryb zaznaczania (tytuł „Wybierz …”) i skrypt go nie znalazł. Tekst w zrzucie 08 przewinął się, bo został wypisany przed powiększeniem okna. Poprawiłem to (dopasowanie tytułu wzorcem, 2 s pauzy) i powtórzyłem zrzuty 08–11.
4. **Analityka Oscara** podbija licznik wyświetleń produktu w roboczej bazie przy każdej wizycie na stronie produktu (20 → 22 w E3). To normalne działanie sklepu; produkty, ceny i stany pozostały bez zmian.
5. Ostrzeżenie `Whoosh does not handle query faceting.` w testach stron katalogu i wyszukiwarki jest znane i nieszkodliwe.
6. Problemy z poprzednich etapów nadal obowiązują: interpreter jest współdzielony z LAB3, a ceny produktów (min. 2 999 PLN) przekraczają próg 200 zł.

## 15. Gotowość do E4

**Gotowy.** Lokalna kopia `basket.html` jest identyczna z oryginałem (SHA-256 zgodne) i Django faktycznie jej używa, co potwierdzają loader, renderowany widok i 2 nowe testy.
Kontrola `check`/`makemigrations` jest czysta, wszystkie 28 testów przechodzi, a sklep renderuje pusty koszyk bez błędów.
Miejsce komunikatu w E4 to `basket.html`, wewnątrz `{% block content %}`, po linii 24. Przed implementacją architekt musi rozstrzygnąć, jak obsłużyć znikanie komunikatu po aktualizacji koszyka przez AJAX (pkt 7).
