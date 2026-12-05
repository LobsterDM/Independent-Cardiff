// Independent Cardiff: suggestion relay (Cloudflare Worker, free plan).
//
// Receives the form on https://independentcardiff.co.uk/suggest/, checks it is from a real
// person (Cloudflare Turnstile), and files it as a GitHub issue in the site's repo, so
// visitors don't need a GitHub account.
//
// Deployed from this folder via Cloudflare Workers Builds (see wrangler.jsonc).
// Secrets in the Cloudflare dashboard (Worker > Settings > Variables and Secrets):
//   GITHUB_TOKEN      (Secret)  fine-grained token: only this repo, Issues: Read and write
//   TURNSTILE_SECRET  (Secret)  Turnstile widget secret key
//   GITHUB_REPO       (set in wrangler.jsonc)
//   ALLOWED_ORIGINS   (set in wrangler.jsonc)
//
// No secrets live in this file. Submissions become PUBLIC issues, so the form collects no
// personal contact details.

const LIMITS = { name: 120, address: 200, link: 300, about: 1500, details: 2000, change: 60 };
const CATEGORIES = ["Shop / retail", "Food shop or producer", "Restaurant", "Café", "Bar", "Pub", "Takeaway", "Music or arts venue", "Hair & beauty", "Repairs or services", "Pets or vets", "Hotel, B&B or guest house"];
const CHANGES = ["It has closed", "It has moved", "Details are wrong", "It is part of a chain", "Something else"];

function json(body, status, cors) {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...cors } });
}

// Strip control characters, trim, cap length.
function clean(value, max) {
  return String(value ?? "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, " ").trim().slice(0, max);
}

// Make visitor text inert in GitHub markdown: no @mentions, #issue links, HTML or headings.
function md(text) {
  return text
    .replace(/[\\`*_{}\[\]<>#|~]/g, (c) => "\\" + c)
    .replace(/@/g, "@​")
    .replace(/\r\n?/g, "\n")
    .split("\n").map((l) => "> " + l).join("\n");
}

async function verifyTurnstile(token, ip, secret) {
  if (!token) return false;
  const form = new FormData();
  form.append("secret", secret);
  form.append("response", token);
  if (ip) form.append("remoteip", ip);
  const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form });
  const out = await res.json().catch(() => ({}));
  return out.success === true;
}

export default {
  async fetch(request, env) {
    const allowed = (env.ALLOWED_ORIGINS || "https://independentcardiff.co.uk").split(",").map((s) => s.trim());
    const origin = request.headers.get("Origin") || "";
    const cors = {
      "Access-Control-Allow-Origin": allowed.includes(origin) ? origin : allowed[0],
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
      Vary: "Origin",
    };

    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    if (request.method !== "POST") return json({ ok: false, error: "Use POST." }, 405, cors);
    if (!allowed.includes(origin)) return json({ ok: false, error: "Not allowed from this site." }, 403, cors);
    const missing = ["GITHUB_TOKEN", "TURNSTILE_SECRET", "GITHUB_REPO"].filter((k) => !env[k]);
    if (missing.length) {
      // Names only, never values, so the site owner can see what to fix.
      console.log("Missing settings:", missing.join(", "));
      return json({ ok: false, error: `The form isn't fully set up yet (missing: ${missing.join(", ")}). Please try again later.` }, 503, cors);
    }

    let data;
    try {
      if (Number(request.headers.get("Content-Length") || 0) > 20000) throw new Error("too big");
      data = await request.json();
    } catch {
      return json({ ok: false, error: "Something went wrong reading the form. Please try again." }, 400, cors);
    }

    // Honeypot: real people never fill this hidden field. Pretend success so bots move on.
    if (clean(data.company, 200)) return json({ ok: true }, 200, cors);

    const ip = request.headers.get("CF-Connecting-IP");
    if (!(await verifyTurnstile(clean(data.token, 4096), ip, env.TURNSTILE_SECRET))) {
      return json({ ok: false, error: "We couldn't confirm you're not a robot. Please complete the check and try again." }, 400, cors);
    }

    const kind = data.kind === "correction" ? "correction" : "suggestion";
    let title, body;
    const errors = [];

    if (kind === "suggestion") {
      const name = clean(data.name, LIMITS.name);
      const address = clean(data.address, LIMITS.address);
      const link = clean(data.link, LIMITS.link);
      const about = clean(data.about, LIMITS.about);
      const cats = (Array.isArray(data.categories) ? data.categories : []).filter((c) => CATEGORIES.includes(c));
      if (!name) errors.push("name");
      if (!address) errors.push("address");
      if (!cats.length) errors.push("categories");
      if (data.independent !== true) errors.push("independent");
      if (errors.length) return json({ ok: false, error: "Some required answers are missing.", fields: errors }, 400, cors);
      title = `Suggestion: ${name.replace(/[\r\n]+/g, " ")}`;
      body = [
        "**Business name**", md(name), "",
        "**Type**", md(cats.join(", ")), "",
        "**Address or street**", md(address), "",
        "**Website or social**", link ? md(link) : "> (not given)", "",
        "**What it's like**", about ? md(about) : "> (not given)", "",
        "**Independent?** Submitter confirmed: as far as they know, locally owned and not part of a chain.", "",
        "_Sent via the form at independentcardiff.co.uk/suggest. Not yet verified._",
      ].join("\n");
    } else {
      const business = clean(data.business, LIMITS.name);
      const businessId = clean(data.businessId, 80).replace(/[^a-z0-9-]/g, "");
      const change = CHANGES.includes(data.change) ? data.change : "";
      const details = clean(data.details, LIMITS.details);
      if (!business) errors.push("business");
      if (!change) errors.push("change");
      if (!details) errors.push("details");
      if (errors.length) return json({ ok: false, error: "Some required answers are missing.", fields: errors }, 400, cors);
      title = `Correction: ${business.replace(/[\r\n]+/g, " ")}`;
      body = [
        "**Business**", md(business) + (businessId ? `\n\nListing: https://independentcardiff.co.uk/place/${businessId}/` : ""), "",
        "**What's changed**", md(change), "",
        "**Details**", md(details), "",
        "_Sent via the form at independentcardiff.co.uk/suggest. Not yet verified._",
      ].join("\n");
    }

    const gh = await fetch(`https://api.github.com/repos/${env.GITHUB_REPO}/issues`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${env.GITHUB_TOKEN}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "independent-cardiff-suggest",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ title, body, labels: [kind] }),
    });
    if (!gh.ok) {
      console.log("GitHub error", gh.status, await gh.text().catch(() => ""));
      return json({ ok: false, error: "Sorry, we couldn't save that just now. Please try again later." }, 502, cors);
    }
    return json({ ok: true }, 200, cors);
  },
};
