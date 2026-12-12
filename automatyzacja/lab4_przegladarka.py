"""LAB4 E4: test komunikatu o darmowej dostawie w prawdziwej przeglądarce (Google Chrome).

Playwright (z .venv LAB3) steruje zainstalowanym Chrome (channel="chrome") w trybie z oknem,
na działającym `runserver` z roboczą bazą sklepu. Zrzuty to przechwycenia okna Chrome
(Pillow ImageGrab, Win32). Skrypt nie tworzy produktów: używa istniejącego produktu 1.
Uwaga: dodanie/usunięcie produktu zapisuje w roboczej bazie koszyk anonimowy, sesję i analitykę Oscara.

Uruchomienie (serwer musi działać):
  python automatyzacja\\lab4_przegladarka.py http://127.0.0.1:8050
"""
import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8050"
PRODUCT = "/catalogue/laptop-lenovo-thinkbook_1/"
OUT = Path(__file__).resolve().parent.parent / "zrzuty_lab4"
MSG = "#free-shipping-progress"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
user32.SetProcessDPIAware()
for fn, res, args in (
    (user32.GetWindowDC, wintypes.HDC, [wintypes.HWND]),
    (user32.ReleaseDC, ctypes.c_int, [wintypes.HWND, wintypes.HDC]),
    (user32.PrintWindow, wintypes.BOOL, [wintypes.HWND, wintypes.HDC, wintypes.UINT]),
    (gdi32.CreateCompatibleDC, wintypes.HDC, [wintypes.HDC]),
    (gdi32.CreateCompatibleBitmap, wintypes.HBITMAP, [wintypes.HDC, ctypes.c_int, ctypes.c_int]),
    (gdi32.SelectObject, wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]),
    (gdi32.GetDIBits, ctypes.c_int, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                     ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]),
    (gdi32.DeleteObject, wintypes.BOOL, [wintypes.HGDIOBJ]),
    (gdi32.DeleteDC, wintypes.BOOL, [wintypes.HDC]),
):
    fn.restype, fn.argtypes = res, args


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


def grab_window(hwnd):
    """Zawartość okna przez PrintWindow z PW_RENDERFULLCONTENT (2), potrzebnym dla okien Chrome (GPU)."""
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow(hwnd, mdc, 2)
    header = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=w, biHeight=-h,
                              biPlanes=1, biBitCount=32, biCompression=0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(header), 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(hwnd, hdc)
    return Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)


def chrome_window(title_part):
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        buf = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, buf, 512)
        if user32.IsWindowVisible(hwnd) and title_part in buf.value and "Chrome" in buf.value:
            found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    if not found:
        raise RuntimeError(f"brak okna Chrome z tytułem zawierającym {title_part!r}")
    return found[0]


def shot(page, name):
    page.bring_to_front()
    page.wait_for_timeout(800)
    hwnd = chrome_window(page.title())
    user32.SetForegroundWindow(hwnd)
    page.wait_for_timeout(300)
    grab_window(hwnd).save(OUT / name)
    print(f"  zrzut: {OUT / name}")


def check_message(page, expected_start):
    count = page.locator(MSG).count()
    text = " ".join(page.locator(MSG).inner_text().split()) if count else ""
    ok = count == 1 and text.startswith(expected_start)
    print(f"  komunikat x{count}: {text!r} -> {'OK' if ok else 'BLAD'}")
    assert ok, (count, text)
    return text


def ajax_post(page, action):
    """Wykonuje akcję i czeka na odpowiedź AJAX z BasketView (POST /basket/ z X-Requested-With)."""
    with page.expect_response(lambda r: r.request.method == "POST" and r.url.endswith("/basket/")) as info:
        action()
    response = info.value
    xrw = response.request.headers.get("x-requested-with")
    print(f"  AJAX: POST {response.url} -> {response.status} {response.headers.get('content-type')}, X-Requested-With={xrw}")
    assert response.status == 200 and xrw == "XMLHttpRequest" and "application/json" in response.headers["content-type"]
    page.wait_for_timeout(500)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    js_errors, resource_errors = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome", headless=False,
            args=["--window-size=1280,900", "--window-position=40,40"],
        )
        page = browser.new_context(no_viewport=True).new_page()
        # pageerror = wyjątek JavaScript; console.error "Failed to load resource" = brakujący zasób (HTTP 4xx/5xx)
        page.on("pageerror", lambda e: js_errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: m.type == "error" and (
            resource_errors if m.text.startswith("Failed to load resource") else js_errors
        ).append(f"console.error: {m.text} [{m.location.get('url')}]"))
        page.on("requestfailed", lambda r: js_errors.append(f"requestfailed: {r.url}"))

        print("1. Pusty koszyk")
        page.goto(BASE + "/basket/")
        check_message(page, "Dodaj jeszcze 200.00 zł")
        shot(page, "15_koszyk_pusty_200.png")

        print("2. Dodanie istniejącego produktu 1 (2 999 PLN)")
        page.goto(BASE + PRODUCT)
        page.click("#add_to_basket_form button[type=submit]")
        page.wait_for_load_state()
        page.goto(BASE + "/basket/")
        check_message(page, "Gratulacje! Przysługuje Ci darmowa dostawa.")
        print("  suma:", " ".join(page.locator("#basket_totals").inner_text().split()))
        shot(page, "16_koszyk_darmowa_dostawa.png")

        print("3. Zmiana ilości 1 -> 2 przez AJAX (przycisk Update)")
        page.evaluate("window.__lab4_bez_przeladowania = true")
        page.fill("#id_form-0-quantity", "2")
        ajax_post(page, lambda: page.click("#basket_formset button[type=submit]"))
        assert page.evaluate("window.__lab4_bez_przeladowania === true"), "strona została przeładowana"
        print("  strona nieprzeładowana (znacznik JS zachowany), ilość:", page.input_value("#id_form-0-quantity"))
        check_message(page, "Gratulacje! Przysługuje Ci darmowa dostawa.")
        print("  suma:", " ".join(page.locator("#basket_totals").inner_text().split()))
        shot(page, "17_koszyk_po_ajax.png")

        print("4. Usunięcie produktu przez AJAX (link Remove)")
        ajax_post(page, lambda: page.click('#basket_formset a[data-behaviours~="remove"]'))
        assert page.evaluate("window.__lab4_bez_przeladowania === true"), "strona została przeładowana"
        check_message(page, "Dodaj jeszcze 200.00 zł")
        print("  formset obecny:", page.locator("#basket_formset").count() == 1)

        print("5. Komunikat po pełnym przeładowaniu")
        page.reload()
        check_message(page, "Dodaj jeszcze 200.00 zł")

        browser.close()

    print("Błędy JavaScript:", js_errors or "brak")
    print("Brakujące zasoby (HTTP 4xx/5xx):", len(resource_errors))
    for err in resource_errors:
        print("  ", err)
    return 1 if js_errors else 0


if __name__ == "__main__":
    sys.exit(main())
