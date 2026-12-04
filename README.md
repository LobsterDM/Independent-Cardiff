# Independent Cardiff

A yellow-pages style directory of Cardiff's local independent shops, restaurants, cafés, bars and takeaways.
No chains, no ratings.

- `index.html`: searchable directory (search, category, area and feature filters, A–Z). WCAG 2.2 AA.
- `businesses.json`: the listings. `collections.json`: hand-picked collections.
- `build.py`: generates a page per business (with schema.org data), collection pages,
  `/new/`, `feed.xml` and `sitemap.xml`. Run `python3 build.py` after editing the JSON.

Hosted on GitHub Pages from the `main` branch. Built by [Russell Davies Studio](https://russelldavies.studio).
