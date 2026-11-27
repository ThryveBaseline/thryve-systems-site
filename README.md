# Thryve Systems

The audience site for Thryve. It is a reading library and an email list. The supplements are retired. This repository is a preview. It does not change DNS, the live Shopify store, or any public posting.

## Local development

Requires Node 22 or newer.

```bash
npm install
npm run dev -- --host 127.0.0.1 --port 4731
```

Open http://127.0.0.1:4731

```bash
npm run build
```

The build writes static files to `dist/` and checks that all 25 articles, 25 migrated pages, 5 legal pages, and `dist/_redirects` are present.

## Cloudflare Pages

Create a Pages project from this repo. Do not attach the live domain until the cutover checklist below is done on purpose.

| Setting | Value |
| --- | --- |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Node version | 22 (`NODE_VERSION=22`) |
| Environment variables | None required for this preview |

`public/_redirects` is copied into `dist/_redirects` and handles:

- `/products/*` and `/collections/*` to `/archive`
- `/policies/*` to `/legal/:splat`
- `/cart` to `/`
- `/about` to `/pages/our-story`
- `/pages/press-coverage-2` to `/`

Article URLs stay `/blogs/learn/<slug>`. Other migrated pages stay `/pages/<slug>`.

## GitHub Pages

`.github/workflows/pages.yml` builds with Node 22 (`npm ci`, `npm run build`) and deploys `dist/`. The site URL in Astro is `https://thryve-systems.com` with no base path. There is no CNAME file.

GitHub Pages does not read `_redirects`. The build writes meta-refresh pages for the product and collection URLs that were on the public sitemap, plus `/products`, `/collections`, `/cart`, `/about`, `/policies`, and the five policy paths. An unknown product URL that was never in that sitemap will not redirect.

## Newsletter embed

Open `src/config/site.ts`.

`newsletterEmbed` is the one switch.

- Leave it as `""` to keep the built-in placeholder form. The form does not store addresses and is not connected to a provider.
- Paste a Kit or beehiiv embed snippet into `newsletterEmbed`. That snippet replaces the placeholder on the home page, article footers, and Our Story.

## Social links

TikTok (https://www.tiktok.com/@thryvesystems) is the only social link on the site. Instagram and Facebook stay in `src/config/site.ts` as unconfirmed placeholders and stay hidden while `showUnconfirmedSocials` is `false`. Set that flag to `true` after the profiles are confirmed. Visible links are also the Organization `sameAs` values.

## DNS cutover checklist

Not done in this preview. Do these only when the Pages preview is accepted.

1. Review the Pages preview on a `*.pages.dev` URL.
2. Confirm the Instagram and Facebook URLs, then set `showUnconfirmedSocials` to `true`.
3. Paste the newsletter embed and send a test signup on the preview URL.
4. Read `/legal/refund-policy` and `/legal/shipping-policy`. The return-address placeholder is gone. Checkout wording is gone. Legal contact mail is hello@thryve-systems.com.
5. Lower TTL on the current DNS records ahead of the change.
6. Add `thryve-systems.com` to the Pages project. Do not flip traffic yet.
7. Point the apex and `www` records at Cloudflare Pages when you are ready. Leave Shopify in place until the new site answers on the domain.
8. After cutover, confirm `/sitemap-index.xml`, a sample article canonical, `/products/<old-handle>` landing on `/archive`, `/policies/privacy-policy` landing on `/legal/privacy-policy`, and `/cart` landing on `/`.
9. Submit the sitemap in Search Console after the domain serves this build.
