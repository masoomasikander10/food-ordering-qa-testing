// Connects login, order and contact forms to the API (server.py)
(function () {
  function show(form, ok, text) {
    let box = form.querySelector(".api-msg");
    if (!box) { box = document.createElement("p"); box.className = "api-msg"; form.appendChild(box); }
    box.textContent = text;
    box.style.color = ok ? "green" : "red";
  }
  function bind(selector, build, url, okText) {
    const form = document.querySelector(selector);
    if (!form) return;
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      const fields = form.querySelectorAll("input:not([type=submit]), textarea");
      const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(build(fields)) });
      const b = await r.json();
      show(form, r.ok, r.ok ? okText(b) : (b.fields ? Object.values(b.fields).join(", ") : b.error));
    });
  }
  bind("section.login form", f => ({ email: f[0].value, password: f[1].value }), "/api/login", () => "Login successful");
  bind("section.order form.form", f => ({
    name: f[0].value, phone: f[1].value, email: f[2].value, address: f[3].value,
    items: Array.from(document.querySelectorAll(".tbl-full tr")).slice(1, -1).map(function (tr, n) {
      return { foodId: n + 1, qty: parseInt(tr.querySelectorAll("td")[4].textContent, 10) };
    })
  }), "/api/orders", b => "Order confirmed! ID: " + b.orderId + ", Total: $" + b.total.toFixed(2));
  bind("form.form:has(textarea)", f => ({ name: f[0].value, email: f[1].value, message: f[4].value }), "/api/contact", () => "Message received");
})();
