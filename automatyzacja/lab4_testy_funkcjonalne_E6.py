"""LAB4 E6: testy funkcjonalne T09–T19 (próg 250 zł + informacja o progu) w Google Chrome.

Wykorzystuje funkcje z lab4_testy_funkcjonalne.py (E5) bez ich zmiany; skrypt E5 i jego wyniki
pozostają nienaruszone. Dodatkowo sprawdzana jest pogrubiona informacja „Darmowa dostawa od 250.00 zł.”.
Wyniki: wyniki_lab4/E6_testy_funkcjonalne.json, zrzuty: zrzuty_lab4/31–37.

Uruchomienie (serwer musi działać):
  python automatyzacja\\lab4_testy_funkcjonalne_E6.py http://127.0.0.1:8052
"""
import json
import sys
from decimal import Decimal
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))  # także przy uruchomieniu z python -I
from lab4_testy_funkcjonalne import (  # noqa: E402
    BASE, MOUSE, MSG, PAD, ROOT, Monitor, add, ajax_step, basket_state, product_urls, scroll_to_totals, shot,
)

RESULTS = ROOT / "wyniki_lab4" / "E6_testy_funkcjonalne.json"
THRESHOLD_INFO = "Darmowa dostawa od 250.00 zł."
ACHIEVED = f"{THRESHOLD_INFO} Gratulacje! Przysługuje Ci darmowa dostawa."


def missing(amount):
    return f"{THRESHOLD_INFO} Dodaj jeszcze {amount} zł, aby otrzymać darmową dostawę."


def state(page):
    s = basket_state(page)
    strong = page.locator(f"{MSG} strong")
    s["threshold_info"] = " ".join(strong.inner_text().split()) if strong.count() == 1 else None
    return s


def verdict(result):
    a, e = result["actual"], result["expected"]
    checks = {
        "zawartosc": a["items"] == e["items"],
        "wartosc": Decimal(a["total"]) == Decimal(e["total"]),
        "komunikat": a["message"] == e["message"],
        "informacja_o_progu": a["threshold_info"] == THRESHOLD_INFO,
        "jeden_komunikat": a["message_count"] == 1,
        "brak_http500": not result["http500"],
        "brak_wyjatkow_js": not result["js_errors"],
    }
    for x in result.get("ajax", []):
        checks["ajax_200_json_xhr"] = x["status"] == 200 and x["json"] and x["xhr"]
        checks["ajax_jeden_komunikat_w_json"] = x["message_count_in_json"] == 1
    if "no_reload" in result:
        checks["bez_przeladowania"] = result["no_reload"]
    result["checks"] = checks
    result["status"] = "PASS" if all(checks.values()) else "FAIL"
    print(f"{result['id']}: {result['status']} | koszyk={a['items']} | suma={a['total']} | "
          f"komunikat x{a['message_count']}: {a['message']!r}" + ("" if result["status"] == "PASS" else f" | {checks}"))
    return result


def static_case(browser, urls, case_id, contents, total, message, screenshot):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    for title, qty in contents:
        add(page, urls[title], qty)
    page.goto(BASE + "/basket/")
    scroll_to_totals(page)
    result = {
        "id": case_id, "input": [list(c) for c in contents],
        "expected": {"items": [list(c) for c in contents], "total": total, "message": message},
        "actual": state(page), "screenshot": shot(page, screenshot) if screenshot else None,
        "http500": mon.http500, "js_errors": mon.js, "missing_resources": len(mon.resources),
    }
    context.close()
    return verdict(result)


