#!/usr/bin/env python3
"""TeamViewer export (outgoing-connection-reports_*.xlsx) -> self-contained HTML report in bruto.sk style.

Usage:
  python3 tv_report.py EXPORT.xlsx [-c customers.json] [-o report.html]
         [--customer NAME ...] [--per-customer DIR] [--customer-view]
         [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--redact-contacts] [--no-internal]
         [--design-assets DIR]

Columns (TeamViewer SK export): A technician, B group, C device name, D TeamViewer ID,
F start, G end, H duration (min), J billing status, N notes.
"""
import argparse, base64, datetime as dt, html, json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path

import openpyxl

DEFAULT_ASSETS = Path.home() / ".claude/skills/bruto-design/assets"
UNASSIGNED = "Nezaradené"
COL = dict(user=0, group=1, device=2, id=3, start=5, end=6, minutes=7, billing=9, notes=13)


# ---------- loading ----------
def parse_dt(v):
    if isinstance(v, dt.datetime):
        return v
    m = re.match(r"\s*(\d+)\.\s*(\d+)\.\s*(\d{4}),?\s*(\d+):(\d+)", str(v or ""))
    if not m:
        return None
    d, mo, y, h, mi = map(int, m.groups())
    return dt.datetime(y, mo, d, h, mi)


def clean(v):
    s = "" if v is None else str(v)
    s = s.replace("_x000D_", "").replace("\r", "")
    return re.sub(r"[ \t]+", " ", s).strip()


