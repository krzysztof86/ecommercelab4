# ecommercelab3 – Django Oscar: rozszerzenie katalogu produktów (LAB3)

Mini-sklep Django Oscar rozwijany na kolejnych laboratoriach:

| Lab | Zakres | Sprawozdanie |
|-----|--------|--------------|
| 1 | instalacja Oscara, katalog, koszyk, checkout, zamówienie | (repozytorium lab1) |
| 2 | architektura: moduły, własność danych, API, awarie | `Sprawozdanie_LAB2_Django_Oscar.docx` |
| 3 | **atrybuty produktów + nadpisanie szablonu `detail.html`** | `Sprawozdanie_LAB3_Django_Oscar.docx` |

## Struktura

```
ecommercelab3/
  Sprawozdanie_LAB3_Django_Oscar.docx   sprawozdanie z LAB3
  requirements.txt                      zależności (pip install -r requirements.txt)
  mini-shop/                            projekt Django
    mini_shop/settings.py               TEMPLATES: 'DIRS': [BASE_DIR / 'templates']
    templates/oscar/catalogue/detail.html   LAB3: kopia szablonu Oscara z sekcją atrybutów
    db.sqlite3                          baza z produktami, atrybutami i zamówieniami
  zrzuty/                               zrzuty ekranu LAB3
  zrzuty_lab2/, analiza/, api_przyklady/, symulacje/, docs/   materiały LAB2
  automatyzacja/                        skrypty, które wykonały laboratoria i zbudowały sprawozdania
```

## LAB3 krok po kroku (PowerShell)

**0. Start** – w katalogu repozytorium:

```
.\.venv\Scripts\Activate.ps1
cd .\mini-shop
python manage.py check
```

Ma się pojawić `System check identified no issues (0 silenced).`

**1. Wersja i lokalizacja Oscara**

```
python -m pip show django-oscar
python -c "import oscar; print(oscar.__file__)"
```

**2. Oryginalny szablon produktu** (tylko odczyt – nie edytujemy niczego w `.venv`)

```
python -c "import oscar,pathlib; p=pathlib.Path(oscar.__file__).parent/'templates/oscar/catalogue/detail.html'; print(p); print('ISTNIEJE:',p.exists())"
```

**3. `settings.py` → `TEMPLATES`** – w pierwszym słowniku:

```python
'DIRS': [BASE_DIR / 'templates'],   # było: []
'APP_DIRS': True,                    # bez zmian
```

`DIRS` to katalogi przeszukiwane **przed** szablonami aplikacji – plik z projektu wygrywa z plikiem Oscara.

**4. Kopia szablonu do projektu**

```
python -c "import oscar,pathlib,shutil; src=pathlib.Path(oscar.__file__).parent/'templates/oscar/catalogue/detail.html'; dst=pathlib.Path('templates/oscar/catalogue/detail.html'); dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst); print('Skopiowano:',src,'->',dst)"
tree templates /F
```

**5. Atrybuty w Dashboard** – `python manage.py runserver`, potem http://127.0.0.1:8000/dashboard/:

1. **Catalog → Product Types → Laptop → zakładka Attributes**
2. w pustych wierszach: nazwa / kod / typ **Text**:
   `Producent` / `producent`, `Model` / `model`, `Okres gwarancji` / `okres_gwarancji` → **Save**
   (kod: małe litery, bez spacji i polskich znaków)
3. **Catalog → Products →** produkt → zakładka **Attributes** → wpisz wartości → **Save** (minimum dwa produkty)

**6. Edycja kopii szablonu** – `mini-shop\templates\oscar\catalogue\detail.html`, pod linią
`<h1>{{ product.get_title }}</h1>` wklej:

```django
{% if product.attribute_values.all %}
<section class="card card-body my-3">
  <h2>Informacje o produkcie</h2>
  <dl>
    {% for av in product.attribute_values.all %}
      <dt>{{ av.attribute.name }}</dt>
      <dd>{{ av.value_as_text }}</dd>
    {% endfor %}
  </dl>
</section>
{% endif %}
```

**7. Kontrola** – dopisz chwilowo `<p>Mój szablon produktu</p>`, odśwież stronę produktu (napis widać → Django używa kopii z projektu), usuń napis.

**Testy:** (1) produkt z atrybutami, (2) drugi produkt – własne wartości, (3) zmiana wartości w Dashboard → widać po odświeżeniu,
(4) produkt bez wartości (`Lenovo ThinkPad X1 Carbon`) – strona działa, sekcja ukryta.
**Samodzielna modyfikacja:** atrybut `Kraj produkcji` / `kraj_produkcji` – pojawia się na stronie bez zmiany szablonu.

## Uruchomienie po sklonowaniu repozytorium

```
git clone https://github.com/krzysztof86/ecommercelab3.git
cd ecommercelab3
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd mini-shop
python manage.py rebuild_index --noinput
python manage.py runserver
```

## PythonAnywhere

Konsola **Bash** na PythonAnywhere (`TWOJLOGIN` = login PythonAnywhere):

```
git clone https://github.com/krzysztof86/ecommercelab3.git ~/ecommercelab3
mkvirtualenv --python=/usr/bin/python3.13 oscar-venv
pip install -r ~/ecommercelab3/requirements.txt
cd ~/ecommercelab3/mini-shop
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py rebuild_index --noinput
```

Zakładka **Web → Add a new web app → Manual configuration** (ten sam Python):

- **Virtualenv:** `/home/TWOJLOGIN/.virtualenvs/oscar-venv`
- **Source code / Working directory:** `/home/TWOJLOGIN/ecommercelab3/mini-shop`
- **Static files:** `/static/` → `/home/TWOJLOGIN/ecommercelab3/mini-shop/staticfiles`,
  `/media/` → `/home/TWOJLOGIN/ecommercelab3/mini-shop/media`
- **Plik WSGI** – całą zawartość zastąp:

```python
import os
import sys

path = '/home/TWOJLOGIN/ecommercelab3/mini-shop'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'mini_shop.settings'
os.environ['DJANGO_DEBUG'] = '0'
os.environ['DJANGO_SECRET_KEY'] = 'WKLEJ-TU-DLUGI-LOSOWY-KLUCZ'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Klucz wygenerujesz w konsoli Bash (przy aktywnym `oscar-venv`):
`python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"`

W sekcji **Security** zakładki Web włącz **Force HTTPS** (ciasteczka sesji i CSRF są na serwerze wysyłane tylko po HTTPS).

Potem **Reload**. Aktualizacja po nowym `git push`: `cd ~/ecommercelab3 && git pull`, a następnie **Reload**.

`settings.py` czyta `DJANGO_DEBUG` i `DJANGO_SECRET_KEY` ze zmiennych środowiskowych: lokalnie działa tryb
deweloperski, na serwerze `DEBUG = False` i prawdziwy, niejawny klucz (nie trafia do repozytorium).
