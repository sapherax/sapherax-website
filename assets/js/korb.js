/* Anfragekorb: Modelle merken (nur im Browser des Besuchers, localStorage),
   Zähler am Button im Kopf, Vorbelegung im Fragebogen der Terminseite.
   Es wird nichts übertragen, bis der Besucher das Formular selbst absendet. */
(function () {
  var KEY = "sxAnfrage";

  function load() {
    try {
      var v = JSON.parse(window.localStorage.getItem(KEY) || "[]");
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }
  function save(list) {
    try { window.localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* privates Fenster o. ä. */ }
  }

  function updateCounter() {
    var n = load().length;
    var btn = document.querySelector("header.site .btn-primary");
    if (!btn) return;
    var badge = btn.querySelector(".korb-count");
    if (!n) { if (badge) badge.remove(); btn.removeAttribute("title"); return; }
    if (!badge) {
      badge = document.createElement("span");
      badge.className = "korb-count";
      btn.appendChild(badge);
    }
    badge.textContent = n;
    btn.setAttribute("title", n === 1 ? "1 Modell gemerkt" : n + " Modelle gemerkt");
  }

  function updateButtons() {
    var list = load();
    Array.prototype.forEach.call(document.querySelectorAll("[data-korb-add]"), function (b) {
      var name = b.getAttribute("data-korb-name");
      var on = list.indexOf(name) > -1;
      b.hidden = false;
      b.classList.toggle("is-added", on);
      b.textContent = on ? "In der Anfrage gemerkt ✓" : "Zur Anfrage hinzufügen";
      b.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  document.addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-korb-add]") : null;
    if (!b) return;
    var name = b.getAttribute("data-korb-name");
    var list = load();
    var i = list.indexOf(name);
    if (i > -1) list.splice(i, 1); else list.push(name);
    save(list);
    updateButtons();
    updateCounter();
  });

  // Terminseite: gemerkte Modelle im Fragebogen ankreuzen
  function prefill() {
    var form = document.getElementById("quizForm");
    if (!form) return;
    var list = load();
    var params = new URLSearchParams(window.location.search);
    var p = params.get("modell");
    if (p && list.indexOf(p) < 0) list.push(p);
    list.forEach(function (name) {
      var box = form.querySelector('input[name="Modelle"][value="' + name.replace(/"/g, "") + '"]');
      if (box) box.checked = true;
    });
  }

  updateButtons();
  updateCounter();
  prefill();
})();
