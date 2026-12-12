"""LAB4 E5: testy funkcjonalne T01–T08 komunikatu o darmowej dostawie w Google Chrome.

Playwright (z .venv LAB3) steruje zainstalowanym Chrome z oknem, na działającym `runserver`
z roboczą bazą sklepu. Każdy wynik pochodzi z rzeczywistej strony: lista linii koszyka
(nazwa + ilość z pola formularza), suma „Cart total” z #basket_totals, tekst i liczba
elementów #free-shipping-progress. Zbierane osobno: odpowiedzi HTTP >= 500, wyjątki JS,
brakujące zasoby (404 miniatur – znany problem, nie wpływa na status testu).
Wyniki: wyniki_lab4/E5_testy_funkcjonalne.json, zrzuty: zrzuty_lab4/19–26.

Uruchomienie (serwer musi działać, produkty z lab4_dane_testowe.py muszą istnieć):
  python automatyzacja\\lab4_testy_funkcjonalne.py http://127.0.0.1:8051
"""
import json
import re
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))  # także przy uruchomieniu z python -I
from lab4_przegladarka import chrome_window, grab_window, user32  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8051"
ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "zrzuty_lab4"
RESULTS = ROOT / "wyniki_lab4" / "E5_testy_funkcjonalne.json"
DB = ROOT / "mini-shop" / "db.sqlite3"
MSG = "#free-shipping-progress"
MOUSE, PAD = "Mysz komputerowa", "Podkładka pod mysz"
ACHIEVED = "Gratulacje! Przysługuje Ci darmowa dostawa."


def missing(amount):
    return f"Dodaj jeszcze {amount} zł, aby otrzymać darmową dostawę."


def product_urls():
    """Adresy produktów testowych po SKU (odczyt bazy tylko do odczytu)."""
    con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    rows = dict(con.execute(
        "select sr.partner_sku, p.slug || '_' || p.id from partner_stockrecord sr "
        "join catalogue_product p on p.id = sr.product_id where sr.partner_sku in ('LAB4-MOUSE-150', 'LAB4-PAD-50')"
    ))
    return {MOUSE: f"/catalogue/{rows['LAB4-MOUSE-150']}/", PAD: f"/catalogue/{rows['LAB4-PAD-50']}/"}


class Monitor:
    """Błędy jednej strony, rozdzielone na kategorie."""

    def __init__(self, page):
        self.http500, self.js, self.resources, self.ajax = [], [], [], []
        page.on("response", lambda r: r.status >= 500 and self.http500.append(f"{r.status} {r.url}"))
        page.on("pageerror", lambda e: self.js.append(str(e)))
        page.on("console", lambda m: m.type == "error" and (
            self.resources if m.text.startswith("Failed to load resource") else self.js
        ).append(f"{m.text} [{m.location.get('url')}]"))


def basket_state(page):
    items = []
    for row in page.locator("#basket_formset .basket-items").all():
        items.append([row.locator("h3 a").inner_text().strip(), int(row.locator("input[name$='-quantity']").input_value())])
    if page.locator("#basket_totals").count():
        text = page.locator("#basket_totals").inner_text()
        total = re.search(r"Cart total\s*PLN([\d,]+\.\d{2})", text).group(1).replace(",", "")
    else:
        total = "0.00"  # pusty koszyk: Oscar nie renderuje tabeli sum
    count = page.locator(MSG).count()
    message = " ".join(page.locator(MSG).inner_text().split()) if count == 1 else None
    return {"items": items, "total": total, "message": message, "message_count": count,
            "empty_text": page.locator("text=Your cart is empty").count() == 1}


def shot(page, name):
    page.bring_to_front()
    page.wait_for_timeout(700)
    hwnd = chrome_window(page.title())
    user32.SetForegroundWindow(hwnd)
    page.wait_for_timeout(300)
    grab_window(hwnd).save(SHOTS / name)
    return f"zrzuty_lab4/{name}"


def scroll_to_totals(page):
    # przewinięcie okna tak, by komunikat, linie i suma były razem widoczne
    page.evaluate("window.scrollTo(0, document.querySelector('.page-header').getBoundingClientRect().top + window.scrollY - 10)")


def verdict(result):
    a, e = result["actual"], result["expected"]
    ok = (a["items"] == e["items"] and Decimal(a["total"]) == Decimal(e["total"]) and a["message"] == e["message"]
          and a["message_count"] == 1 and not result["http500"] and not result["js_errors"]
          and all(x["status"] == 200 and x["json"] and x["xhr"] and x["message_count_in_json"] == 1 for x in result.get("ajax", [])))
    if "no_reload" in result:
        ok = ok and result["no_reload"]
    result["status"] = "PASS" if ok else "FAIL"
    print(f"{result['id']}: {result['status']} | koszyk={a['items']} | suma={a['total']} | komunikat x{a['message_count']}: {a['message']!r}")
    return result


def add(page, url, quantity):
    # pole ilości na stronie produktu Oscara jest ukryte (=1): N sztuk = N kliknięć „Add to basket”
    for _ in range(quantity):
        page.goto(BASE + url)
        page.click("#add_to_basket_form button[type=submit]")
        page.wait_for_load_state()


