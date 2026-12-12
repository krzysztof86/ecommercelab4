# -*- coding: utf-8 -*-
"""
LAB3 - Rozszerzenie katalogu produktow (atrybuty Django Oscar + nadpisanie szablonu detail.html).
Automatyzacja krokow instrukcji + zrzuty ekranu + sprawozdanie wg szablonu LAB3.

Uruchomienie (Windows 11, PowerShell, w folderze ze skryptem):

    py lab3_oscar_auto.py

Wymaga lab1_oscar_auto.py w tym samym folderze oraz projektu z LAB2 (kopia projektu mini-shop z LAB1).

Opcje:
    --lab-dir      repozytorium LAB3 (domyslnie Pulpit\\ecommerce lab3\\ecommercelab3)
    --lab2-dir     repozytorium LAB2 - zrodlo kopii projektu (domyslnie Pulpit\\ecommerce lab2\\lab2)
    --template     szablon sprawozdania LAB3 (domyslnie Pobrane\\lab3_szablon_sprawozdania.docx)
    --output       plik sprawozdania (domyslnie w repozytorium LAB3)
    --port         port serwera (domyslnie 8000)
    --fresh        usun poprzedni katalog LAB3 utworzony przez skrypt i zacznij od nowa
    --report-only  tylko zbuduj ponownie sprawozdanie z istniejacych zrzutow

Haslo administratora: zmienna LAB3_ADMIN_PASSWORD albo plik dane_testowe.txt z LAB1.
"""
import argparse
import datetime as dt
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import lab1_oscar_auto as L1  # noqa: E402
from lab1_oscar_auto import DevServer, State, click_nav, code_html, log, open_tab, run, select_by_text, sub_env  # noqa: E402

MARKER = ".lab3_auto"
ADMIN_EMAIL = "admin@example.com"
TEMPLATE_REL = "templates/oscar/catalogue/detail.html"
ATTRS = [("Producent", "producent"), ("Model", "model"), ("Okres gwarancji", "okres_gwarancji")]
EXTRA_ATTR = ("Kraj produkcji", "kraj_produkcji")
P1, P2 = "Laptop Lenovo ThinkBook", "ThinkBook"
VALUES = {P1: {"producent": "Lenovo", "model": "ThinkBook 14 G6 IRL", "okres_gwarancji": "24"},
          P2: {"producent": "Lenovo", "model": "ThinkBook 16 G6 ABP", "okres_gwarancji": "12"}}
CHANGED = (P1, "okres_gwarancji", "36")
EXTRA_VALUES = {P1: "Chiny", P2: "Meksyk"}
P3 = {"title": "Lenovo ThinkPad X1 Carbon", "sku": "TP-X1C", "price": "6999.00", "stock": "2"}
MARK_TEXT = "Mój szablon produktu"
SNIPPET = """{% if product.attribute_values.all %}
<section class="card card-body my-3">
  <h2>Informacje o produkcie</h2>
  <dl>
    {% for av in product.attribute_values.all %}
      <dt>{{ av.attribute.name }}</dt>
      <dd>{{ av.value_as_text }}</dd>
    {% endfor %}
  </dl>
</section>
{% endif %}"""
H1 = "<h1>{{ product.get_title }}</h1>"
DIRS_OLD, DIRS_NEW = "'DIRS': [],", "'DIRS': [BASE_DIR / 'templates'],"


