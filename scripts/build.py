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
    "einsatzbereiche-1": "einsatzbereiche",
    "systeme-and-loesungen": "systeme",
    "service": "service",
    "roi-rechner": "service",
    "faq": "service",
    "wissen": "service",
    "unternehmen": "unternehmen",
    "kontakt": "unternehmen",
}

GALLERY_SLUGS = {
    "dinerbot-t10", "dinerbot-t11", "dinerbot-t9",
    "kleenbot-c30", "kleenbot-c40", "butlerbot-w3",
    "transportroboter-s100", "transportroboter-s300",
    "kleenbot-c55", "dinerbot-t8", "dinerbot-t3",
    "gausium-phantas", "gausium-beetle", "gausium-mira", "gausium-marvel", "gausium-omnie",
    "marketing-bot-t10",
}

SOCIAL_LINKS = (
    '<div class="social-links">'
    '<a href="https://www.facebook.com/profile.php?id=61578538902775" target="_blank" rel="noopener" aria-label="Facebook"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 12.06C22 6.505 17.523 2 12 2S2 6.505 2 12.06c0 5.02 3.657 9.184 8.438 9.94v-7.03H7.898v-2.91h2.54V9.845c0-2.506 1.492-3.89 3.777-3.89 1.094 0 2.238.196 2.238.196v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562v1.878h2.773l-.443 2.91h-2.33V22c4.78-.756 8.437-4.92 8.437-9.94Z"/></svg></a>'
    '<a href="https://www.instagram.com/sapherax/" target="_blank" rel="noopener" aria-label="Instagram"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.07 4.849-.07Zm0 2.16c-3.15 0-3.499.012-4.733.068-2.104.096-3.008 1.003-3.104 3.103-.056 1.234-.067 1.583-.067 4.734 0 3.152.011 3.5.067 4.734.096 2.099 1 3.007 3.104 3.103 1.234.057 1.583.068 4.733.068 3.152 0 3.5-.011 4.734-.068 2.1-.096 3.007-1.003 3.104-3.103.056-1.234.068-1.582.068-4.734 0-3.15-.012-3.5-.068-4.734-.097-2.098-1.003-3.007-3.104-3.103-1.234-.056-1.582-.068-4.734-.068ZM12 6.865a5.135 5.135 0 1 1 0 10.27 5.135 5.135 0 0 1 0-10.27Zm0 2.163a2.972 2.972 0 1 0 0 5.944 2.972 2.972 0 0 0 0-5.944Zm5.406-2.4a1.2 1.2 0 1 1-2.4 0 1.2 1.2 0 0 1 2.4 0Z"/></svg></a>'
    '<a href="https://www.linkedin.com/company/sapherax-systems-gmbh/" target="_blank" rel="noopener" aria-label="LinkedIn"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.452 20.452h-3.554v-5.569c0-1.328-.024-3.037-1.852-3.037-1.853 0-2.137 1.447-2.137 2.94v5.666H9.355V9h3.414v1.561h.048c.476-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286ZM5.337 7.433a2.063 2.063 0 1 1 0-4.126 2.063 2.063 0 0 1 0 4.126ZM7.114 20.452H3.558V9h3.556v11.452ZM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003Z"/></svg></a>'
    '<a href="https://www.youtube.com/@SapheraX/" target="_blank" rel="noopener" aria-label="YouTube"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814ZM9.545 15.568V8.432L15.818 12l-6.273 3.568Z"/></svg></a>'
    '</div>'
)


# Megamenue Systeme & Loesungen: (Ordner der Modellseite, Anzeigename). Vorschaubilder liegen in assets/img/menu/<ordner>.webp
CLEANING_MENU = [("kleenbot-c30", "KLEENBOT C30"), ("kleenbot-c40", "KLEENBOT C40"), ("kleenbot-c55", "KLEENBOT C55"),
                 ("gausium-phantas", "Gausium Phantas"), ("gausium-beetle", "Gausium Beetle"), ("gausium-mira", "Gausium Mira"),
                 ("gausium-omnie", "Gausium Omnie"), ("gausium-marvel", "Gausium Marvel")]
GASTRO_MENU = [("dinerbot-t3", "DINERBOT T3"), ("dinerbot-t8", "DINERBOT T8"), ("dinerbot-t9", "DINERBOT T9"),
               ("dinerbot-t10", "DINERBOT T10"), ("dinerbot-t11", "DINERBOT T11")]
MARKETING_MENU = [("marketing-bot-t10", "MARKETING BOT T10")]
ROOM_MENU = [("butlerbot-w3", "BUTLERBOT W3")]
TRANSPORT_MENU = [("transportroboter-s100", "Transportroboter S100"), ("transportroboter-s300", "Transportroboter S300")]


def mega_items(rel, items):
    return "".join(
        f'<a class="mega-item" href="{rel}systeme-and-loesungen/{slug}/index.html">'
        f'<img src="{rel}assets/img/menu/{slug}.webp" alt="" width="40" height="40" loading="lazy">{name}</a>'
        for slug, name in items)


