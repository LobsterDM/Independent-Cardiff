# Independent Cardiff — maintenance rules

Static site: `index.html` loads `businesses.json`. Hosted on GitHub Pages from `main` (root).
Pushing to `main` deploys. Russell asks for changes like "add Bob's Bakery on Albany Road"
or "remove X, it's closed"; adding a business only ever touches `businesses.json`.

## Listing rules
- Only local independent businesses in Cardiff. No chains (a small Cardiff/Welsh group of a
  few sites is fine). Categories: retail, restaurant, cafe, bar.
- Never add ratings, review scores or review quotes.
- Descriptions in our own words, one or two short sentences.
- Never invent a website, Instagram handle, phone or street number. Omit unknown fields;
  put anything to confirm in `notes` (not shown on the site).
- Before adding, web-search to confirm the business exists, is independent and is open.
- Closed businesses are deleted, not marked.

## Entry schema (`businesses[]`)
id (kebab-case, unique), name, categories[], tags[] (short lowercase keywords), area (reuse
existing values), address, description, optional website (https URL), instagram (handle),
phone, notes, added + checked (YYYY-MM-DD). Bump `meta.updated` to today on every change.

## Workflow
1. Edit `businesses.json`; validate with `python3 -c "import json;json.load(open('businesses.json'))"`.
2. Commit with a clear message (e.g. "Add Bob's Bakery (Roath)") and push to `main`.
3. Also mirror the file to the claude.ai Project doc `directory/businesses.json` if available.

## Accessibility (required: WCAG 2.2 AA minimum)
Any change to `index.html` must keep AA. Currently zero axe-core violations
(wcag2a/aa, 21a/aa, 22aa, best-practice) in light and dark mode; reflows at 320px; works at
200% zoom; fully keyboard operable. Keep: skip link, real labels, role="status" result count,
sensible focus after filter changes, focusable letter headings, external links with hidden
"for <business> (opens in a new tab)" text, tag buttons containing their visible text,
contrast ≥ 4.5:1 text / 3:1 UI and focus, reduced motion respected, lang="cy" on Welsh.
Re-run axe-core with Playwright after any page edit.

## Footer
Keep the credit link to https://russelldavies.studio ("low-cost websites, maintenance and
hosting for small businesses").
