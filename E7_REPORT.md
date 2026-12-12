# E7 – Przygotowanie końcowego sprawozdania

Data: 2026-12-12.

## 1. Pliki

| | Ścieżka | SHA-256 |
|---|---|---|
| Szablon wykładowcy (użyty) | `C:\Users\krzysztof\Downloads\lab4_szablon_sprawozdania (1).docx` | `0ee6f393621605fb63b3e936eaca10415c04d72f2937a162b0ec9aff404142f3` (bez zmian po E7) |
| Instrukcja | `C:\Users\krzysztof\Downloads\lab4_instrukcja (1).pdf` | `ef0d41e5…c5600b8` |
| **Dokument końcowy** | `C:\lab4 ecommerce\Sprawozdanie_LAB4_Django_Oscar.docx` (701 395 B) | **`378dd4a52dc9c6108d2d25db35391af7ccb7136a95162c92e1d1414050983088`** |
| Odniesienie stylistyczne | `C:\lab4 ecommerce\Sprawozdanie_LAB3_Django_Oscar.docx` (bez zmian) | `922ec034…d194f3` |

Szablonu i instrukcji nie było w katalogu projektu; znalazłem je w `C:\Users\krzysztof\Downloads`.
Pliki bez „(1)” w nazwie mają identyczne sumy SHA-256, więc to te same dokumenty.

## 2. Sposób przygotowania

