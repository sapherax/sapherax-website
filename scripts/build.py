#!/usr/bin/env python3
"""
Single-source-of-truth generator for the site-wide header and footer.

Problem this solves: header/footer markup used to be hand-copied into every
index.html file. That meant 30+ near-identical copies that could (and did)
drift apart or get corrupted independently.

How it works: this script owns the ONE canonical HEADER_TMPL / FOOTER_TMPL
below. It walks every index.html in the repo, works out how many directory
levels deep the file is (to get the right "../" prefix) and which top-level
section it belongs to (to highlight the right nav item), and replaces
whatever currently sits between <header class="site"> ... </header> and
<footer class="site"> ... </footer> with a freshly rendered copy.

Usage:
    python3 scripts/build.py            # rewrite all pages in place
    python3 scripts/build.py --check    # exit 1 if anything would change (CI)

To change the header or footer site-wide: edit HEADER_TMPL / FOOTER_TMPL
below, then run this script once. Do NOT hand-edit <header>/<footer> blocks
inside individual index.html files - they will be overwritten on the next run.
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ACTIVE_MAP = {
    "systeme-and-loesungen": "roboter",
    "einsatzbereiche-1": "branchen",
    "service": "service",
    "roi-rechner": "service",
    "faq": "service",
    "wissen": "service",
    "videos": "ueber",
    "unternehmen": "ueber",
    "kontakt": "ueber",
}

GALLERY_SLUGS = {
    "dinerbot-t10", "dinerbot-t11", "dinerbot-t9",
    "kleenbot-c30", "kleenbot-c40", "butlerbot-w3",
    "transportroboter-s100", "transportroboter-s300",
    "kleenbot-c55", "dinerbot-t8", "dinerbot-t3",
    "gausium-phantas", "gausium-beetle", "gausium-mira", "gausium-marvel",
}

SOCIAL_LINKS = (
    '<div class="social-links">'
    '<a href="https://www.facebook.com/profile.php?id=61578538902775" target="_blank" rel="noopener" aria-label="Facebook"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12.06C22 6.505 17.523 2 12 2S2 6.505 2 12.06c0 5.02 3.657 9.184 8.438 9.94v-7.03H7.898v-2.91h2.54V9.845c0-2.506 1.492-3.89 3.777-3.89 1.094 0 2.238.196 2.238.196v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562v1.878h2.773l-.443 2.91h-2.33V22c4.78-.756 8.437-4.92 8.437-9.94Z"/></svg></a>'
    '<a href="https://www.instagram.com/sapherax/" target="_blank" rel="noopener" aria-label="Instagram"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.07 4.849-.07Zm0 2.16c-3.15 0-3.499.012-4.733.068-2.104.096-3.008 1.003-3.104 3.103-.056 1.234-.067 1.583-.067 4.734 0 3.152.011 3.5.067 4.734.096 2.099 1 3.007 3.104 3.103 1.234.057 1.583.068 4.733.068 3.152 0 3.5-.011 4.734-.068 2.1-.096 3.007-1.003 3.104-3.103.056-1.234.068-1.582.068-4.734 0-3.15-.012-3.5-.068-4.734-.097-2.098-1.003-3.007-3.104-3.103-1.234-.056-1.582-.068-4.734-.068ZM12 6.865a5.135 5.135 0 1 1 0 10.27 5.135 5.135 0 0 1 0-10.27Zm0 2.163a2.972 2.972 0 1 0 0 5.944 2.972 2.972 0 0 0 0-5.944Zm5.406-2.4a1.2 1.2 0 1 1-2.4 0 1.2 1.2 0 0 1 2.4 0Z"/></svg></a>'
    '<a href="https://www.linkedin.com/company/sapherax-systems-gmbh/" target="_blank" rel="noopener" aria-label="LinkedIn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.452 20.452h-3.554v-5.569c0-1.328-.024-3.037-1.852-3.037-1.853 0-2.137 1.447-2.137 2.94v5.666H9.355V9h3.414v1.561h.048c.476-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286ZM5.337 7.433a2.063 2.063 0 1 1 0-4.126 2.063 2.063 0 0 1 0 4.126ZM7.114 20.452H3.558V9h3.556v11.452ZM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003Z"/></svg></a>'
    '<a href="https://www.youtube.com/@SapheraX/" target="_blank" rel="noopener" aria-label="YouTube"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814ZM9.545 15.568V8.432L15.818 12l-6.273 3.568Z"/></svg></a>'
    '</div>'
)


PHONE_DISPLAY = "+49 2689 9259298"
PHONE_TEL = "+4926899259298"
EMAIL = "info@sapherax.com"


def header_html(rel, active):
    """Navigation nach Konzept Abschnitt 4. Seiten aus Prompt 2 bis 4 zeigen vorerst auf bestehende Ziele."""
    def cls(key):
        return ' class="active"' if active == key else ""

    r = rel
    return (
        '<header class="site sx-header">\n'
        '  <div class="wrap">\n'
        f'    <a href="{r}index.html" class="logo logo-mark" aria-label="SapheraX Startseite"><img src="{r}assets/img/logo/icon-96.png" alt="" class="logo-icon"><img src="{r}assets/img/logo/wordmark.svg" alt="SapheraX" class="logo-word"></a>\n'
        '    <button class="nav-toggle" aria-label="Menü öffnen" aria-expanded="false" onclick="var n=document.querySelector(\'nav.main\');n.classList.toggle(\'open\');this.setAttribute(\'aria-expanded\',n.classList.contains(\'open\'))">&#9776;</button>\n'
        '    <nav class="main" aria-label="Hauptnavigation">\n'
        f'      <div class="sx-nav-item has-mega"><a href="{r}systeme-and-loesungen/index.html"{cls("roboter")}>Roboter</a><div class="sx-mega sx-mega--2">'
        f'<div><span class="sx-mega-title">Reinigungsroboter</span><a href="{r}systeme-and-loesungen/index.html#reinigen">Katalog</a><a href="{r}index.html#auswahlhilfe">Auswahlhilfe</a></div>'
        f'<div><span class="sx-mega-title">Serviceroboter</span><a href="{r}systeme-and-loesungen/index.html#liefern-abraeumen">Servieren</a><a href="{r}systeme-and-loesungen/index.html#praesentieren">Marketing und Empfang</a><a href="{r}systeme-and-loesungen/index.html#roomservice">Hotel</a><a href="{r}systeme-and-loesungen/index.html#transportieren">Transport</a></div>'
        '</div></div>\n'
        f'      <div class="sx-nav-item has-mega"><a href="{r}einsatzbereiche-1/index.html"{cls("branchen")}>Branchen</a><div class="sx-mega">'
        f'<a href="{r}index.html#industrie">Industrie und Logistik</a><a href="{r}einsatzbereiche-1/handel/index.html">Handel</a><a href="{r}einsatzbereiche-1/reinigung/index.html">Autohaus</a><a href="{r}einsatzbereiche-1/reinigung/index.html">Fitness und Freizeit</a><a href="{r}einsatzbereiche-1/reinigung/index.html#kundenobjekte">Gebäudedienstleister</a><a href="{r}einsatzbereiche-1/gastronomie/index.html">Gastronomie und Hotel</a><a href="{r}einsatzbereiche-1/pflege/index.html">Pflege</a>'
        '</div></div>\n'
        f'      <a href="{r}index.html#auswahlhilfe"{cls("auswahlhilfe")}>Auswahlhilfe</a>\n'
        f'      <a href="{r}index.html#modelle"{cls("preise")}>Preise</a>\n'
        f'      <div class="sx-nav-item has-mega"><a href="{r}service/index.html"{cls("service")}>Service</a><div class="sx-mega">'
        f'<a href="{r}kontakt/termin/index.html">Machbarkeitsanalyse</a><a href="{r}service/projekt-und-service/index.html#einrichtung">Einrichtung</a><a href="{r}service/projekt-und-service/index.html#service">Service</a><a href="{r}kontakt/index.html">Showroom</a>'
        '</div></div>\n'
        f'      <div class="sx-nav-item has-mega"><a href="{r}unternehmen/index.html"{cls("ueber")}>Über uns</a><div class="sx-mega">'
        f'<a href="{r}unternehmen/ansprechpartner/index.html">Ansprechpartner</a><a href="{r}unternehmen/referenzen/index.html">Referenzen</a><a href="{r}kontakt/index.html">Kontakt</a>'
        '</div></div>\n'
        f'      <a href="{r}kontakt/termin/index.html" class="sx-btn sx-btn--primary sx-nav-cta-mobile">Machbarkeitsanalyse anfragen</a>\n'
        '    </nav>\n'
        f'    <a href="{r}kontakt/termin/index.html" class="sx-btn sx-btn--primary sx-cta">Machbarkeitsanalyse anfragen</a>\n'
        '  </div>\n'
        '</header>'
    )


def footer_html(rel):
    r = rel
    return (
        '<footer class="site sx-footer">\n'
        '  <div class="sx-wrap sx-footer-grid">\n'
        '    <div class="footer-brand">\n'
        f'      <div class="logo logo-mark"><img src="{r}assets/img/logo/icon-96.png" alt="" class="logo-icon"><span class="logo-text">SapheraX</span></div>\n'
        '      <p>Anbieter und Integrator für Service-, Reinigungs- und Transportrobotik.</p>\n'
        f'      {SOCIAL_LINKS}\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Roboter</div>\n'
        f'      <a href="{r}systeme-and-loesungen/index.html#reinigen">Reinigungsroboter</a>\n'
        f'      <a href="{r}systeme-and-loesungen/index.html#liefern-abraeumen">Serviceroboter</a>\n'
        f'      <a href="{r}systeme-and-loesungen/index.html#transportieren">Transportroboter</a>\n'
        f'      <a href="{r}index.html#auswahlhilfe">Auswahlhilfe</a>\n'
        f'      <a href="{r}index.html#modelle">Preise</a>\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Branchen</div>\n'
        f'      <a href="{r}index.html#industrie">Industrie und Logistik</a>\n'
        f'      <a href="{r}einsatzbereiche-1/handel/index.html">Handel</a>\n'
        f'      <a href="{r}einsatzbereiche-1/reinigung/index.html#kundenobjekte">Gebäudedienstleister</a>\n'
        f'      <a href="{r}einsatzbereiche-1/gastronomie/index.html">Gastronomie</a>\n'
        f'      <a href="{r}einsatzbereiche-1/hotellerie/index.html">Hotel</a>\n'
        f'      <a href="{r}einsatzbereiche-1/pflege/index.html">Pflege</a>\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Service</div>\n'
        f'      <a href="{r}kontakt/termin/index.html">Machbarkeitsanalyse</a>\n'
        f'      <a href="{r}service/projekt-und-service/index.html">Einrichtung und Service</a>\n'
        f'      <a href="{r}service/integrationen/index.html">Integrationen</a>\n'
        f'      <a href="{r}roi-rechner/index.html">ROI Rechner</a>\n'
        f'      <a href="{r}faq/index.html">FAQ</a>\n'
        f'      <a href="{r}videos/index.html">Videos</a>\n'
        f'      <a href="{r}wissen/index.html">Wissen</a>\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Kontakt</div>\n'
        f'      <a class="sx-contact-line" href="tel:{PHONE_TEL}"><strong>Telefon</strong>{PHONE_DISPLAY}</a>\n'
        f'      <a class="sx-contact-line" href="mailto:{EMAIL}"><strong>E-Mail</strong>{EMAIL}</a>\n'
        '      <span class="sx-contact-line"><strong>Showroom</strong>an der A3 zwischen Köln und Frankfurt</span>\n'
        f'      <a href="{r}unternehmen/ansprechpartner/index.html">Ansprechpartner</a>\n'
        f'      <a href="{r}unternehmen/referenzen/index.html">Referenzen</a>\n'
        f'      <a href="{r}unternehmen/jobs/index.html">Jobs</a>\n'
        '    </div>\n'
        '  </div>\n'
        '  <div class="sx-wrap legal">\n'
        '    <span>&copy; 2026 SapheraX Systems GmbH</span>\n'
        '    <span class="legal-links">'
        f'<a href="{r}kontakt/agb/index.html">AGB</a><a href="{r}kontakt/impressum/index.html">Impressum</a><a href="{r}kontakt/datenschutz/index.html">Datenschutz</a><a href="{r}kontakt/bild-und-medienachweis/index.html">Bild- und Mediennachweise</a></span>\n'
        '  </div>\n'
        '</footer>'
    )


def scripts_html(rel, slug):
    lines = []
    if slug in GALLERY_SLUGS:
        lines.append(f'<script src="{rel}assets/js/gallery.js" defer></script>')
    lines.append(f'<script src="{rel}assets/js/consent.js" defer></script>')
    return "\n".join(lines)


HEADER_RE = re.compile(r'<header class="site[^"]*">.*?</header>', re.DOTALL)
FOOTER_RE = re.compile(r'<footer class="site[^"]*">.*?</footer>', re.DOTALL)
SCRIPTS_RE = re.compile(
    r'(?:<script src="(?:\.\./)*assets/js/gallery\.js"[^>]*></script>\s*)?'
    r'<script src="(?:\.\./)*assets/js/consent\.js"[^>]*></script>'
)
HERO_RE = re.compile(r'(<section class="hero[^"]*"[^>]*>\n)(?:[ \t]*<a href="[^"]*" class="hero-brand">.*?</a>\n)?')
PROTO_BANNER_RE = re.compile(r'[ \t]*<div class="proto-banner">.*?</div>\n?', re.DOTALL)
CANONICAL_RE = re.compile(r'<link rel="canonical" href="[^"]*">')
STYLE_RE = re.compile(r'(<link rel="stylesheet" href="((?:\.\./)*)assets/css/style\.css[^"]*">)(?:\n<link rel="stylesheet" href="(?:\.\./)*assets/css/premium\.css[^"]*">)?(?:\n<link rel="stylesheet" href="(?:\.\./)*assets/css/sx\.css[^"]*">)?')
PREMIUM_VERSION = "20261129a"
SX_VERSION = "20261129e"

# Preise kommen ausschliesslich aus data/preise.json (Quelle: Tabelle 5.3 im Konzept).
# Es wird nichts berechnet. Angezeigt wird netto zzgl. MwSt. (Schalter "mwst_anzeige").
# Marker im HTML:  <!--price:slug--><!--/price-->       Preisbox
#                  <!--model:slug--><!--/model-->       Modellkarte mit Kennzahlen und Preisbox
#                  <!--modelmini:slug[:variante]--><!--/modelmini-->  kleine Modellkarte mit Kaufpreis
DATA_DIR = os.path.join(REPO, "data")
OLD_PRICE_RE = re.compile(r'<!--price-->.*?<!--/price-->', re.S)
PRICE_RE = re.compile(r'<!--price:([a-z0-9-]+)-->.*?<!--/price-->', re.S)
MODEL_RE = re.compile(r'<!--model:([a-z0-9-]+)-->.*?<!--/model-->', re.S)
MINI_RE = re.compile(r'<!--modelmini:([a-z0-9-]+)(?::([a-z0-9-]+))?-->.*?<!--/modelmini-->', re.S)
_DATA = {}


def load_data(name):
    if name not in _DATA:
        with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
            _DATA[name] = json.load(f)
    return _DATA[name]


def fmt_eur(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def _price_rows(v):
    kauf = fmt_eur(v["kauf_netto"])
    lease = fmt_eur(v["leasing_ab_monat_netto"])
    rows = []
    if kauf:
        rows.append(f'<div class="sx-price__row"><span class="sx-price__label">Kauf</span><span class="sx-price__value">{kauf} <small>netto</small></span></div>')
    else:
        rows.append('<div class="sx-price__row"><span class="sx-price__label">Kauf</span><span class="sx-price__value sx-price__value--ask">auf Anfrage</span></div>')
    if lease:
        rows.append(f'<div class="sx-price__row"><span class="sx-price__label">Leasing</span><span class="sx-price__value sx-price__value--lease">ab {lease} <small>pro Monat bei {v["leasing_laufzeit_monate"]} Monaten Laufzeit</small></span></div>')
    else:
        rows.append('<div class="sx-price__row"><span class="sx-price__label">Leasing</span><span class="sx-price__value sx-price__value--ask">auf Anfrage</span></div>')
    rows.append(f'<div class="sx-price__row"><span class="sx-price__label">Miete</span><span class="sx-price__value sx-price__value--ask">{v["miete"]}</span></div>')
    return "".join(rows)


def price_html(slug, compact=False):
    data = load_data("preise.json")
    if data.get("mwst_anzeige") != "netto":
        raise SystemExit('preise.json: nur "mwst_anzeige": "netto" ist freigegeben')
    m = data["modelle"].get(slug)
    if not m:
        return f"<!--price:{slug}--><!--/price-->"
    h = data["hinweise"]
    multi = len(m["varianten"]) > 1
    parts = ['<div class="sx-price">']
    for v in m["varianten"]:
        parts.append('<div class="sx-price__variant">')
        if multi:
            parts.append(f'<div class="sx-price__vname">{v["name"]}</div>')
        parts.append(_price_rows(v))
        parts.append('</div>')
    if m["zubehoer"]:
        parts.append('<div class="sx-price__acc"><span class="sx-price__acc-title">Zubehör</span>')
        rec = [z for z in m["zubehoer"] if z.get("empfohlen")]
        alt = [z for z in m["zubehoer"] if not z.get("empfohlen")]
        for z in rec:
            parts.append(f'<div class="sx-price__acc-item sx-price__acc-item--rec"><span>{z["name"]}<em>empfohlen</em></span><span>{fmt_eur(z["preis_netto"]) or z["preis_netto"]}</span></div>')
        for z in alt:
            label = f'alternativ {z["name"]}' if rec else z["name"]
            parts.append(f'<div class="sx-price__acc-item"><span>{label}</span><span>{fmt_eur(z["preis_netto"]) or z["preis_netto"]}</span></div>')
        if slug.startswith("gausium-"):
            parts.append(f'<p>Die Station ist nicht im Kaufpreis enthalten. {h["station_gausium"]}</p>')
        parts.append('</div>')
    if not compact:
        parts.append(f'<p class="sx-price__note">{h["netto"]} {h["zielgruppe"]} {h["leasing"]} {h["service"]}</p>')
    parts.append('</div>')
    return f"<!--price:{slug}-->" + "".join(parts) + "<!--/price-->"


def _product(slug):
    for p in load_data("produkte.json")["produkte"]:
        if p["slug"] == slug:
            return p
    raise SystemExit(f"produkte.json: Modell {slug} fehlt")


def _title(p, v=None):
    """Anzeigename mit Hersteller, z. B. "Gausium Beetle 2.0" oder "KEENON KLEENBOT C40"."""
    name = v["name"] if v else p["name"]
    if p["hersteller"] == "Gausium":
        return f"Gausium {name}"
    if name.startswith(("KLEENBOT",)):
        return f"KEENON {name}"
    return name


def _link(p, rel):
    return rel + p["seite"] + "index.html" if p["seite"] else rel + "kontakt/termin/index.html"


def model_card_html(slug, rel):
    p = _product(slug)
    # Auf Karten zeigt Beetle die Variante 2.0, sonst die erste Variante
    v = p["varianten"][-1] if slug == "gausium-beetle" else p["varianten"][0]
    title = _title(p, v) if slug == "gausium-beetle" else _title(p)
    facts = "".join(f'<li><b>{k["wert"]}</b>{k["label"]}</li>' for k in v["kennzahlen"])
    link = _link(p, rel)
    img = f'<img class="sx-card__img" src="{rel}{p["bild"]}" alt="{title} im Einsatz" loading="lazy">' if p["bild"] else ""
    return (f'<!--model:{slug}--><article class="sx-card sx-model">{img}<div class="sx-card__body">'
            f'<span class="sx-model__maker">{p["bereich"]}sroboter · {p["kategorie"]}</span>'
            f'<h3><a href="{link}" style="color:inherit;text-decoration:none">{title}</a></h3>'
            f'<p>{p["einsatz"]}</p><ul class="sx-facts">{facts}</ul>'
            f'{price_html(slug, compact=True)}'
            f'<a class="sx-card__more" href="{link}">Zum Modell &rarr;</a>'
            '</div></article><!--/model-->')


def model_mini_html(slug, variant, rel):
    p = _product(slug)
    pr = load_data("preise.json")["modelle"][slug]
    vi = next((i for i, v in enumerate(p["varianten"]) if v["id"] == variant), 0)
    v = p["varianten"][vi]
    k = v["kennzahlen"][0] if v["kennzahlen"] else None
    kauf = fmt_eur(pr["varianten"][vi]["kauf_netto"])
    price = f'<span class="sx-price-from">{kauf} netto</span>' if kauf else '<span class="sx-price-from">Preis auf Anfrage</span>'
    extra = f'<span>{v.get("zusatz", "").capitalize() + ", " if v.get("zusatz") else ""}{k["label"]} {k["wert"]}</span>' if k else ""
    tag = slug + (":" + variant if variant else "")
    return (f'<!--modelmini:{tag}--><a class="sx-model-mini" href="{_link(p, rel)}"><strong>{_title(p, v)}</strong>'
            f'{extra}{price}</a><!--/modelmini-->')


def canonical_html(path_parts):
    if path_parts:
        return '<link rel="canonical" href="https://www.sapherax.com/' + "/".join(path_parts) + '/">'
    return '<link rel="canonical" href="https://www.sapherax.com/">'


def process(path, check_only):
    rel_path = os.path.relpath(path, REPO)
    parts = rel_path.split(os.sep)
    depth = len(parts) - 1
    rel = "../" * depth
    top = parts[0] if depth >= 1 else None
    active = "home" if depth == 0 else ACTIVE_MAP.get(top)
    if parts[:2] == ["unternehmen", "referenzen"]:
        active = "ueber"
    if parts[:2] == ["kontakt", "termin"]:
        active = "service"
    slug = parts[-2] if len(parts) >= 2 else None

    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    if 'http-equiv="refresh"' in content:
        return False  # Weiterleitungsseite, nicht anfassen

    original = content
    content, n_header = HEADER_RE.subn(lambda m: header_html(rel, active), content, count=1)
    content, n_footer = FOOTER_RE.subn(lambda m: footer_html(rel), content, count=1)
    if n_header and n_footer:
        content, n_scripts = SCRIPTS_RE.subn(lambda m: scripts_html(rel, slug), content, count=1)
    content = STYLE_RE.sub(lambda m: m.group(1) + '\n<link rel="stylesheet" href="' + m.group(2) + 'assets/css/premium.css?v=' + PREMIUM_VERSION + '">' + '\n<link rel="stylesheet" href="' + m.group(2) + 'assets/css/sx.css?v=' + SX_VERSION + '">', content, count=1)
    content = HERO_RE.sub(lambda m: m.group(1) + '  <a href="' + rel + 'index.html" class="hero-brand"><img src="' + rel + 'assets/img/logo/wordmark-original.png" alt="SapheraX" width="1607" height="508"></a>\n', content, count=1)
    content = PROTO_BANNER_RE.sub("", content)
    # Alte Preismarker der Modellseiten bleiben leer, bis die Modellvorlage (Prompt 2) kommt.
    content = OLD_PRICE_RE.sub("<!--price--><!--/price-->", content)
    content = PRICE_RE.sub(lambda m: price_html(m.group(1)), content)
    content = MODEL_RE.sub(lambda m: model_card_html(m.group(1), rel), content)
    content = MINI_RE.sub(lambda m: model_mini_html(m.group(1), m.group(2), rel), content)
    content = CANONICAL_RE.sub(lambda m: canonical_html(parts[:-1]), content, count=1)

    if content != original:
        if check_only:
            print(f"WOULD UPDATE: {rel_path}")
            return True
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"updated: {rel_path}")
        return True
    return False


def main():
    check_only = "--check" in sys.argv
    changed = False
    for root, dirs, files in os.walk(REPO):
        if os.sep + ".git" in root + os.sep:
            continue
        dirs[:] = [d for d in dirs if d not in (".git", "scripts")]
        for fn in files:
            if fn != "index.html":
                continue
            path = os.path.join(root, fn)
            if process(path, check_only):
                changed = True
    if check_only and changed:
        print("Header/footer out of sync with template - run scripts/build.py")
        sys.exit(1)
    print("Done." if not check_only else "All pages match the template.")


if __name__ == "__main__":
    main()
