// Anonymous visit counts for the website, with GoatCounter (goatcounter.com): free for
// non-commercial sites, no cookies, nothing stored in the browser, and no way to follow
// one person around. Each screen someone opens sends one tiny request with only:
//   - which screen it was, with deck numbers taken out ("/quiz", "/new", "/settings" ...),
//     or which page, for pages outside the game ("/about", "/compare/stoat-vs-weasel") (0.16.1)
//   - the site the visitor came from, if any (for example a link on social media)
//   - the screen size (width, height and pixel density), so phones and laptops can be told apart
// GoatCounter also sees the browser's IP address and type, like any website, and uses them
// only to count unique visitors without storing them. See docs/12-website.md.
//
// Off until a GoatCounter code is filled in below. Never counts on your own computer
// (localhost), nor when the browser asks sites not to track it (Do Not Track / GPC).
window.IQ = window.IQ || {};

IQ.visits = (() => {
  // Your GoatCounter code: the "mysite" part of https://mysite.goatcounter.com.
  // Leave it empty ("") to turn counting off.
  const GOATCOUNTER_CODE = "second-nature";

  const LOCAL_HOSTS = ["localhost", "127.0.0.1", "::1", "[::1]", ""];

  function enabled() {
    if (!/^[a-z0-9-]+$/i.test(GOATCOUNTER_CODE)) return false;
    if (LOCAL_HOSTS.includes(location.hostname)) return false;
    if (navigator.doNotTrack === "1" || navigator.globalPrivacyControl) return false;
    return true;
  }

  // The page this script is on, relative to the site: "" or "index.html" for the game,
  // "about.html", "compare/stoat-vs-weasel.html" ... Worked out from where the script itself
  // was loaded (".../static/local/visits.js"), so it works on GitHub Pages and in /play/.
  const SCRIPT = document.currentScript && document.currentScript.src;
  function relativePage(href, scriptSrc) {
    const base = (scriptSrc || "").split("static/local/visits.js")[0];
    const path = (href || "").split("#")[0].split("?")[0];
    return base && path.startsWith(base) ? path.slice(base.length) : "";
  }

  // Pages outside the game: "about.html" -> "/about", "compare/" -> "/compare",
  // "compare/monarch-vs-viceroy.html" -> "/compare/monarch-vs-viceroy". The game -> null.
  function pageName(rel) {
    const name = (rel || "").replace(/(^|\/)index\.html$/, "$1").replace(/\.html$/, "").replace(/\/$/, "");
    return name ? "/" + name : null;
  }

  // "#/quiz/12" -> "/quiz", "#/deck/3/edit" -> "/deck/edit", "" -> "/"
  function screenName(hash) {
    const path = (hash || "").replace(/^#/, "").split("?")[0].replace(/\/\d+/g, "");
    return path && path !== "/" ? path : "/";
  }

  // Screen size as GoatCounter's own script sends it: "width,height,pixel ratio" (0.9.8).
  function screenSize() {
    const s = window.screen || {};
    return [s.width || 0, s.height || 0, window.devicePixelRatio || 1].join(",");
  }

  function countUrl(code, screen, referrer) {
    let url = `https://${code}.goatcounter.com/count?p=${encodeURIComponent(screen)}&s=${encodeURIComponent(screenSize())}`;
    // Only where the visitor came from on their first screen, and never this site itself.
    if (referrer && !referrer.startsWith(location.origin)) url += `&r=${encodeURIComponent(referrer)}`;
    return url + `&rnd=${Math.random().toString(36).slice(2)}`;    // stops the browser reusing a cached answer
  }

  let last = null, first = true;
  function count() {
    if (!enabled()) return;
    const screen = pageName(relativePage(location.href, SCRIPT)) || screenName(location.hash);
    if (screen === last) return;           // the same screen again (for example the next question)
    last = screen;
    new Image().src = countUrl(GOATCOUNTER_CODE, screen, first ? document.referrer : "");
    first = false;
  }

  window.addEventListener("hashchange", count);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", count);
  else count();

  return { enabled, screenName, pageName, relativePage, countUrl };
})();
