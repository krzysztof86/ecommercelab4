# LAB4: rzeczywiste zrzuty ekranu okien konsoli.
# Kazdy zrzut: otwiera okno konsoli (conhost + PowerShell), wykonuje w nim polecenie,
# a nastepnie przechwytuje zawartosc tego okna do PNG (Win32 PrintWindow).
# Uruchomienie: powershell -ExecutionPolicy Bypass -File automatyzacja\lab4_zrzuty.ps1 -Etap E2
param(
    [ValidateSet('E1', 'E2', 'E3-kopia', 'E3', 'E4', 'E5', 'E6')][string]$Etap = 'E1',
    [string]$Python = 'C:\Users\krzysztof\Desktop\ecommerce lab3\ecommercelab3\.venv\Scripts\python.exe'
)
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Shop = Join-Path $Root 'mini-shop'
$Out = Join-Path $Root 'zrzuty_lab4'
New-Item -ItemType Directory -Force $Out | Out-Null

Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Win {
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int ht, bool repaint);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
}
'@
[Win]::SetProcessDPIAware() | Out-Null

function Save-ConsoleShot([string]$Name, [string]$Title, [string]$Command, [int]$Width, [int]$Height, [int]$WaitSec) {
    # unikalny tytul okna pozwala znalezc wlasnie to okno konsoli
    $script = "`$Host.UI.RawUI.WindowTitle='$Title'; Set-Location '$Shop'; Start-Sleep -Seconds 2; $Command"
    $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
    $proc = Start-Process conhost.exe -ArgumentList "powershell.exe -NoProfile -NoExit -EncodedCommand $enc" -PassThru
    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 150 -and $h -eq [IntPtr]::Zero; $i++) {
        Start-Sleep -Milliseconds 200
        $p = Get-Process powershell -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*$Title" } | Select-Object -First 1
        if ($p) { $h = $p.MainWindowHandle }
    }
    if ($h -eq [IntPtr]::Zero) { throw "Nie znaleziono okna '$Title'" }
    [Win]::MoveWindow($h, 40, 40, $Width, $Height, $true) | Out-Null
    Start-Sleep -Seconds $WaitSec
    $r = New-Object Win+RECT
    [Win]::GetWindowRect($h, [ref]$r) | Out-Null
    $bmp = New-Object System.Drawing.Bitmap ($r.Right - $r.Left), ($r.Bottom - $r.Top)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [Win]::PrintWindow($h, $hdc, 2) | Out-Null   # 2 = PW_RENDERFULLCONTENT
    $g.ReleaseHdc($hdc); $g.Dispose()
    $path = Join-Path $Out $Name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
    Stop-Process -Id $proc.Id -Force
    Write-Host "zapisano $path"
}