def header_html(rel, active):
    def cls(key):
        return ' class="active"' if active == key else ""

    return (
        '<header class="site">\n'
        '  <div class="wrap">\n'
        f'    <a href="{rel}index.html" class="logo logo-mark"><img src="{rel}assets/img/logo/icon-96.png" alt="" class="logo-icon"><img src="{rel}assets/img/logo/wordmark.svg" alt="SapheraX" class="logo-word"></a>\n'
        '<button class="nav-toggle" aria-label="Menü öffnen" onclick="document.querySelector(\'nav.main\').classList.toggle(\'open\')">&#9776;</button>\n'
        '    <nav class="main">\n'
        f'      <div class="has-submenu"><a href="{rel}index.html"{cls("home")}>Home</a><div class="submenu"><a href="{rel}index.html#angebot">Unser Angebot für Sie</a><a href="{rel}index.html#loesungen">Unsere Lösungen im Überblick</a><a href="{rel}index.html#branchen">Lösungen nach Branche</a><a href="{rel}index.html#marketing">Marketing und Aufmerksamkeit</a><a href="{rel}index.html#gebaeudedienstleister">Angebot für Gebäudedienstleister</a><a href="{rel}index.html#referenzprojekte">Referenzprojekte</a><a href="{rel}index.html#praxis">Robotik in der Praxis</a><a href="{rel}index.html#ablauf">So arbeiten wir</a></div></div>\n'
        f'      <div class="has-submenu"><a href="{rel}systeme-and-loesungen/index.html"{cls("systeme")}>Systeme &amp; Lösungen</a><div class="submenu submenu-mega">'
        f'<div class="submenu-col"><span class="submenu-label">Flächenreinigung</span>'
        f'<a href="{rel}systeme-and-loesungen/reinigung/index.html">Übersicht</a>'
        f'<a href="{rel}systeme-and-loesungen/reinigung/index.html#auswahlhilfe">Auswahlhilfe</a>'
        + mega_items(rel, CLEANING_MENU) +
        f'</div><div class="submenu-col">'
        f'<span class="submenu-label">Gastronomie</span>' + mega_items(rel, GASTRO_MENU) +
        f'<span class="submenu-label">Marketing und Infopoint</span>' + mega_items(rel, MARKETING_MENU) +
        f'<span class="submenu-label">Roomservice &amp; Etagenlieferung</span>' + mega_items(rel, ROOM_MENU) +
        f'<span class="submenu-label">Transportieren</span>' + mega_items(rel, TRANSPORT_MENU) +
        f'</div>'
        '</div></div>\n'
        f'      <div class="has-submenu"><a href="{rel}einsatzbereiche-1/index.html"{cls("einsatzbereiche")}>Einsatzbereiche</a><div class="submenu"><a href="{rel}einsatzbereiche-1/industrie/index.html">Industrie und Logistik</a><a href="{rel}einsatzbereiche-1/handel/index.html">Einzelhandel und Baumarkt</a><a href="{rel}einsatzbereiche-1/autohaus/index.html">Autohaus</a><a href="{rel}einsatzbereiche-1/fitness/index.html">Fitness und Freizeit</a><a href="{rel}einsatzbereiche-1/reinigung/index.html">Reinigung und Gebäudedienstleister</a><a href="{rel}einsatzbereiche-1/gastronomie/index.html">Gastronomie</a><a href="{rel}einsatzbereiche-1/hotellerie/index.html">Hotellerie</a><a href="{rel}einsatzbereiche-1/pflege/index.html">Pflege</a></div></div>\n'
        f'      <div class="has-submenu"><a href="{rel}service/index.html"{cls("service")}>Leistungen</a><div class="submenu"><a href="{rel}kontakt/termin/index.html">Machbarkeitsanalyse</a><a href="{rel}service/projekt-und-service/index.html">Projekt und Service</a><a href="{rel}service/integrationen/index.html">Integrationen</a><a href="{rel}roi-rechner/index.html">ROI-Rechner</a><a href="{rel}faq/index.html">FAQ</a><a href="{rel}wissen/index.html">Wissen</a></div></div>\n'
        f'      <a href="{rel}unternehmen/referenzen/index.html"{cls("referenzen")}>Referenzen</a>\n'
        f'      <div class="has-submenu"><a href="{rel}unternehmen/index.html"{cls("unternehmen")}>Unternehmen</a><div class="submenu"><a href="{rel}unternehmen/ansprechpartner/index.html">Ansprechpartner</a><a href="{rel}unternehmen/jobs/index.html">Jobs</a><a href="{rel}kontakt/index.html">Kontakt</a></div></div>\n'
        '    </nav>\n'
        f'    <a href="{rel}kontakt/termin/index.html" class="btn btn-primary">Beratung anfragen</a>\n'
        '  </div>\n'
        '</header>'
    )