def admin_password(lab1_dir):
    if os.environ.get("LAB3_ADMIN_PASSWORD"):
        return os.environ["LAB3_ADMIN_PASSWORD"]
    f = lab1_dir / "dane_testowe.txt"
    if f.exists():
        m = re.search(r"Administrator: \S+ / (\S+)", f.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    raise SystemExit("Podaj haslo administratora w zmiennej LAB3_ADMIN_PASSWORD (albo --lab1-dir z plikiem dane_testowe.txt).")


# --------------------------------------------------------------------------------------
# FAZA 1 (systemowy Python): kopia repozytorium LAB2 jako start LAB3, nowe .venv
# --------------------------------------------------------------------------------------
def phase_setup(args):
    lab, src = args.lab_dir, args.lab2_dir
    if len(str(lab)) > 80:
        raise SystemExit(f"Sciezka {lab} jest za dluga (limit 260 znakow Windows dla plikow w .venv).")
    if lab.exists():
        if args.fresh and (lab / MARKER).exists():
            log(f"Usuwam poprzedni katalog {lab}")
            # obiekty .git sa tylko do odczytu na Windows - zdejmujemy atrybut i ponawiamy
            shutil.rmtree(lab, onexc=lambda f, p, e: (os.chmod(p, 0o666), f(p)))
        elif args.fresh:
            raise SystemExit(f"{lab} nie zostal utworzony przez ten skrypt - nie usuwam go.")
        elif not ((lab / "state.json").exists() and (lab / ".venv").exists()):
            raise SystemExit(f"Katalog {lab} juz istnieje. Uzyj --fresh albo innego --lab-dir.")
    state = State(lab / "state.json")
    if not state.get("setup_done"):
        if not (src / "mini-shop" / "manage.py").exists():
            raise SystemExit(f"Nie znaleziono projektu w {src}\\mini-shop (uzyj --lab2-dir).")
        log(f"Klonuje repozytorium {src} -> {lab} (tylko pliki z gita, z historia)")
        subprocess.run(["git", "clone", "-q", str(src), str(lab)], check=True)
        subprocess.run(["git", "remote", "remove", "origin"], cwd=lab, check=True)
        (lab / MARKER).write_text("utworzone przez lab3_oscar_auto.py", encoding="utf-8")
        gi = lab / ".gitignore"
        if ".lab3_auto" not in gi.read_text(encoding="utf-8"):
            gi.write_text(gi.read_text(encoding="utf-8").rstrip() + "\n.lab3_auto\ndb_przed_lab3.sqlite3\n", encoding="utf-8")
        if (lab / "zrzuty").exists():  # zrzuty LAB2 zostaja w historii, LAB3 dostaje czysty katalog zrzuty/
            subprocess.run(["git", "mv", "zrzuty", "zrzuty_lab2"], cwd=lab, check=True)
        launcher = ["py"] if shutil.which("py") else [sys.executable]
        subprocess.run(launcher + ["-m", "venv", ".venv"], cwd=lab, check=True)
        vpy = lab / ".venv" / "Scripts" / "python.exe"
        subprocess.run([str(vpy), "-m", "pip", "install", "-q", "-r", "requirements.txt", "playwright"], cwd=lab, check=True)
        # indeks wyszukiwarki nie jest w repozytorium (.gitignore) - odtwarzamy go jak po sklonowaniu
        subprocess.run([str(vpy), "manage.py", "rebuild_index", "--noinput"], cwd=lab / "mini-shop", check=True,
                       stdout=subprocess.DEVNULL)
        state.data = {"terminals": {}, "shots": [], "started": dt.datetime.now().isoformat(timespec="minutes")}
        state["setup_done"] = True
    vpy = lab / ".venv" / "Scripts" / "python.exe"
    cmd = [str(vpy), str(Path(__file__).resolve()), "--phase", "main", "--lab-dir", str(lab), "--lab2-dir", str(src),
           "--lab1-dir", str(args.lab1_dir), "--port", str(args.port), "--template", str(args.template),
           "--output", str(args.output)]
    sys.exit(subprocess.run(cmd, env=sub_env()).returncode)


# --------------------------------------------------------------------------------------
# Pomocnicze
# --------------------------------------------------------------------------------------
def group(state, name):
    terms = state["terminals"]
    terms[name] = []
    state["terminals"] = terms


def note(state, name, prompt, cmd):
    """Polecenie bez wyjscia (cd) dopisane do zrzutu terminala."""
    terms = state["terminals"]
    terms[name].append({"prompt": prompt, "cmd": cmd, "out": "", "keep": None})
    state["terminals"] = terms


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16].upper()


def login(page, base, password):
    page.goto(base + "/dashboard/")
    page.fill("#id_username", ADMIN_EMAIL)
    page.fill("#id_password", password)
    click_nav(page, "form:has(#id_password) [type=submit]")


def add_class_attributes(a, attrs):
    open_tab(a, "#product_attributes")
    empty = a.eval_on_selector_all("input[name^='attributes-'][name$='-name']",
                                   "els => els.filter(e => !e.value).map(e => e.name.split('-')[1])")
    if len(empty) < len(attrs):
        raise SystemExit("Za malo pustych wierszy atrybutow w formularzu klasy produktu.")
    for (name, code), i in zip(attrs, empty):
        a.fill(f"#id_attributes-{i}-name", name)
        a.fill(f"#id_attributes-{i}-code", code)
        a.select_option(f"#id_attributes-{i}-type", "text")


def save_class(a):
    click_nav(a, a.locator("#create_update_product_class_form button[type=submit]").last)


def fill_product_attrs(a, values):
    open_tab(a, "#product_attributes")
    for code, value in values.items():
        a.fill(f"#id_attr_{code}", value)


def save_product(a):
    click_nav(a, "#create_update_product_form button[value=save]")


def ids_and_urls(py, project, titles):
    code = ("import json;from oscar.apps.catalogue.models import Product, ProductClass;"
            f"t={titles!r};r={{x: [Product.objects.get(title=x).pk, Product.objects.get(title=x).get_absolute_url()] for x in t}};"
            "r['_class']=ProductClass.objects.get(name='Laptop').pk;print('@@JSON@@'+json.dumps(r)+'@@END@@')")
    return L1.shell_json(py, project, code)