def fold(s):
    """lowercase + strip diacritics, for keyword matching"""
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def load_sessions(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    out = []
    for r in rows[1:]:
        r = list(r) + [None] * 14
        start = parse_dt(r[COL["start"]])
        if not start or r[COL["id"]] is None:
            continue
        end = parse_dt(r[COL["end"]]) or start
        try:
            minutes = int(r[COL["minutes"]])
        except (TypeError, ValueError):
            minutes = max(1, int((end - start).total_seconds() // 60))
        out.append(dict(
            user_raw=clean(r[COL["user"]]), group=clean(r[COL["group"]]), device=clean(r[COL["device"]]),
            id=str(r[COL["id"]]).strip(), start=start, end=end, minutes=minutes,
            billing=clean(r[COL["billing"]]), notes=clean(r[COL["notes"]]),
        ))
    return out


# ---------- classification ----------
def classify(sessions, cfg):
    aliases = cfg.get("user_aliases", {})
    non_cust = {g.lower() for g in cfg.get("non_customer_groups", [])}
    gmap = {k.lower(): v for k, v in cfg.get("group_customers", {}).items()}
    kws = [(re.compile(p, re.I), c) for p, c in cfg.get("keywords", [])]
    overrides = cfg.get("device_overrides", {})

    def kw(text):
        t = fold(text)
        for rx, c in kws:
            if rx.search(t):
                return c
        return None

    by_id = defaultdict(list)
    for s in sessions:
        by_id[s["id"]].append(s)

    id_info = {}
    for tid, ss in by_id.items():
        ov = overrides.get(tid, {})
        groups = [s["group"] for s in ss if s["group"]]
        devices = [s["device"] for s in ss if s["device"]]
        cust, how = ov.get("customer"), "override"
        if not cust:
            for g in groups:
                if g.lower() in gmap:
                    cust, how = gmap[g.lower()], "skupina"
                    break
                if g.lower() not in non_cust:
                    cust, how = g, "skupina"
                    break
        if not cust:
            for d in devices:
                cust = kw(d)
                if cust:
                    how = "názov PC"
                    break
        if not cust:
            # earliest-dated note wins only by order; use the most frequent match
            votes = defaultdict(int)
            for s in ss:
                c = kw(s["notes"]) if s["notes"] else None
                if c:
                    votes[c] += 1
            if votes:
                cust, how = max(votes, key=votes.get), "poznámka"
        if not cust:
            cust, how = UNASSIGNED, "-"
        id_info[tid] = dict(customer=cust, how=how, name=ov.get("name") or (devices[0] if devices else ""),
                            group=groups[0] if groups else "")

    for s in sessions:
        s["user"] = aliases.get(s["user_raw"], s["user_raw"] or "Neznámy")
        s.update({k: id_info[s["id"]][k] for k in ("customer", "how")})
        s["device_name"] = id_info[s["id"]]["name"]
    return id_info


# ---------- helpers ----------
def fmt_min(m):
    h, mm = divmod(int(m), 60)
    return f"{h} h {mm:02d} min" if h else f"{mm} min"


def merged_minutes(ss):
    iv = sorted((s["start"], s["start"] + dt.timedelta(minutes=s["minutes"])) for s in ss)
    total, cur_s, cur_e = 0, None, None
    for a, b in iv:
        if cur_e is None or a > cur_e:
            if cur_e is not None:
                total += (cur_e - cur_s).total_seconds() / 60
            cur_s, cur_e = a, b
        else:
            cur_e = max(cur_e, b)
    if cur_e is not None:
        total += (cur_e - cur_s).total_seconds() / 60
    return int(round(total))


def fmt_date(d):
    return f"{d.day}. {d.month}. {d.year}"


DAYS = ["po", "ut", "st", "št", "pi", "so", "ne"]

PHONE = re.compile(r"(\+?\d[\d \-/]{7,}\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def esc(s):
    return html.escape(s or "")


def sort_customers(names):
    return sorted(names, key=lambda c: (c == UNASSIGNED, fold(c)))


# ---------- rendering ----------
EXTRA_CSS = """
.tv-hero { padding-block: 56px 44px; background: var(--bruto-wash); border-bottom: 1px solid var(--bruto-line); }
.tv-hero h1 { font-size: clamp(34px, 4.4vw, 54px); font-weight: 800; letter-spacing: -1.6px; line-height: 1.08; margin: 10px 0 0; }
.tv-hero h1 span { color: var(--bruto-blue); }
.tv-meta { color: var(--bruto-muted); margin-top: 14px; font-size: 16px; }
.tv-header { border-bottom: 1px solid #e6eaf0; background: #fff; }
.tv-header .bruto-shell { display: flex; align-items: center; justify-content: space-between; min-height: 88px; gap: 20px; }
.tv-header img { width: 92px; height: 60px; object-fit: contain; }
.tv-header-right { text-align: right; color: var(--bruto-muted); font-size: 14px; line-height: 1.5; }
.tv-header-right strong { color: var(--bruto-ink); }
.tv-sec { padding-block: 56px; }
.tv-sec.is-wash { background: var(--bruto-wash); }
.tv-customer { margin-top: 44px; }
.tv-customer > h3 { font-size: 26px; font-weight: 780; letter-spacing: -.5px; margin: 0; display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 16px; }
.tv-customer > h3 small { font-size: 15px; font-weight: 600; color: var(--bruto-muted); letter-spacing: 0; }
.tv-pc { margin-top: 20px; background: #fff; border: 1px solid var(--bruto-line); border-radius: 10px; padding: 20px 22px; break-inside: avoid; }
.tv-pc-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px 20px; margin-bottom: 14px; }
.tv-pc-head h4 { margin: 0; font-size: 19px; font-weight: 750; }
.tv-pc-head .tv-id { color: var(--bruto-muted); font-size: 14px; font-weight: 600; }
.tv-pc-head .tv-sum { color: var(--bruto-muted); font-size: 15px; }
.tv-pc-head .tv-sum strong { color: var(--bruto-ink); }
.tv-pc .bruto-table.is-compact td:first-child { font-weight: 700; }
.tv-pc .bruto-table.is-compact table { min-width: 640px; table-layout: fixed; }
.tv-pc col.c-d { width: 150px; } .tv-pc col.c-t { width: 150px; } .tv-pc col.c-m { width: 105px; } .tv-pc col.c-b { width: 130px; }
.tv-note { white-space: pre-line; }
.bruto-table td.is-num { white-space: nowrap; }
.tv-empty { color: var(--bruto-muted); font-style: italic; }
.tv-badge { display: inline-block; font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; border: 1px solid var(--bruto-field); color: var(--bruto-muted); white-space: nowrap; }
.tv-badge.is-done { border-color: var(--bruto-blue); color: var(--bruto-blue); }
.tv-tag { font-size: 12px; font-weight: 700; color: var(--bruto-blue); background: #e3e8f7; border-radius: 6px; padding: 2px 8px; }
.tv-hint { color: var(--bruto-muted); font-size: 14px; margin-top: 12px; max-width: 820px; }
.tv-toc { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }
.tv-toc a { font-size: 14px; font-weight: 700; padding: 6px 12px; border: 1px solid var(--bruto-line); border-radius: 6px; background: #fff; }
.tv-toc a:hover { border-color: var(--bruto-blue); }
.tv-foot { border-top: 1px solid var(--bruto-line); padding-block: 28px; color: var(--bruto-muted); font-size: 14px; }
.tv-foot .bruto-shell { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px 30px; }
@media (max-width: 650px) { .tv-header-right { display: none; } .tv-pc { padding: 16px 14px; } }
@media print {
  body { font-size: 12px; } .tv-sec, .tv-hero { padding-block: 18px; } .bruto-proof { padding-block: 14px; }
  .tv-toc { display: none; } .tv-pc { break-inside: avoid; } .tv-tech { break-before: page; }
  .bruto-table { overflow: visible; } .bruto-table table { min-width: 0 !important; }
  .bruto-table th:first-child, .bruto-table td:first-child { position: static; }
}
"""


def load_design(assets):
    css = (assets / "css/bruto-ui.css").read_text(encoding="utf-8")
    font = base64.b64encode((assets / "fonts/manrope.woff2").read_bytes()).decode()
    css = css.replace("url('../fonts/manrope.woff2')", f"url(data:font/woff2;base64,{font})")
    logo = base64.b64encode((assets / "img/logo.png").read_bytes()).decode()
    return css, f"data:image/png;base64,{logo}"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-") or "x"


def render(sessions, title_main, title_accent, customer_view, redact, css, logo):
    def note_html(n):
        if not n:
            return '<span class="tv-empty">bez poznámky</span>'
        if redact:
            n = EMAIL.sub("[e-mail]", n)
            n = PHONE.sub("[tel.]", n)
        return f'<span class="tv-note">{esc(n)}</span>'

    users = sorted({s["user"] for s in sessions}, key=fold)
    customers = sort_customers({s["customer"] for s in sessions})
    d0, d1 = min(s["start"] for s in sessions), max(s["start"] for s in sessions)
    total = sum(s["minutes"] for s in sessions)
    total_net = sum(merged_minutes([s for s in sessions if s["user"] == u]) for u in users)
    pcs = {s["id"] for s in sessions}

    o = []
    w = o.append
    w(f"""<!DOCTYPE html>
<html lang="sk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title_main)} {esc(title_accent)} – Bruto s.r.o.</title>
<link rel="icon" href="https://bruto.sk/favicon.ico">
<style>{css}{EXTRA_CSS}</style></head>
<body class="bruto">
<a class="bruto-skip" href="#obsah">Preskočiť na obsah</a>
<header class="tv-header"><div class="bruto-shell">
  <a href="https://bruto.sk/"><img src="{logo}" width="92" height="60" alt="Bruto"></a>
  <div class="tv-header-right"><strong>Bruto s.r.o.</strong> · Nová Trnavská 913, 926 01 Sereď<br>+421 31 789 28 30 · bruto@bruto.sk</div>
</div></header>
<main id="obsah">
<section class="tv-hero"><div class="bruto-shell">
  <p class="bruto-eyebrow">Prehľad vzdialenej podpory</p>
  <h1>{esc(title_main)} <span>{esc(title_accent)}</span></h1>
  <p class="tv-meta">Obdobie {fmt_date(d0)} – {fmt_date(d1)} · vzdialené pripojenia cez TeamViewer · vygenerované {fmt_date(dt.date.today())}</p>
</div></section>
<section class="bruto-proof" aria-label="Súhrn"><div class="bruto-shell bruto-proof-grid">
  <p class="bruto-proof-item"><strong>{len(sessions)}</strong>pripojení</p>
  <p class="bruto-proof-item is-accent"><strong>{fmt_min(total_net)}</strong>čistý čas práce</p>
  <p class="bruto-proof-item"><strong>{len(pcs)}</strong>počítačov</p>
  <p class="bruto-proof-item"><strong>{len(users)}</strong>{'technik' if len(users) == 1 else 'technici'}</p>
</div></section>
""")

    # --- summary tables
    w('<section class="tv-sec"><div class="bruto-shell">')
    w('<p class="bruto-eyebrow">Súhrn</p><h2 class="bruto-title">Kto a koľko pracoval</h2>')
    w('<p class="bruto-intro">Čistý čas počíta súbežné pripojenia jedného technika (napr. na server a klienta naraz) iba raz. Súčet relácií je celkový súčet časov trvaní jednotlivých pripojení cez TeamViewer.</p>')
    w('<div class="bruto-table"><table><thead><tr><th>Technik</th><th class="is-num">Pripojenia</th>'
      '<th class="is-num">Počítače</th><th>Zákazníci</th><th class="is-num">Súčet relácií</th><th class="is-num">Čistý čas</th></tr></thead><tbody>')
    for u in users:
        us = [s for s in sessions if s["user"] == u]
        cs = ", ".join(sort_customers({s["customer"] for s in us}))
        w(f'<tr><td><a href="#t-{slug(u)}">{esc(u)}</a></td><td class="is-num">{len(us)}</td><td class="is-num">{len({s["id"] for s in us})}</td>'
          f'<td>{esc(cs)}</td><td class="is-num">{fmt_min(sum(s["minutes"] for s in us))}</td><td class="is-num">{fmt_min(merged_minutes(us))}</td></tr>')
    if len(users) > 1:
        w(f'<tr class="is-total"><td>Spolu</td><td class="is-num">{len(sessions)}</td><td class="is-num">{len(pcs)}</td><td></td>'
          f'<td class="is-num">{fmt_min(total)}</td><td class="is-num">{fmt_min(total_net)}</td></tr>')
    w('</tbody></table></div>')

    if len(customers) > 1:
        w('<h2 class="bruto-title" style="margin-top:56px;font-size:clamp(26px,2.6vw,34px)">Podľa zákazníka</h2>')
        w('<div class="bruto-table"><table><thead><tr><th>Zákazník</th><th class="is-num">Pripojenia</th><th class="is-num">Počítače</th>'
          '<th>Technici</th><th class="is-num">Súčet relácií</th><th class="is-num">Čistý čas</th></tr></thead><tbody>')
        for c in customers:
            cs_ = [s for s in sessions if s["customer"] == c]
            net = sum(merged_minutes([s for s in cs_ if s["user"] == u]) for u in users)
            w(f'<tr><td>{esc(c)}</td><td class="is-num">{len(cs_)}</td><td class="is-num">{len({s["id"] for s in cs_})}</td>'
              f'<td>{esc(", ".join(sorted({s["user"] for s in cs_}, key=fold)))}</td>'
              f'<td class="is-num">{fmt_min(sum(s["minutes"] for s in cs_))}</td><td class="is-num">{fmt_min(net)}</td></tr>')
        w('</tbody></table></div>')
    w('</div></section>')

    # --- detail per technician -> customer -> computer
    for i, u in enumerate(users):
        us = [s for s in sessions if s["user"] == u]
        ucust = sort_customers({s["customer"] for s in us})
        w(f'<section class="tv-sec tv-tech{" is-wash" if i % 2 == 0 else ""}" id="t-{slug(u)}"><div class="bruto-shell">')
        w(f'<p class="bruto-eyebrow">Technik</p><h2 class="bruto-title">{esc(u)}</h2>')
        w(f'<p class="bruto-intro">{len(us)} pripojení · čistý čas {fmt_min(merged_minutes(us))} · {len(ucust)} '
          f'{"zákazník" if len(ucust) == 1 else "zákazníkov"}</p>')
        if len(ucust) > 1:
            w('<nav class="tv-toc" aria-label="Zákazníci">' + "".join(
                f'<a href="#t-{slug(u)}-{slug(c)}">{esc(c)}</a>' for c in ucust) + '</nav>')
        for c in ucust:
            cs_ = [s for s in us if s["customer"] == c]
            w(f'<div class="tv-customer" id="t-{slug(u)}-{slug(c)}"><h3>{esc(c)} <small>{len(cs_)} pripojení · '
              f'čistý čas {fmt_min(merged_minutes(cs_))} · súčet {fmt_min(sum(s["minutes"] for s in cs_))}</small></h3>')
            by_pc = defaultdict(list)
            for s in cs_:
                by_pc[s["id"]].append(s)
            for tid in sorted(by_pc, key=lambda t: min(s["start"] for s in by_pc[t])):
                ps = sorted(by_pc[tid], key=lambda s: s["start"])
                name = ps[0]["device_name"] or "Počítač bez názvu"
                w(f'<article class="tv-pc"><div class="tv-pc-head"><div><h4>{esc(name)}</h4>'
                  f'<span class="tv-id">TeamViewer ID {esc(tid)}</span></div>'
                  f'<div class="tv-sum"><strong>{len(ps)}×</strong> pripojenie · <strong>{fmt_min(sum(s["minutes"] for s in ps))}</strong></div></div>')
                w('<div class="bruto-table is-compact"><table><colgroup><col class="c-d"><col class="c-t"><col class="c-m"><col>'
                  + ('' if customer_view else '<col class="c-b">') + '</colgroup><thead><tr><th>Dátum</th><th>Čas</th><th class="is-num">Trvanie</th><th>Čo sa robilo</th>'
                  + ('' if customer_view else '<th>Fakturácia</th>') + '</tr></thead><tbody>')
                for s in ps:
                    end_txt = s["end"].strftime("%H:%M") if s["end"].date() == s["start"].date() else f'{s["end"].strftime("%H:%M")} (+1 d)'
                    row = (f'<tr><td>{DAYS[s["start"].weekday()]} {fmt_date(s["start"])}</td>'
                           f'<td style="white-space:nowrap">{s["start"].strftime("%H:%M")} – {end_txt}</td>'
                           f'<td class="is-num" style="white-space:nowrap">{fmt_min(s["minutes"])}</td><td>{note_html(s["notes"])}</td>')
                    if not customer_view:
                        b = s["billing"]
                        row += f'<td><span class="tv-badge{" is-done" if b.lower().startswith("fakturovan") else ""}">{esc(b) or "–"}</span></td>'
                    w(row + '</tr>')
                w('</tbody></table></div></article>')
            w('</div>')
        w('</div></section>')

    w(f"""</main>
<footer class="tv-foot"><div class="bruto-shell">
  <span>© {dt.date.today().year} Bruto s.r.o. · Slovenský výrobca váh a vážiacich systémov od roku 1993</span>
  <span>Zdroj údajov: záznam pripojení TeamViewer</span>
</div></footer>
</body></html>""")
    return "\n".join(o)


# ---------- main ----------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("xlsx")
    ap.add_argument("-c", "--config", default=str(Path(__file__).with_name("customers.json")))
    ap.add_argument("-o", "--out", default="teamviewer-report.html")
    ap.add_argument("--customer", action="append", help="iba tento zákazník (možno opakovať); zapína zákaznícky pohľad")
    ap.add_argument("--per-customer", metavar="DIR", help="vygeneruj samostatný zákaznícky report pre každého zákazníka do DIR")
    ap.add_argument("--customer-view", action="store_true", help="skry stĺpec fakturácie")
    ap.add_argument("--redact-contacts", action="store_true", help="v poznámkach nahraď telefóny a e-maily")
    ap.add_argument("--no-internal", action="store_true", help="vynechaj interné pripojenia (internal_customers)")
    ap.add_argument("--from", dest="dfrom"); ap.add_argument("--to", dest="dto")
    ap.add_argument("--design-assets", default=str(DEFAULT_ASSETS))
    ap.add_argument("--list", action="store_true", help="iba vypíš mapovanie ID -> zákazník (bez HTML)")
    a = ap.parse_args()

    cfg = json.loads(Path(a.config).read_text(encoding="utf-8")) if Path(a.config).exists() else {}
    sessions = load_sessions(a.xlsx)
    id_info = classify(sessions, cfg)
    if a.dfrom:
        sessions = [s for s in sessions if s["start"].date() >= dt.date.fromisoformat(a.dfrom)]
    if a.dto:
        sessions = [s for s in sessions if s["start"].date() <= dt.date.fromisoformat(a.dto)]
    internal = set(cfg.get("internal_customers", []))
    if a.no_internal or a.customer or a.per_customer:
        sessions = [s for s in sessions if s["customer"] not in internal]

    # diagnostics -> stderr
    print(f"{len(sessions)} relácií, {len(id_info)} TeamViewer ID", file=sys.stderr)
    if a.list:
        for tid, inf in sorted(id_info.items(), key=lambda x: (fold(x[1]["customer"]), x[0])):
            notes = "; ".join(s["notes"][:60] for s in sessions if s["id"] == tid and s["notes"])[:150]
            print(f'{tid:>11}  {inf["customer"]:<22} [{inf["how"]}]  {inf["name"] or "-":<24} {inf["group"] or "-":<14} {notes}')
        return
    un = [t for t, i in id_info.items() if i["customer"] == UNASSIGNED]
    if un:
        print(f"POZOR: {len(un)} ID bez zákazníka (doplň do device_overrides v {a.config}):", file=sys.stderr)
        for t in un:
            ss = [s for s in sessions if s["id"] == t]
            if ss:
                print(f'  {t}  {ss[0]["user"]}  {", ".join(fmt_date(s["start"]) for s in ss)}  '
                      f'{sum(s["minutes"] for s in ss)} min  {id_info[t]["name"] or ""}', file=sys.stderr)

    css, logo = load_design(Path(a.design_assets))
    if a.per_customer:
        outdir = Path(a.per_customer); outdir.mkdir(parents=True, exist_ok=True)
        for c in sort_customers({s["customer"] for s in sessions}):
            if c == UNASSIGNED:
                continue
            ss = [s for s in sessions if s["customer"] == c]
            p = outdir / f"teamviewer-{slug(c)}.html"
            p.write_text(render(ss, "Zákazník", c, True, a.redact_contacts, css, logo), encoding="utf-8")
            print(f"  -> {p}", file=sys.stderr)
        return
    if a.customer:
        wanted = {fold(c) for c in a.customer}
        sessions = [s for s in sessions if fold(s["customer"]) in wanted]
        if not sessions:
            sys.exit("Žiadne relácie pre zadaného zákazníka.")
        title = ("Zákazník", ", ".join(sorted({s["customer"] for s in sessions})))
        cview = True
    else:
        title = ("Práce na diaľku", "podľa technika")
        cview = a.customer_view
    Path(a.out).write_text(render(sessions, *title, cview, a.redact_contacts, css, logo), encoding="utf-8")
    print(f"-> {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