function Save-BrowserShot([string]$Name, [string]$Url, [string]$TitlePart, [int]$WaitSec) {
    # osobny, tymczasowy profil Chrome: nie dotyka profilu uzytkownika i daje osobny proces do zamkniecia
    $profile = Join-Path $env:TEMP ('lab4_chrome_' + [guid]::NewGuid().ToString('N'))
    $browser = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
    Start-Process $browser -ArgumentList "--user-data-dir=`"$profile`" --no-first-run --no-default-browser-check --disable-search-engine-choice-screen --disable-sync --new-window --window-size=1280,900 --window-position=40,40 $Url" | Out-Null
    $h = [IntPtr]::Zero
    for ($i = 0; $i -lt 150 -and $h -eq [IntPtr]::Zero; $i++) {
        Start-Sleep -Milliseconds 200
        $p = Get-Process chrome -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -like "*$TitlePart*" } | Select-Object -First 1
        if ($p) { $h = $p.MainWindowHandle }
    }
    if ($h -eq [IntPtr]::Zero) { throw "Nie znaleziono okna przegladarki '$TitlePart'" }
    Start-Sleep -Seconds $WaitSec
    $r = New-Object Win+RECT
    [Win]::GetWindowRect($h, [ref]$r) | Out-Null
    $bmp = New-Object System.Drawing.Bitmap ($r.Right - $r.Left), ($r.Bottom - $r.Top)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $g.GetHdc()
    [Win]::PrintWindow($h, $hdc, 2) | Out-Null
    $g.ReleaseHdc($hdc); $g.Dispose()
    $path = Join-Path $Out $Name
    $bmp.Save($path, [System.Drawing.Imaging.ImageFormat]::Png); $bmp.Dispose()
    Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | Where-Object { $_.CommandLine -like "*$profile*" } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Start-Sleep -Seconds 2
    Remove-Item -Recurse -Force $profile -ErrorAction SilentlyContinue
    Write-Host "zapisano $path"
}

$py = "& '$Python'"
# podglad pliku z numerami linii (E4, E6); linie pasujace do $Mark wyrozniane na zielono
$show = @'
param($Path, $From, $To, $Mark)
Write-Host "PS> Get-Content $Path (linie $From-$To)" -ForegroundColor Yellow
$n = 1
foreach ($l in (Get-Content $Path -Encoding UTF8)) {
    if ($n -ge $From -and $n -le $To) {
        $t = '{0,4}: {1}' -f $n, $l
        if ($Mark -and $l -match $Mark) { Write-Host $t -ForegroundColor Green } else { Write-Host $t }
    }
    $n++
}
'@
$enc = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($show))
$def = "`$show = [scriptblock]::Create([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('$enc'))); "
if ($Etap -eq 'E6') {
    Save-ConsoleShot '29_context_processor_250.png' 'LAB4 E6 - context_processors.py' `
        ($def + "& `$show 'mini_shop\context_processors.py' 1 19 'FREE_SHIPPING_THRESHOLD = '") 1000 440 3
    Save-ConsoleShot '30_komunikat_z_progiem.png' 'LAB4 E6 - free_shipping_progress.html' `
        ($def + "& `$show 'templates\oscar\basket\partials\free_shipping_progress.html' 1 13 'strong>|Darmowa dostawa od|free_shipping_threshold'") 1000 400 3
    $c38 = @'
# 54 testy nie mieszcza sie przy czcionce 16 px: Consolas 14 px w tym oknie i ponowne ustawienie jego rozmiaru
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class ConFont {
    [StructLayout(LayoutKind.Sequential)] public struct COORD { public short X; public short Y; }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct CONSOLE_FONT_INFOEX {
        public uint cbSize; public uint nFont; public COORD dwFontSize; public int FontFamily; public int FontWeight;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string FaceName; }
    [DllImport("kernel32.dll")] static extern IntPtr GetStdHandle(int n);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern bool SetCurrentConsoleFontEx(IntPtr h, bool max, ref CONSOLE_FONT_INFOEX f);
    [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
    [DllImport("user32.dll")] static extern bool MoveWindow(IntPtr h, int x, int y, int w, int ht, bool r);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    public static void Apply(short size, int w, int h) {
        SetProcessDPIAware();
        var f = new CONSOLE_FONT_INFOEX(); f.cbSize = (uint)Marshal.SizeOf(f);
        f.dwFontSize = new COORD { X = 0, Y = size }; f.FontFamily = 54; f.FontWeight = 400; f.FaceName = "Consolas";
        SetCurrentConsoleFontEx(GetStdHandle(-11), false, ref f);
        MoveWindow(GetConsoleWindow(), 40, 40, w, h, true);
    }
}
"@
[ConFont]::Apply(14, 1250, 1150); Start-Sleep -Seconds 1
Write-Host 'PS> python manage.py test mini_shop -v 2   (wyjscie bez linii "Applying ..." tworzenia bazy testowej)' -ForegroundColor Yellow
cmd /s /c """__PY__"" manage.py test mini_shop -v 2 2>&1 | findstr /V /R /C:""^  Applying .* OK$"""
'@
    Save-ConsoleShot '38_testy_regresji_E6.png' 'LAB4 E6 - testy regresji' $c38.Replace('__PY__', $Python) 1250 1150 25
    $c39 = @'
Write-Host 'PS> python manage.py check' -ForegroundColor Yellow
& '__PY__' manage.py check; Write-Host ('exit code: ' + $LASTEXITCODE)
Write-Host 'PS> python manage.py makemigrations --check --dry-run' -ForegroundColor Yellow
& '__PY__' manage.py makemigrations --check --dry-run; Write-Host ('exit code: ' + $LASTEXITCODE)
Write-Host 'PS> python manage.py showmigrations --plan   (podsumowanie: zastosowane [X] / niezastosowane [ ])' -ForegroundColor Yellow
$plan = & '__PY__' manage.py showmigrations --plan
Write-Host ('exit code: ' + $LASTEXITCODE)
Write-Host ('migracje w planie: ' + $plan.Count + ', zastosowane [X]: ' + ($plan | Select-String '\[X\]').Count + ', niezastosowane [ ]: ' + ($plan | Select-String '\[ \]').Count)
Write-Host 'ostatnie 5 pozycji planu:'; $plan | Select-Object -Last 5
Write-Host 'PS> Select-String mini_shop\context_processors.py -Pattern FREE_SHIPPING_THRESHOLD =' -ForegroundColor Yellow
(Select-String mini_shop\context_processors.py -Pattern 'FREE_SHIPPING_THRESHOLD =').Line
'@
    Save-ConsoleShot '39_kontrola_django_E6.png' 'LAB4 E6 - kontrola Django' $c39.Replace('__PY__', $Python) 1000 480 20
    return
}
if ($Etap -eq 'E3-kopia') {
    # zrzut 07 wykonuje faktyczne kopiowanie szablonu poleceniem z instrukcji
    $c07 = @'
$cmd = "import oscar,pathlib,shutil; s=pathlib.Path(oscar.__file__).parent/'templates/oscar/basket/basket.html'; d=pathlib.Path('templates/oscar/basket/basket.html'); d.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(s,d); print(s)"
Write-Host "PS> python -c `"$cmd`"" -ForegroundColor Yellow
$src = & '__PY__' -c $cmd
Write-Host $src
Write-Host ''
Write-Host 'PS> Get-FileHash -Algorithm SHA256 <oryginal>, templates\oscar\basket\basket.html' -ForegroundColor Yellow
$h1 = Get-FileHash -Algorithm SHA256 $src
$h2 = Get-FileHash -Algorithm SHA256 templates\oscar\basket\basket.html
Write-Host "oryginal: $($h1.Hash)"; Write-Host "          $($h1.Path)"
Write-Host "kopia   : $($h2.Hash)"; Write-Host "          $($h2.Path)"
if ($h1.Hash -eq $h2.Hash) { Write-Host 'SHA-256 ZGODNE - kopia identyczna z oryginalem' -ForegroundColor Green } else { Write-Host 'SHA-256 ROZNE' -ForegroundColor Red }
'@
    Save-ConsoleShot '07_kopia_szablonu_koszyka.png' 'LAB4 E3 - kopia szablonu koszyka' $c07.Replace('__PY__', $Python) 1200 420 10
    return
}
if ($Etap -eq 'E5') {
    $c27 = @'
Write-Host 'PS> python manage.py test mini_shop -v 2   (wyjscie bez linii "Applying ..." tworzenia bazy testowej)' -ForegroundColor Yellow
cmd /s /c """__PY__"" manage.py test mini_shop -v 2 2>&1 | findstr /V /R /C:""^  Applying .* OK$"""
'@
    Save-ConsoleShot '27_testy_regresji_E5.png' 'LAB4 E5 - testy regresji' $c27.Replace('__PY__', $Python) 1250 1000 20
    $c28 = @'
Write-Host 'PS> python manage.py check' -ForegroundColor Yellow
& '__PY__' manage.py check; Write-Host ('exit code: ' + $LASTEXITCODE)
Write-Host 'PS> python manage.py makemigrations --check --dry-run' -ForegroundColor Yellow
& '__PY__' manage.py makemigrations --check --dry-run; Write-Host ('exit code: ' + $LASTEXITCODE)
Write-Host 'PS> python manage.py showmigrations --plan | Select-String "\[ \]" | Measure-Object   (niezastosowane migracje)' -ForegroundColor Yellow
(& '__PY__' manage.py showmigrations --plan | Select-String '\[ \]' | Measure-Object).Count
'@
    Save-ConsoleShot '28_kontrola_django_E5.png' 'LAB4 E5 - kontrola Django' $c28.Replace('__PY__', $Python) 1000 380 15
    return
}
if ($Etap -eq 'E4') {
    Save-ConsoleShot '12_komunikat_kod.png' 'LAB4 E4 - free_shipping_progress.html' `
        ($def + "& `$show 'templates\oscar\basket\partials\free_shipping_progress.html' 1 9 ''") 1000 340 3
    Save-ConsoleShot '13_basket_html.png' 'LAB4 E4 - basket.html block content' `
        ($def + "& `$show 'templates\oscar\basket\basket.html' 20 30 'free_shipping_progress|lab4_alert_rendered'") 1150 360 3
    Save-ConsoleShot '14_basket_content_ajax.png' 'LAB4 E4 - basket_content.html' `
        ($def + "& `$show 'templates\oscar\basket\partials\basket_content.html' 1 20 'lab4_alert_rendered|free_shipping_progress'") 1000 480 3
    $c18 = @'
Write-Host 'PS> python manage.py test mini_shop -v 2   (wyjscie bez linii "Applying ..." tworzenia bazy testowej)' -ForegroundColor Yellow
cmd /s /c """__PY__"" manage.py test mini_shop -v 2 2>&1 | findstr /V /R /C:""^  Applying .* OK$"""
'@
    Save-ConsoleShot '18_testy_regresji_E4.png' 'LAB4 E4 - testy regresji' $c18.Replace('__PY__', $Python) 1250 1000 20
    return
}
if ($Etap -eq 'E3') {
    $c08 = @'
Write-Host 'PS> Get-Content templates\oscar\basket\basket.html (z numerami linii)' -ForegroundColor Yellow
$n = 1; Get-Content templates\oscar\basket\basket.html | ForEach-Object { '{0,3}: {1}' -f $n++, $_ }
'@
    Save-ConsoleShot '08_struktura_szablonu_koszyka.png' 'LAB4 E3 - basket.html' $c08 1000 740 4
    $c09 = @'
$code = "from django.template.loader import get_template; template = get_template('oscar/basket/basket.html'); print(template.origin.name)"
Write-Host "PS> python manage.py shell -c `"$code`"" -ForegroundColor Yellow
& '__PY__' manage.py shell -c $code
Write-Host 'oczekiwana lokalizacja: C:\lab4 ecommerce\mini-shop\templates\oscar\basket\basket.html' -ForegroundColor Green
'@
    Save-ConsoleShot '09_lokalizacja_szablonu.png' 'LAB4 E3 - lokalizacja szablonu' $c09.Replace('__PY__', $Python) 1200 300 10
    Save-BrowserShot '10_koszyk_przed_modyfikacja.png' 'http://127.0.0.1:8049/basket/' 'Cart | Oscar' 6
    Save-ConsoleShot '11_testy_regresji_E3.png' 'LAB4 E3 - testy regresji' `
        "Write-Host 'PS> python manage.py test mini_shop -v 2' -ForegroundColor Yellow; $py manage.py test mini_shop -v 2" 1200 900 15
    return
}
if ($Etap -eq 'E2') {
    Save-ConsoleShot '04_settings_context_processor.png' 'LAB4 E2 - settings.py TEMPLATES' `
        ("Write-Host 'PS> Get-Content mini_shop\settings.py (linie 105-123)' -ForegroundColor Yellow; " +
         "`$n=105; Get-Content mini_shop\settings.py | Select-Object -Skip 104 -First 19 | ForEach-Object { `$l='{0,4}: {1}' -f `$n++, `$_; if (`$l -match 'delivery_progress') { Write-Host `$l -ForegroundColor Green } else { Write-Host `$l } }; " +
         "Write-Host ''; Write-Host 'PS> (Select-String mini_shop\settings.py -Pattern delivery_progress).Count' -ForegroundColor Yellow; (Select-String mini_shop\settings.py -Pattern 'delivery_progress').Count") 1000 560 4
    Save-ConsoleShot '05_testy_integracyjne.png' 'LAB4 E2 - testy integracyjne' `
        "Write-Host 'PS> python manage.py test mini_shop.test_integration -v 2' -ForegroundColor Yellow; $py manage.py test mini_shop.test_integration -v 2" 1200 720 15
    Save-ConsoleShot '06_kontrola_konfiguracji.png' 'LAB4 E2 - kontrola konfiguracji' `
        ("Write-Host 'PS> python manage.py check' -ForegroundColor Yellow; $py manage.py check; Write-Host ('exit code: ' + `$LASTEXITCODE); " +
         "Write-Host 'PS> python manage.py makemigrations --check --dry-run' -ForegroundColor Yellow; $py manage.py makemigrations --check --dry-run; Write-Host ('exit code: ' + `$LASTEXITCODE)") 1000 360 12
    return
}
Save-ConsoleShot '01_context_processors_kod.png' 'LAB4 E1 - context_processors.py' `
    "Write-Host 'PS> Get-Content mini_shop\context_processors.py' -ForegroundColor Yellow; Get-Content mini_shop\context_processors.py" 1000 620 3
Save-ConsoleShot '02_manage_check.png' 'LAB4 E1 - manage.py check' `
    "Write-Host 'PS> python manage.py check' -ForegroundColor Yellow; $py manage.py check" 1000 300 8
Save-ConsoleShot '03_testy_jednostkowe.png' 'LAB4 E1 - testy jednostkowe' `
    "Write-Host 'PS> python manage.py test mini_shop -v 2' -ForegroundColor Yellow; $py manage.py test mini_shop -v 2" 1200 560 10


