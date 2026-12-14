---
name: bruto-design
description: Vizuálny štýl webu bruto.sk (logo, farby, písmo Manrope, tlačidlá, tabuľky, formuláre, hlavička, pätička) ako hotové CSS a HTML vzory. Použi, keď treba existujúcu PHP/HTML stránku alebo aplikáciu Bruto prerobiť tak, aby vyzerala ako nový web https://bruto.sk.
---

# Bruto dizajn — ako zladiť stránku s bruto.sk

Cieľ: stránka má na prvý pohľad pôsobiť ako súčasť https://bruto.sk. Biele pozadie, tmavomodrý text, modrá hlavná farba, červená iba ako drobný akcent, písmo Manrope a pokojné, vzdušné rozloženie.
Pôvodným zdrojom je téma `wp-content/themes/bruto-kadence/style.css` v `/home/bruto/GitHub/Bruto.sk-WEB`. Kit v tomto skille je jej samostatný výťah, nezávislý od WordPressu.

## Hotový kit (`assets/` vedľa tohto súboru)

```
assets/css/bruto-ui.css      všetky tokeny a komponenty (prefix bruto-)
assets/fonts/manrope.woff2   písmo Manrope (variabilné 200–800, licencia OFL v OFL.txt)
assets/img/logo.png          logo Bruto, 300×196 PNG (zobrazuje sa 104×68, na mobile 76×50)
assets/js/bruto-menu.js      mobilné menu (pod 900 px), Escape a klik mimo menu ho zavrú
assets/example.html          ukážka všetkých prvkov: hlavička, hero, pás s faktami, tabuľka, formulár, karty, FAQ, pätička
```

Postup:
1. Skopíruj `css/`, `fonts/`, `img/` a `js/` do projektu. Cesta písma v CSS je `../fonts/manrope.woff2`, preto drž túto štruktúru alebo cestu uprav.
2. Na `<body>` daj triedu `bruto`. Načítaj `bruto-ui.css?v=…` a `bruto-menu.js?v=…` s `defer`.
   Na serveri aeu10 nginx cachuje statiku rok, pozri skill `aeu10-server`. Pri každej zmene súboru zvýš `?v=`, v PHP pokojne `?v=<?= filemtime(...) ?>`.
3. Otvor `example.html` a skopíruj z neho štruktúru hlavičky a pätičky. Potom prepíš existujúce šablóny na triedy z kitu.
4. Pôvodné CSS projektu postupne odstraňuj. Nenechávaj dva konkurenčné štýly tlačidiel, tabuliek a formulárov.
5. Over stránku na šírke 1440, 1024, 390 a 320 px. Nesmie vzniknúť vodorovný posun stránky, tabuľky sa posúvajú vo svojom obale.

## Farby (tokeny v `:root`)

| Token | Hodnota | Použitie |
|---|---|---|
| `--bruto-ink` | `#152238` | text, nadpisy |
| `--bruto-blue` | `#303c92` | **hlavná farba**: tlačidlá, odkazy, aktívne menu, zvýraznené slovo v H1 |
| `--bruto-blue-hover` | `#222e76` | hover tlačidiel |
| `--bruto-navy` | `#1c2850` | tmavé pásy, hlavička tabuľky |
| `--bruto-red` | `#e30028` | **iba akcent**: linka pred eyebrow, hviezdička povinného poľa, fajka v zozname, jeden zvýraznený prvok. Nikdy nie plochy ani tlačidlá |
| `--bruto-muted` | `#4b586b` | sekundárny text, popisy |
| `--bruto-line` | `#dde3eb` | okraje, oddeľovače |
| `--bruto-wash` | `#f3f5f9` | svetlé pozadie hero a striedavých sekcií |
| `--bruto-field` | `#b9c3d2` | okraj inputov a outline tlačidla |
| `--bruto-error` | `#c4001f` | chyby vo formulári |
| focus | `#6681ff` | obrys `:focus-visible` (3 px) |

Úspech (zelená) `#1a9e50` sa na webe používa iba pre WhatsApp. Nové farby nepridávaj.

## Typografia

- Písmo **Manrope**, záloha Arial. Základ 17 px a riadkovanie 1,65, na mobile 16 px.
- H1 v hero: 42–62 px, hrúbka 800, `letter-spacing: -2.2px`, jedno slovo môže byť v `<span>` modrou.
- Nadpis sekcie `.bruto-title`: 30–46 px, hrúbka 780. Nad ním býva `.bruto-eyebrow` (13 px, VEĽKÉ písmená, modrá, s krátkou červenou linkou).
- Úvodný text `.bruto-intro` alebo `.bruto-lead` je v tlmenej farbe a má najviac ~680 px.
- H3 na kartách: 20 px, hrúbka 750.
- Texty sú po slovensky a vecné, bez marketingových superlatív.

## Rozloženie

- Obsah je v `.bruto-shell`: max. 1200 px, okraje 32 px, na mobile 20 px.
- Sekcie `.bruto-section` majú vertikálny padding 96 / 72 / 56 px. Striedaj biele a `.is-wash`.
- Zlomy: **1100 / 900 / 650 px**. Pod 900 px sa zobrazí tlačidlo Menu, pod 650 px je všetko v jednom stĺpci.
- Zaoblenie: 6 px tlačidlá a polia, 8–12 px karty, tabuľky a panely.
- Tiene sú jemné (`0 24px 50px #15223814`). Hover na karte = mierne zdvihnutie a tmavší okraj.

## Komponenty (triedy z `bruto-ui.css`)

