(function () {
  "use strict";
  var KEY = "sx_consent_external";

  function getConsent() {
    try { return localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function setConsent(val) {
    try { localStorage.setItem(KEY, val); } catch (e) {}
  }

  // Live-Chat (tawk.to): only loaded once the visitor has granted consent,
  // same as the YouTube/Bookings embeds below - it sets cookies and talks to
  // tawk.to's servers, so it must not load before consent is given.
  var TAWK_SRC = "https://embed.tawk.to/6a4f59f5b98d761d48d5ec9e/1jt2veqgb";
  var tawkLoaded = false;
  function loadTawk() {
    if (tawkLoaded) return;
    tawkLoaded = true;
    window.Tawk_API = window.Tawk_API || {};
    window.Tawk_LoadStart = new Date();
    var s1 = document.createElement("script");
    var s0 = document.getElementsByTagName("script")[0];
    s1.async = true;
    s1.src = TAWK_SRC;
    s1.charset = "UTF-8";
    s1.setAttribute("crossorigin", "*");
    s0.parentNode.insertBefore(s1, s0);
  }

  // Videos never start on their own. They only load and play once the
  // visitor explicitly clicks the preview/play button for that specific
  // video. Since there is no German audio track yet, playback then starts
  // muted by default so nothing suddenly plays with sound; the visitor can
  // unmute via the YouTube player controls.
  function activateVideo(el) {
    if (!el || el.dataset.activated) return;
    el.dataset.activated = "1";
    var id = el.getAttribute("data-yt-id");
    var title = el.getAttribute("data-yt-title") || "YouTube-Video";
    var iframe = document.createElement("iframe");
    iframe.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1&mute=1&rel=0";
    iframe.title = title;
    iframe.loading = "lazy";
    iframe.referrerPolicy = "strict-origin-when-cross-origin";
    iframe.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture";
    iframe.allowFullscreen = true;
    iframe.style.position = "absolute";
    iframe.style.top = "0";
    iframe.style.left = "0";
    iframe.style.width = "100%";
    iframe.style.height = "100%";
    iframe.style.border = "0";
    el.innerHTML = "";
    el.appendChild(iframe);
  }

  // Google Consent Mode v2: die Standardwerte (alles abgelehnt) setzt der Block
  // im <head> jeder Seite (scripts/build.py), damit sie vor dem Tag Manager gelten.
  // Hier wird nur die Wahl des Besuchers nachgereicht.
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  function consentUpdate(granted) {
    var v = granted ? "granted" : "denied";
    gtag("consent", "update", { ad_storage: v, ad_user_data: v, ad_personalization: v, analytics_storage: v });
    if (granted && typeof window.sxLoadGtm === "function") window.sxLoadGtm();
    window.dataLayer.push({ event: granted ? "consent_granted" : "consent_denied" });
  }

  // Herkunft der Anfrage (Google Ads oder Kampagne): nur mit Einwilligung.
  // Die Werte aus der Adresse gelten fuer die Sitzung (sessionStorage) und
  // werden als versteckte Felder in die Formulare geschrieben.
  var HERKUNFT_KEY = "sx_herkunft";
  var HERKUNFT_PARAMS = ["gclid", "utm_source", "utm_medium", "utm_campaign"];
  function captureHerkunft() {
    var params, data = {}, found = false;
    try { params = new URLSearchParams(window.location.search); } catch (e) { return; }
    HERKUNFT_PARAMS.forEach(function (k) {
      var v = params.get(k);
      if (v) { data[k] = v.slice(0, 200); found = true; }
    });
    if (!found) return;
    try { sessionStorage.setItem(HERKUNFT_KEY, JSON.stringify(data)); } catch (e) {}
  }
  function readHerkunft() {
    try { return JSON.parse(sessionStorage.getItem(HERKUNFT_KEY) || "null"); } catch (e) { return null; }
  }
  function clearHerkunft() {
    try { sessionStorage.removeItem(HERKUNFT_KEY); } catch (e) {}
    var old = document.querySelectorAll("input[data-sx-herkunft]");
    for (var i = 0; i < old.length; i++) old[i].parentNode.removeChild(old[i]);
  }
  function setHidden(form, name, value) {
    var el = form.querySelector('input[data-sx-herkunft][name="' + name + '"]');
    if (!el) {
      el = document.createElement("input");
      el.type = "hidden";
      el.name = name;
      el.setAttribute("data-sx-herkunft", "1");
      form.appendChild(el);
    }
    el.value = value;
  }
  function fillHerkunft() {
    var data = readHerkunft();
    if (!data) return;
    var label = data.gclid ? "Google Ads" : (data.utm_source ? "Kampagne " + data.utm_source + (data.utm_medium ? " / " + data.utm_medium : "") : "");
    var forms = document.querySelectorAll('form[action*="formsubmit.co"]');
    for (var i = 0; i < forms.length; i++) {
      if (label) setHidden(forms[i], "Herkunft", label);
      for (var j = 0; j < HERKUNFT_PARAMS.length; j++) {
        var k = HERKUNFT_PARAMS[j];
        if (data[k]) setHidden(forms[i], k, data[k]);
      }
    }
  }

  // Beim Widerruf die bereits gesetzten Google Cookies entfernen.
  function deleteGoogleCookies() {
    var names = document.cookie.split(";").map(function (c) { return c.split("=")[0].trim(); })
      .filter(function (n) { return /^(_ga|_gid|_gat|_gcl_|_gac_)/.test(n); });
    var host = window.location.hostname, parts = host.split("."), domains = [""];
    for (var i = 0; i < parts.length - 1; i++) domains.push("; domain=." + parts.slice(i).join("."));
    names.forEach(function (n) {
      domains.forEach(function (d) {
        document.cookie = n + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/" + d;
      });
    });
  }

  function hideBanner() {
    var b = document.getElementById("sx-consent-banner");
    if (b) b.style.display = "none";
  }
  function showBanner() {
    var b = document.getElementById("sx-consent-banner");
    if (b) b.style.display = "flex";
  }

  // Accepting only marks external content (YouTube) as generally allowed.
  // It must NOT start any video playback by itself - videos are always
  // started individually, by clicking their own preview.
  function accept() {
    setConsent("granted");
    hideBanner();
    consentUpdate(true);
    captureHerkunft();
    fillHerkunft();
    loadTawk();
  }
  function decline() {
    var before = getConsent();
    setConsent("denied");
    hideBanner();
    consentUpdate(false);
    clearHerkunft();
    if (before === "granted") deleteGoogleCookies();
  }

  function init() {
    var state = getConsent();
    if (state !== "granted" && state !== "denied") {
      showBanner();
    } else if (state === "granted") {
      captureHerkunft();
      fillHerkunft();
      loadTawk();
    }

    // Klick auf die Microsoft Bookings Terminbuchung als Ereignis fuer den Tag Manager
    document.addEventListener("click", function (e) {
      var t = e.target && e.target.closest ? e.target.closest('a[href*="outlook.office.com"], #sx-booking-load') : null;
      if (t) window.dataLayer.push({ event: "bookings_click", bookings_ort: window.location.pathname });
    });

    var a = document.getElementById("sx-consent-accept");
    var d = document.getElementById("sx-consent-decline");
    if (a) a.addEventListener("click", accept);
    if (d) d.addEventListener("click", decline);

    var facades = document.querySelectorAll(".yt-facade .yt-facade-inner");
    for (var i = 0; i < facades.length; i++) {
      facades[i].addEventListener("click", function () {
        activateVideo(this.closest(".yt-facade"));
      });
    }

    var manageLinks = document.querySelectorAll(".sx-consent-manage");
    for (var j = 0; j < manageLinks.length; j++) {
      manageLinks[j].addEventListener("click", function (e) {
        e.preventDefault();
        showBanner();
      });
    }
  }

  // Mobile nav: submenus (Einsatzbereiche, Systeme & Lösungen) are collapsed
  // by default on small screens and opened via a small toggle button, so the
  // parent link still navigates normally while the submenu stays tucked away
  // until the visitor asks for it.
  function initMobileSubmenus() {
    var groups = document.querySelectorAll("nav.main .has-submenu");
    for (var i = 0; i < groups.length; i++) {
      (function (group) {
        var submenu = group.querySelector(".submenu");
        if (!submenu || group.querySelector(".submenu-toggle")) return;
        var btn = document.createElement("button");
        btn.type = "button";
        btn.className = "submenu-toggle";
        btn.setAttribute("aria-label", "Untermenü ein-/ausklappen");
        submenu.insertAdjacentElement("beforebegin", btn);
        btn.addEventListener("click", function (e) {
          e.preventDefault();
          e.stopPropagation();
          group.classList.toggle("open");
        });
      })(groups[i]);
    }
  }

  // Microsoft Bookings widget (Kontaktseite): same click-to-load pattern as
  // YouTube - the iframe is only created once the visitor explicitly clicks
  // the button, since loading it immediately would contact Microsoft servers
  // without consent.
  // On small screens the embedded iframe often stays blank (mobile browsers,
  // especially Safari/iOS, block the third-party storage/session Bookings
  // needs inside a cross-site iframe). So on mobile we skip the iframe
  // entirely and just open the booking page in a new tab instead.
  function initBookingEmbed() {
    var container = document.getElementById("sx-booking-embed");
    var btn = document.getElementById("sx-booking-load");
    if (!container || !btn) return;
    var isMobile = window.matchMedia && window.matchMedia("(max-width: 900px)").matches;
    if (isMobile) {
      btn.textContent = "Termin buchen (öffnet in neuem Tab)";
    }
    btn.addEventListener("click", function () {
      var url = container.getAttribute("data-booking-url");
      if (!url) return;
      if (isMobile) {
        window.open(url, "_blank", "noopener");
        return;
      }
      var iframe = document.createElement("iframe");
      iframe.src = url;
      iframe.setAttribute("scrolling", "yes");
      iframe.title = "SapheraX Terminbuchung";
      container.innerHTML = "";
      container.appendChild(iframe);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
    document.addEventListener("DOMContentLoaded", initMobileSubmenus);
    document.addEventListener("DOMContentLoaded", initBookingEmbed);
  } else {
    init();
    initMobileSubmenus();
    initBookingEmbed();
  }
})();
