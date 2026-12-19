---
name: enumerate-source
description: Use for a `source:<id>` item in qu-conf/pen. List every page of the source as a page record, from the source's complete raw listing, then date the enumeration.
---

# Enumerate a source

The source's `how` says where its pages are and how each page record is shaped; `text` says
where the raw text lives (`github:owner/repo@ref:path`).

1. **List from the complete inventory**, never from a rendered index page or a summary:
   `git ls-tree -r --name-only` of a cloned repository at the given ref, a sitemap fetched
   whole, a directory listing. Apply `how` exactly; note what it excludes.
2. **Write one page record per page**, `data/pages/<source>/<slug>.toml`, with `schema = 1`,
   `url`, `text` and `title` as `how` says. Slugs are lower-case words joined by hyphens.
   Never edit or delete an existing page record: on re-enumeration, add only the new pages.
3. **Count.** The number of page files for the source equals the number of pages in the
   inventory after `how`'s exclusions; if not, find the difference before going on.
4. **Date it.** Set the source's `enumerated` to today, commit (`Enumerate source:<id> (N
   pages)`) with `python3 -m pen done source:<id>`, and land.

Do not mine pages here: each page is its own `page:` item.
