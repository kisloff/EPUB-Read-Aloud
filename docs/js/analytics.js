// Site analytics: Cloudflare Web Analytics, Google Analytics and Amplitude, the "Agents1440 Website" project: one for the whole site, apart from the
// apps' projects. `product` tells the products apart. Web events start with `site_`, except the page
// view, which has Amplitude's standard name. No cookies in Europe. Never add this to /success: its
// address carries license keys.
(function () {
  "use strict";
  // Global Privacy Control, Do Not Track and automated browsers are not counted.
  if (navigator.globalPrivacyControl || navigator.doNotTrack === "1" || navigator.webdriver) return;

  // Cloudflare Web Analytics: page views and load speed, no cookies. The token is public and
  // belongs to this domain. Loaded from here so that the opt-outs above cover it too.
  if (location.hostname === "epub-read-aloud.agents1440.com") {
    var beacon = document.createElement("script");
    beacon.type = "module";
    beacon.src = "https://static.cloudflareinsights.com/beacon.min.js";
    beacon.setAttribute("data-cf-beacon", '{"token": "4a1bdf2538ce48beb2276e471e473a03"}');
    document.head.appendChild(beacon);
  }

  var amplitude = window.amplitude;
  if (!amplitude) return;

  // Storing an id needs consent in Europe: there, and wherever the place is unknown, nothing is
  // stored in the browser and each page view counts as a new visitor.
  var zone = "";
  try { zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  var storesNothing = !/^(Africa|America|Antarctica|Asia|Atlantic|Australia|Indian|Pacific)\//.test(zone) ||
    /^(Atlantic\/(Reykjavik|Canary|Madeira|Azores|Faroe|Faeroe)|Asia\/(Nicosia|Famagusta)|Africa\/Ceuta|America\/(Cayenne|Guadeloupe|Martinique|Marigot|St_Barthelemy)|Indian\/(Reunion|Mayotte))$/.test(zone);

  // Google Analytics. It sets cookies, so it is only loaded outside Europe; the opt-outs above
  // cover it too.
  if (!storesNothing && location.hostname === "epub-read-aloud.agents1440.com") {
    window.dataLayer = window.dataLayer || [];
    var gtag = function () { window.dataLayer.push(arguments); };
    gtag("js", new Date());
    gtag("config", "G-0339DLC26V");
    var googleTag = document.createElement("script");
    googleTag.async = true;
    googleTag.src = "https://www.googletagmanager.com/gtag/js?id=G-0339DLC26V";
    document.head.appendChild(googleTag);
  }

  var options = {
    serverZone: "US",
    autocapture: false,
    fetchRemoteConfig: false,
    enableDiagnostics: false,
    identityStorage: storesNothing ? "none" : "localStorage",
    flushIntervalMillis: 500
  };
  if (storesNothing) {
    // Our relay swaps the id for one that holds for a day, so that a visitor counts once, and keeps
    // the IP address from Amplitude (RoboReader/Server/site-analytics-worker).
    options.serverUrl = "https://agents1440-site-analytics.agents1440.workers.dev/2/httpapi";
    // A storage that says it is off: the SDK keeps unsent events in memory instead.
    options.storageProvider = {
      isEnabled: function () { return Promise.resolve(false); },
      get: function () { return Promise.resolve(undefined); },
      getRaw: function () { return Promise.resolve(undefined); },
      set: function () { return Promise.resolve(); },
      remove: function () { return Promise.resolve(); },
      reset: function () { return Promise.resolve(); }
    };
  }
  amplitude.init("6f8ee1a1313603cf95bc979768475994", options);

  var common = {
    environment: location.hostname === "epub-read-aloud.agents1440.com" ? "production" : "test",
    source: "website",
    product: "epub_read_aloud",
    page_path: location.pathname
  };
  function track(name, properties) {
    amplitude.track(name, Object.assign({}, common, properties));
  }

  // Page view, with where the visitor came from.
  var view = {
    "[Amplitude] Page Domain": location.hostname,
    "[Amplitude] Page Location": location.origin + location.pathname,
    "[Amplitude] Page Path": location.pathname,
    "[Amplitude] Page Title": document.title
  };
  var query = new URLSearchParams(location.search);
  ["utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"].forEach(function (name) {
    if (query.get(name)) view[name] = query.get(name);
  });
  try {
    var from = new URL(document.referrer);
    if (from.hostname !== location.hostname) {
      view.referrer = from.origin + from.pathname;
      view.referring_domain = from.hostname;
    }
  } catch (e) {}
  track("[Amplitude] Page Viewed", view);

  // Clicks: downloads, email, links.
  function placement(link) {
    if (link.closest("header")) return "header";
    if (link.closest("footer")) return "footer";
    if (link.closest(".hero")) return "hero";
    var section = link.closest("section[id]");
    return section ? section.id : "page";
  }
  function clicked(event) {
    var link = event.target.closest && event.target.closest("a[href]");
    if (!link || (event.type === "auxclick" && event.button !== 1)) return;
    // The file name says which build was taken: <name>-<version>-<build>.<dmg|apk>.
    var download = /\/((?:PDF-)?EPUB-Read-Aloud-([\d.]+)-(\d+)\.(dmg|apk))$/.exec(link.pathname || "");
    if (download) {
      var platform = download[4] === "dmg" ? "mac" : "android";
      track("site_download_clicked", {
        target_platform: platform,
        artifact_version: download[2],
        artifact_build: download[3],
        artifact: platform + " " + download[2] + " (" + download[3] + ")",
        file_name: download[1],
        placement: placement(link)
      });
    } else if (link.protocol === "mailto:") {
      track("site_email_clicked", { placement: placement(link) });
    } else if (/^https?:$/.test(link.protocol)) {
      track("site_link_clicked", {
        link: link.hostname === location.hostname ? link.pathname + link.hash : link.origin + link.pathname,
        placement: placement(link)
      });
    }
  }
  document.addEventListener("click", clicked);
  document.addEventListener("auxclick", clicked);

  // Sections reached on the home page, once each per page view.
  if ("IntersectionObserver" in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        observer.unobserve(entry.target);
        track("site_section_viewed", { section: entry.target.id });
      });
    }, { rootMargin: "0px 0px -30% 0px" });
    document.querySelectorAll("section[id]").forEach(function (section) { observer.observe(section); });
  }

  // How far down the page, once per mark.
  var marks = [25, 50, 75, 100];
  function scrolled() {
    var page = document.documentElement;
    var reach = page.scrollHeight - innerHeight;
    if (reach < 200) return;
    var percent = (window.scrollY / reach) * 100;
    while (marks.length && percent >= marks[0] - 1) track("site_scrolled", { depth_percent: marks.shift() });
  }
  addEventListener("scroll", scrolled, { passive: true });

  addEventListener("pagehide", function () {
    amplitude.setTransport("beacon");
    amplitude.flush();
  });
})();
