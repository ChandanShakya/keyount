# Keyount — documentation site

Astro + Starlight site for the Local Word Counter project
(repo: `ChandanShakya/local-wordcounter`). Static output, zero
external requests (system fonts, no analytics, no CDN).

## Rename the site

The display name **"Keyount"** (pronounced kee-ount) lives in one
place: `title` in [`astro.config.mjs`](./astro.config.mjs).
Change it there, then search the content for "Keyount" to update
headings. The repo name and install URLs are independent of the
site name.

## Local development

```bash
npm install
npm run dev       # dev server
npm run build     # production build -> dist/
npm run preview   # preview the production build
```

Requires Node 20+ (built and tested with Node 24).

## Deploy on Cloudflare Pages

1. Cloudflare dashboard → **Workers & Pages → Create → Pages →
   Connect to Git** → select `ChandanShakya/local-wordcounter`.
2. Build settings:
   - **Root directory:** `site`
   - **Build command:** `npm run build`
   - **Build output directory:** `dist`
   - **Node version:** set environment variable `NODE_VERSION=24`
     (or any 20+; `.nvmrc`-style pinning also works if added).
3. Deploy. Every push to `main` that touches `site/` rebuilds.
4. Optional custom domain: Pages project → **Custom domains** →
   e.g. `keyount.chandanshakya.com.np`.

`public/_headers` ships cache/security headers with the build
(immutable caching for hashed `/_astro/*` assets).

## Structure

```text
src/content/docs/
  index.mdx                  landing page (splash)
  getting-started/           install, first run
  widgets/                   one page per desktop family
  guides/                    privacy, resource use, troubleshooting
  reference/                 commands, data format
  development.md             repo layout, tests, contributing
src/styles/custom.css        theme overrides (accent, system fonts)
src/assets/logo.svg          site logo
public/                      favicon.svg, _headers
```
