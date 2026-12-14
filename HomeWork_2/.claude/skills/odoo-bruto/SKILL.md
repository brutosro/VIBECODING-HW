---
name: odoo-bruto
description: Ako beží firemné Odoo 19 Enterprise Bruto na Contabo (odoo.bruto.sk) — produkcia a testovacie prostredie (test-odoo.bruto.sk), Docker, vlastné moduly z GitHub brutosro/odoo, postup nasadenia, PDF faktúry, platobné metódy, e-mail cez Office 365, zálohy a dôležité úskalia. Použi pri akejkoľvek práci na Odoo Bruto (úprava modulov, nasadenie, faktúry, e-mail, web, šablóny, licencia).
---

# Odoo Bruto — ako to beží

Odoo **19 Enterprise** (platené predplatné, on-premise). Do 2026-11-19 bežalo na odoo.sh, odvtedy na vlastnom VPS **Contabo**.
Podrobný denník zmien: `/home/bruto/GitHub/ODOO/deploy/README.md`. Heslá NIKDY nevypisuj ani necommituj.

## Prostredia

| | Produkcia | Test (vývoj) |
|---|---|---|
| URL | https://odoo.bruto.sk | https://test-odoo.bruto.sk |
| Priečinok na serveri | `/opt/odoo` | `/opt/odoo-test` |
| Databáza | `odoo` | `odoo_test` (kópia produkcie, **neutralizovaná**: žiadne e-maily ani crony) |
| Porty (127.0.0.1) | 8069 / 8072 | 8079 / 8073 |
| Custom moduly | `/opt/odoo/addons/custom` | `/opt/odoo-test/addons/custom` (vlastná kópia) |

- Server: `ssh contabo` (root, <SERVER_IP>, Debian 13, CloudPanel). Na serveri bežia aj iné veci (obedy, hermes, mosquitto, iné weby) — nesiahaj na ne.
- Obe prostredia zdieľajú image `odoo-bruto:19` (odoo:19 + `pay-by-square`) a kontajner PostgreSQL 17 + pgvector (`odoo-db-1`, image `pgvector/pgvector:pg17-trixie`).
- **Verzia Odoo (od 8.12.2026):** prod aj test bežia na `odoo-bruto:19-20261207` (Odoo 19.0-20261207). Image sa stavia z `/opt/odoo/Dockerfile` (kópia v `deploy/Dockerfile`): `FROM odoo:19` + doinštalovaný oficiálny nightly .deb `odoo_19.0.<ODOO_RELEASE>_all.deb` z nightly.odoo.com (Docker Hub `odoo:19` zaostáva) + pay-by-square + `patch_cve_2026_130029.py` (už len zistí, že oprava je v kóde). Aktualizácia: zmeň `ARG ODOO_RELEASE`, `docker build -t odoo-bruto:19-<dátum>`, najprv test (`-u all`), potom prod. Staré image `odoo-bruto:19-sec` / `:19` ponechané na rollback (+ `docker-compose.yml.bak-20261208`, `Dockerfile.bak-20261208`).
- **l10n_sk_peppol (Slovak - E-Invoicing (Peppol))** nainštalovaný 8.12.2026: 0245 Peppol ID sa po novom berie z DIČ (`res.partner.l10n_sk_dic`, na firme `income_tax_id`), predtým z IČO (`company_registry`). Firmy majú `income_tax_id` vyplnené (= ich 0245 endpoint). ~698 partnerov má ešte 0245 endpoint = IČO (Odoo ich sám neprepočíta) – treba doplniť DIČ a prepnúť. Registrácia cez slovenské KYC (peppol_validation_token) robí používateľ v nastaveniach účtovníctva.
- **Lokalizácia SK:** `l10n_sk` aktualizovaný 24.11.2026 (predtým chýbal DPH výkaz a tax tagy → chyba „missing tax tag 03“ pri novej firme), `l10n_sk_reports` nainštalovaný 25.11.2026. Pôvodných 11 daní Bruto nemá tax tagy (DPH výkaz z nich nevyplní). **Peppol:** demo parameter `account_edi_proxy_client.demo` odstránený v prod (test ostáva demo); firmy sú registrované pod 0245+DIČ (prepnuté z 9950, lebo SK dodávatelia adresujú „SK:DIC:…“). Pri preregistrácii: `_peppol_deregister_participant()` zmaže kontaktný e-mail/telefón a vráti EAS na 9950 — ID zapisuj na partner firmy, e-mail/telefón a nákupný denník nastav znova. Stav Peppol kontroluje týždenný cron – pri čakaní spusti `_cron_peppol_get_participant_status()` ručne.
- Enterprise kód: `/opt/odoo/addons/enterprise` (pripojený read-only do oboch).
- Tajomstvá: `/opt/odoo/.env`, `/opt/odoo/.secrets`, `/opt/odoo-test/.secrets` (len root).
- nginx = CloudPanel reverse proxy (`/etc/nginx/sites-enabled/odoo.bruto.sk.conf`, `test-odoo…`). Blok `location /websocket` je pridaný ručne **aj do DB CloudPanelu** (`/home/clp/htdocs/app/data/db.sq3`, tabuľka `site`), aby ho úprava v UI nezmazala.
- Lokálne kópie: Docker súbory `/home/bruto/GitHub/ODOO/deploy/`, repo modulov `/home/bruto/GitHub/ODOO/repo`.