- Dokument powstał z kopii oryginalnego szablonu (rozpakowanie → podmiana wyłącznie pól do uzupełnienia → spakowanie). Generator jest powtarzalny i zapisuje wynik w katalogu roboczym; kopiowanie do projektu nie nadpisuje istniejącego pliku.
- Fragmenty kodu wczytywałem bezpośrednio z plików projektu, a skrypt sprawdzał ich treść asercjami:
  - wersja z progiem 200 zł: kopie z `wyniki_lab4\E5_prog200\kod\`;
  - wersja końcowa: `mini-shop\…`.
- Wyniki w tabeli testów pochodzą z `wyniki_lab4\E5_testy_funkcjonalne.json` i `E6_testy_funkcjonalne.json`. Skrypt sprawdzał dla każdego wiersza `status == PASS` i dokładnie jeden komunikat.
- Obrazy to oryginalne pliki PNG z `zrzuty_lab4`, bez kadrowania i retuszu. Proporcje są zachowane (wysokość liczona z rozmiaru PNG), a szerokość nie przekracza 7,0 cala przy szerokości tekstu 7,08 cala.

## 3. Renderowanie

Renderowanie sprawdziłem w Microsoft Word: dokument otwarty przez COM tylko do odczytu, bez trybu naprawy. Word otworzył plik bez błędów i wyeksportował go do PDF, a strony obejrzałem jako obrazy (PyMuPDF).

| Parametr | Wartość |
|---|---|
| **Liczba stron** | **15** |
| Obrazy osadzone | 15 |
| Tabele | 3 (nagłówek, testy 11 × 4, punktacja) |

LibreOffice i pandoc nie są zainstalowane. Walidator XSD ze skilla wymaga pakietu `defusedxml`, którego nie ma, a pakietów nie instalowałem. Zamiast tego wszystkie części XML przeszły parsowanie, a archiwum nie zawiera wpisów katalogów.

## 4. Wykorzystane zrzuty (15 z 39)

| Rys. | Plik | Sekcja | Uzasadnienie |
|---|---|---|---|
| 1 | `21_test_koszyk_150.png` | 1. Co dodasz do sklepu? | koszyk przy progu 200 zł, brakuje 50.00 zł |
| 2 | `01_context_processors_kod.png` | 2. Context processor | kod z progiem 200 zł |
| 3 | `04_settings_context_processor.png` | 3. Włączenie context processora | wpis w settings.py |
| 4 | `07_kopia_szablonu_koszyka.png` | 4. Kopia szablonu koszyka | wykonanie polecenia i SHA-256 |
| 5 | `09_lokalizacja_szablonu.png` | 4. | Django używa lokalnej kopii |
| 6 | `14_basket_content_ajax.png` | 5. Komunikat na stronie koszyka | obsługa AJAX w partialu |
| 7 | `15_koszyk_pusty_200.png` | 5. | pusty koszyk – brakuje 200.00 zł |
| 8 | `17_koszyk_po_ajax.png` | 5. | komunikat po aktualizacji AJAX |
| 9 | `29_context_processor_250.png` | 6. Test i samodzielna zmiana | stała 250.00 |
| 10 | `30_komunikat_z_progiem.png` | 6. | szablon z informacją o progu |
| 11 | `22_test_koszyk_200.png` | 6. | 200 zł przed zmianą – darmowa dostawa |
| 12 | `33_koszyk_200_prog250.png` | 6. | 200 zł po zmianie – brakuje 50.00 zł |
| 13 | `34_koszyk_250_prog250.png` | 6. | 250 zł – próg osiągnięty |
| 14 | `36_ajax_200_250.png` | 6. | AJAX 200 → 250 zł |
| 15 | `38_testy_regresji_E6.png` | Testy | 54/54 testów automatycznych |

Pominąłem zrzuty pomocnicze (sprawdzenia techniczne E1–E3, zrzuty kontroli Django, kolejne wersje testów regresji, katalog oraz pozostałe przypadki AJAX). Ich wyniki są podsumowane w tekście i w tabeli testów.

## 5. Uzupełnione sekcje (kolejność i nagłówki zgodne z szablonem)

| Sekcja szablonu | Zawartość |
|---|---|
| Tabela nagłówkowa | Imię i nazwisko: Krzysztof Koch; Nr albumu: 32071; Data wykonania: 12.12.2026; Data oddania: **pusta** (pole bez kropek) |
| Wersje | „Python: 3.14.5  Django Oscar: 4.2.1 (Django 6.1.2)” – w tej samej linii szablonu |
| Rezultat | opis funkcjonalności, AJAX, próg 250 zł, charakter informacyjny |
| 1. Co dodasz do sklepu? | założenia, próg 200 zł, produkty testowe; Rys. 1 |
| 2. 1. Context processor | kod z progiem 200 zł; request.basket, total_incl_tax, Decimal, max, 3 zmienne; Rys. 2 |
| 3. 2. Włączenie context processora | fragment settings.py, uzasadnienie wpisu, check / makemigrations; Rys. 3 |
| 4. 3. Kopia szablonu koszyka | wykonane polecenie i wynik, mechanizm DIRS → APP_DIRS; Rys. 4–5 |
| 5. 4. Komunikat na stronie koszyka | problem AJAX; kod free_shipping_progress.html (200 zł), block content, fragment basket_content.html; brak duplikatów; Rys. 6–8 |
| 6. Test i samodzielna zmiana | stała 200 → 250, blok `<strong>`, brak wartości na sztywno (test 123.45), porównanie koszyka 200 zł; Rys. 9–14 |
| Testy | tabela: 4 oryginalne kolumny; 3 puste wiersze szablonu zastąpione 10 wierszami (T01–T03, T09, T11–T13, T17–T19) o tej samej strukturze komórek; podsumowanie 41/41, 8/8, 54/54, 11/11, check, migracje; Rys. 15 |
| Wnioski | co zaimplementowano, problem AJAX i rozwiązanie, zmienione pliki, charakter informacyjny |
| Punktacja | **bez zmian** (kolumna „Ocena” pusta) |

Teksty poleceń wykładowcy w szablonie („Opisz…”, „Wklej fragment…”) zostały na swoich miejscach. Treść dopisałem w miejsce pól z kropkami.

## 6. Kontrola formatowania

| Kontrola | Wynik |
|---|---|
| Części pakietu DOCX | 34 części szablonu: 31 bajtowo identycznych (style, motyw, numeracja, czcionki, ustawienia, właściwości); zmienione tylko `document.xml`, `document.xml.rels`, `[Content_Types].xml` (obrazy PNG); +15 plików `word/media` |
| Strona i marginesy (`sectPr`: Letter, marginesy 1020/907 twipów) | identyczne z szablonem |
| Strona tytułowa, tytuł, podtytuł, tabela nagłówkowa | bez zmian w formatowaniu, uzupełnione tylko wartości |
| Kolejność i treść nagłówków Heading1 | identyczne: Rezultat, 1.–6., Testy, Wnioski, Punktacja |
| Siatki tabel (szerokości kolumn) | identyczne we wszystkich 3 tabelach |
| Tabela punktacji | bajtowo identyczna z szablonem |
| Style | treść w stylu Normal szablonu (Arial 9 pt), podpisy rysunków w stylu Caption szablonu, kod lokalnie Consolas 8 pt (bez zmiany definicji stylów) |
| Pozostałości pól („.....”) | 0 |
| Polskie znaki | poprawne w Word/PDF |
| Obrazy | proporcje zachowane, maks. szerokość 7,0″ (limit 7,08″), żaden nie jest ucięty |
| Kod | bez uciętych linii; długie polecenie kopiowania łamie się w obrębie akapitu |
| Puste strony | brak |

## 7. Kontrola merytoryczna

- Fragmenty kodu są zgodne z plikami projektu: wczytane z plików i sprawdzone asercjami. Wersja 200 zł pochodzi z kopii E5, a wersja 250 zł z bieżącego projektu.
- Wyniki testów są zgodne z JSON E5/E6, a liczby 41/41, 8/8, 54/54 i 11/11 z raportami E5/E6. Liczby 41 i 54 nie są sumowane.
- Opis rozwiązania AJAX przedstawiony jest jako rozszerzenie instrukcji, nie jako rozwiązanie z instrukcji.
- Dokument wprost zaznacza informacyjny charakter funkcjonalności („Free shipping” bez zmian). Nigdzie nie twierdzi, że wprowadzono płatną dostawę.
- Instrukcja wymaga „fragmentów kodu, zrzutów ekranu sklepu i wyników testów” oraz testów 0 zł, 150 zł i ≥ 200 zł i samodzielnej zmiany na 250 zł z informacją o progu. Wszystkie te elementy są w dokumencie.

## 8. Wykryte problemy i uwagi

1. **Nazwisko w sprawozdaniu LAB3.** Wypełnione sprawozdanie LAB3 (`Downloads\Sprawozdanie_LAB3_Django_Oscar.docx`) ma w polu „Wykonał(a)” wpis „Krzysztof **Kicg**”. Sprawozdanie LAB2 (`Sprawozdanie_LAB2_Krzysztof Koch.docx`) i autor commitów Git podają „Krzysztof **Koch**”, a nr albumu 32071 jest wszędzie ten sam. Przyjąłem „Krzysztof Koch”; „Kicg” to najpewniej literówka w LAB3. **Proszę potwierdzić.** Kopia LAB3 w katalogu projektu ma puste pola nagłówka.
2. **Rys. 15 (54 testy)** to zrzut gęstego wyjścia konsoli. Na wydruku tekst jest mały (ok. 6 pt), ale w dokumencie elektronicznym czytelny po powiększeniu; obraz jest osadzony w pełnej rozdzielczości.
3. Przy dużych zrzutach okna przeglądarki część stron ma wolne miejsce pod rysunkiem: rysunek i podpis są trzymane razem, więc kolejny rysunek przechodzi na następną stronę. Obrazów nie pomniejszałem, żeby komunikaty i kwoty w koszyku pozostały czytelne.
4. Nagłówki sekcji mają podwójną numerację z szablonu („2. 1. Context processor” itd.). Pozostawiłem ją bez zmian, zgodnie z wymaganiem zachowania szablonu.
5. Kwoty w komunikatach mają kropkę dziesiętną (`LANGUAGE_CODE = 'en-us'`), co zaznaczono w dokumencie (decyzja architekta z E5).

## 9. Dane wymagające uzupełnienia

- **Data oddania** – pozostawiona pusta, zgodnie z poleceniem.
- **Punktacja / Ocena** – puste pola dla wykładowcy.
- Potwierdzenie pisowni nazwiska (pkt 8.1).

## 10. Ograniczenia zachowane

Kod aplikacji, baza danych, próg 250 zł, projekt LAB3, oryginalny szablon i wcześniejsze sprawozdania pozostały bez zmian. Nie instalowałem pakietów i nie wysyłałem sprawozdania.

## 11. Ocena gotowości

**Dokument jest gotowy do oddania po potwierdzeniu nazwiska (pkt 8.1) i ewentualnym wpisaniu daty oddania.**
Wszystkie sekcje szablonu są uzupełnione, formatowanie jest zachowane, a dokument otwiera się w Word bez błędów (15 stron). Kod i wyniki pochodzą z rzeczywistych plików i testów.