def static_case(browser, urls, case_id, contents, expected_total, expected_message, screenshot):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    for title, qty in contents:
        add(page, urls[title], qty)
    page.goto(BASE + "/basket/")
    scroll_to_totals(page)
    result = {
        "id": case_id, "input": contents,
        "expected": {"items": [list(c) for c in contents], "total": expected_total, "message": expected_message},
        "actual": basket_state(page), "screenshot": shot(page, screenshot) if screenshot else None,
        "http500": mon.http500, "js_errors": mon.js, "missing_resources": len(mon.resources),
    }
    context.close()
    return verdict(result)


def ajax_step(page, mon, action):
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/basket/")) as info:
        action()
    response = info.value
    body = response.json()
    page.wait_for_timeout(500)
    return {
        "status": response.status,
        "json": "application/json" in response.headers.get("content-type", ""),
        "xhr": response.request.headers.get("x-requested-with") == "XMLHttpRequest",
        "message_count_in_json": body["content_html"].count('id="free-shipping-progress"'),
    }


def ajax_cases(browser, urls):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    add(page, urls[MOUSE], 1)
    page.goto(BASE + "/basket/")
    page.evaluate("window.__lab4_bez_przeladowania = true")  # znika przy każdym pełnym przeładowaniu
    results = []
    steps = [
        ("T06", "zmiana ilości myszy 1 → 2 (pole ilości + Update)", "quantity", 2, [[MOUSE, 2]], "300.00", ACHIEVED, "24_test_ajax_150_300.png"),
        ("T07", "zmiana ilości myszy 2 → 1 (pole ilości + Update)", "quantity", 1, [[MOUSE, 1]], "150.00", missing("50.00"), "25_test_ajax_300_150.png"),
        ("T08", "usunięcie ostatniego produktu (link Remove)", "remove", None, [], "0.00", missing("200.00"), "26_test_ajax_usuniecie.png"),
    ]
    for case_id, description, kind, qty, items, total, message, screenshot in steps:
        before = basket_state(page)
        mon.http500.clear(); mon.js.clear()
        if kind == "quantity":
            page.fill("#id_form-0-quantity", str(qty))
            ajax = ajax_step(page, mon, lambda: page.click("#basket_formset button[type=submit]"))
        else:
            ajax = ajax_step(page, mon, lambda: page.click('#basket_formset a[data-behaviours~="remove"]'))
        scroll_to_totals(page)
        result = {
            "id": case_id, "input": description, "before": {"items": before["items"], "total": before["total"]},
            "expected": {"items": items, "total": total, "message": message},
            "actual": basket_state(page), "ajax": [ajax],
            "no_reload": page.evaluate("window.__lab4_bez_przeladowania === true"),
            "screenshot": shot(page, screenshot),
            "http500": list(mon.http500), "js_errors": list(mon.js), "missing_resources": len(mon.resources),
        }
        print(f"  AJAX {case_id}: {ajax}, bez przeładowania={result['no_reload']}, przed={before['total']}")
        results.append(verdict(result))
    context.close()
    return results


def catalogue_check(browser, urls):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    page.goto(BASE + "/catalogue/")
    cards = {t: page.locator(f"article.product_pod:has-text('{t}')").count() for t in (MOUSE, PAD)}
    page.locator(f"article.product_pod:has-text('{PAD}')").scroll_into_view_if_needed()
    screenshot = shot(page, "19_produkty_testowe.png")
    # LAB1–LAB3: strona istniejącego produktu z atrybutami i nadpisanym szablonem
    page.goto(BASE + "/catalogue/laptop-lenovo-thinkbook_1/")
    lab3 = {
        "naglowek_LAB3": "Mój  szablon details nadpisany" in page.content(),
        "sekcja_atrybutow": page.locator("text=Informacje o produkcie").count() == 1,
        "atrybuty": page.locator("section dl dt").all_inner_texts(),
    }
    context.close()
    result = {"cards": cards, "screenshot": screenshot, "lab3": lab3, "http500": mon.http500, "js_errors": mon.js,
              "missing_resources": len(mon.resources)}
    print(f"katalog: {cards} | LAB3: {lab3} | HTTP500={mon.http500} | JS={mon.js}")
    return result


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    urls = product_urls()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False,
                                    args=["--window-size=1280,1150", "--window-position=0,0"])
        catalogue = catalogue_check(browser, urls)
        results = [
            static_case(browser, urls, "T01", [], "0.00", missing("200.00"), "20_test_koszyk_0.png"),
            static_case(browser, urls, "T02", [(MOUSE, 1)], "150.00", missing("50.00"), "21_test_koszyk_150.png"),
            static_case(browser, urls, "T03", [(MOUSE, 1), (PAD, 1)], "200.00", ACHIEVED, "22_test_koszyk_200.png"),
            static_case(browser, urls, "T04", [(MOUSE, 1), (PAD, 2)], "250.00", ACHIEVED, "23_test_koszyk_250.png"),
            static_case(browser, urls, "T05", [(MOUSE, 2)], "300.00", ACHIEVED, None),  # brak wymaganego zrzutu
        ]
        results += ajax_cases(browser, urls)
        browser.close()
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps({"base": BASE, "catalogue": catalogue, "tests": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"PASS {passed}/{len(results)}; wyniki: {RESULTS}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