- **Horná lišta** `.bruto-topbar`: claim vľavo, telefón vpravo. **Hlavička** `.bruto-header` je sticky: logo, `nav#bruto-navigation.bruto-navigation`, modré CTA `.bruto-header-cta` „Kontaktujte nás ↗“ a `.bruto-menu-toggle`.
  Aktívnu položku menu označ `aria-current="page"`.
- **Tlačidlá**: `.bruto-btn` (modré), `.bruto-btn.is-outline` (sivý okraj), `.is-small`. Skupinu obaľ do `.bruto-buttons`. Na mobile sú tlačidlá na celú šírku.
- **Textový odkaz** `.bruto-text-link`: modrý, tučný, pri hoveri červené podčiarknutie. Odkazy v texte obaľ do `.bruto-prose`.
- **Tabuľka**: `<div class="bruto-table"><table>…</table></div>`. Hlavička je tmavomodrá, riadky sa striedajú (`#f7f8fb`).
  Prvý stĺpec je tučný a pri vodorovnom posune ostáva prilepený. Čísla daj do `td.is-num` (zarovnané vpravo), súčet do `tr.is-total`.
  Pre husté dátové a administrátorské tabuľky použi `.bruto-table.is-compact` (svetlá hlavička, menší padding).
  Vždy použi `<thead>` a `<th>`. Hlavičku tabuľky v štýle bruto.sk nerob z `<td>`.
- **Formulár**: `<form class="bruto-form">`, každé pole v `<div class="bruto-field">` s `<label for>`. Dve polia vedľa seba obaľ do `.bruto-form-row`.
  - Povinné pole: `.is-required` (pridá červenú `*`).
  - Chyba: `.is-error` alebo `aria-invalid="true"` a pod poľom `<span class="bruto-field-error" id=…>`, na ktorý ukazuje `aria-describedby`.
  - Pomocný text: `.bruto-field-help`.
  - Checkbox: `<label class="bruto-check"><input type="checkbox"><span>text s odkazom</span></label>`. Text musí byť v `<span>`, inak sa pri zalomení rozpadne.
  - Odosielacie tlačidlo je `.bruto-btn` na celú šírku. Antispam: skryté pole `website` v `.bruto-honeypot`.
  - Formulár sa zvyčajne vkladá do bieleho panelu `.bruto-panel` s modrou hornou linkou.
  - Hlásenia: `.bruto-alert`, `.is-success`, `.is-error`, s `role="status"` alebo `role="alert"`.
  Inputy, selecty a textarey majú výšku 50 px, písmo 16 px (iOS potom nezoomuje) a focus s modrým obrysom.
- **Zoznam výhod** `.bruto-checklist`: červená fajka v svetlomodrom krúžku.
- **Karty** `.bruto-cards` > `.bruto-card` (+ `.bruto-card-image`, `.bruto-card-copy`, `.bruto-card-description`).
- **FAQ** `.bruto-faq` s `<details><summary>`: „+“ v krúžku.
- **Pás s faktami** `.bruto-proof`: tmavomodrý, jedna položka môže mať `.is-accent` (červená linka).
- **Pätička** `.bruto-footer`: logo s claimom, odkazy, kontakt, adresa a spodný riadok s © a „Ochrana súkromia“.

## Firemné údaje do hlavičky a pätičky

- Bruto s.r.o., Nová Trnavská 913, 926 01 Sereď, Slovensko.
- Telefón +421 31 789 28 30 (`tel:+421317892830`), e-mail bruto@bruto.sk, WhatsApp +421 917 862 299.
- Claim: „Výrobca váh od roku 1993 · Akreditované kalibračné laboratórium ISO/IEC 17025“.
- Pätička: „Slovenský výrobca váh a vážiacich systémov od roku 1993. Akreditované kalibračné laboratórium hmotnosti podľa ISO/IEC 17025:2017.“ a „Registrovaný výrobca váh · člen C.E.C.I.P.“
- Hlavné menu bruto.sk: Úvod, O nás, Ponuka váh, Automatizácia, Referencie, Servis a kalibrácia. CTA vedie na https://bruto.sk/kontakt/.
  Ak je nový projekt samostatná aplikácia, nech má vlastné menu. Logo však má viesť na https://bruto.sk/ a pätička má odkazovať na hlavný web.
- Favicon: https://bruto.sk/favicon.ico. Ostrý veľký podklad loga zatiaľ nemáme, `logo.png` (300×196) stačí do veľkosti 104×68 px.

## Prístupnosť (na bruto.sk je dodržaná, drž to aj tu)

- Odkaz „Preskočiť na obsah“ (`.bruto-skip`), `<main id>`, `lang="sk"`.
- Viditeľný `:focus-visible` a ovládanie klávesnicou (menu, `<details>`).
- `alt` pri obrázkoch, `<label>` pri každom poli, kontrast nemeň: tlmený text `#4b586b` na bielej je hranica.
- Klikateľné ciele majú aspoň 44–46 px (tlačidlá 54, inputy 50).

## Čo nerobiť

- Nepoužívaj červenú na veľké plochy, tlačidlá ani nadpisy.
- Nepridávaj gradienty, nové farby, iné písma ani ikonové fonty. Ikony rob ako inline SVG s `stroke="currentColor"`.
- Nevkladaj veľké tiene a nepoužívaj zaoblenie nad 12 px.
- Nemeň obsahovú logiku ani PHP spracovanie formulárov. Ide o zmenu vzhľadu: premenuj triedy, uprav HTML štruktúru a CSS.
- Nenačítavaj Google Fonts ani CDN. Písmo je lokálne (GDPR a rýchlosť).
