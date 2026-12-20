/* Pagina de inicio de Mapache. Licencia MPL 2.0: https://mozilla.org/MPL/2.0/ */
"use strict";
{
  const es = Services.locale.appLocaleAsBCP47.startsWith("es");
  const T = es
    ? { dia: "Buenos días", tarde: "Buenas tardes", noche: "Buenas noches", buscar: "Busca o escribe una dirección", privada: "Ventana privada" }
    : { dia: "Good morning", tarde: "Good afternoon", noche: "Good evening", buscar: "Search or enter an address", privada: "Private window" };
  const ACCESOS = [
    { nombre: "FLUX", url: "https://fluxplayable.com/app", icono: "flux" },
    { nombre: "TuttiFrutti", url: "https://tuttifrutti.app/", icono: "tuttifrutti" },
  ];
  const H = (tag, clase, texto) => {
    const e = document.createElementNS("http://www.w3.org/1999/xhtml", tag);
    if (clase) e.className = clase;
    if (texto) e.textContent = texto;
    return e;
  };

  function abrir(url) {
    const { host } = new URL(url);
    // Si ya esta fijado en la barra lateral, se usa esa pestana
    const fijada = gBrowser.tabs.find(
      t => t.hasAttribute("zen-essential") && gBrowser.getBrowserForTab(t)?.currentURI?.asciiHost === host
    );
    if (fijada) gBrowser.selectedTab = fijada;
    else openTrustedLinkIn(url, "tab");
  }

  function montar() {
    const caja = document.getElementById("tabbrowser-tabbox");
    if (!caja || document.getElementById("mapache-inicio")) return;
    const raiz = H("div");
    raiz.id = "mapache-inicio";
    const logo = H("img", "mi-logo");
    logo.src = "chrome://branding/content/about-logo.svg";
    logo.alt = "";
    const saludo = H("h1"), fecha = H("p");
    const buscar = H("button", "mi-buscar", T.buscar);
    buscar.addEventListener("click", () => BrowserCommands.openTab()); // abre la barra flotante, como «Nueva pestaña»
    const accesos = H("div", "mi-accesos");
    for (const a of ACCESOS) {
      const b = H("button", "mi-acceso");
      const i = H("img");
      i.src = `chrome://browser/content/zen-images/favicons/${a.icono}.svg`;
      i.alt = "";
      b.append(i, H("span", "", a.nombre));
      b.addEventListener("click", () => abrir(a.url));
      accesos.append(b);
    }
    raiz.append(logo, saludo, fecha, buscar, accesos);
    caja.append(raiz);

    const privada = PrivateBrowsingUtils.isWindowPrivate(window);
    const poner = () => {
      const ahora = new Date(), h = ahora.getHours();
      saludo.textContent = privada ? T.privada : h >= 6 && h < 13 ? T.dia : h >= 13 && h < 21 ? T.tarde : T.noche;
      fecha.textContent = ahora.toLocaleDateString(Services.locale.appLocaleAsBCP47, { weekday: "long", day: "numeric", month: "long" });
    };
    poner();
    new MutationObserver(poner).observe(document.documentElement, { attributeFilter: ["zen-has-empty-tab"] });
    window.addEventListener("focus", poner);
  }
  window.addEventListener("load", montar, { once: true });
}