## Vlastné moduly (GitHub `brutosro/odoo`, vetva **`prod`**)

`custom_pay_by_square`, `repair_slm_workflow`, `sale_quotation_product_images`,
`partner_ico` (IČO + **DIČ** na kontakte; DIČ sa doplní z IČ DPH `SKxxxxxxxxxx` pri vytvorení aj migráciou 19.0.6),
`repair_multi_responsible` (viac zodpovedných + e-mail pri zmene stavu opravy so starým→novým stavom, Popis poruchy, Popis opravy),
`bruto_invoice_number` (čísla faktúr RRNNNNN, napr. 2600014, od januára 2700001),
`bruto_portal_style` (zákaznícky portál, pätička webu, stránka Kontakt a tlačidlo v hlavičke v štýle bruto.sk), `bruto_quote_report` (PDF cenovej ponuky / objednávky / pro forma v dizajne Bruto, používa štýly a údaje firmy z bruto_invoice_report a Studio polia ponuky), `bruto_delivery_report` (dodací list v dizajne Bruto), `bruto_fsm_worksheet` (Služby v teréne: Pracovný list – zariadenia, zaškrtávané Servisné úkony, podpis zákazníka, PDF v dizajne Bruto; plánovanie po dňoch cez pole bruto_plan_date; návod v Vedomosti „Servis u zákazníka – návod“), `bruto_stock_report`, `bruto_repair_workflow` (opravy: stav to_invoice „Opravené/faktúrovať“ pred done=„Vybavené“, tlačidlá namiesto End Repair, filter Na fakturáciu; boxy na formulári sa vkladajú PATCHOM do Studio pohľadu studio_customization.odoo_studio_repair_f_227ed94f… funkciou _bruto_apply_repair_boxes pri každom -u – pri úprave formulára v Studiu pozor), `bruto_peppol_pdf` (prijaté Peppol e-faktúry bez PDF: vytvorí PDF z UBL XML a nastaví ho ako hlavnú prílohu; ručne cez Akcia → Vytvoriť PDF z e-faktúry), `bruto_peppol_sk` (Sklad → Prehľady → Zásoby: bočný panel ukáže všetkých ~395 kategórií, bez limitu 200),
`bruto_invoice_report` (PDF faktúry a dobropisu v rozložení starého fakturačného systému, pozri nižšie).

## PDF faktúry (`bruto_invoice_report`)

