/* Versand der Website Formulare an die HubSpot Forms API.
   Formular IDs, Feldnamen und Wertezuordnungen stehen zentral im Objekt HS.
   Es werden nur Felder gesendet, die einen Wert haben und hier eingetragen sind. */
(function () {
  "use strict";

  var HS = {
    endpoint: "https://api.hsforms.com/submissions/v3/integration/submit/",
    portalId: "148312720",
    forms: {
      termin: { id: "bb94c451-d36a-4d28-a663-ac94f3c1cbf4", pageName: "Machbarkeitsanalyse" },
      kontakt: { id: "4a6134b4-ca53-4e0f-8fb6-ed4855849132", pageName: "Kontakt" }
    },

    // Freitextfelder je Formular: Name auf der Website -> HubSpot Feld
    text: {
      termin: { Firma: "company", email: "email", Name: "lastname", Telefon: "phone", Ort: "city", Nachricht: "message" },
      kontakt: { name: "lastname", company: "company", email: "email", phone: "phone", message: "message" }
    },

    // Auswahlfelder der Machbarkeitsanalyse: sichtbarer Wert -> interner HubSpot Wert
    auswahl: {
      Kundentyp: { feld: "web_kundentyp", werte: {
        "Für ein Unternehmen oder eine Einrichtung": "unternehmen",
        "Privat": "privat"
      } },
      Branche: { feld: "web_branche", werte: {
        "Reinigungsfirma oder Gebäudedienstleister": "reinigungsfirma",
        "Facility Management": "facility_management",
        "Pflegeheim oder betreutes Wohnen": "pflegeheim",
        "Krankenhaus oder Klinik": "krankenhaus",
        "Arztpraxis oder Therapie": "arztpraxis",
        "Hotel": "hotel",
        "Restaurant oder Café": "restaurant",
        "Kantine oder Catering": "kantine",
        "Supermarkt oder Lebensmittelhandel": "supermarkt",
        "Einzelhandel": "einzelhandel",
        "Autohaus": "autohaus",
        "Fitnessstudio": "fitnessstudio",
        "Büro oder Verwaltung": "buero",
        "Schule, Akademie oder Bildung": "bildung",
        "Marketing und Werbung": "marketing",
        "Messe oder Events": "messe",
        "Freizeit, Museum oder Kino": "freizeit",
        "Industrie oder Produktion": "industrie",
        "Logistik oder Lager": "logistik",
        "Sonstiges": "sonstiges"
      } },
      Aufgabe: { feld: "web_aufgabe", werte: {
        "Böden reinigen": "boeden_reinigen",
        "Speisen und Getränke servieren": "servieren",
        "Abräumen und Geschirr transportieren": "abraeumen",
        "Produkte präsentieren und werben": "praesentieren",
        "Gäste empfangen und leiten": "empfangen",
        "Roomservice und Etagenlieferung": "roomservice",
        "Material und Waren transportieren": "transport",
        "Noch offen, bitte beraten Sie mich": "offen"
      } },
      Modelle: { feld: "web_modelle", werte: {
        "KEENON KLEENBOT C30": "c30",
        "KEENON KLEENBOT C40": "c40",
        "KEENON KLEENBOT C55": "c55",
        "Gausium Phantas": "phantas",
        "Gausium Mira": "mira",
        "Gausium Beetle": "beetle",
        "Gausium Marvel": "marvel",
        "KEENON DINERBOT T3": "t3",
        "KEENON DINERBOT T8": "t8",
        "KEENON DINERBOT T9": "t9",
        "KEENON DINERBOT T10": "t10",
        "KEENON DINERBOT T11": "t11",
        "KEENON MARKETING BOT T10": "marketing_t10",
        "KEENON BUTLERBOT W3": "w3",
        "KEENON S100": "s100",
        "KEENON S300": "s300",
        "Weiß ich noch nicht, bitte beraten Sie mich": "offen"
      } },
      Flaeche: { feld: "web_flaeche", werte: {
        "bis 3.000 m²": "bis_3000",
        "3.000 bis 8.000 m²": "3000_8000",
        "über 8.000 m²": "ueber_8000",
        "Weiß ich nicht": "unbekannt"
      } },
      Gebaeude: { feld: "web_gebaeude", werte: {
        "Nichts davon, alles ebenerdig und offen": "ebenerdig",
        "Einzelne Stufen bis 10 cm": "stufen_10",
        "Höhere Stufen oder Treppen": "treppen",
        "Mehrere Etagen mit Aufzug": "etagen_aufzug",
        "Mehrere Etagen ohne Aufzug": "etagen_ohne_aufzug",
        "Automatische Türen": "auto_tueren",
        "Türen zum Aufdrücken": "tueren_aufdruecken",
        "Auch Außenbereiche": "aussen",
        "Weiß ich nicht": "unbekannt"
      } },
      Zeitrahmen: { feld: "web_zeitrahmen", werte: {
        "So bald wie möglich": "sofort",
        "In den nächsten 3 Monaten": "3_monate",
        "In 3 bis 12 Monaten": "3_12_monate",
        "Ich informiere mich erst": "informiere"
      } },
      Nutzung: { feld: "web_nutzung", werte: {
        "Kauf": "kauf",
        "Leasing": "leasing",
        "Miete": "miete",
        "Noch offen": "offen"
      } },
      Wunsch: { feld: "web_wunsch", werte: {
        "Rückruf": "rueckruf",
        "Termin online buchen": "termin"
      } },
      Rueckrufzeit: { feld: "web_rueckrufzeit", werte: {
        "Vormittags": "vormittags",
        "Nachmittags": "nachmittags"
      } }
    },

    // Fragen der Machbarkeitsanalyse (entfallen, wenn der Besucher sie überspringt)
    fragen: ["Kundentyp", "Branche", "Aufgabe", "Modelle", "Flaeche", "Gebaeude", "Zeitrahmen", "Nutzung"],

    // Herkunft aus consent.js (sessionStorage sx_herkunft), nur mit Einwilligung
    herkunft: { gclid: "web_gclid", utm_source: "web_utm_source", utm_medium: "web_utm_medium", utm_campaign: "web_utm_campaign" },
    consentKey: "sx_consent_external",
    herkunftKey: "sx_herkunft",

    // Unsichtbares Spamfeld (Honeypot) in beiden Formularen. Bots füllen es aus, Besucher sehen es nicht.
    honeypot: "sx_feld_3",

    fehlertext: "Senden hat leider nicht geklappt. Bitte versuchen Sie es erneut oder schreiben Sie uns an info@sapherax.com."
  };

  // Sichtbare Werte eines Auswahlfelds in interne Werte umsetzen, Mehrfachauswahl mit Semikolon
  function auswahl(name, sichtbar) {
    var def = HS.auswahl[name];
    if (!def) return "";
    var intern = [];
    sichtbar.forEach(function (v) {
      var w = def.werte[v];
      if (w) { if (intern.indexOf(w) < 0) intern.push(w); }
      else if (v && window.console) console.warn("HubSpot: kein Wert für " + name + " = " + v);
    });
    return intern.join(";");
  }

  function herkunft() {
    var out = {};
    try {
      if (localStorage.getItem(HS.consentKey) !== "granted") return out;
      var data = JSON.parse(sessionStorage.getItem(HS.herkunftKey) || "null");
      if (!data) return out;
      Object.keys(HS.herkunft).forEach(function (k) { if (data[k]) out[HS.herkunft[k]] = String(data[k]); });
    } catch (e) {}
    return out;
  }

  // felder: { hubspotFeld: wert }. Leere Werte werden weggelassen.
  function send(formKey, felder) {
    var f = HS.forms[formKey];
    var alle = {};
    Object.keys(felder).forEach(function (k) { alle[k] = felder[k]; });
    var h = herkunft();
    Object.keys(h).forEach(function (k) { alle[k] = h[k]; });
    var fields = [];
    Object.keys(alle).forEach(function (k) {
      var v = alle[k] == null ? "" : String(alle[k]).trim();
      if (v) fields.push({ objectTypeId: "0-1", name: k, value: v });
    });
    var body = {
      fields: fields,
      context: { pageUri: window.location.origin + window.location.pathname, pageName: f.pageName }
    };
    return fetch(HS.endpoint + HS.portalId + "/" + f.id, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify(body)
    }).then(function (res) {
      if (res.status === 200) { if (window.console) console.info("HubSpot: Anfrage gesendet (" + f.pageName + ")"); return res; }
      return res.json().catch(function () { return null; }).then(function (data) {
        var gruende = data && data.errors ? data.errors.map(function (e) { return e.errorType + (e.message ? " (" + e.message + ")" : ""); }) : [];
        if (window.console) console.error("HubSpot Formular abgelehnt, HTTP " + res.status + ": " + (gruende.join(", ") || "ohne Angabe"));
        throw new Error("hubspot " + res.status);
      });
    });
  }

  function istSpam(form) {
    var el = form.querySelector('input[name="' + HS.honeypot + '"]');
    var spam = !!(el && el.value);
    if (spam && window.console) console.warn("HubSpot: Spamfeld ausgefüllt, Anfrage wurde nicht gesendet");
    return spam;
  }

  window.sxHubspot = { config: HS, auswahl: auswahl, send: send, istSpam: istSpam };
})();