def footer_html(rel):
    return (
        '<footer class="site">\n'
        '  <div class="wrap footer-grid">\n'
        '    <div class="footer-brand">\n'
        f'      <div class="logo logo-mark"><img src="{rel}assets/img/logo/icon-96.png" alt="" class="logo-icon"><span class="logo-text">SapheraX</span></div>\n'
        '      <p>Anbieter und Integrator für Service-, Reinigungs- und Transportrobotik.</p>\n'
        f'      {SOCIAL_LINKS}\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Einsatzbereiche</div>\n'
        f'      <a href="{rel}einsatzbereiche-1/industrie/index.html">Industrie und Logistik</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/handel/index.html">Einzelhandel und Baumarkt</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/autohaus/index.html">Autohaus</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/fitness/index.html">Fitness und Freizeit</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/reinigung/index.html">Reinigung und Gebäudedienstleister</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/gastronomie/index.html">Gastronomie</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/hotellerie/index.html">Hotellerie</a>\n'
        f'      <a href="{rel}einsatzbereiche-1/pflege/index.html">Pflege</a>\n'
        f'      \n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Leistungen</div>\n'
        f'      <a href="{rel}systeme-and-loesungen/index.html">Systeme &amp; Lösungen</a>\n'
        f'      <a href="{rel}kontakt/termin/index.html">Machbarkeitsanalyse</a>\n'
        f'      <a href="{rel}service/projekt-und-service/index.html">Projekt und Service</a>\n'
        f'      <a href="{rel}roi-rechner/index.html">ROI-Rechner</a>\n'
        f'      <a href="{rel}service/integrationen/index.html">Integrationen</a>\n'
        f'      <a href="{rel}faq/index.html">FAQ</a>\n'
        f'      <a href="{rel}unternehmen/referenzen/index.html">Referenzen</a>\n'
        '    </div>\n'
        '    <div class="footer-col">\n'
        '      <div class="footer-title">Kontakt</div>\n'
        '      <a href="mailto:info@sapherax.com">info@sapherax.com</a>\n'
        '      <span>Showroom an der A3 zwischen Köln und Frankfurt</span>\n'
        f'      <a href="{rel}unternehmen/ansprechpartner/index.html">Ansprechpartner</a>\n'
        f'      <a href="{rel}unternehmen/jobs/index.html">Jobs</a>\n'
        f'      <a href="{rel}kontakt/termin/index.html" class="btn btn-primary footer-btn">Beratung anfragen</a>\n'
        '    </div>\n'
        '  </div>\n'
        '  <div class="wrap legal">\n'
        '    <span>&copy; 2026 SapheraX Systems GmbH</span>\n'
        '    <span class="legal-links">'
        f'<a href="{rel}kontakt/agb/index.html">AGB</a><a href="{rel}kontakt/impressum/index.html">Impressum</a><a href="{rel}kontakt/datenschutz/index.html">Datenschutz</a><a href="{rel}kontakt/bild-und-medienachweis/index.html">Bild- und Mediennachweise</a><a href="#cookie-einstellungen" class="sx-consent-manage">Cookie-Einstellungen</a></span>\n'
        '  </div>\n'
        '</footer>'
    )


def scripts_html(rel, slug):
    lines = []
    if slug in GALLERY_SLUGS:
        lines.append(f'<script src="{rel}assets/js/gallery.js" defer></script>')
    lines.append(f'<script src="{rel}assets/js/korb.js?v=20261129a" defer></script>')
    lines.append(f'<script src="{rel}assets/js/consent.js?v={CONSENT_VERSION}" defer></script>')
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Tracking (Google Tag Manager mit Consent Mode v2). EINZIGE Stelle fuer die IDs.
#   GTM_ID: Container ID aus dem Tag Manager. Solange hier der Platzhalter steht,
#           wird nichts von Google geladen (nur die Consent Standardwerte).
#   GA4 (G-1238FGVCZ5) und die Ads Conversion (AW-.../Label) werden NICHT im Code
#   eingebunden, sondern im Tag Manager als Tags angelegt (Ausloeser: Seitenaufruf /kontakt/danke/
#   mit form=termin oder Ereignis formular_gesendet). Die Werte hier nur zur Info.
# Nach dem Eintragen: python scripts/build.py ausfuehren, dann alle Seiten hochladen.
# ---------------------------------------------------------------------------
GTM_ID = "GTM-T75RMP3L"
GA4_ID_INFO = "G-1238FGVCZ5"          # nur Info, wird im Tag Manager eingetragen
ADS_CONVERSION_INFO = "AW-18620182905/GiYJCN6cl8cdEPni5a5F"  # "Anfrage Machbarkeitsanalyse", nur Info, wird im Tag Manager eingetragen
# False: Tag Manager laedt immer, Google Tags halten sich an Consent Mode (so beauftragt).
# True:  Tag Manager laedt erst nach "Akzeptieren" (strenger, siehe PRUEFEN Hinweis in der Datenschutzerklaerung).
GTM_NUR_NACH_EINWILLIGUNG = False
CONSENT_KEY = "sx_consent_external"   # muss zu assets/js/consent.js passen
CONSENT_VERSION = "20261207a"


def gtm_active():
    return bool(re.fullmatch(r"GTM-[A-Z0-9]{4,}", GTM_ID)) and "XXXX" not in GTM_ID


