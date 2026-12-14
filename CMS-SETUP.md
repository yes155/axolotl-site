# MyAxolotl visual editor: setup guide

After this migration, **the articles live in `content/articles/` (121 files) and are edited in a
WordPress-style editor at `https://myaxolotl.us/admin/`.** The old Word (.docx) files are no longer
read by the build. Editing them will not change the site any more.

## 1. Add the files and rebuild (about 5 minutes)

1. Unzip this package **over your repository folder** so the folders merge (`content/`, `build/`, `public/admin/`, `cms-oauth-worker/`).
2. Run `pip install -r requirements.txt` then `python build/build.py` from the repo folder.
3. Commit and push. Do this on your `chatgpt-work` branch first and check the preview before merging to `main`.

## 2. Make Cloudflare rebuild the site when you publish an edit

In Cloudflare: **Workers & Pages → axolotl-site → Settings → Build → Build command**, set:

```
pip install -r requirements.txt && python build/build.py
```

Without this, an edit saved in the editor reaches GitHub but the live pages are not regenerated.

## 3. GitHub login for the editor (one time)

1. In a terminal: `cd cms-oauth-worker` then `npx wrangler deploy`. It prints an address like `https://myaxolotl-cms-login.YOURNAME.workers.dev`.
2. On GitHub: **Settings → Developer settings → OAuth Apps → New OAuth App**.
   Homepage URL `https://myaxolotl.us`. Authorization callback URL: the worker address + `/callback`.
3. Copy the Client ID and generate a Client Secret, then run:
   `npx wrangler secret put GITHUB_CLIENT_ID` and `npx wrangler secret put GITHUB_CLIENT_SECRET`.
4. Open `public/admin/config.yml` and replace `https://REPLACE-WITH-YOUR-OAUTH-WORKER.workers.dev` with your worker address. Commit and push.

## 4. Everyday use

Open `https://myaxolotl.us/admin/` → **Log in with GitHub** → **Articles** → pick an article →
edit → **Save** → set status to **Ready** → **Publish**. Each save is a draft pull request;
publishing merges it and the site rebuilds in a minute or two.

- To change an article's text, use the big editor at the bottom ("Article body").
- To change the search-result title or description, use "Browser/search title" and "Meta description".
- **Do not change "URL path" on an existing article.** It changes the live address.
- Update "Last updated" when you change an article.
- To add an article: **New Article**, fill the fields, set "Section". It appears in its section page, the sitemap and search automatically.

Editing on your own PC without logging in: run `npx decap-server` in the repo folder and
`python -m http.server 8000 --directory public`, then open `http://localhost:8000/admin/`.

## What is NOT in the editor yet

Still edited in `build/config.py` / `build/build.py`: the homepage text, section (hub) pages,
author and editor profiles, menus, tools, and the 4 tool pages whose source files live outside the repo.

## What changed on the live pages (verified by rebuilding all 150 pages and comparing them with the current site)

- **127 of the 150 pages are byte-for-byte identical.** Every article body, table of contents and structured-data block matches; the 23 pages below are the only differences.
- **Word counts** shown in the byline and structured data are now counted from the final text. About 21 pages change (a few noticeably, e.g. 597 → 728), because the old counts were taken before later edits.
- **`care-basics/axolotl-facts`**: the old table of contents listed two headings that no longer exist and pointed some links at the wrong sections. It now matches the page.
- **`morphs/morphs-comparison-chart`**: one table was missing the scroll wrapper every other table has. It now has it.
- **Search index**: old entries contained leftover internal text (`[[EMBED_IMG:...]]` markers and a "Contextual bridges" paragraph). These are gone.
- **FAQ mismatch to review (not changed):** on 26 pages the FAQ in the Google structured data differs from the FAQ visible on the page, and on about 18 of them the page shows no FAQ at all. Google expects them to match. They are kept exactly as before, stored in each article's "FAQ for search engines (advanced)" field, so you can fix or remove them deliberately.

The site's own QA script passes on the rebuilt site: 0 errors, same 25 warnings as before.
