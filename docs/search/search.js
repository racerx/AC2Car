(function () {
  var q = (new URLSearchParams(location.search).get("s") || "").trim();
  var status = document.getElementById("search-status");
  var list = document.getElementById("search-results");
  if (!q) { status.textContent = "Type a word in the search box above."; return; }
  var words = q.toLowerCase().split(/\s+/);
  status.textContent = "Searching...";
  fetch("index.json").then(function (r) { return r.json(); }).then(function (docs) {
    var hits = docs.filter(function (d) {
      var hay = (d.title + " " + d.text).toLowerCase();
      return words.every(function (w) { return hay.indexOf(w) !== -1; });
    });
    status.textContent = hits.length + " result" + (hits.length === 1 ? "" : "s") + " for \"" + q + "\"";
    hits.forEach(function (d) {
      var li = document.createElement("li"), a = document.createElement("a"), p = document.createElement("p");
      var at = Math.max(0, d.text.toLowerCase().indexOf(words[0]) - 60);
      a.href = "../" + d.url; a.textContent = d.title;
      p.textContent = (at ? "..." : "") + d.text.slice(at, at + 200) + "...";
      li.appendChild(a); li.appendChild(p); list.appendChild(li);
    });
  }).catch(function () { status.textContent = "Search is not available right now."; });
})();
