# jskt.in - two businesses, one site

Pages: Home, PCD regrinding, PCD retipping, Special PCD tools, Industries, Process & quality, Wafer slicing, About, Contact, Privacy, 404.
PCD tooling is the front door (orderable now). Wafer slicing has its own page and an honest "in development" status, so the two stories never mix.

## Before you deploy (5 minutes)
1. Open `build.py`, edit the SITE block:
   - `web3forms_key`: your Web3Forms access key (restrict it to jskt.in in their dashboard). Until you set it, the form posts normally to Web3Forms and will not deliver.
   - `phone` / `whatsapp`, `street`, `postal`, `cin`, `gstin`: fill what you have. Empty values are hidden automatically.
   - `email`: set to the mailbox you actually read (default info@jskt.in).
   - `cf_analytics_token`: optional, from Cloudflare Web Analytics.
2. Run `python3 build.py` to regenerate the pages (this repo keeps the built site at the repo root).

## Deploy
Pushing to `main` deploys through Cloudflare. Manual: `npx wrangler deploy`.
- The config has no Worker script. If your current `jsk-website` Worker has logic besides serving the page, keep it and make it end with `return env.ASSETS.fetch(request)`.
- `_headers` sets the security headers and cache rules. `not_found_handling: 404-page` returns a real 404.

## Then
- Deploy `redirect-old-pages-site/` to the old Pages project so jsk-website.pages.dev redirects to jskt.in.
- Add jskt.in to Google Search Console and Bing Webmaster Tools, submit https://jskt.in/sitemap.xml.
- Create a Google Business Profile for Bengaluru.
- Check the result at securityheaders.com and PageSpeed Insights.

## Review items covered
1 mobile menu (Enquire always visible) | 2 robots.txt + sitemap.xml | 3 real 404 | 4-5 self-hosted Inter, preloaded, size-matched fallback | 6 deeper orange for text/buttons | 7 SVG logo, favicon, touch icon | 8 titles + share image | 9 JSON-LD (Organization, Service, FAQPage) | 10 security headers | 11 honeypot spam trap | 12 clickable email, phone/WhatsApp slots | 13 old-site redirect | A real pages | B privacy policy, legal-detail slots | C early-access offer | D investor story separated | E FAQs | F analytics option | G h2 headings, skip link.

## Check these claims before going live (I wrote them without seeing your real copy)
- Early-access offer: "free inspection of a small batch of worn tools".
- Whether you offer courier or pickup, and which tool types and sizes you accept.
- The sample report values are illustrative and labelled so. Replace with a real anonymised report.
- Industries list and the "two divisions, one skill" framing.
- About page mentions a semiconductor-equipment background (no names, per your earlier instruction). Remove if you prefer.
- The privacy policy is a plain-language starter, not legal advice.
