(function () {
  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem("contest-theme", theme);
    } catch (e) {}
    var btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.textContent = theme === "dark" ? "لایت" : "دارک";
    }
  }

  var current =
    document.documentElement.getAttribute("data-theme") ||
    (function () {
      try {
        return localStorage.getItem("contest-theme") || "light";
      } catch (e) {
        return "light";
      }
    })();
  applyTheme(current === "dark" ? "dark" : "light");

  var toggle = document.getElementById("theme-toggle");
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next =
        document.documentElement.getAttribute("data-theme") === "dark"
          ? "light"
          : "dark";
      applyTheme(next);
    });
  }

  var el = document.getElementById("contest-timer");
  if (!el) return;

  var seconds = Number(el.dataset.seconds || 0);
  var state = el.dataset.state || "running";

  function format(sec) {
    var s = Math.max(0, sec | 0);
    var h = String(Math.floor(s / 3600)).padStart(2, "0");
    var m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
    var r = String(s % 60).padStart(2, "0");
    return h + ":" + m + ":" + r;
  }

  function render() {
    if (state !== "running" || seconds <= 0) {
      el.textContent = "پایان مسابقه";
      el.classList.add("ended");
      return false;
    }
    el.textContent = format(seconds);
    return true;
  }

  if (!render()) return;
  setInterval(function () {
    seconds -= 1;
    render();
  }, 1000);
})();
