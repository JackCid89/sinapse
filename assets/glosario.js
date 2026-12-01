/* SINAPSE · glosario.js — definiciones en contexto.
   Cada <a class="term" href="#def-…"> apunta a una entrada del glosario del
   número. Con JS, el clic abre la definición en una ventana junto al término;
   sin JS, el enlace baja al glosario. Sin dependencias. */
(function () {
  "use strict";
  var terms = document.querySelectorAll('a.term[href^="#def-"]');
  if (!terms.length) return;

  var EN = (document.documentElement.lang || "es").slice(0, 2) === "en";
  var T = EN
    ? { close: "Close", more: "See the full glossary" }
    : { close: "Cerrar", more: "Ver el glosario completo" };
  var pop = null, current = null;

  function build() {
    pop = document.createElement("div");
    pop.className = "term-pop";
    pop.setAttribute("role", "dialog");
    pop.setAttribute("aria-modal", "false");
    pop.setAttribute("aria-labelledby", "term-pop-t");
    pop.tabIndex = -1;
    pop.hidden = true;

    var x = document.createElement("button");
    x.type = "button";
    x.className = "term-pop-x";
    x.setAttribute("aria-label", T.close);
    x.textContent = "×";
    var t = document.createElement("p");
    t.className = "term-pop-t";
    t.id = "term-pop-t";
    var d = document.createElement("p");
    d.className = "term-pop-d";
    var more = document.createElement("a");
    more.className = "term-pop-more";
    more.href = "#glosario";
    more.textContent = T.more;

    pop.appendChild(x); pop.appendChild(t); pop.appendChild(d); pop.appendChild(more);
    document.body.appendChild(pop);
    x.addEventListener("click", function () { close(true); });
    more.addEventListener("click", function () { close(false); });
  }

  function place(a) {
    if (window.innerWidth <= 560) {          // móvil: hoja fija abajo
      pop.classList.add("sheet");
      pop.style.left = pop.style.top = "";
      return;
    }
    pop.classList.remove("sheet");
    var r = a.getBoundingClientRect(), w = pop.offsetWidth, h = pop.offsetHeight, m = 12;
    var left = Math.min(Math.max(m, r.left + r.width / 2 - w / 2), window.innerWidth - w - m);
    var below = r.bottom + 8;
    var top = (below + h > window.innerHeight - m && r.top - h - 8 > m) ? r.top - h - 8 : below;
    pop.style.left = (left + window.scrollX) + "px";
    pop.style.top = (top + window.scrollY) + "px";
  }

  function open(a) {
    var item = document.getElementById(a.getAttribute("href").slice(1));
    var dt = item && item.querySelector("dt"), dd = item && item.querySelector("dd");
    if (!dt || !dd) return false;            // sin entrada: se comporta como enlace normal
    if (!pop) build();
    if (current) current.setAttribute("aria-expanded", "false");
    pop.querySelector(".term-pop-t").textContent = dt.textContent;
    pop.querySelector(".term-pop-d").innerHTML = dd.innerHTML;
    pop.hidden = false;
    place(a);
    current = a;
    a.setAttribute("aria-expanded", "true");
    pop.focus({ preventScroll: true });
    return true;
  }

  function close(refocus) {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (current) {
      current.setAttribute("aria-expanded", "false");
      if (refocus) current.focus({ preventScroll: true });
    }
    current = null;
  }

  terms.forEach(function (a) {
    a.setAttribute("aria-haspopup", "dialog");
    a.setAttribute("aria-expanded", "false");
    a.addEventListener("click", function (ev) {
      if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      if (current === a) { ev.preventDefault(); close(true); return; }
      if (open(a)) ev.preventDefault();
    });
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") close(true);
  });
  document.addEventListener("click", function (ev) {
    if (!pop || pop.hidden) return;
    if (pop.contains(ev.target) || (ev.target.closest && ev.target.closest("a.term"))) return;
    close(false);
  });
  window.addEventListener("resize", function () { if (current) place(current); });
})();
