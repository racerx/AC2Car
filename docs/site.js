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

  // moving drawings: run only while on screen, with a pause button, and wait for Play if the visitor prefers less motion
  var play = function (drawing, button, draw, time) {
    var last = null, seen = true, playing = !matchMedia("(prefers-reduced-motion:reduce)").matches;
    var tick = function (now) {
      if (!playing || !seen) { last = null; return; }
      if (last !== null) time += Math.min(now - last, 100);
      last = now; draw(time); requestAnimationFrame(tick);
    };
    var label = function () { button.textContent = playing ? "Pause" : "Play"; };
    button.hidden = false; label();
    button.addEventListener("click", function () { playing = !playing; label(); if (playing && last === null) requestAnimationFrame(tick); });
    if (window.IntersectionObserver) new IntersectionObserver(function (e) {
      var was = seen; seen = e[e.length - 1].isIntersecting;
      if (seen && !was && playing && last === null) requestAnimationFrame(tick);
    }).observe(drawing);
    if (playing) requestAnimationFrame(tick);
  };

  // the AC wave from the transformer, past two triggers, to the cars in one lane (drawn by tools/powerpath.py)
  document.querySelectorAll(".power").forEach(function (power) {
    var LONG = +power.getAttribute("data-wave"), HIGH = +power.getAttribute("data-height"), shapes = [];
    var slot = power.getAttribute("data-slot").split(" ").map(function (p) { return p.split(",").map(Number); }), n = slot.length, start = +power.getAttribute("data-start");
    var LOOP = 13000, pulls = { a: [500, 9000], b: [2700, 11200] }, say = power.parentNode.querySelector(".call p");
    power.querySelectorAll(".wave").forEach(function (g) {
      var wire = g.getAttribute("data-wire").split(" ").map(function (p) { return p.split(",").map(Number); });
      var back = wire.map(function (p) { return p[0].toFixed(1) + " " + p[1].toFixed(1); }).reverse().join("L");
      g.querySelectorAll("path").forEach(function (path) { shapes.push({ path: path, side: +path.getAttribute("data-side"), who: path.getAttribute("data-who"), wire: wire, back: back }); });
    });
    var round = shapes[shapes.length - 1].wire, turn = (round[round.length - 1][4] - start) / n;   // how far the wave moves on at each step of the slot
    var ease = function (x) { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
    var pull = function (who, t) { return ease((t - pulls[who][0]) / 350) - ease((t - pulls[who][1]) / 350); };
    // how far each car has gone: it speeds up and coasts a little after the trigger moves
    var gone = {};
    Object.keys(pulls).forEach(function (who) {
      gone[who] = [0];
      for (var i = 0; i < LOOP / 20; i++) { var t = i * 20; gone[who].push(gone[who][i] + (ease((t - pulls[who][0]) / 900) - ease((t - pulls[who][1]) / 900))); }
    });
    var SPEED = n / gone.a[LOOP / 20];          // each car does one lap in every loop
    var half = function (side, time, s) { return Math.max(0, side * Math.sin(2 * Math.PI * (time / 1000 - s / LONG))); };
    power.drawAt = function (time) {
      var t = time % LOOP, on = { "": 1, a: pull("a", t), b: pull("b", t) };
      shapes.forEach(function (s) {
        var high = HIGH * s.side * on[s.who];
        s.path.setAttribute("d", high ? "M" + s.wire.map(function (p) {
          var v = half(s.side, time, p[4]) * high;
          return (p[0] + p[2] * v).toFixed(1) + " " + (p[1] + p[3] * v).toFixed(1);
        }).join("L") + "L" + s.back + "Z" : "M0 0");
      });
      power.querySelectorAll(".trigger").forEach(function (g) { g.setAttribute("transform", "rotate(" + (46 * on[g.getAttribute("data-who")]).toFixed(1) + " 385 420)"); });
      power.querySelectorAll(".racer").forEach(function (car) {
        var who = car.getAttribute("data-who"), i = t / 20, k = Math.floor(i), d = gone[who][k] + (gone[who][k + 1] - gone[who][k]) * (i - k);
        var x = ((who === "a" ? 0.75 : 0.25) * n + d * SPEED) % n, j = Math.floor(x), f = x - j, p = slot[j], q = slot[(j + 1) % n], a = slot[(j + n - 4) % n], b = slot[(j + 5) % n];
        var angle = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
        car.setAttribute("transform", "translate(" + (p[0] + (q[0] - p[0]) * f).toFixed(1) + " " + (p[1] + (q[1] - p[1]) * f).toFixed(1) + ") rotate(" + angle.toFixed(1) + ") scale(.82)");
        car.querySelector("text").setAttribute("transform", "translate(-14 0) rotate(" + (-angle).toFixed(1) + ")");
        car.querySelector(".glow").setAttribute("opacity", (0.75 * on[who] * half(who === "a" ? 1 : -1, time, start + x * turn)).toFixed(2));
      });
      var text = on.a > 0.5 ? (on.b > 0.5 ? "Both drivers pull their triggers, so each car runs on its own half." : "Driver 1A pulls the trigger. Only the orange half flows, and only car 1A moves.")
        : on.b > 0.5 ? "Driver 1B pulls the trigger. Only the blue half flows, and only car 1B moves." : "Both triggers are released. Nothing flows, and both cars stop.";
      if (say.textContent !== text) say.textContent = text;
    };
    power.drawAt(5000);
    play(power, power.parentNode.querySelector(".call button"), power.drawAt, 5000);
  });

  // four cars on a small road course (drawn by tools/racetrack.py)
  // Every lap the leader holds up the second car in the driving lane (on the
  // right), and the other two go by in the passing lane. The order changes each lap and is back where it began after four.
  document.querySelectorAll(".race").forEach(function (race) {
    var LAP = 13000, GAP = 0.036, slots = {}, cars = {}, n = 0;
    race.querySelectorAll(".slot").forEach(function (p) {
      slots[p.getAttribute("data-way")] = p.getAttribute("d").slice(1, -1).split("L").map(function (q) { return q.split(" ").map(Number); });
      n = slots[p.getAttribute("data-way")].length;
    });
    race.querySelectorAll(".car").forEach(function (c) { cars[c.getAttribute("data-name")] = c; });
    var low = race.querySelector(".low"), high = race.querySelector(".high"), box = race.closest("section"), say = box.querySelector(".call p"), button = box.querySelector(".call button");
    var over = race.getAttribute("data-over").split(",").map(Number);
    var orders = [["Yellow", "Blue", "Green", "Orange"]];
    for (var k = 0; k < 3; k++) orders.push([orders[k][2], orders[k][0], orders[k][3], orders[k][1]]);
    var ease = function (u, a, b) { var t = Math.min(1, Math.max(0, (u - a) / (b - a))); return t * t * (3 - 2 * t); };
    // how far each place in the order is from the front of the pack, in gaps
    var place = [
      function (u) { return -ease(u, 0.25, 0.8); },
      function (u) { return -1 - ease(u, 0.25, 0.8) + 0.2 * ease(u, 0.15, 0.3) * (1 - ease(u, 0.58, 0.72)) - ease(u, 0.62, 0.85); },
      function (u) { return -2 + 2 * ease(u, 0.2, 0.7); },
      function (u) { return -3 + ease(u, 0.25, 0.7); }
    ];
    var at = function (ps, x) {
      x = (x % n + n) % n;
      var i = Math.floor(x), f = x - i, a = ps[i], b = ps[(i + 1) % n];
      return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
    };
    var draw = function (time) {
      var lap = Math.floor(time / LAP) % 4, u = time % LAP / LAP, order = orders[lap];
      order.forEach(function (name, i) {
        var s = u + GAP * place[i](u), now = lap, was = i;
        if (s < 0) { now = (lap + 3) % 4; was = orders[now].indexOf(name); }   // still finishing the last lap
        var left = was > 1, car = cars[name];
        var ps = slots[car.getAttribute("data-lane") + (left ? "L" : "R")], x = s * n;
        var p = at(ps, x), a = at(ps, x - 2), b = at(ps, x + 2), on = (x + n) % n;
        car.setAttribute("transform", "translate(" + p[0].toFixed(1) + " " + p[1].toFixed(1) + ") rotate(" + (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI).toFixed(1) + ")");
        // go on top before the nose reaches the bridge, and stay there until the tail is off it
        var layer = on > over[0] - 6 && on < over[1] + 6 ? high : low;
        if (car.parentNode !== layer) layer.appendChild(car);
      });
      var text = u < 0.28 ? order[0] + " and " + order[1] + " go back to the driving lane. " + order[2] + " and " + order[3] + " hold their buttons for the passing lane."
        : u < 0.8 ? order[1] + " is stuck behind " + order[0] + " in the driving lane, so " + order[2] + " and " + order[3] + " go by in the passing lane."
        : order[2] + " reaches the lane changer first. Everyone goes back to the driving lane unless they hold the button.";
      if (say.textContent !== text) say.textContent = text;
    };
    race.drawAt = draw;
    play(race, button, draw, LAP * 0.1);
  });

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
