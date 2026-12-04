{
const $ = (id) => document.getElementById(id);
const form = $("sform");
const ENDPOINT = form.dataset.endpoint;
const kind = () => form.querySelector("input[name=kind]:checked").value;

// Each check: [field id, wrapper id, message, test]. Messages say how to fix it.
const CHECKS = {
  suggestion: [
    ["name", "w-name", "Enter the business name", () => $("name").value.trim()],
    ["categories", "w-categories", "Choose at least one kind of business", () => form.querySelector("input[name=categories]:checked")],
    ["address", "w-address", "Enter the address or street", () => $("address").value.trim()],
    ["independent", "w-independent", "Confirm the business is independent, as far as you know", () => $("independent").checked],
  ],
  correction: [
    ["business", "w-business", "Choose which business", () => $("business").value],
    ["change", "w-change", "Choose what has changed", () => $("change").value],
    ["details", "w-details", "Describe what should change", () => $("details").value.trim()],
  ],
};
// Where each error link sends focus.
const FOCUS = { categories: () => form.querySelector("input[name=categories]"), robot: () => $("w-robot") };

function setMode() {
  const k = kind();
  $("f-suggestion").hidden = k !== "suggestion";
  $("f-correction").hidden = k !== "correction";
  clearErrors();
}
form.querySelectorAll("input[name=kind]").forEach((r) => r.addEventListener("change", setMode));

// /suggest/?correct=<business-id> opens the correction form for that listing.
const pre = new URLSearchParams(location.search).get("correct");
if (pre && [...$("business").options].some((o) => o.value === pre)) {
  form.querySelector("input[name=kind][value=correction]").checked = true;
  $("business").value = pre;
  setMode();
  document.querySelector("h1").textContent = "Report a correction";
}

function clearErrors() {
  $("summary").hidden = true;
  $("summary").innerHTML = "";
  form.querySelectorAll(".err").forEach((e) => { e.hidden = true; e.textContent = ""; });
  form.querySelectorAll("[aria-invalid]").forEach((e) => e.removeAttribute("aria-invalid"));
  form.querySelectorAll(".inv").forEach((e) => e.classList.remove("inv"));
  form.querySelectorAll("[data-errdesc]").forEach((e) => {
    e.setAttribute("aria-describedby", e.dataset.errdesc); if (!e.dataset.errdesc) e.removeAttribute("aria-describedby"); delete e.dataset.errdesc;
  });
}

function showErrors(list) {
  for (const [id, wrap, msg] of list) {
    const err = $(id + "-err");
    if (err) { err.hidden = false; err.textContent = msg; }
    $(wrap).classList.add("inv");
    const el = $(id) || $(wrap);
    if ($(id)) {
      el.setAttribute("aria-invalid", "true");
      el.dataset.errdesc = el.getAttribute("aria-describedby") || "";
      el.setAttribute("aria-describedby", (id + "-err " + el.dataset.errdesc).trim());
    } else {
      $(wrap).setAttribute("aria-invalid", "true");
      $(wrap).dataset.errdesc = $(wrap).getAttribute("aria-describedby") || "";
      $(wrap).setAttribute("aria-describedby", (id + "-err " + $(wrap).dataset.errdesc).trim());
    }
  }
  $("summary").innerHTML = `<h2>There ${list.length === 1 ? "is a problem" : "are " + list.length + " problems"}</h2><ul>` +
    list.map(([id, , msg]) => `<li><a href="#${id}" data-focus="${id}">${msg}</a></li>`).join("") + "</ul>";
  $("summary").hidden = false;
  $("summary").focus();
}
$("summary").addEventListener("click", (e) => {
  const a = e.target.closest("[data-focus]"); if (!a) return;
  e.preventDefault();
  const id = a.dataset.focus;
  (FOCUS[id] ? FOCUS[id]() : $(id)).focus();
});

function token() {
  try { return window.turnstile ? window.turnstile.getResponse() : (form.querySelector("[name='cf-turnstile-response']") || {}).value; }
  catch { return ""; }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearErrors();
  const k = kind();
  const bad = CHECKS[k].filter((c) => !c[3]());
  const t = token();
  if (!t) bad.push(["robot", "w-robot", "Complete the check that you're a person", () => 0]);
  if (bad.length) { showErrors(bad); return; }

  const payload = { kind: k, token: t, company: $("company").value };
  if (k === "suggestion") {
    Object.assign(payload, {
      name: $("name").value, address: $("address").value, link: $("link").value, about: $("about").value,
      categories: [...form.querySelectorAll("input[name=categories]:checked")].map((c) => c.value),
      independent: $("independent").checked,
    });
  } else {
    const sel = $("business");
    Object.assign(payload, {
      businessId: sel.value, business: sel.options[sel.selectedIndex].text,
      change: $("change").value, details: $("details").value,
    });
  }

  $("send").disabled = true;
  $("status").textContent = "Sending…";
  try {
    const res = await fetch(ENDPOINT, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const out = await res.json().catch(() => ({}));
    if (!res.ok || !out.ok) throw new Error(out.error || "Sorry, that didn't send. Please try again.");
    form.hidden = true;
    $("done-msg").textContent = k === "suggestion"
      ? "We've got your suggestion. We'll check the business is local and independent before adding it."
      : "We've got your correction and will check it soon.";
    $("done").hidden = false;
    $("done-h").focus();
    try { window.goatcounter && goatcounter.count({ path: "form/" + k + "-sent", title: "Form sent: " + k, event: true }); } catch {}
  } catch (err) {
    $("status").textContent = err.message;
    try { window.turnstile && turnstile.reset(); } catch {}
  } finally {
    $("send").disabled = false;
  }
});
}
