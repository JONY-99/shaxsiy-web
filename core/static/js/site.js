(function () {
  var d = document, r = d.documentElement, B = d.body;
  function $(id) { return d.getElementById(id); }

  // dark / light
  var th = $("theme");
  if (th) th.addEventListener("click", function () {
    var cur = r.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    var next = cur === "dark" ? "light" : "dark";
    r.dataset.theme = next;
    try { localStorage.setItem("theme", next); } catch (e) {}
  });

  // mobil menyu
  var bg = $("burger"), nav = $("nav");
  if (bg) bg.addEventListener("click", function () { nav.classList.toggle("open"); });
  if (nav) nav.addEventListener("click", function (e) { if (e.target.tagName === "A") nav.classList.remove("open"); });

  // paydo bo'lish animatsiyasi
  var els = d.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
    }, { threshold: 0.12 });
    els.forEach(function (e) { io.observe(e); });
  } else els.forEach(function (e) { e.classList.add("in"); });

  // xizmatdan buyurtma: select'ni oldindan tanlash
  d.querySelectorAll("[data-service]").forEach(function (a) {
    a.addEventListener("click", function () { var s = $("f-service"); if (s) s.value = a.dataset.service; });
  });

  // buyurtma formasi
  var f = $("order-form"), note = $("form-note");
  if (f) f.addEventListener("submit", function (e) {
    e.preventDefault();
    var fd = new FormData(f), body = {};
    fd.forEach(function (v, k) { body[k] = v; });
    body.service = body.service ? parseInt(body.service, 10) : null;
    body.lang = B.dataset.lang;
    if (!body.phone && !body.telegram && !body.email) { note.className = "note err"; note.textContent = B.dataset.err; return; }
    fetch("/api/orders/", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (res) {
        if (!res.ok) throw new Error();
        note.className = "note ok"; note.textContent = B.dataset.ok; f.reset();
      })
      .catch(function () { note.className = "note err"; note.textContent = B.dataset.err; });
  });

  // rozilik va anonim statistika
  var c = null;
  try { c = localStorage.getItem("consent"); } catch (e) {}
  var box = $("consent");
  function track() {
    if (B.dataset.track !== "1") return;
    try {
      fetch("/api/track/", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: location.pathname }) });
    } catch (e) {}
  }
  function choose(v) {
    try { localStorage.setItem("consent", v); } catch (e) {}
    box.hidden = true;
    if (v === "yes") track();
  }
  if (c === "yes") track();
  else if (!c && box && B.dataset.track === "1") {
    box.hidden = false;
    $("c-yes").onclick = function () { choose("yes"); };
    $("c-no").onclick = function () { choose("no"); };
  }
})();