def tracking_head_html():
    # Consent Mode v2: Standard ist alles abgelehnt. Eine gespeicherte Zustimmung
    # wird sofort wieder angewendet, bevor der Tag Manager laedt.
    # window.sxLoadGtm laedt den Tag Manager genau einmal. consent.js ruft es bei
    # "Akzeptieren" auf (wichtig, wenn GTM_NUR_NACH_EINWILLIGUNG = True).
    granted = f"(function(){{try{{return localStorage.getItem('{CONSENT_KEY}')==='granted'}}catch(e){{return false}}}})()"
    js = (
        "window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
        "gtag('consent','default',{ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied',analytics_storage:'denied',wait_for_update:500});"
        "gtag('set','ads_data_redaction',true);"
        f"var sxGranted={granted};"
        "if(sxGranted){gtag('consent','update',{ad_storage:'granted',ad_user_data:'granted',ad_personalization:'granted',analytics_storage:'granted'});}"
    )
    if gtm_active():
        js += (
            "window.sxLoadGtm=function(){if(window.sxGtmLoaded)return;window.sxGtmLoaded=true;"
            "(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
            "var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;"
            "j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
            f"}})(window,document,'script','dataLayer','{GTM_ID}');}};"
            + ("if(sxGranted){window.sxLoadGtm();}" if GTM_NUR_NACH_EINWILLIGUNG else "window.sxLoadGtm();")
        )
    return f"<!--sx-tracking--><script>{js}</script><!--/sx-tracking-->"


def tracking_body_html():
    inner = ""
    if gtm_active() and not GTM_NUR_NACH_EINWILLIGUNG:
        inner = (f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={GTM_ID}" '
                 'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>')
    return f"<!--sx-gtm-ns-->{inner}<!--/sx-gtm-ns-->"


# Cookie Banner: der erste Satz bleibt je Seite wie er ist, der Satz zu Google kommt zentral dazu.
BANNER_GOOGLE = "Mit Ihrer Einwilligung nutzen wir au&szlig;erdem Google Analytics und Google Ads, um zu messen, wie Besucher uns finden."
BANNER_DEFAULT = "Diese Seite bindet einen Live-Chat (tawk.to) ein, der Daten an externe Server &uuml;bertragen kann."


def banner_html(rel, first):
    return (
        '<div id="sx-consent-banner" class="consent-banner" style="display:none"><div class="consent-banner-inner">'
        f'<p>{first} {BANNER_GOOGLE} <a href="{rel}kontakt/datenschutz/index.html">Mehr in der Datenschutzerkl&auml;rung</a>.</p>'
        '<div class="consent-banner-actions"><button id="sx-consent-decline" type="button" class="btn btn-secondary">Nur notwendige</button>'
        '<button id="sx-consent-accept" type="button" class="btn btn-primary">Akzeptieren</button></div></div></div>'
    )


BANNER_RE = re.compile(r'<div id="sx-consent-banner".*?<p>(.*?) (?:' + re.escape(BANNER_GOOGLE) + r' )?<a href="[^"]*">Mehr in der Datenschutzerkl.*?</div></div></div>', re.S)
TRACK_HEAD_RE = re.compile(r'<!--sx-tracking-->.*?<!--/sx-tracking-->', re.S)
TRACK_BODY_RE = re.compile(r'<!--sx-gtm-ns-->.*?<!--/sx-gtm-ns-->', re.S)
CHARSET_RE = re.compile(r'<meta charset="UTF-8">')
BODY_RE = re.compile(r'<body[^>]*>')


def apply_tracking(content, rel):
    head = tracking_head_html()
    if TRACK_HEAD_RE.search(content):
        content = TRACK_HEAD_RE.sub(lambda m: head, content, count=1)
    else:
        content = CHARSET_RE.sub(lambda m: m.group(0) + "\n" + head, content, count=1)
    body = tracking_body_html()
    if TRACK_BODY_RE.search(content):
        content = TRACK_BODY_RE.sub(lambda m: body, content, count=1)
    else:
        content = BODY_RE.sub(lambda m: m.group(0) + "\n" + body, content, count=1)
    if BANNER_RE.search(content):
        content = BANNER_RE.sub(lambda m: banner_html(rel, m.group(1)), content, count=1)
    else:
        content = TRACK_BODY_RE.sub(lambda m: m.group(0) + "\n" + banner_html(rel, BANNER_DEFAULT), content, count=1)
    return content


HEADER_RE = re.compile(r'<header class="site">.*?</header>', re.DOTALL)
FOOTER_RE = re.compile(r'<footer class="site">.*?</footer>', re.DOTALL)
SCRIPTS_RE = re.compile(
    r'(?:<script src="(?:\.\./)*assets/js/gallery\.js"[^>]*></script>\s*)?'
    r'(?:<script src="(?:\.\./)*assets/js/korb\.js[^"]*"[^>]*></script>\s*)?'
    r'<script src="(?:\.\./)*assets/js/consent\.js[^"]*"[^>]*></script>'
)
HERO_RE = re.compile(r'(<section class="hero[^"]*"[^>]*>\n)(?:[ \t]*<a href="[^"]*" class="hero-brand">.*?</a>\n)?')
PROTO_BANNER_RE = re.compile(r'[ \t]*<div class="proto-banner">.*?</div>\n?', re.DOTALL)
CANONICAL_RE = re.compile(r'<link rel="canonical" href="[^"]*">')
STYLE_RE = re.compile(r'(<link rel="stylesheet" href="((?:\.\./)*)assets/css/style\.css[^"]*">)(?:\n<link rel="stylesheet" href="(?:\.\./)*assets/css/premium\.css[^"]*">)?(?:\n<link rel="stylesheet" href="(?:\.\./)*assets/css/theme\.css[^"]*">)?')
PREMIUM_VERSION = "20261129a"
THEME_VERSION = "20261202a"