- Predloha: stará faktúra `/home/bruto/GitHub/ODOO/download/2600922.pdf`. Šablóna `bruto_invoice_report.report_invoice_document`, výber cez `_get_name_invoice_report()` (len `out_invoice`/`out_refund`) + `t-elif` v `account.report_invoice`.
- Obsah: hlavička na každej strane (BRUTO, spol. s r.o., IČO/DIČ/IČ DPH, kontakty, zápis v OR, čiarový kód čísla), nadpis + číslo v rámčeku, logo BRUTO, Platba, Doprava, dátumy (vystavenia / splatnosti / vzniku daň. povinnosti = `taxable_supply_date`), symboly (konštantný / variabilný = číslice z `payment_reference`), IBAN + SWIFT všetkých firemných účtov, odberateľ s IČO/DIČ/IČ DPH, konečný príjemca (`partner_shipping_id`), položky (1. riadok popisu = názov, zvyšok kurzívou), rekapitulácia DPH 0/5/23 %, Celkom k úhrade / Zostáva uhradiť (zľava, zaokrúhlenie, preddavok len ak ≠ 0), pečiatka, PAY by square QR, Poznámka (`narration`), pätička „Vytlačil(a)“ + Strana X / Y.
- Nové polia faktúry: `bruto_constant_symbol` (predvolene 0008), `bruto_transport` (predvolene „vlastné“, z dopravcu objednávky ak je).
- Údaje do hlavičky/pätičky, logo a **pečiatka** (zatiaľ prázdna, používateľ dodá sken): Nastavenia → Spoločnosti → záložka **Faktúra (Bruto)**.
- Papier `A4 – Bruto faktúra` (okraj hore 28 mm) je nastavený na akciách `account.account_invoices` aj `account_invoices_without_payment`.
- wkhtmltopdf: tabuľky musia mať triedu `o_ignore_layout_styling` a `border-collapse: separate` (inak Odoo/wkhtmltopdf kreslí sivé čiary); nepoužívaj flex/grid. Náhľad: vyrenderuj PDF v odoo shell na teste (`_render_qweb_pdf("account.account_invoices", ids)`), na produkcii len s `env.cr.rollback()`.
- **Platba** = pole faktúry *Payment Method* (`preferred_payment_method_line_id`, predvolené aj na zákazníkovi). Platobné metódy: na bankových denníkoch BNK1 a BNK2 „prevodom“ a „kartou“, pokladničný denník **POK Pokladňa** (účet 211001) „v hotovosti“. Bez výberu sa tlačí „prevodom“.
- Predvolená poznámka na nových faktúrach (penále 0,05 %/deň, výhrada vlastníctva, dodací list, záruka na batérie 6 mesiacov): Fakturácia → Nastavenia → *Default Terms & Conditions*; na faktúre sa dá upraviť.
- Účet ČSOB `<IBAN>` má banku ČSOB, SWIFT CEKOSKBX.
- Bankové denníky: **BNK2 „Unicredit“** (účet 221004, <IBAN>, online synchronizácia UniCredit pripojená, všetky výpisy) a **BNK1 „ČSOB“** (účet 221001, <IBAN>, synchronizácia ČSOB *odpojená* — znovu pripojí používateľ v Účtovníctve). Kód denníka BNK2 nemeniť (je v číslach dokladov).
- Online platba na portáli: poskytovateľ a metóda „Wire Transfer“ sú premenované na **„Platba prevodom“** (sk) / „Bank transfer“ (en); zapnutý je aj „Cash on Delivery“. Dialóg „Zaplatiť“ je biely vďaka `bruto_portal_style` (tmavá téma ho farbila na rgb(66,66,66)).

## Postup pri zmene (vždy najprv test)

1. Uprav modul v `/home/bruto/GitHub/ODOO/repo` (vetva `prod`). Pri zmene dát/migrácie zvýš `version` v manifeste.
2. Nahraj na **test** a aktualizuj:
   ```bash
   cd /home/bruto/GitHub/ODOO/repo && tar c <modul> | ssh contabo 'rm -rf /opt/odoo-test/addons/custom/<modul> && tar x -C /opt/odoo-test/addons/custom'
   ssh contabo 'cd /opt/odoo-test && docker compose stop odoo && docker compose run --rm -T odoo odoo -c /etc/odoo/odoo.conf -d odoo_test -u <modul> --stop-after-init --no-http && docker compose up -d odoo'
   ```
   Nový modul: `-i` namiesto `-u`. Over na test-odoo (screenshoty cez Playwright, Chromium v `~/.cache/ms-playwright/chromium-1248`).
3. Po schválení používateľom: commit + push na `prod`, potom **záloha DB** a rovnaký postup na `/opt/odoo` s `-d odoo`:
   ```bash
   ssh contabo 'cd /opt/odoo && docker compose exec -T db pg_dump -U odoo -Fc odoo > /root/odoo-backups/odoo-db-$(date +%Y%m%d-%H%M)-<popis>.dump'
   ```
   Výpadok pri `stop`/`-u`/`up` je ~20 s.
- Server nemá deploy kľúč na GitHub — moduly sa kopírujú z lokálneho repa cez `tar` (pridanie deploy kľúča treba vopred odsúhlasiť).
- Odoo shell: `docker compose exec -T odoo odoo shell -c /etc/odoo/odoo.conf -d <db> --db_host db --db_user odoo --db_password "$(grep DB_PASSWORD .env | cut -d= -f2)" --no-http < skript.py` (skript nahraj cez scp; heredoc v ssh sa často rozbije na úvodzovkách). Pri teste zmien v DB používaj `env.cr.rollback()`.
- Obnova testu z produkcie: dropdb/createdb `odoo_test`, `pg_dump odoo | pg_restore`, skopírovať filestore z volume `odoo_odoo-data` do `odoo-test_odoo-data` (`filestore/odoo_test`), `odoo neutralize -d odoo_test`, nastaviť `web.base.url` na `https://test-odoo.bruto.sk`.