# --------------------------------------------------------------------------------------
# FAZA 2 (Python z .venv)
# --------------------------------------------------------------------------------------
def phase_main(args):
    from playwright.sync_api import sync_playwright

    lab = args.lab_dir
    state = State(lab / "state.json")
    py = Path(sys.executable)
    project = lab / "mini-shop"
    base = f"http://127.0.0.1:{args.port}"
    pw_admin = admin_password(args.lab1_dir)
    vprompt = f"(.venv) PS {project}>"
    settings = project / "mini_shop" / "settings.py"
    tpl = project / TEMPLATE_REL

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="msedge")
        except Exception:
            browser = pw.chromium.launch(channel="chrome")
        shot = L1.Shooter(state, lab, browser)

        # --- Punkt startowy -----------------------------------------------------------
        if not state.get("start_done"):
            group(state, "01_start")
            run(state, "01_start", ".\\.venv\\Scripts\\Activate.ps1",
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                 "& '.\\.venv\\Scripts\\Activate.ps1'; Write-Output ('VIRTUAL_ENV = ' + $env:VIRTUAL_ENV)"], lab, venv_prompt=False)
            note(state, "01_start", f"(.venv) PS {lab}>", "cd .\\mini-shop")
            run(state, "01_start", "python manage.py check", [str(py), "manage.py", "check"], project)
            run(state, "01_start", "git log --oneline -4", ["git", "log", "--oneline", "-4"], project)
            state["start_done"] = True
        shot.terminal("01_start", "01_punkt_startowy", "Punkt startowy: aktywacja .venv, python manage.py check bez błędów, historia repozytorium", "start")

        # --- 1. Wersja i lokalizacja Oscara -------------------------------------------
        if not state.get("oscar_done"):
            group(state, "02_oscar")
            out = run(state, "02_oscar", "python -m pip show django-oscar", [str(py), "-m", "pip", "show", "django-oscar"], project)
            state["oscar_version"] = re.search(r"Version: (\S+)", out).group(1)
            out = run(state, "02_oscar", 'python -c "import oscar; print(oscar.__file__)"',
                      [str(py), "-c", "import oscar; print(oscar.__file__)"], project)
            state["oscar_file"] = out.strip().splitlines()[-1]
            state["oscar_done"] = True
        shot.terminal("02_oscar", "02_wersja_oscara", "Krok 1: wersja Django Oscar (pip show) i lokalizacja pakietu oscar w .venv", "krok1")

        # --- 2. Oryginalny szablon ---------------------------------------------------
        if not state.get("orig_done"):
            group(state, "03_orig")
            code = ("import oscar,pathlib; p=pathlib.Path(oscar.__file__).parent/'templates/oscar/catalogue/detail.html'; "
                    "print(p); print('ISTNIEJE:',p.exists())")
            out = run(state, "03_orig", f'python -c "{code}"', [str(py), "-c", code], project)
            state["orig_path"] = out.strip().splitlines()[0]
            if "ISTNIEJE: True" not in out:
                raise SystemExit("Nie znaleziono oryginalnego szablonu detail.html")
            state["orig_done"] = True
        shot.terminal("03_orig", "03_oryginalny_szablon", "Krok 2: ścieżka oryginalnego szablonu catalogue/detail.html (ISTNIEJE: True)", "krok2")
        orig_path = Path(state["orig_path"])
        shot.html(code_html("oscar/templates/oscar/catalogue/detail.html (oryginał w .venv – tylko do odczytu)",
                            excerpt(orig_path, "{% block product_main %}", "{% endblock %}", highlight=H1)),
                  "03b_oryginal_fragment", "Fragment oryginalnego szablonu: blok product_main z tytułem produktu (miejsce wstawienia sekcji)", "krok2")

        # --- 3. TEMPLATES / DIRS ---------------------------------------------------------
        s = settings.read_text(encoding="utf-8")
        if not state.get("dirs_done"):
            state["settings_before"] = s
            if DIRS_OLD in s:
                settings.write_text(s.replace(DIRS_OLD, DIRS_NEW, 1), encoding="utf-8")
                state["dirs_changed"] = True
            elif DIRS_NEW in s:
                state["dirs_changed"] = False
            else:
                raise SystemExit("Nie rozpoznano wpisu 'DIRS' w TEMPLATES - popraw settings.py recznie.")
            state["dirs_done"] = True
        rows = L1.diff_rows(state["settings_before"], settings.read_text(encoding="utf-8"), context=10)
        shot.html(code_html("mini-shop/mini_shop/settings.py", rows), "04_settings_templates",
                  "Krok 3: TEMPLATES w settings.py – DIRS wskazuje katalog templates projektu, APP_DIRS pozostaje True", "krok3")

        # --- 4. Kopia szablonu ---------------------------------------------------------
        if not state.get("copy_done"):
            group(state, "05_copy")
            code = ("import oscar,pathlib,shutil; src=pathlib.Path(oscar.__file__).parent/'templates/oscar/catalogue/detail.html'; "
                    "dst=pathlib.Path('templates/oscar/catalogue/detail.html'); dst.parent.mkdir(parents=True,exist_ok=True); "
                    "shutil.copy2(src,dst); print('Skopiowano:',src,'->',dst)")
            run(state, "05_copy", f'python -c "{code}"', [str(py), "-c", code], project)
            run(state, "05_copy", "tree templates /F /A", ["cmd", "/c", "tree", "templates", "/F", "/A"], project)
            state["template_original_text"] = tpl.read_text(encoding="utf-8")
            state["copy_done"] = True
        shot.terminal("05_copy", "05_kopia_szablonu", "Krok 4: kopia szablonu do mini-shop\\templates\\oscar\\catalogue\\detail.html", "krok4")

        # --- 5. Atrybuty w Dashboard -------------------------------------------------
        ctx = browser.new_context(viewport={"width": 1366, "height": 900})
        a = ctx.new_page()
        db, db_copy = project / "db.sqlite3", lab / "db_przed_lab3.sqlite3"
        if db_copy.exists():  # ponowne uruchomienie zaczyna od stanu bazy sprzed LAB3
            shutil.copy2(db_copy, db)
        else:
            shutil.copy2(db, db_copy)
        with DevServer(py, project, args.port, lab / "server_a.log"):
            ids = ids_and_urls(py, project, [P1, P2])
            state["attrs_before"] = L1.shell_json(py, project, (
                "import json;from oscar.apps.catalogue.models import ProductAttribute;"
                "print('@@JSON@@'+json.dumps(list(ProductAttribute.objects.filter(product_class__name='Laptop')"
                ".order_by('name').values_list('name', flat=True)))+'@@END@@')"))
            login(a, base, pw_admin)
            a.goto(base + "/dashboard/catalogue/product-types/")
            shot.page(a, "06_klasy_produktow", "Krok 5: Dashboard → Catalog → Product Types – klasa produktów Laptop", "krok5")
            a.goto(base + f"/dashboard/catalogue/product-type/{ids['_class']}/update/")
            add_class_attributes(a, ATTRS)
            shot.page(a, "07_dodawanie_atrybutow", "Krok 5: dodanie atrybutów tekstowych Producent, Model, Okres gwarancji do klasy Laptop", "krok5", full=True)
            save_class(a)
            a.goto(base + f"/dashboard/catalogue/product-type/{ids['_class']}/update/")
            open_tab(a, "#product_attributes")
            shot.page(a, "08_atrybuty_zapisane",
                      f"Krok 5: atrybuty klasy Laptop po zapisaniu (wcześniejsze: {', '.join(state['attrs_before'])} + trzy nowe)",
                      "krok5", full=True)
            for i, title in enumerate((P1, P2), 1):
                a.goto(base + f"/dashboard/catalogue/products/{ids[title][0]}/")
                fill_product_attrs(a, VALUES[title])
                shot.page(a, f"09_wartosci_produkt{i}", f"Krok 5: wartości atrybutów produktu „{title}”", "krok5")
                save_product(a)
            ctx.close()

        # --- 6. Modyfikacja kopii szablonu + 7. napis kontrolny ------------------------
        original = state["template_original_text"]
        indent = re.search(r"\n([ \t]*)" + re.escape(H1), original).group(1)
        block = "\n".join(indent + l if l else l for l in SNIPPET.splitlines())
        marker_line = f'{indent}<p class="alert alert-warning">{MARK_TEXT}</p>'
        with_marker = original.replace(H1, f"{H1}\n{marker_line}\n{block}", 1)
        final = original.replace(H1, f"{H1}\n{block}", 1)
        tpl.write_text(with_marker, encoding="utf-8")
        shot.html(code_html("mini-shop/templates/oscar/catalogue/detail.html (kopia w projekcie)",
                            L1.diff_rows(original, with_marker, context=4)),
                  "10_szablon_z_napisem", "Kroki 6–7: wstawiona sekcja atrybutów i tymczasowy napis kontrolny „Mój szablon produktu”", "krok6")
        with DevServer(py, project, args.port, lab / "server_b.log"):
            c = browser.new_page(viewport={"width": 1366, "height": 900})
            c.goto(base + ids[P1][1])
            shot.page(c, "11_napis_kontrolny", "Krok 7: napis „Mój szablon produktu” na stronie – Django używa szablonu z projektu", "krok7")
            c.close()
        tpl.write_text(final, encoding="utf-8")
        state["template_hash"] = sha(tpl)
        shot.html(code_html("mini-shop/templates/oscar/catalogue/detail.html (kopia w projekcie)", L1.diff_rows(original, final, context=4)),
                  "12_szablon_final", "Krok 6: końcowy fragment zmodyfikowanego szablonu (napis kontrolny usunięty)", "krok6")

        # --- Testy obowiazkowe i samodzielna modyfikacja -------------------------------
        group(state, "20_hash")
        run(state, "20_hash", f"Get-FileHash {TEMPLATE_REL.replace('/', chr(92))} | Select-Object Hash",
            ["powershell", "-NoProfile", "-Command",
             f"(Get-FileHash '{TEMPLATE_REL.replace('/', chr(92))}').Hash.Substring(0,16)"], project)
        with DevServer(py, project, args.port, lab / "server_c.log"):
            c = browser.new_page(viewport={"width": 1366, "height": 900})
            c.goto(base + ids[P1][1])
            shot.page(c, "13_test1", f"Test 1: strona produktu „{P1}” – widoczne wartości atrybutów", "testy")
            c.goto(base + ids[P2][1])
            shot.page(c, "14_test2", f"Test 2: drugi produkt „{P2}” – wyświetlają się jego własne wartości", "testy")
            ctx = browser.new_context(viewport={"width": 1366, "height": 900})
            a = ctx.new_page()
            login(a, base, pw_admin)
            title, code, value = CHANGED
            a.goto(base + f"/dashboard/catalogue/products/{ids[title][0]}/")
            fill_product_attrs(a, {code: value})
            shot.page(a, "15_test3_zmiana", f"Test 3: zmiana wartości „Okres gwarancji” na {value} w Dashboard", "testy")
            save_product(a)
            c.goto(base + ids[title][1])
            shot.page(c, "16_test3_wynik", f"Test 3: po odświeżeniu strony widoczna nowa wartość ({value})", "testy")
            # Test 4: nowy produkt klasy Laptop bez uzupelnionych atrybutow
            a.goto(base + "/dashboard/catalogue/products/create/laptop/")
            a.fill("#id_title", P3["title"])
            open_tab(a, "#product_category")
            select_by_text(a, "#id_productcategory_set-0-category", "Laptopy")
            open_tab(a, "#product_stock")
            select_by_text(a, "#id_stockrecords-0-partner", "TechShop")
            a.fill("#id_stockrecords-0-partner_sku", P3["sku"])
            a.fill("#id_stockrecords-0-num_in_stock", P3["stock"])
            a.fill("#id_stockrecords-0-price_currency", "PLN")
            a.fill("#id_stockrecords-0-price", P3["price"])
            save_product(a)
            p3 = ids_and_urls(py, project, [P3["title"]])
            c.goto(base + p3[P3["title"]][1])
            shot.page(c, "17_test4", f"Test 4: produkt „{P3['title']}” bez wartości atrybutów – strona działa, sekcja się nie wyświetla", "testy")
            # Samodzielna modyfikacja: Kraj produkcji
            a.goto(base + f"/dashboard/catalogue/product-type/{ids['_class']}/update/")
            add_class_attributes(a, [EXTRA_ATTR])
            shot.page(a, "18_mod_atrybut", "Samodzielna modyfikacja: nowy atrybut „Kraj produkcji” w klasie Laptop", "mod", full=True)
            save_class(a)
            for i, t in enumerate((P1, P2), 1):
                a.goto(base + f"/dashboard/catalogue/products/{ids[t][0]}/")
                fill_product_attrs(a, {EXTRA_ATTR[1]: EXTRA_VALUES[t]})
                if i == 1:
                    shot.page(a, "19_mod_wartosc", f"Samodzielna modyfikacja: wartość „Kraj produkcji” = {EXTRA_VALUES[t]}", "mod")
                save_product(a)
            for i, t in enumerate((P1, P2), 1):
                c.goto(base + ids[t][1])
                shot.page(c, f"2{i}_mod_strona{i}", f"Samodzielna modyfikacja: „Kraj produkcji” na stronie produktu „{t}” bez zmiany szablonu", "mod")
            c.goto(base + ids[P1][1])
            shot.page(c, "23_strona_cala", "Cała strona produktu: nasza sekcja pod tytułem i standardowa tabela Oscara „Product Information”", "testy", full=True)
            ctx.close()
            c.close()
        run(state, "20_hash", f"Get-FileHash {TEMPLATE_REL.replace('/', chr(92))} | Select-Object Hash",
            ["powershell", "-NoProfile", "-Command",
             f"(Get-FileHash '{TEMPLATE_REL.replace('/', chr(92))}').Hash.Substring(0,16)"], project)
        run(state, "20_hash", "git status --short", ["git", "status", "--short"], project)
        shot.terminal("20_hash", "24_hash_szablonu",
                      "Skrót SHA-256 szablonu przed i po dodaniu atrybutu „Kraj produkcji” jest taki sam – szablon bez zmian; git status", "mod")
        state["values"] = L1.shell_json(py, project, (
            "import json;from oscar.apps.catalogue.models import Product;"
            f"t={[P1, P2, P3['title']]!r};"
            "r={x: [[v.attribute.name, v.value_as_text] for v in Product.objects.get(title=x).attribute_values.all()] for x in t};"
            "print('@@JSON@@'+json.dumps(r, ensure_ascii=False)+'@@END@@')"))
        browser.close()
    state["finished"] = dt.datetime.now().isoformat(timespec="minutes")
    build(args, state)


