# Independent Cardiff — maintenance rules

Static site at https://independentcardiff.co.uk, hosted on GitHub Pages from `main` (root).
Pushing to `main` deploys. Russell asks for changes like "add Bob's Bakery on Albany Road"
or "remove X, it's closed".

- `businesses.json`: the listings (one business per line). `meta.features` lists allowed features.
- `collections.json`: hand-picked collections (ordered lists of business ids).
- `index.html`: hand-written searchable directory; reads both JSON files. Supports
  ?q= ?tag= ?area= ?cat= ?feature= query params.
- `build.py`: GENERATES place/<id>/, collections/, new/, feed.xml, sitemap.xml.
  Never hand-edit generated files; always run `python3 build.py` after any data change.
- `assets/site.css`: styles for generated pages.
- `.github/ISSUE_TEMPLATE/`: public "Suggest a business" and "Report a correction" forms.
  Suggestions arrive as GitHub issues labelled suggestion/correction.
- Analytics: GoatCounter (cookie-free) at independentcardiff.goatcounter.com, with search,
  tag and filter events.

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

## Features (practical filters)
Optional `features` array per business, values from `meta.features`: step-free, dog-friendly,
vegan, cymraeg, living-wage. Only add one when a source confirms it (business site, AccessAble,
Living Wage Foundation employer list, etc.). A filter button appears on the site once 3+
businesses have that feature.

## Collections
Each collection: id, title, intro (our words), items (business ids, in walking/reading order).
build.py fails if a collection references a missing id, so remove ids from collections when
deleting a business.

## Workflow
1. Edit `businesses.json` (and `collections.json` if needed). New entries: added + checked = today.
2. Run `python3 build.py` (it validates ids, categories, features and collection references).
3. Commit with a clear message (e.g. "Add Bob's Bakery (Roath)") and push to `main`.
4. Also mirror businesses.json to the claude.ai Project doc `directory/businesses.json` if available.
5. To handle suggestions: read open issues at
   https://github.com/LobsterDM/Independent-Cardiff/issues, verify each, add, and mention the
   issue number in the commit ("Add X (Roath), closes #12").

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
