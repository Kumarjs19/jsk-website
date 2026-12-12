/* JSK Technologies - menu and contact form. No inline handlers, so CSP can block inline script. */
(function () {
  "use strict";

  // Mobile menu: one button opens every link
  var btn = document.getElementById("menu-btn");
  var nav = document.getElementById("site-nav");
  if (btn && nav) {
    btn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      btn.textContent = open ? "Close" : "Menu";
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) {
        nav.classList.remove("open");
        btn.setAttribute("aria-expanded", "false");
        btn.textContent = "Menu";
        btn.focus();
      }
    });
  }

  // Contact form: send through the form service, fall back to a plain email link on failure
  var form = document.getElementById("enquiry-form");
  if (!form) return;
  var status = document.getElementById("form-status");
  var submit = form.querySelector("button[type=submit]");
  var mailto = form.getAttribute("data-mailto") || "";

  // Pre-select the topic from the link, e.g. /contact/?topic=wafer-slicing
  var params = new URLSearchParams(window.location.search);
  var topic = params.get("topic");
  var select = form.querySelector("select[name=topic]");
  if (topic && select) {
    for (var i = 0; i < select.options.length; i++) {
      if (select.options[i].value === topic) { select.selectedIndex = i; break; }
    }
  }

  function show(kind, html) {
    status.hidden = false;
    status.className = "form-status " + kind;
    status.innerHTML = html;
    status.focus();
  }

  form.addEventListener("submit", function (e) {
    var key = form.querySelector("input[name=access_key]");
    if (!window.fetch || !key || !key.value || key.value.indexOf("YOUR_") === 0) { return; } // plain form post
    e.preventDefault();
    // Honeypot filled in: pretend success, send nothing
    var bot = form.querySelector("input[name=botcheck]");
    if (bot && bot.checked) { show("ok", "Thank you. We will reply soon."); return; }

    submit.disabled = true;
    var original = submit.textContent;
    submit.textContent = "Sending...";
    fetch(form.action, { method: "POST", headers: { Accept: "application/json" }, body: new FormData(form) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok && j.success, j: j }; }); })
      .then(function (res) {
        if (res.ok) {
          form.reset();
          show("ok", "Thank you. Your enquiry has been sent and we will reply by email.");
        } else { throw new Error("rejected"); }
      })
      .catch(function () {
        var link = mailto ? ' You can also email us directly at <a href="mailto:' + mailto + '">' + mailto + "</a>." : "";
        show("err", "Sorry, the message could not be sent." + link);
      })
      .then(function () { submit.disabled = false; submit.textContent = original; });
  });
})();
