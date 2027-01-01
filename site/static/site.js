(function () {
  document.documentElement.classList.add("js");
  var menu = document.querySelector(".menu"), nav = document.querySelector(".nav");
  menu.addEventListener("click", function () {
    menu.setAttribute("aria-expanded", nav.classList.toggle("open"));
  });

  // photo viewer: every zoomable picture on the page, in order
  var links = [].slice.call(document.querySelectorAll("a[data-zoom]"));
  if (links.length && window.HTMLDialogElement) {
    var box = document.createElement("dialog"), at = 0, x0 = null;
    box.className = "viewer";
    box.setAttribute("aria-label", "Photo viewer");
    box.innerHTML = '<img alt=""><div class="bar"><button type="button" data-go="-1">Previous</button><output></output>' +
      '<button type="button" data-go="1">Next</button><button type="button" data-close>Close</button></div>';
    document.body.appendChild(box);
    var pic = box.querySelector("img");
    var show = function (i) {
      at = (i + links.length) % links.length;
      pic.src = links[at].href;
      pic.alt = links[at].querySelector("img").alt;
      var group = links[at].getAttribute("data-zoom");
      box.querySelector("output").textContent = (group ? group + ", " : "") + (at + 1) + " of " + links.length;
      new Image().src = links[(at + 1) % links.length].href;   // have the next one ready
    };
    links.forEach(function (a, i) {
      a.addEventListener("click", function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey) return;
        e.preventDefault(); show(i); box.showModal();
      });
    });
    box.addEventListener("click", function (e) {
      var go = e.target.getAttribute("data-go");
      if (go) show(at + Number(go));
      else if (e.target.hasAttribute("data-close") || e.target === box) box.close();
    });
    box.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight") show(at + 1);
      if (e.key === "ArrowLeft") show(at - 1);
    });
    box.addEventListener("touchstart", function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    box.addEventListener("touchend", function (e) {
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) show(at + (dx < 0 ? 1 : -1));
    });
    box.addEventListener("close", function () { links[at].focus(); });
  }

  // moving diagrams stand still for people who ask for less motion
  if (matchMedia("(prefers-reduced-motion:reduce)").matches)
    document.querySelectorAll("svg.loop").forEach(function (s) { s.pauseAnimations(); });

  // search page
  var list = document.getElementById("results");
  if (list) {
    var q = (new URLSearchParams(location.search).get("s") || "").trim(), status = document.getElementById("status");
    document.getElementById("s").value = q;
    if (!q) return;
    var words = q.toLowerCase().split(/\s+/);
    fetch("index.json").then(function (r) { return r.json(); }).then(function (docs) {
      var hits = docs.filter(function (d) {
        var hay = (d.title + " " + d.text).toLowerCase();
        return words.every(function (w) { return hay.indexOf(w) > -1; });
      });
      status.textContent = hits.length + (hits.length === 1 ? " result" : " results") + " for “" + q + "”";
      hits.forEach(function (d) {
        var li = document.createElement("li"), a = document.createElement("a"), p = document.createElement("p");
        var from = Math.max(0, d.text.toLowerCase().indexOf(words[0]) - 60);
        a.href = "../" + d.url; a.textContent = d.title;
        p.textContent = (from ? "…" : "") + d.text.slice(from, from + 200) + "…";
        li.append(a, p); list.append(li);
      });
    }).catch(function () { status.textContent = "Search could not load. Please reload the page."; });
  }
})();
