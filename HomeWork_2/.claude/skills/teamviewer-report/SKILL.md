---
name: teamviewer-report
description: Spracovanie exportu pripojení z TeamViewera (outgoing-connection-reports_*.xlsx) do HTML reportu v štýle bruto.sk – rozdelenie podľa technika, zákazníka a počítača (TeamViewer ID), čistý čas bez prekryvov, samostatné reporty pre zákazníkov. Použi, keď používateľ dodá nový TeamViewer export, chce report pre zákazníka, alebo treba priradiť počítače k zákazníkom.
---

# TeamViewer report (Bruto s.r.o.)

Všetko je v tomto priečinku:
- `tv_report.py` – generátor (Python 3, iba `openpyxl`). Výsledkom je jeden samostatný HTML súbor: písmo a logo sú vložené ako base64, takže ho stačí poslať e-mailom alebo vytlačiť do PDF. Dizajn berie z `~/.claude/skills/bruto-design/assets`.
- `customers.json` – **trvalé mapovanie** počítačov na zákazníkov. Rastie s každým exportom. Uprav ho vždy, keď sa niečo dozvieš od používateľa.

## Stĺpce exportu (TeamViewer, SK)

A technik · B skupina · C názov zariadenia · D TeamViewer ID · F začiatok · G koniec (`14. 9. 2026, 21:34`) · H trvanie v min · J fakturácia (Fakturovateľné / Fakturované) · N poznámky.

## Doménové pravidlá (od používateľa)

- „Bruto s.r.o.“ v stĺpci A = **Technik A** (používateľ). Kolegovia: **Technik B**, **Technik C**. Nového technika pridaj do `user_aliases` iba vtedy, keď je v A firemný názov.
- Skupina **„Moje počítače“ NIE JE náš počítač**, väčšinou ide o PC klienta. Skupina **„AVS“** je produkt (vážiaci softvér), nie zákazník. Obe sú v `non_customer_groups`.
- Skupina „BRUTO“ a PC technika C sú interné (`Bruto (interné)`). Do zákazníckych reportov nejdú.
- Poznámky (N) často obsahujú zákazníka alebo prevádzku: „alfa sever“, „beta stav“, „GAMA Nitra“ atď. Prevádzky jedného zákazníka sa zlučujú pod neho: Alfa = Sever, Juh, Západ. Gama = Nitra, Trnava.
- Rovnaké TeamViewer ID = rovnaký počítač. Zákazník nájdený v jednej relácii platí pre všetky relácie toho ID.
- Poradie určenia zákazníka: `device_overrides[ID]` > `group_customers` / skupina B > `keywords` v názve PC > `keywords` v poznámkach > „Nezaradené“.
- Kľúčové slová sú regexy a porovnávajú sa s textom bez diakritiky a v malých písmenách.

## Postup pri novom exporte

1. Nájdi xlsx (zvyčajne najnovší `outgoing-connection-reports_*.xlsx` v pracovnom priečinku).
2. Skontroluj priradenie:
   ```bash
   python3 ~/.claude/skills/teamviewer-report/tv_report.py EXPORT.xlsx --list
   ```
   Výpis ukazuje `ID  zákazník [ako sa určil]  názov  skupina  poznámky`. Over najmä riadky `[poznámka]` (môže ísť o omyl) a všetky `Nezaradené`.
3. Pri nezaradených ID sa **opýtaj používateľa** (AskUserQuestion, max. 4 naraz). Ku každému uveď technika, dátumy, trvanie a svoj odhad s dôvodom. Dobrou stopou je časový prekryv s inou reláciou toho istého technika u známeho zákazníka.
   Ak povie „neskôr“, nechaj ID nezaradené. Interný report ich ukáže v sekcii Nezaradené a zákaznícke reporty ich vynechajú.
4. Odpovede zapíš do `customers.json`: konkrétne PC do `device_overrides` (`{"customer": ..., "name": "čitateľný názov"}`), opakujúci sa vzor do `keywords`, novú skupinu do `group_customers`. Používaj Python a `json` s `ensure_ascii=False, indent=2`.
5. Vygeneruj reporty:
   ```bash
   S=~/.claude/skills/teamviewer-report/tv_report.py
   python3 $S EXPORT.xlsx -o report-vsetko.html                 # interný: technik → zákazník → PC, so stĺpcom fakturácie
   python3 $S EXPORT.xlsx --customer "Alfa" -o report-alfa.html   # jeden zákazník, bez fakturácie a interných
   python3 $S EXPORT.xlsx --per-customer reporty/               # všetci zákazníci, každý do svojho súboru
   ```
   Ďalšie prepínače: `--from/--to YYYY-MM-DD`, `--redact-contacts` (telefóny a e-maily v poznámkach nahradí), `--no-internal`, `--customer-view`.
6. Over vzhľad v headless prehliadači (Playwright headless shell; v sandboxe padá, preto `--no-sandbox` a spúšťaj mimo sandboxu):
   ```bash
   B=$(ls ~/.cache/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-linux64/chrome-headless-shell | tail -1)
   $B --no-sandbox --hide-scrollbars --window-size=1440,3000 --screenshot=$SCRATCH/r.png "file://$PWD/report-alfa.html"
   ```
7. Reporty obsahujú kontakty a telefóny zákazníkov, preto **ich nepublikuj** (artifacts a pod.) bez výslovného súhlasu. Nechaj ich ako lokálne súbory.

## Čo report počíta

- **Súčet relácií** = súčet stĺpca H.
- **Čistý čas** = zjednotenie intervalov [začiatok, začiatok + H] jedného technika. Súbežné pripojenia (server a klient naraz) sa tak rátajú iba raz. V súhrnoch sa zobrazujú obe hodnoty.
- Poznámky sa zobrazujú doslova (`_x000D_` sa odstráni). Interné poznámky typu „nefakturovať“ alebo ceny zostanú. Pred odoslaním zákazníkovi na ne upozorni používateľa.

## Webová verzia: tw.bruto.sk

PHP aplikácia v `/home/bruto/GitHub/Teamviewer-report/tw`. Git remote je `<repo-id>@aeu10.vas-server.cz:/git/<repo-id>/<repo>.git`, push do `master` sa nasadí na https://tw.bruto.sk. Ide o rovnakú logiku v PHP a MariaDB:
- import XLSX,
- pravidlá v DB namiesto `customers.json`,
- úprava textu „Čo sa robilo“ a skrytie riadkov,
- zverejnenie zmrazenej kópie na `/r/<token>`.

Ak zmeníš pravidlá priradenia alebo výpočty tu, prenes ich aj do `tw/lib/classify.php` a `tw/lib/report.php`.
Lokálny test: MariaDB v Dockeri (`tw-mariadb`, port 33306) a `php -S 127.0.0.1:8099 router.php`. Router prepisuje `/r/<token>` na `r.php`, lebo vstavaný PHP server nepozná `.htaccess`.