def ajax_sequence(browser, urls, start, steps):
    """start: [(produkt, ilość)]; steps: (id, opis, produkt, nowa ilość albo None=usuń, oczekiwane linie, suma, komunikat, zrzut)."""
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    for title, qty in start:
        add(page, urls[title], qty)
    page.goto(BASE + "/basket/")
    page.evaluate("window.__lab4_bez_przeladowania = true")  # znika przy każdym pełnym przeładowaniu
    results = []
    for case_id, description, title, qty, items, total, message, screenshot in steps:
        before = basket_state(page)
        row = [r[0] for r in before["items"]].index(title)
        mon.http500.clear(); mon.js.clear()
        if qty is None:
            ajax = ajax_step(page, mon, lambda: page.click(f'#basket_formset a[data-behaviours~="remove"][data-id="{row}"]'))
        else:
            page.fill(f"#id_form-{row}-quantity", str(qty))
            ajax = ajax_step(page, mon, lambda: page.click("#basket_formset button[type=submit] >> nth=0"))
        scroll_to_totals(page)
        result = {
            "id": case_id, "input": description, "before": {"items": before["items"], "total": before["total"]},
            "expected": {"items": items, "total": total, "message": message},
            "actual": state(page), "ajax": [ajax],
            "no_reload": page.evaluate("window.__lab4_bez_przeladowania === true"),
            "screenshot": shot(page, screenshot) if screenshot else None,
            "http500": list(mon.http500), "js_errors": list(mon.js), "missing_resources": len(mon.resources),
        }
        print(f"  AJAX {case_id}: {ajax}, bez przeładowania={result['no_reload']}, przed={before['total']}")
        results.append(verdict(result))
    context.close()
    return results


def lab3_check(browser):
    context = browser.new_context(no_viewport=True)
    page = context.new_page()
    mon = Monitor(page)
    response = page.goto(BASE + "/catalogue/laptop-lenovo-thinkbook_1/")
    result = {
        "status": response.status,
        "naglowek_LAB3": "Mój  szablon details nadpisany" in page.content(),
        "sekcja_atrybutow": page.locator("text=Informacje o produkcie").count() == 1,
        "atrybuty": page.locator("section dl dt").all_inner_texts(),
        "komunikat_poza_koszykiem": page.locator(MSG).count(),
        "http500": mon.http500, "js_errors": mon.js,
    }
    page.goto(BASE + "/catalogue/")
    result["katalog_komunikat"] = page.locator(MSG).count()
    context.close()
    print("LAB3:", result)
    return result


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    urls = product_urls()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False,
                                    args=["--window-size=1280,1150", "--window-position=0,0"])
        lab3 = lab3_check(browser)
        results = [
            static_case(browser, urls, "T09", [], "0.00", missing("250.00"), "31_koszyk_0_prog250.png"),
            static_case(browser, urls, "T10", [(PAD, 1)], "50.00", missing("200.00"), None),
            static_case(browser, urls, "T11", [(MOUSE, 1)], "150.00", missing("100.00"), "32_koszyk_150_prog250.png"),
            static_case(browser, urls, "T12", [(MOUSE, 1), (PAD, 1)], "200.00", missing("50.00"), "33_koszyk_200_prog250.png"),
            static_case(browser, urls, "T13", [(MOUSE, 1), (PAD, 2)], "250.00", ACHIEVED, "34_koszyk_250_prog250.png"),
            static_case(browser, urls, "T14", [(MOUSE, 2)], "300.00", ACHIEVED, "35_koszyk_300_prog250.png"),
        ]
        results += ajax_sequence(browser, urls, [(MOUSE, 1)], [
            ("T15", "AJAX: mysz 1 → 2 (Update), 150 → 300 zł", MOUSE, 2, [[MOUSE, 2]], "300.00", ACHIEVED, None),
            ("T16", "AJAX: mysz 2 → 1 (Update), 300 → 150 zł", MOUSE, 1, [[MOUSE, 1]], "150.00", missing("100.00"), None),
            ("T17", "AJAX: usunięcie myszy (Remove), 150 → 0 zł", MOUSE, None, [], "0.00", missing("250.00"), None),
        ])
        results += ajax_sequence(browser, urls, [(MOUSE, 1), (PAD, 1)], [
            ("T18", "AJAX: podkładka 1 → 2 (Update), 200 → 250 zł", PAD, 2, [[MOUSE, 1], [PAD, 2]], "250.00", ACHIEVED,
             "36_ajax_200_250.png"),
            ("T19", "AJAX: podkładka 2 → 1 (Update), 250 → 200 zł", PAD, 1, [[MOUSE, 1], [PAD, 1]], "200.00", missing("50.00"),
             "37_ajax_250_200.png"),
        ])
        browser.close()
    RESULTS.write_text(json.dumps({"base": BASE, "lab3": lab3, "tests": results}, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    passed = sum(r["status"] == "PASS" for r in results)
    print(f"PASS {passed}/{len(results)}; wyniki: {RESULTS}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