## E-mail (Office 365, OAuth)

- Odchádzajúca aj prichádzajúca pošta cez schránku **odoo@bruto.sk** (modul `microsoft_outlook`). Entra app „ODOO Bruto“, single tenant `<TENANT_ID>`; systémový parameter `microsoft_outlook.endpoint` = tenantový endpoint (predvolený `/common/` nefunguje).
- Pri pripájaní účtu v Odoo sa prihlás **ako odoo@bruto.sk v súkromnom okne** (inak sa pripojí osobný účet a SMTP vráti 535).
- **Client secret v Entra platí 24 mesiacov od 2026-11-19** — pred expiráciou vytvoriť nový a vložiť do Odoo.
- Alias doména v Odoo = **`odoo.bruto.sk`** (catch-all): v M365 je to accepted domain „Internal relay“ + pravidlo „recipient domain is odoo.bruto.sk → redirect to odoo@bruto.sk“. Každý alias (napr. `projekt@odoo.bruto.sk` pre projekt) funguje bez ďalšieho nastavovania. Bounce alias musí byť iný ako catchall.
- Odosielateľ je vždy „Meno“ <odoo@bruto.sk>; firemný e-mail spoločnosti je obchod@bruto.sk (aj v pätičke webu a PDF dokumentov, spolu s www.bruto.sk).

## Ďalšie dôležité

- **Licencia**: kód predplatného `<SUBSCRIPTION_CODE>`, UUID databázy `<DB_UUID>`, platnosť do 2027-12-14. Pri obnove produkcie vždy zachovať rovnakú DB (UUID). Neutralizovaná kópia s rovnakým UUID je v poriadku (crony sú vypnuté).
- Šablóna e-mailu opravy „Opravný príkaz: zmena stavu (s detailmi)“ je `noupdate` — upgrade modulu ju neprepíše; na teste ju pred `-u` treba zmazať, ak sa má načítať nová verzia. Stará automatizácia „Notifikácia pri zmene stavu“ je archivovaná.
- Obsah webu (texty v hlavičke/pätičke, Kontakt, copyright) je v DB (website-specific views, jsonb po jazykoch `sk_SK`/`en_US`) — upravuje sa vo Website → Edit, nie v gite.
- Téma webu je tmavá; `bruto_portal_style` prekresľuje portál/pätičku/Kontakt. Inline `border-radius !important` z editora sa nedá prebiť CSS — karty sa kreslia cez `::before`. Chatter portálu je v shadow DOM (farby cez CSS premenné, napr. `--body-bg`).
- odoo.sh je stále pripojené k repu `brutosro/odoo` — push na `prod` tam spustí build starej kópie (neškodí, ale treba zrušiť hosting).

## Otvorené úlohy (k 2026-11-19)

- **Nočné zálohy (od 2026-11-26):** `/etc/cron.d/odoo-backup` o 2:00 spúšťa `/opt/odoo/odoo-backup.sh` (zdroj aj v deploy/odoo-backup.sh): pg_dump + filestore + /opt/odoo konfigurácia → tar → gpg AES256 (heslo `/root/.odoo-backup-pass`, NIKDY nevypisovať) → rsync na Hetzner Storage Box `<USER>@<STORAGEBOX_HOST>` port 23, kľúč `/root/.ssh/storagebox_ed25519`, priečinky `odoo/daily` (14), `odoo/weekly` (8, nedeľa), `odoo/monthly` (12, 1. deň). Lokálne 3 dni v `/root/odoo-backups/nightly`. Log `/var/log/odoo-backup.log`; pri chybe e-mail cez Odoo používateľovi uid 2. Obnova: `gpg -d súbor | tar x` → odoo.dump (pg_restore), filestore.tar, config.tar. Ručné zálohy pred zmenami stále v `/root/odoo-backups/`. Starý NAS NEPOUŽÍVAŤ (EOL); NIE aeu10.
- Zrušiť hosting odoo.sh u Odoo (ponechať predplatné a UUID).
- Sken pečiatky s podpisom (PNG, priehľadné pozadie) nahrať do Spoločnosť → Faktúra (Bruto).
- Testovacie faktúry 2600012 a 2600013 majú variabilný symbol ešte `INV/2026/000xx` (po prečíslovaní sa neaktualizoval).
- Kvalifikovaný elektronický podpis PDF (ako v starom systéme) Odoo nevie — prípadne neskôr cez pyHanko s certifikátom .p12.
- Zmazať stiahnuté produkčné zálohy a náhľady z `/home/bruto/GitHub/ODOO/download/` a `/root/odoo-import/`.