# Preise (Konzept Abschnitt 7): ausschliesslich aus data/preise.json, netto, nichts wird berechnet.
# Marker im HTML:
#   <!--price--><!--/price-->               Preisbox auf der Modellseite (Modell = Ordnername)
#   <!--pricecard:slug--><!--/pricecard-->  kurze Preiszeile auf Karten in der Uebersicht
PRICES_FILE = os.path.join(REPO, "data", "preise.json")
PRICE_RE = re.compile(r'<!--price-->.*?<!--/price-->', re.S)
PRICECARD_RE = re.compile(r'<!--pricecard:([a-z0-9-]+)(?::([a-z0-9-]+))?-->.*?<!--/pricecard-->', re.S)
_PRICES = None


def load_prices():
    global _PRICES
    if _PRICES is None:
        with open(PRICES_FILE, encoding="utf-8") as f:
            _PRICES = json.load(f)
        if _PRICES.get("mwst_anzeige") != "netto":
            raise SystemExit('data/preise.json: freigegeben ist nur "mwst_anzeige": "netto"')
    return _PRICES


def fmt_eur(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    s = f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def _price_rows(v, h):
    kauf, lease = fmt_eur(v["kauf_netto"]), fmt_eur(v["leasing_ab_monat_netto"])
    if not kauf and not lease:
        return '<div class="price-line"><span class="price-label">Preis</span><span class="price-value price-ask">auf Anfrage</span></div>'
    rows = []
    rows.append(f'<div class="price-line"><span class="price-label">Kauf</span><span class="price-value">{kauf}</span><span class="price-net">netto</span></div>' if kauf else
                '<div class="price-line"><span class="price-label">Kauf</span><span class="price-value price-ask">auf Anfrage</span></div>')
    rows.append(f'<div class="price-line"><span class="price-label">Leasing</span><span class="price-value price-lease">ab {lease}</span><span class="price-net">pro Monat bei {v["leasing_laufzeit_monate"]} Monaten Laufzeit, netto. {h["leasing"]}</span></div>' if lease else
                '<div class="price-line"><span class="price-label">Leasing</span><span class="price-value price-ask">auf Anfrage</span></div>')
    rows.append(f'<div class="price-line"><span class="price-label">Miete</span><span class="price-value price-ask">{v["miete"]}</span></div>')
    return "".join(rows)


def price_html(slug):
    m = load_prices()["modelle"].get(slug)
    if not m:
        return "<!--price--><!--/price-->"
    h = load_prices()["hinweise"]
    vs = m["varianten"]
    out = ['<div class="price-block">']
    if len(vs) > 1:
        out.append('<div class="price-switch" role="tablist">')
        for i, v in enumerate(vs):
            out.append(f'<button type="button" role="tab" class="price-tab{" is-active" if i == 0 else ""}" aria-selected="{"true" if i == 0 else "false"}" data-variant="{v["id"]}">{v["name"]}</button>')
        out.append('</div>')
    for i, v in enumerate(vs):
        title = f'<div class="price-variant-title">{v["name"]}</div>' if len(vs) > 1 else ""
        note = f'<p class="price-variant-note">{v["hinweis"]}</p>' if v.get("hinweis") else ""
        out.append(f'<div class="price-variant" data-variant="{v["id"]}">{title}{_price_rows(v, h)}{note}</div>')
    if m["zubehoer"]:
        out.append('<div class="price-acc"><div class="price-acc-title">Zubeh&ouml;r</div>')
        rec = [z for z in m["zubehoer"] if z["empfohlen"]]
        for z in m["zubehoer"]:
            price = fmt_eur(z["preis_netto"]) or z["preis_netto"]
            if z["empfohlen"]:
                out.append(f'<div class="price-acc-item is-rec"><span>{z["name"]} <em>empfohlen</em></span><span>{price}</span></div>')
            else:
                label = f'alternativ {z["name"]}' if rec else z["name"]
                out.append(f'<div class="price-acc-item"><span>{label}</span><span>{price}</span></div>')
        if slug.startswith("gausium-"):
            out.append('<p class="price-acc-note">Die Station ist nicht im Kaufpreis enthalten.</p>')
        out.append('</div>')
    out.append(f'<p class="price-note">{h["netto"]} {h["zielgruppe"]}</p>')
    out.append('</div>')
    if len(vs) > 1:
        out.append('<script>(function(s){var b=s.previousElementSibling;b.classList.add("has-switch");b.querySelectorAll(".price-tab").forEach(function(t){t.addEventListener("click",function(){var id=t.getAttribute("data-variant");b.querySelectorAll(".price-tab").forEach(function(x){var on=x===t;x.classList.toggle("is-active",on);x.setAttribute("aria-selected",on)});b.querySelectorAll(".price-variant").forEach(function(v){v.hidden=v.getAttribute("data-variant")!==id})})});b.querySelector(".price-tab").click()})(document.currentScript)</script>')
    return "<!--price-->" + "".join(out) + "<!--/price-->"


def pricecard_html(slug, variant=None):
    tag = slug + (":" + variant if variant else "")
    m = load_prices()["modelle"].get(slug)
    if not m:
        return f"<!--pricecard:{tag}--><!--/pricecard-->"
    vs = [v for v in m["varianten"] if v["id"] == variant] if variant else m["varianten"]
    if not variant:
        priced = [v for v in vs if fmt_eur(v["kauf_netto"])]
        vs = priced or vs
    if all(fmt_eur(v["kauf_netto"]) is None for v in vs):
        inner = '<span class="pc-line">Preis auf Anfrage</span>'
        inner += "".join(f'<span class="pc-note">{v["hinweis"]}</span>' for v in vs if v.get("hinweis"))
    else:
        lines = []
        for v in vs:
            label = f'<span class="pc-var">{v["name"].split(" (")[0]}</span>' if len(vs) > 1 else ""
            lines.append(f'<span class="pc-line">{label}<span class="pc-price"><strong>{fmt_eur(v["kauf_netto"])}</strong> netto</span></span>')
        leases = [v["leasing_ab_monat_netto"] for v in vs if fmt_eur(v["leasing_ab_monat_netto"])]
        if leases:
            lines.append(f'<span class="pc-line pc-lease">Leasing ab {fmt_eur(min(leases))} pro Monat</span>')
        inner = "".join(lines)
    return f'<!--pricecard:{tag}--><span class="price-card">{inner}</span><!--/pricecard-->'


# Flaechenangaben Reinigungsroboter (Konzept Abschnitt 5 und 6): ausschliesslich aus data/reinigung.json.
# Marker:
#   <!--flaechen--><!--/flaechen-->              Box "Flaechen auf einen Blick" auf der Modellseite
#   <!--rkarten--><!--/rkarten-->                Modellkarten auf der Uebersicht Reinigungsroboter
#   <!--auswahltabelle--><!--/auswahltabelle-->  Auswahlhilfe wie in der Industrie Broschuere
#   <!--vergleich--><!--/vergleich-->            Gegenueberstellung der Daten
CLEAN_FILE = os.path.join(REPO, "data", "reinigung.json")
FLAECHEN_RE = re.compile(r'<!--flaechen-->.*?<!--/flaechen-->', re.S)
RKARTEN_RE = re.compile(r'<!--rkarten-->.*?<!--/rkarten-->', re.S)
AUSWAHL_RE = re.compile(r'<!--auswahltabelle-->.*?<!--/auswahltabelle-->', re.S)
VERGLEICH_RE = re.compile(r'<!--vergleich-->.*?<!--/vergleich-->', re.S)
_CLEAN = None


def load_clean():
    global _CLEAN
    if _CLEAN is None:
        with open(CLEAN_FILE, encoding="utf-8") as f:
            _CLEAN = json.load(f)
    return _CLEAN


def _klassen_text(m):
    names = {k["id"]: k["name"] for k in load_clean()["klassen"]}
    return ", ".join(names[k] for k in m["klassen"])


def _real_label(m):
    return {"hersteller": "praktisch laut Hersteller", "richtwert": "Richtwert SapheraX"}.get(m["real_quelle"], "")


def flaechen_html(slug, rel):
    ms = [m for m in load_clean()["modelle"] if m["seite"] == slug]
    if not ms:
        return "<!--flaechen--><!--/flaechen-->"
    cols = []
    for m in ms:
        real = m["leistung_real"] + (f' <small>({_real_label(m)})</small>' if _real_label(m) else "")
        rows = [("Fläche", _klassen_text(m)), ("Flächenleistung theoretisch", m["leistung_theoretisch"]),
                ("Flächenleistung real", real), ("Fläche pro Akkuladung", m["flaeche_ladung"]),
                ("Schmalster Gang", m["gang"]), ("Bodenbeläge", m["boden"]), ("Reinigungsart", m["funktionen"]),
                ("Einsatzort", m["einsatzort"])]
        title = f'<h3>{m["name"]}</h3>' if len(ms) > 1 else ""
        cols.append('<div class="fl-col">' + title + '<dl>' + "".join(f'<dt>{a}</dt><dd>{b}</dd>' for a, b in rows) + '</dl></div>')
    note = load_clean()["richtwert_hinweis"] if any(m["real_quelle"] == "richtwert" for m in ms) else ""
    return ('<!--flaechen--><section class="flaechen-box"><div class="wrap"><div class="fl-card">'
            '<h2>Flächen auf einen Blick</h2>'
            f'<div class="fl-grid fl-grid-{len(ms)}">{"".join(cols)}</div>'
            + (f'<p class="fl-note">{note}</p>' if note else "")
            + f'<p class="fl-link"><a href="{rel}systeme-and-loesungen/reinigung/index.html">Alle Reinigungsroboter vergleichen und Auswahlhilfe &rarr;</a></p>'
            '</div></div></section><!--/flaechen-->')


def _model_img(m):
    for n in ("card.jpg", "hero.jpg"):
        if os.path.exists(os.path.join(REPO, "assets", "img", "products", m["seite"], n)):
            return f'assets/img/products/{m["seite"]}/{n}'
    return ""


def rkarten_html(rel):
    ms = _tabellen_modelle()
    names = {k["id"]: k["name"] for k in load_clean()["klassen"]}
    cards = []
    for m in ms:
        tags = "".join(f'<span class="rk-tag">{names[k]}</span>' for k in m["klassen"])
        price = pricecard_html(m["preis"][0]) if m.get("preise") else pricecard_html(m["preis"][0], m["preis"][1])
        cards.append(
            f'<a class="card product-card rk-card" href="{rel}systeme-and-loesungen/{m["seite"]}/index.html">'
            f'<img src="{rel}{_model_img(m)}" class="hero-preview" alt="{m["name"]}" loading="lazy">'
            f'<h3>{m["name"]}</h3><span class="rk-tags">{tags}</span>'
            f'<p>{m["funktionen"]}. Real {m["leistung_real"]}, schmalster Gang {m["gang"]}.</p>{price}</a>')
    return '<!--rkarten--><div class="grid grid-products rk-grid">' + "".join(cards) + '</div><!--/rkarten-->'


def _tabellen_modelle():
    d = load_clean()
    by_id = {m["id"]: m for m in d["modelle"]}
    out = []
    for i in d["tabellen_reihenfolge"]:
        m = dict(by_id[i])
        m.update(m.get("tabelle", {}))
        out.append(m)
    return out


def auswahl_html(rel):
    d = load_clean()
    ms = _tabellen_modelle()
    dots = {3: "●●●", 2: "●●", 1: "●"}
    head = "".join(f'<th scope="col"><a href="{rel}systeme-and-loesungen/{m["seite"]}/index.html">{m["kurz"].replace("KLEENBOT ", "KLEENBOT<br>")}</a></th>' for m in ms)
    body = ""
    for z in d["auswahl_zeilen"]:
        cells = "".join(f'<td class="dots-{m["auswahl"][z["id"]]}">{dots[m["auswahl"][z["id"]]]}</td>' for m in ms)
        body += f'<tr><th scope="row">{z["name"]}</th>{cells}</tr>'
    body += f'<tr class="row-group"><th scope="row" colspan="{len(ms) + 1}">Bodenbelag laut Hersteller</th></tr>'
    for z in d["boden_zeilen"]:
        cells = "".join('<td class="ok">✓</td>' if m["boeden"][z["id"]] else '<td class="no">–</td>' for m in ms)
        body += f'<tr><th scope="row">{z["name"]}</th>{cells}</tr>'
    prices = load_prices()["modelle"]

    def kauf(m):
        out = []
        for slug, vid in m.get("preise", [m["preis"]]):
            v = next(x for x in prices[slug]["varianten"] if x["id"] == vid)
            label = v["name"].split(" (")[0].replace("Phantas Extra", "Extra") + " " if m.get("preise") else ""
            out.append(label + (fmt_eur(v["kauf_netto"]) or "auf Anfrage"))
        return "<br>".join(out)
    body += '<tr class="row-price"><th scope="row">Kaufpreis netto</th>' + "".join(f'<td>{kauf(m)}</td>' for m in ms) + '</tr>'
    return ('<!--auswahltabelle--><div class="table-scroll"><table class="sx-table auswahl-table">'
            f'<thead><tr><th scope="col">Ihre Situation</th>{head}</tr></thead><tbody>{body}</tbody></table></div>'
            '<p class="table-legend">●●● sehr gut geeignet · ●● geeignet · ● nur eingeschränkt · ✓ laut Hersteller geeignet · – nicht vorgesehen</p><!--/auswahltabelle-->')


def vergleich_html(rel):
    ms = _tabellen_modelle()
    prices = load_prices()["modelle"]
    rows = [("Einsatzbereiche", "einsatz"), ("Funktionen", "funktionen"), ("Flächenleistung theoretisch", "leistung_theoretisch"),
            ("Flächenleistung real", "leistung_real"), ("Fläche pro Akkuladung", "flaeche_ladung"),
            ("Schmalster Gang", "gang"), ("Bodenbeläge", "boden"), ("Laufzeit", "laufzeit"), ("Ladezeit", "ladezeit"), ("Einsatzort", "einsatzort")]
    head = '<th scope="col">Daten</th>' + "".join(
        f'<th scope="col"><a href="{rel}systeme-and-loesungen/{m["seite"]}/index.html">{m["kurz"].replace("KLEENBOT ", "KLEENBOT<br>")}</a></th>' for m in ms)
    body = ""
    for label, key in rows:
        body += f'<tr><th scope="row">{label}</th>' + "".join(f'<td>{m[key]}</td>' for m in ms) + '</tr>'

    def price_cell(m):
        parts = []
        for slug, vid in m.get("preise", [m["preis"]]):
            v = next(x for x in prices[slug]["varianten"] if x["id"] == vid)
            kauf, lease = fmt_eur(v["kauf_netto"]), fmt_eur(v["leasing_ab_monat_netto"])
            name = f'{v["name"].split(" (")[0]}: ' if m.get("preise") else ""
            parts.append(f'{name}<strong>{kauf}</strong><br><small>Leasing ab {lease} pro Monat</small>' if kauf else f'{name}auf Anfrage')
        return "<br>".join(parts)
    body += '<tr class="row-price"><th scope="row">Preis netto</th>' + "".join(f'<td>{price_cell(m)}</td>' for m in ms) + '</tr>'
    return ('<!--vergleich--><div class="table-scroll"><table class="sx-table vergleich-table">'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div><!--/vergleich-->')


# SapheraX Datenblatt (CLAUDE.md Regel 10): Download aus assets/datenblaetter/<ordner>.pdf, sonst "Datenblatt folgt".
DATENBLATT_RE = re.compile(r'<!--datenblatt-->.*?<!--/datenblatt-->', re.S)


def datenblatt_html(slug, rel):
    if slug and os.path.exists(os.path.join(REPO, "assets", "datenblaetter", f"{slug}.pdf")):
        inner = (f'<a href="{rel}assets/datenblaetter/{slug}.pdf" class="btn btn-secondary bb-datenblatt" '
                 f'target="_blank" rel="noopener">Datenblatt (PDF)</a>')
    else:
        inner = '<span class="bb-datenblatt-folgt">Datenblatt folgt</span>'
    return "<!--datenblatt-->" + inner + "<!--/datenblatt-->"


# Herstellerflyer (Gausium): Download aus assets/downloads/<ordner>-flyer-de.pdf
FLYER_RE = re.compile(r'<!--flyer-->.*?<!--/flyer-->', re.S)


def flyer_html(slug, rel):
    if slug and os.path.exists(os.path.join(REPO, "assets", "downloads", f"{slug}-flyer-de.pdf")):
        inner = (f'<a href="{rel}assets/downloads/{slug}-flyer-de.pdf" class="btn btn-secondary bb-datenblatt" '
                 f'target="_blank" rel="noopener">Flyer (PDF)</a>')
    else:
        inner = ""
    return "<!--flyer-->" + inner + "<!--/flyer-->"


# Anfragekorb: Button "Zur Anfrage hinzufügen" auf den Modellseiten (assets/js/korb.js)
KORB_RE = re.compile(r'<!--korb-->.*?<!--/korb-->', re.S)
KORB_NAMES = {
    "kleenbot-c30": "KEENON KLEENBOT C30", "kleenbot-c40": "KEENON KLEENBOT C40", "kleenbot-c55": "KEENON KLEENBOT C55",
    "gausium-phantas": "Gausium Phantas", "gausium-mira": "Gausium Mira", "gausium-beetle": "Gausium Beetle", "gausium-marvel": "Gausium Marvel", "gausium-omnie": "Gausium Omnie",
    "dinerbot-t3": "KEENON DINERBOT T3", "dinerbot-t8": "KEENON DINERBOT T8", "dinerbot-t9": "KEENON DINERBOT T9",
    "dinerbot-t10": "KEENON DINERBOT T10", "marketing-bot-t10": "KEENON MARKETING BOT T10", "dinerbot-t11": "KEENON DINERBOT T11", "butlerbot-w3": "KEENON BUTLERBOT W3",
    "transportroboter-s100": "KEENON S100", "transportroboter-s300": "KEENON S300",
}


def korb_html(slug):
    name = KORB_NAMES.get(slug)
    inner = (f'<button type="button" class="btn btn-secondary korb-btn" data-korb-add data-korb-name="{name}" hidden>'
             'Zur Anfrage hinzufügen</button>') if name else ""
    return "<!--korb-->" + inner + "<!--/korb-->"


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
        active = "referenzen"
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
    content = STYLE_RE.sub(lambda m: m.group(1) + '\n<link rel="stylesheet" href="' + m.group(2) + 'assets/css/premium.css?v=' + PREMIUM_VERSION + '">' + '\n<link rel="stylesheet" href="' + m.group(2) + 'assets/css/theme.css?v=' + THEME_VERSION + '">', content, count=1)
    content = HERO_RE.sub(lambda m: m.group(1) + '  <a href="' + rel + 'index.html" class="hero-brand"><img src="' + rel + 'assets/img/logo/wordmark-original.png" alt="SapheraX" width="1607" height="508"></a>\n', content, count=1)
    content = PROTO_BANNER_RE.sub("", content)
    content = PRICE_RE.sub(lambda m: price_html(slug), content, count=1)
    content = DATENBLATT_RE.sub(lambda m: datenblatt_html(slug, rel), content)
    content = KORB_RE.sub(lambda m: korb_html(slug), content)
    content = FLYER_RE.sub(lambda m: flyer_html(slug, rel), content)
    content = PRICECARD_RE.sub(lambda m: pricecard_html(m.group(1), m.group(2)), content)
    content = FLAECHEN_RE.sub(lambda m: flaechen_html(slug, rel), content, count=1)
    content = RKARTEN_RE.sub(lambda m: rkarten_html(rel), content, count=1)
    content = AUSWAHL_RE.sub(lambda m: auswahl_html(rel), content, count=1)
    content = VERGLEICH_RE.sub(lambda m: vergleich_html(rel), content, count=1)
    content = CANONICAL_RE.sub(lambda m: canonical_html(parts[:-1]), content, count=1)
    content = apply_tracking(content, rel)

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
