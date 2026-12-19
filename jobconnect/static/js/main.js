(function () {
  const csrf = (document.querySelector('meta[name="csrf-token"]') || {}).content || "";

  // page loader
  window.addEventListener("load", () => {
    const l = document.getElementById("page-loader");
    if (l) l.classList.add("hide");
  });
  window.addEventListener("pageshow", () => {
    const l = document.getElementById("page-loader");
    if (l) l.classList.add("hide");
  });

  // toasts
  const icons = { success: "fa-circle-check", danger: "fa-circle-xmark", warning: "fa-triangle-exclamation", info: "fa-circle-info" };
  window.showToast = function (message, type) {
    type = type || "info";
    const wrap = document.getElementById("toast-wrap");
    const el = document.createElement("div");
    el.className = "toast toast-jc " + type;
    el.setAttribute("role", "alert");
    el.innerHTML = '<div class="toast-body"><i class="fa-solid ' + (icons[type] || icons.info) + '"></i><span class="flex-grow-1"></span><button type="button" class="btn-close btn-close-sm" data-bs-dismiss="toast"></button></div>';
    el.querySelector("span").textContent = message;
    wrap.appendChild(el);
    new bootstrap.Toast(el, { delay: 4500 }).show();
    el.addEventListener("hidden.bs.toast", () => el.remove());
  };
  document.querySelectorAll("#toast-wrap .toast").forEach(t => new bootstrap.Toast(t, { delay: 4500 }).show());

  // confirm dialogs + button loading state
  document.addEventListener("submit", function (e) {
    const form = e.target;
    const msg = form.getAttribute("data-confirm");
    if (msg && !confirm(msg)) { e.preventDefault(); return; }
    if (form.classList.contains("save-form") || e.defaultPrevented) return;
    const btn = form.querySelector('button[type="submit"], button:not([type])');
    if (btn && !btn.classList.contains("btn-icon")) setTimeout(() => btn.classList.add("loading"), 0);
  });

  // AJAX bookmark toggle
  document.addEventListener("submit", function (e) {
    const form = e.target;
    if (!form.classList.contains("save-form")) return;
    e.preventDefault();
    fetch(form.action, {
      method: "POST",
      headers: { "X-CSRFToken": csrf, "X-Requested-With": "fetch" },
      body: new FormData(form),
    }).then(r => r.json()).then(d => {
      const btn = form.querySelector("button");
      const i = btn.querySelector("i");
      btn.classList.toggle("saved", d.saved);
      i.className = (d.saved ? "fa-solid" : "fa-regular") + " fa-bookmark";
      showToast(d.message, d.saved ? "success" : "info");
      if (!d.saved && form.dataset.removeCard) {
        const card = form.closest(".job-col");
        if (card) card.remove();
      }
    }).catch(() => showToast("Could not update saved jobs. Please try again.", "danger"));
  });

  // animated counters
  const counters = document.querySelectorAll(".counter");
  if (counters.length) {
    const io = new IntersectionObserver(entries => {
      entries.forEach(en => {
        if (!en.isIntersecting) return;
        const el = en.target, target = +el.dataset.target, start = performance.now();
        (function tick(now) {
          const p = Math.min((now - start) / 1200, 1);
          el.textContent = Math.floor(target * (1 - Math.pow(1 - p, 3))).toLocaleString();
          if (p < 1) requestAnimationFrame(tick);
        })(start);
        io.unobserve(el);
      });
    }, { threshold: 0.4 });
    counters.forEach(c => io.observe(c));
  }

  // dashboard sidebar (mobile)
  const side = document.getElementById("sidebar"), back = document.getElementById("sidebar-backdrop");
  document.querySelectorAll(".sidebar-toggle").forEach(b => b.addEventListener("click", () => {
    side.classList.toggle("open"); back.classList.toggle("show");
  }));
  if (back) back.addEventListener("click", () => { side.classList.remove("open"); back.classList.remove("show"); });

  // register: show company field for employers
  const roleInputs = document.querySelectorAll('input[name="role"]');
  const companyBox = document.getElementById("company-box");
  if (roleInputs.length && companyBox) {
    const sync = () => {
      const emp = document.querySelector('input[name="role"]:checked').value === "employer";
      companyBox.classList.toggle("d-none", !emp);
      companyBox.querySelector("input").required = emp;
    };
    roleInputs.forEach(r => r.addEventListener("change", sync));
    sync();
  }

  // password visibility toggle
  document.querySelectorAll("[data-toggle-pass]").forEach(b => b.addEventListener("click", () => {
    const inp = document.querySelector(b.dataset.togglePass);
    inp.type = inp.type === "password" ? "text" : "password";
    b.querySelector("i").classList.toggle("fa-eye-slash");
  }));

  // external jobs (optional API) loaded asynchronously
  const ext = document.getElementById("external-jobs");
  if (ext) {
    const box = document.getElementById("external-list");
    fetch(ext.dataset.url).then(r => r.json()).then(list => {
      box.innerHTML = "";
      if (!list.length) { ext.classList.add("d-none"); return; }
      list.forEach(j => {
        const col = document.createElement("div");
        col.className = "col-md-6 col-xl-4";
        const card = document.createElement("div");
        card.className = "job-card h-100";
        const a = document.createElement("a");
        a.className = "job-title"; a.textContent = j.title; a.href = j.url; a.target = "_blank"; a.rel = "noopener noreferrer";
        const co = document.createElement("div"); co.className = "meta"; co.textContent = j.company;
        const tags = document.createElement("div"); tags.className = "d-flex flex-wrap gap-2";
        [j.location, j.type, j.category].filter(Boolean).forEach(t => {
          const s = document.createElement("span"); s.className = "tag"; s.textContent = t; tags.appendChild(s);
        });
        const foot = document.createElement("a");
        foot.className = "btn btn-outline-accent btn-sm mt-auto"; foot.href = j.url; foot.target = "_blank"; foot.rel = "noopener noreferrer";
        foot.innerHTML = 'View on Remotive <i class="fa-solid fa-arrow-up-right-from-square ms-1"></i>';
        card.append(a, co, tags, foot); col.appendChild(card); box.appendChild(col);
      });
    }).catch(() => ext.classList.add("d-none"));
  }
})();