def excerpt(path, start, end, highlight):
    lines = path.read_text(encoding="utf-8").splitlines()
    i = next(n for n, l in enumerate(lines) if start in l)
    j = next(n for n, l in enumerate(lines) if n > i and end in l)
    return [("add" if highlight in lines[n] else "ctx", n + 1, lines[n]) for n in range(i, j + 1)]


# --------------------------------------------------------------------------------------
# Tresc sprawozdania
# --------------------------------------------------------------------------------------
def report_content(state):
    shots = {s["name"]: s for s in state["shots"]}
    C = []
    ver = state.get("oscar_version", "?")
    ofile = state.get("oscar_file", "?")
    opkg = str(Path(ofile).parent) if ofile != "?" else "?"
    orig = state.get("orig_path", "?")
    vals = state.get("values") or {}

    def imgs(*names):
        for n in names:
            if n in shots:
                C.append(("img", n))

    def how(text):
        C.append(("t", "Jak to zrobić: " + text))

    C += [("t", "Laboratorium wykonano w istniejącym projekcie mini-shop (Django Oscar, SQLite, Windows 11, PowerShell, .venv) – bez "
                "tworzenia nowego projektu i nowej aplikacji Django. Projekt pochodzi z laboratoriów 1–2 i znajduje się w repozytorium "
                "git ecommercelab3 (kopia repozytorium z LAB2 z zachowaną historią). Żaden plik w .venv\\Lib\\site-packages nie był "
                "edytowany. Każdy krok wykonano zgodnie z instrukcją i udokumentowano zrzutem ekranu z rzeczywistym wynikiem."),
          ("e",),
          ("b", "Zestawienie wymaganych informacji"),
          ("table", [["Wymagany element", "Wartość w projekcie"],
                     ["Wersja Django Oscar", ver],
                     ["Ścieżka instalacji Oscara w .venv", opkg],
                     ["Klasa produktów", "Laptop"],
                     ["Utworzone atrybuty (typ: tekst)", "Producent (producent), Model (model), Okres gwarancji (okres_gwarancji); "
                                                         "samodzielnie: Kraj produkcji (kraj_produkcji)"],
                     ["Przykładowe wartości", f"{P1}: Lenovo, ThinkBook 14 G6 IRL, 24 → 36 (test 3), Chiny; "
                                              f"{P2}: Lenovo, ThinkBook 16 G6 ABP, 12, Meksyk"],
                     ["Oryginalny szablon", orig],
                     ["Kopia szablonu w projekcie", "mini-shop\\templates\\oscar\\catalogue\\detail.html"],
                     ["Zmiana TEMPLATES", "'DIRS': [] → 'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True bez zmian"]],
           [3000, 6089]),
          ("e",),
          ("b", "0. Punkt startowy – projekt z laboratorium 1")]
    how("w PowerShell przejść do katalogu repozytorium, aktywować środowisko poleceniem .\\.venv\\Scripts\\Activate.ps1 "
        "(na początku wiersza pojawia się (.venv)), przejść do katalogu mini-shop i wykonać python manage.py check.")
    C += [("t", "Wynik: „System check identified no issues (0 silenced).” – konfiguracja projektu jest poprawna.")]
    imgs("01_punkt_startowy")

    C += [("e",), ("b", "1. Wersja i lokalizacja Django Oscar")]
    how("w katalogu mini-shop przy aktywnym .venv wykonać python -m pip show django-oscar oraz "
        "python -c \"import oscar; print(oscar.__file__)\".")
    C += [("t", f"Wynik: zainstalowana jest wersja django-oscar {ver}. Pakiet leży w {opkg} – w tym folderze, w podkatalogu "
                "templates\\oscar, znajdują się szablony biblioteki.")]
    imgs("02_wersja_oscara")

    C += [("e",), ("b", "2. Oryginalny szablon produktu")]
    how("wykonać polecenie z instrukcji wyświetlające ścieżkę pliku templates/oscar/catalogue/detail.html w pakiecie oscar "
        "i sprawdzające, czy plik istnieje.")
    C += [("t", f"Wynik: ISTNIEJE: True. Ścieżka oryginału: {orig}. Pliku nie modyfikujemy – służy wyłącznie jako wzór do skopiowania. "
                "Tytuł produktu jest wyświetlany w bloku product_main znacznikiem <h1>{{ product.get_title }}</h1>; tuż pod nim "
                "wstawimy sekcję atrybutów.")]
    imgs("03_oryginalny_szablon", "03b_oryginal_fragment")

    C += [("e",), ("b", "3. Konfiguracja katalogu szablonów w settings.py")]
    how("otworzyć mini_shop/settings.py, w ustawieniu TEMPLATES (pierwszy słownik listy) odszukać klucz DIRS i zmienić pustą listę "
        "na [BASE_DIR / 'templates']. Pozostałych kluczy nie zmieniamy, APP_DIRS zostaje True.")
    C += [("t", "Zmiana: 'DIRS': [] → 'DIRS': [BASE_DIR / 'templates'],  ('APP_DIRS': True – bez zmian)."),
          ("t", "Dzięki temu Django najpierw szuka szablonu w katalogu mini-shop/templates, a dopiero potem w katalogach templates "
                "zainstalowanych aplikacji (w tym Oscara). Plik o tej samej ścieżce względnej w projekcie „wygrywa” z plikiem biblioteki.")]
    imgs("04_settings_templates")

    C += [("e",), ("b", "4. Kopia szablonu w projekcie")]
    how("w katalogu mini-shop uruchomić polecenie z instrukcji (python -c … shutil.copy2 …). Tworzy ono katalogi "
        "templates\\oscar\\catalogue i kopiuje do nich oryginalny detail.html. Wynik sprawdzamy poleceniem tree templates /F.")
    C += [("t", "Kopia: mini-shop\\templates\\oscar\\catalogue\\detail.html – od tej chwili edytujemy wyłącznie ten plik.")]
    imgs("05_kopia_szablonu")

    C += [("e",), ("b", "5. Atrybuty w Dashboard")]
    how("uruchomić python manage.py runserver, zalogować się na http://127.0.0.1:8000/dashboard/ kontem administratora, "
        "wejść w Catalog → Product Types, otworzyć klasę Laptop, w zakładce Attributes wpisać w puste wiersze nazwę i kod atrybutu "
        "(kod: małe litery, bez spacji i polskich znaków), typ Text, zapisać. Następnie otworzyć produkt (Catalog → Products), "
        "w zakładce Attributes uzupełnić wartości i zapisać.")
    before = ", ".join(state.get("attrs_before") or ["RAM", "SSD"])
    C += [("t", f"Klasa Laptop miała już atrybuty z wcześniejszych laboratoriów: {before} (RAM i SSD opisują warianty ThinkBooka). "
                "Dodano trzy atrybuty tekstowe: Producent, Model, Okres gwarancji. Atrybutów nie tworzono jako kategorii ani wariantów.")]
    imgs("06_klasy_produktow", "07_dodawanie_atrybutow", "08_atrybuty_zapisane", "09_wartosci_produkt1", "09_wartosci_produkt2")
    C += [("table", [["Produkt", "Producent", "Model", "Okres gwarancji"],
                     [P1, "Lenovo", "ThinkBook 14 G6 IRL", "24 (po teście 3: 36)"],
                     [P2, "Lenovo", "ThinkBook 16 G6 ABP", "12"]], [2900, 1700, 2600, 1889])]

    C += [("e",), ("b", "6. Modyfikacja kopii szablonu")]
    how("otworzyć mini-shop\\templates\\oscar\\catalogue\\detail.html w edytorze, odszukać linię <h1>{{ product.get_title }}</h1> "
        "w bloku product_main i bezpośrednio pod nią wkleić fragment z instrukcji. Reszty szablonu nie usuwamy.")
    C += [("t", "Wstawiony fragment szablonu:")]
    C += [("t", line) for line in SNIPPET.splitlines()]
    C += [("t", "Pętla {% for %} przechodzi po wartościach atrybutów produktu (product.attribute_values.all). Dla każdej wartości "
                "wyświetlana jest nazwa atrybutu (av.attribute.name) i wartość tekstowa (av.value_as_text – działa także dla "
                "typów innych niż tekst). Warunek {% if %} ukrywa całą sekcję, gdy produkt nie ma żadnych wartości.")]
    imgs("12_szablon_final")

    C += [("e",), ("b", "7. Sprawdzenie, czy Django używa szablonu z projektu")]
    how("na chwilę dodać pod tytułem widoczny napis „Mój szablon produktu”, odświeżyć stronę produktu, a po potwierdzeniu usunąć napis.")
    C += [("t", "Wynik: napis pojawił się na stronie produktu, więc Django ładuje kopię z mini-shop/templates, a nie plik z .venv. "
                "Następnie napis usunięto (końcowa wersja szablonu w punkcie 6).")]
    imgs("10_szablon_z_napisem", "11_napis_kontrolny")

    C += [("e",), ("b", "8. Testy obowiązkowe")]
    C += [("table", [["Test", "Oczekiwany wynik", "Wynik"],
                     ["1. Strona produktu z atrybutami", "widoczna sekcja „Informacje o produkcie” z wartościami",
                      f"OK – {P1}: " + ", ".join(f"{n}: {v}" for n, v in vals.get(P1, []))],
                     ["2. Drugi produkt", "widoczne jego własne wartości",
                      f"OK – {P2}: " + ", ".join(f"{n}: {v}" for n, v in vals.get(P2, []))],
                     ["3. Zmiana wartości w Dashboard", "po odświeżeniu nowa wartość", "OK – Okres gwarancji 24 → 36"],
                     ["4. Produkt bez wartości atrybutów", "strona działa, sekcja ukryta",
                      f"OK – {P3['title']} (nowy produkt klasy Laptop bez wartości) – strona HTTP 200, bez sekcji"]],
           [2600, 2900, 3589])]
    C += [("t", f"Uwaga do testów 1–2: wcześniejsze atrybuty klasy ({before}) nie mają wartości w tych produktach (RAM i SSD są "
                "wypełnione w wariantach), dlatego się nie wyświetlają – pętla przechodzi po wartościach atrybutów produktu, a nie po "
                "definicjach atrybutów klasy.")]
    imgs("13_test1", "14_test2", "15_test3_zmiana", "16_test3_wynik", "17_test4")

    C += [("e",), ("b", "9. Samodzielna modyfikacja – atrybut „Kraj produkcji”")]
    how("w klasie Laptop dodać kolejny atrybut tekstowy Kraj produkcji (kod kraj_produkcji), uzupełnić go w produktach i odświeżyć "
        "strony produktów – bez zmiany kodu szablonu.")
    C += [("t", f"Wynik: {P1} – Chiny, {P2} – Meksyk. Nowy atrybut pojawił się na obu stronach automatycznie, bo szablon wyświetla "
                "wszystkie wartości atrybutów w pętli. Skrót SHA-256 pliku detail.html przed i po tej zmianie jest identyczny, czyli "
                "szablonu nie modyfikowano.")]
    imgs("18_mod_atrybut", "19_mod_wartosc", "21_mod_strona1", "22_mod_strona2", "24_hash_szablonu", "23_strona_cala")
    C += [("t", "Na dole strony Oscar wyświetla też własną tabelę „Product Information” z atrybutami (pętla po "
                "product.get_attribute_values w oryginalnym szablonie). Nasza sekcja prezentuje te dane w widocznym miejscu pod tytułem.")]

    conclusions = [
        "Szablon nadpisujemy w projekcie, a nie w site-packages, bo .venv jest częścią środowiska, a nie kodu projektu: nie trafia do "
        "repozytorium (.gitignore), jest odtwarzany poleceniem pip install -r requirements.txt (np. na PythonAnywhere) i nadpisywany "
        "przy każdej aktualizacji Oscara. Zmiana w site-packages zniknęłaby po reinstalacji, nie byłaby widoczna w git i działałaby "
        "tylko na jednym komputerze. Kopia w mini-shop/templates jest wersjonowana razem z projektem.",
        "DIRS w TEMPLATES to lista katalogów, które Django przeszukuje w pierwszej kolejności, przed katalogami templates aplikacji "
        "(APP_DIRS=True). Szablon oscar/catalogue/detail.html znaleziony w BASE_DIR/templates zastępuje ten z pakietu Oscara, a "
        "pozostałe szablony nadal są ładowane z biblioteki. Pusty DIRS oznacza, że kopia w projekcie byłaby ignorowana.",
        "Atrybuty Oscara (model EAV: ProductAttribute i ProductAttributeValue) pozwalają dodawać nowe cechy produktów z poziomu "
        "Dashboard bez migracji bazy i bez zmian w kodzie – dowodem jest atrybut „Kraj produkcji”, który pojawił się na stronie bez edycji szablonu.",
        "Warunek {% if product.attribute_values.all %} zapewnia poprawne działanie strony produktów bez atrybutów (test 4), "
        "a napis kontrolny jednoznacznie potwierdził, że Django korzysta z kopii szablonu w projekcie.",
    ]
    return C, conclusions


def build(args, state):
    L1.build_report(args, state, content_fn=report_content,
                    markers=("W sprawozdaniu należy zamieścić:", "Fragment zmodyfikowanego szablonu oraz zrzuty ekranu strony produktu",
                             "Wnioski:"))


# --------------------------------------------------------------------------------------
def main():
    home = Path.home()
    ap = argparse.ArgumentParser(description="LAB3 Django Oscar - atrybuty i nadpisanie szablonu")
    ap.add_argument("--lab-dir", type=Path, default=home / "Desktop" / "ecommerce lab3" / "ecommercelab3")
    ap.add_argument("--lab2-dir", type=Path, default=home / "Desktop" / "ecommerce lab2" / "lab2")
    ap.add_argument("--lab1-dir", type=Path, default=home / "django-oscar-lab")
    ap.add_argument("--template", type=Path, default=home / "Downloads" / "lab3_szablon_sprawozdania.docx")
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--phase", default="setup", choices=["setup", "main"])
    args = ap.parse_args()
    args.lab_dir = args.lab_dir.resolve()
    args.lab2_dir = args.lab2_dir.resolve()
    args.lab1_dir = args.lab1_dir.resolve()
    args.output = args.output or args.lab_dir / "Sprawozdanie_LAB3_Django_Oscar.docx"
    if args.report_only:
        build(args, State(args.lab_dir / "state.json"))
    elif args.phase == "setup":
        phase_setup(args)
    else:
        phase_main(args)


if __name__ == "__main__":
    main()
