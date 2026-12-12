#!/usr/bin/env python3
"""
Builds the JSK Technologies site into ./public (plain static files).

Edit the SITE block below, then run:   python3 build.py
Empty values (phone, address, CIN, GSTIN ...) are simply left out of the pages.
"""
import hashlib, json, os, re, shutil, datetime
from html import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "src")
OUT = os.environ.get("JSK_OUT") or ROOT   # site lives at the repo root

# ----------------------------------------------------------------------------
# 1. EDIT THESE
# ----------------------------------------------------------------------------
SITE = dict(
    url="https://jskt.in",
    name="JSK Technologies",
    legal_name="JSK Technologies Pvt Ltd",
    email="info@jskt.in",                 # shown on the site and used as the form fallback
    phone="",                             # e.g. "+91 98xxxxxx00"  (leave empty to hide)
    whatsapp="",                          # digits only with country code, e.g. "9198xxxxxx00"
    street="",                            # registered / workshop address line (leave empty to hide)
    city="Bengaluru",
    region="Karnataka",
    postal="",
    cin="",                               # Corporate Identity Number
    gstin="",
    linkedin="https://www.linkedin.com/company/jskt/",
    web3forms_key="fb6b6271-f367-42c6-bca5-2fcbd71057b3",   # from web3forms.com; restrict it to jskt.in there
    cf_analytics_token="",                # Cloudflare Web Analytics token (leave empty to skip)
    search_console_token="",              # Google Search Console HTML-tag token (leave empty to skip)
    updated="2026-12-12",
)
# ----------------------------------------------------------------------------

S = SITE
TODAY = S["updated"]
YEAR = TODAY[:4]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(rel, text):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def short_hash(text):
    return hashlib.sha1(text.encode()).hexdigest()[:8]


# ---- assets with content hash in the URL (safe to cache forever) -------------
css = read(os.path.join(SRC, "style.css"))
js = read(os.path.join(SRC, "site.js"))
os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
write("assets/style.css", css)
write("assets/site.js", js)
CSS_URL = f"/assets/style.css?v={short_hash(css)}"
JS_URL = f"/assets/site.js?v={short_hash(js)}"

# Remove previously generated pages (only page folders; never source, tools or git)
KEEP = {".git", "src", "tools", "assets", "node_modules", "redirect-old-pages-site", "public"}
for name in os.listdir(OUT):
    full = os.path.join(OUT, name)
    if os.path.isdir(full) and name not in KEEP:
        idx = os.path.join(full, "index.html")
        if os.path.exists(idx):
            os.remove(idx)
for fn in ("index.html", "404.html"):
    if os.path.exists(os.path.join(OUT, fn)):
        os.remove(os.path.join(OUT, fn))

PAGES = []  # (path, priority) for the sitemap

PCD_LINKS = [
    ("/pcd-regrinding/", "PCD regrinding"),
    ("/pcd-retipping/", "PCD retipping"),
    ("/special-pcd-tools/", "Special PCD tools"),
]


# ---- shared layout -------------------------------------------------------------
def nav_html(current):
    def link(href, label, cls=""):
        attrs = ""
        if cls:
            attrs += ' class="' + cls + '"'
        if href == current:
            attrs += ' aria-current="page"'
        elif cls == "d-only" and current in [h for h, _ in PCD_LINKS]:
            attrs += ' aria-current="true"'
        return '<a href="' + href + '"' + attrs + '>' + label + '</a>'

    items = [
        link("/pcd-regrinding/", "PCD tooling", "d-only"),
        '<span class="nav-group-label m-only">PCD tooling</span>',
        link("/pcd-regrinding/", "PCD regrinding", "m-only"),
        link("/pcd-retipping/", "PCD retipping", "m-only"),
        link("/special-pcd-tools/", "Special PCD tools", "m-only"),
        '<span class="nav-group-label m-only">Company</span>',
        link("/wafer-slicing/", "Wafer slicing"),
        link("/industries/", "Industries"),
        link("/process-quality/", "Process &amp; quality"),
        link("/about/", "About"),
    ]
    return "\n        ".join(items)


def org_jsonld():
    org = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": f"{S['url']}/#organization",
        "name": S["name"],
        "legalName": S["legal_name"],
        "url": S["url"] + "/",
        "logo": f"{S['url']}/assets/img/icon-512.png",
        "description": "Precision diamond tooling services (PCD tool regrinding and retipping) in Bengaluru, and a planned silicon wafer slicing facility in Gujarat.",
        "email": S["email"],
        "areaServed": "IN",
        "sameAs": [S["linkedin"]] if S["linkedin"] else [],
        "address": {k: v for k, v in {
            "@type": "PostalAddress",
            "streetAddress": S["street"],
            "addressLocality": S["city"],
            "addressRegion": S["region"],
            "postalCode": S["postal"],
            "addressCountry": "IN",
        }.items() if v},
    }
    if S["phone"]:
        org["telephone"] = S["phone"]
    if S["gstin"]:
        org["taxID"] = S["gstin"]
    if not org["sameAs"]:
        del org["sameAs"]
    return org


def layout(path, title, desc, body, schema=None, h1_dark=True, noindex=False, og_title=None, status_class=""):
    canonical = S["url"] + path
    og = og_title or title
    schemas = [org_jsonld()] if path == "/" else []
    schemas += schema or []
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schemas)
    gsc = f'<meta name="google-site-verification" content="{S["search_console_token"]}">' if S["search_console_token"] else ""
    analytics = (f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
                 f'data-cf-beacon=\'{{"token": "{S["cf_analytics_token"]}"}}\'></script>') if S["cf_analytics_token"] else ""
    robots = "noindex, follow" if noindex else "index, follow, max-image-preview:large"
    phone_btn = ""
    footer_contact = [f'<li><a href="mailto:{S["email"]}">{S["email"]}</a></li>']
    if S["phone"]:
        tel = re.sub(r"[^\d+]", "", S["phone"])
        footer_contact.append(f'<li><a href="tel:{tel}">{escape(S["phone"])}</a></li>')
    if S["whatsapp"]:
        footer_contact.append(f'<li><a href="https://wa.me/{S["whatsapp"]}" rel="noopener">WhatsApp</a></li>')
    if S["linkedin"]:
        footer_contact.append(f'<li><a href="{S["linkedin"]}" rel="noopener">LinkedIn</a></li>')
    legal_bits = [escape(S["legal_name"])]
    addr = ", ".join(x for x in [S["street"], S["city"], S["region"], S["postal"]] if x)
    if addr:
        legal_bits.append("Address: " + escape(addr))
    ids = []
    if S["cin"]:
        ids.append("CIN: " + escape(S["cin"]))
    if S["gstin"]:
        ids.append("GSTIN: " + escape(S["gstin"]))
    legal_line2 = " &middot; ".join(ids)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#ffffff">
<link rel="canonical" href="{canonical}">
<link rel="icon" href="/assets/img/icon-512.png" type="image/png" sizes="512x512">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{S['name']}">
<meta property="og:title" content="{escape(og)}">
<meta property="og:description" content="{escape(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{S['url']}/assets/img/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="JSK Technologies - precision diamond tooling and silicon wafer slicing">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(og)}">
<meta name="twitter:description" content="{escape(desc)}">
<meta name="twitter:image" content="{S['url']}/assets/img/og-image.png">
{gsc}
<link rel="preload" href="/assets/fonts/inter-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{CSS_URL}">
{ld}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/" aria-label="JSK Technologies home"><img src="/assets/img/logo.png" alt="JSK Technologies" width="229" height="132"></a>
    <nav class="nav" id="site-nav" aria-label="Main">
        {nav_html(path)}
    </nav>
    <div class="header-actions">
      <a class="btn btn-primary btn-sm" href="/contact/">Enquire</a>
      <button class="menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
    </div>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div class="footer-brand">
        <img src="/assets/img/logo.png" alt="JSK Technologies" width="229" height="132">
        <p>Precision diamond tooling in Bengaluru. Silicon wafer slicing in development.</p>
      </div>
      <div>
        <h2>PCD tooling</h2>
        <ul>
          <li><a href="/pcd-regrinding/">PCD regrinding</a></li>
          <li><a href="/pcd-retipping/">PCD retipping</a></li>
          <li><a href="/special-pcd-tools/">Special PCD tools</a></li>
          <li><a href="/industries/">Industries</a></li>
          <li><a href="/process-quality/">Process &amp; quality</a></li>
        </ul>
      </div>
      <div>
        <h2>Company</h2>
        <ul>
          <li><a href="/wafer-slicing/">Wafer slicing</a></li>
          <li><a href="/about/">About</a></li>
          <li><a href="/contact/">Contact</a></li>
          <li><a href="/privacy/">Privacy policy</a></li>
        </ul>
      </div>
      <div>
        <h2>Contact</h2>
        <ul>
          {"".join(footer_contact)}
        </ul>
      </div>
    </div>
    <div class="legal">
      <span>&copy; {YEAR} {" &middot; ".join(legal_bits)}</span>
      {f"<span>{legal_line2}</span>" if legal_line2 else ""}
    </div>
  </div>
</footer>
<script src="{JS_URL}" defer></script>
{analytics}
</body>
</html>
"""


def page_head(crumb_label, h1, lead, kicker="", silicon=False, crumbs=None):
    crumbs = crumbs or [("/", "Home")]
    c = " / ".join(f'<a href="{h}">{l}</a>' for h, l in crumbs) + f" / {crumb_label}"
    pill = f'<span class="status-pill{" silicon" if silicon else ""}">{kicker}</span>' if kicker else ""
    return f"""<section class="page-head">
  <div class="wrap">
    <p class="crumbs">{c}</p>
    {pill}
    <h1>{h1}</h1>
    <p class="lead">{lead}</p>
  </div>
</section>"""


def pcd_subnav(current):
    links = ""
    for h, l in PCD_LINKS:
        cur = ' aria-current="page"' if h == current else ""
        links += '<a href="' + h + '"' + cur + '>' + l + '</a>'
    return '<div class="subnav"><div class="wrap" role="navigation" aria-label="PCD tooling pages">' + links + '</div></div>'


def cta(title, text, label="Send an enquiry", href="/contact/"):
    return f"""<section class="cta-band">
  <div class="wrap">
    <div><h2>{title}</h2><p>{text}</p></div>
    <a class="btn" href="{href}">{label}</a>
  </div>
</section>"""


def faq_html(items):
    return '<div class="faq">' + "".join(
        f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in items) + "</div>"


def faq_ld(items):
    return {
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": re.sub(r"<[^>]+>", "", q),
                        "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in items],
    }


def service_ld(name, desc, path):
    return {
        "@context": "https://schema.org", "@type": "Service", "name": name, "description": desc,
        "serviceType": name, "url": S["url"] + path,
        "provider": {"@id": f"{S['url']}/#organization"},
        "areaServed": [{"@type": "City", "name": "Bengaluru"}, {"@type": "Country", "name": "India"}],
    }


def add(path, title, desc, body, priority="0.7", **kw):
    html = layout(path, title, desc, body, **kw)
    rel = "index.html" if path == "/" else path.strip("/") + "/index.html"
    write(rel, html)
    PAGES.append((path, priority))


# =============================================================================
# PAGES
# =============================================================================

# ---- Home ------------------------------------------------------------------
home_body = f"""
<section class="hero">
  <div class="wrap">
    <span class="status-pill">Setup and validation &middot; Bengaluru</span>
    <h1>Precision diamond tooling, <span class="accent">reconditioned in Bengaluru.</span></h1>
    <p class="lead">JSK Technologies retips and regrinds PCD cutting tools for machining shops, so a worn tool goes back on the spindle instead of into the scrap bin. Diamond grinding tools and semiconductor consumables follow on the same foundation.</p>
    <div class="hero-actions">
      <a class="btn btn-primary" href="/contact/?topic=pcd-regrinding">Discuss a tool requirement</a>
      <a class="btn btn-ghost" href="/process-quality/">See how it works</a>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <span class="eyebrow">Our services</span>
    <h2>Services built around the life of a diamond tool.</h2>
    <p class="lead">Polycrystalline diamond (PCD) tools cut aluminium, composites, graphite and wood far longer than carbide, but they are expensive to replace. We focus on keeping them in service.</p>
    <div class="grid three">
      <a class="card link" href="/pcd-regrinding/"><p class="tag">Stage 1 &middot; Core service</p><h3>PCD regrinding</h3><p>Resharpening worn PCD edges back to drawing geometry, so the same tool body runs again.</p><span class="more">Regrinding &rarr;</span></a>
      <a class="card link" href="/pcd-retipping/"><p class="tag">Stage 1 &middot; Core service</p><h3>PCD retipping</h3><p>When an edge is chipped or used up, a new PCD segment is brazed onto the existing carbide or steel body, then ground to size.</p><span class="more">Retipping &rarr;</span></a>
      <a class="card link" href="/special-pcd-tools/"><p class="tag">Stage 1 &middot; On enquiry</p><h3>Special PCD tools to drawing</h3><p>Custom tipped tools made to your component drawing, for operations where a catalogue tool does not fit.</p><span class="more">Special tools &rarr;</span></a>
    </div>
  </div>
</section>

<section class="section soft">
  <div class="wrap">
    <span class="eyebrow">One tool body, several working lives</span>
    <h2>Lower cost per component, shorter wait than a new tool.</h2>
    <div class="grid three">
      <div class="card"><h3>Lower cost per component</h3><p>Reconditioning spreads the price of the PCD across many more parts machined.</p></div>
      <div class="card"><h3>Shorter wait than a new tool</h3><p>A local service avoids the long lead times of imported replacements.</p></div>
      <div class="card"><h3>Less scrap carbide and diamond</h3><p>Reusing tool bodies keeps tungsten carbide and synthetic diamond in use for longer.</p></div>
    </div>
    <p><a class="btn btn-outline" href="/process-quality/">Process &amp; sample report</a></p>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <span class="eyebrow">Two divisions, one skill</span>
    <h2>Controlling diamond and abrasive processes to micron-level tolerances.</h2>
    <p class="lead">Both of our businesses rest on the same capability: working with diamond, holding tight tolerances, and proving the result with measurement.</p>
    <div class="grid two">
      <a class="card link division" href="/pcd-regrinding/">
        <p class="tag">PCD tooling services &middot; Bengaluru &middot; setup and validation</p>
        <h3>Regrinding, retipping and special PCD tools</h3>
        <p>Worn or chipped PCD edges restored to drawing geometry on your existing tool bodies, with an inspection report for every tool.</p>
        <span class="more">Explore PCD services &rarr;</span>
      </a>
      <a class="card link division silicon" href="/wafer-slicing/">
        <p class="tag">Silicon wafer slicing &middot; Gujarat &middot; in development</p>
        <h3>Independent wire-saw slicing for 150 mm and 200 mm wafers</h3>
        <p>A planned slicing service for semiconductor-grade silicon, aimed at power-device, MEMS and research customers. Not taking production orders yet.</p>
        <span class="more">Read the plan &rarr;</span>
      </a>
    </div>
  </div>
</section>

<section class="section soft">
  <div class="wrap split">
    <div>
      <span class="eyebrow">Tell us about the tools you run</span>
      <h2>Which tools wear fastest in your shop?</h2>
      <p>If your shop uses PCD or diamond tools, we would like to hear which ones wear fastest and how you handle them today. Tool suppliers, partners and engineers who want to build with us are welcome too.</p>
      <p><a class="btn btn-primary" href="/contact/?topic=pcd-regrinding">Discuss a tool requirement</a></p>
    </div>
    <div class="note">
      <p><strong>Where we are today.</strong> JSK is in its setup and validation stage, learning from tool users which jobs matter most before we open for orders.</p>
    </div>
  </div>
</section>
"""
add("/", "JSK Technologies | PCD Tool Regrinding & Retipping in Bengaluru",
    "JSK Technologies retips and regrinds PCD cutting tools in Bengaluru, with an inspection report for every tool. Silicon wafer slicing in development.",
    home_body, priority="1.0")

# ---- PCD regrinding ------------------------------------------------------------
faq_regrind = [
    ("Should I regrind or retip my PCD tool?",
     "Regrinding restores the cutting edge on the PCD layer that is still on the tool, so it needs enough diamond left. Retipping replaces the PCD segment when the layer is used up, chipped too deeply or has come loose. We measure the tool first and recommend one with you."),
    ("How many times can a PCD tool be reground?",
     "A PCD tool can usually be reground a number of times and then retipped before the body itself is retired. The number of cycles depends on tool design and wear, and we track the cycles each tool has had."),
    ("Do you accept other makers' tools?",
     "Yes. Other makers' tools are accepted, including turning inserts, boring bars, end mills and form tools."),
    ("What do you need from me to quote?",
     "The tool type and size, a drawing or a reference tool if you have one, the material you machine, a short description of the wear or damage, and the quantity. Photos help."),
    ("How do I send my tools?",
     "Pack each tool separately so the cutting edges cannot touch. Tell us your location and we will confirm how to send them. Please do not send tools before we have agreed the details."),
]
regrind_body = f"""
{page_head("PCD regrinding", "PCD tool regrinding in Bengaluru",
           "Resharpening worn PCD edges back to drawing geometry, so the same tool body runs again, with a measured report for every tool.",
           kicker="Setup and validation &middot; Bengaluru")}
{pcd_subnav("/pcd-regrinding/")}
<section class="section">
  <div class="wrap split">
    <div class="prose">
      <h2>What regrinding does</h2>
      <p>PCD (polycrystalline diamond) tools stay sharp far longer than carbide, but they do wear. While enough diamond layer remains on the cutting edge, regrinding removes the worn material and produces a fresh edge, so you recover most of the value of the tool at a fraction of the price of a new one.</p>
      <h3>Tools we regrind</h3>
      <ul class="checks">
        <li>Turning inserts, boring bars, end mills and form tools.</li>
        <li>Edge, clearance and chip-breaker geometry restored.</li>
        <li>Other makers' tools accepted.</li>
      </ul>
      <p>If the layer is too thin or the damage is too deep, we will say so and recommend <a href="/pcd-retipping/">retipping</a> instead of regrinding.</p>
    </div>
    <div>
      <h2>What you get</h2>
      <ul class="checks">
        <li>A clear recommendation: regrind, retip, or retire the tool.</li>
        <li>Measurement before and after work, against your drawing or a reference tool.</li>
        <li>A tracking number for each tool, so you can see how many cycles it has had.</li>
        <li>An inspection report returned with the tool.</li>
      </ul>
      <div class="note"><p><strong>Where we are today.</strong> JSK is in its setup and validation stage, learning from tool users which jobs matter most before we open for orders.</p></div>
    </div>
  </div>
</section>
<section class="section soft">
  <div class="wrap narrow">
    <h2>Regrinding: common questions</h2>
    {faq_html(faq_regrind)}
  </div>
</section>
{cta("Have worn PCD tools?", "Tell us the tool type, the material and the wear. We will reply with a recommendation.", "Discuss a tool requirement", "/contact/?topic=pcd-regrinding")}
"""
add("/pcd-regrinding/", "PCD Tool Regrinding in Bengaluru | JSK Technologies",
    "PCD tool regrinding in Bengaluru: worn PCD edges restored to drawing geometry on your existing tool bodies, with a measured inspection report.",
    regrind_body, priority="0.9",
    schema=[service_ld("PCD tool regrinding", "Regrinding of worn PCD cutting tools to drawing geometry with before-and-after measurement and an inspection report.", "/pcd-regrinding/"),
            faq_ld(faq_regrind)])

# ---- PCD retipping ---------------------------------------------------------------
faq_retip = [
    ("What is PCD retipping?",
     "When an edge is chipped or used up, a new PCD segment is brazed onto the existing carbide or steel tool body, then ground to size. The tool body is reused."),
    ("When is retipping needed instead of regrinding?",
     "When the PCD layer is used up, the edge is chipped beyond what a regrind can remove, or the tip has come loose from the tool body."),
    ("Does retipping cost less than a new tool?",
     "Yes. You keep the tool body and get the same geometry at lower cost than a new tool."),
    ("Can any tool body be retipped?",
     "Not always. The body must be in good condition and the tip seat must be usable. We inspect the body first and tell you if retipping is not worthwhile."),
]
retip_body = f"""
{page_head("PCD retipping", "PCD tool retipping in Bengaluru",
           "A new PCD segment brazed onto your existing carbide or steel body, ground to size and measured before it goes back on the spindle.",
           kicker="Setup and validation &middot; Bengaluru")}
{pcd_subnav("/pcd-retipping/")}
<section class="section">
  <div class="wrap split">
    <div class="prose">
      <h2>What retipping does</h2>
      <p>Once the diamond layer on a tool has worn away, or an edge is chipped beyond repair, regrinding cannot help. Retipping reuses the expensive tool body and fits a fresh PCD segment, so you are not paying for a whole new tool.</p>
      <h3>Typical steps</h3>
      <ol class="checks">
        <li>Inspect the tool body and tip seat.</li>
        <li>Remove the worn tip and prepare the seat.</li>
        <li>Braze on a new PCD segment.</li>
        <li>Grind to size to your drawing.</li>
        <li>Measure and report the finished tool.</li>
      </ol>
    </div>
    <div class="prose">
      <h2>One tool body, several working lives</h2>
      <svg class="lifecycle" viewBox="0 -16 780 240" role="img" aria-labelledby="lc-title lc-desc">
        <title id="lc-title">PCD tool lifecycle</title>
        <desc id="lc-desc">A new tool goes into service, is inspected when worn, then is reground while PCD layer remains or retipped when it is used up, and returns to service.</desc>
        <defs>
          <marker id="ah" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0 0 L10 5 L0 10 z" class="arrowhead"/></marker>
          <marker id="lh" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0 0 L10 5 L0 10 z" class="loophead"/></marker>
        </defs>
        <rect class="box" x="10" y="78" width="150" height="54" rx="8"/><text x="85" y="110" text-anchor="middle">New tool</text>
        <rect class="box" x="200" y="78" width="150" height="54" rx="8"/><text x="275" y="110" text-anchor="middle">In service</text>
        <rect class="box" x="390" y="78" width="150" height="54" rx="8"/><text x="465" y="102" text-anchor="middle">Inspect</text><text class="small" x="465" y="120" text-anchor="middle">check PCD layer</text>
        <rect class="box hot" x="600" y="18" width="170" height="54" rx="8"/><text x="685" y="42" text-anchor="middle">Regrind</text><text class="small" x="685" y="60" text-anchor="middle">layer remains</text>
        <rect class="box hot" x="600" y="138" width="170" height="54" rx="8"/><text x="685" y="162" text-anchor="middle">Retip</text><text class="small" x="685" y="180" text-anchor="middle">layer used up</text>
        <path class="arrow" d="M160 105 H198" marker-end="url(#ah)"/>
        <path class="arrow" d="M350 105 H388" marker-end="url(#ah)"/>
        <path class="arrow" d="M540 105 H570 V45 H598" marker-end="url(#ah)"/>
        <path class="arrow" d="M540 105 H570 V165 H598" marker-end="url(#ah)"/>
        <path class="loop" d="M685 18 V6 H275 V76" marker-end="url(#lh)"/>
        <path class="loop" d="M685 192 V204 H275 V134" marker-end="url(#lh)"/>
        <text class="small" x="430" y="-3" text-anchor="middle">back into service</text>
        <text class="small" x="430" y="219" text-anchor="middle">back into service</text>
      </svg>
      <p class="help">Illustrative only. The number of cycles depends on tool design and wear.</p>
    </div>
  </div>
</section>
<section class="section soft">
  <div class="wrap narrow">
    <h2>Retipping: common questions</h2>
    {faq_html(faq_retip)}
  </div>
</section>
{cta("Need a tool retipped?", "Send the tool type, a drawing or photos, and the wear you see.", "Discuss a tool requirement", "/contact/?topic=pcd-retipping")}
"""
add("/pcd-retipping/", "PCD Tool Retipping Service in Bengaluru | JSK Technologies",
    "PCD tool retipping in Bengaluru: a new PCD segment brazed onto your carbide or steel tool body, ground to size and measured.",
    retip_body, priority="0.9",
    schema=[service_ld("PCD tool retipping", "Brazing a new PCD segment onto an existing carbide or steel tool body, ground to size and measured.", "/pcd-retipping/"),
            faq_ld(faq_retip)])

# ---- Special PCD tools -----------------------------------------------------------
special_body = f"""
{page_head("Special PCD tools", "Special PCD tools made to your drawing",
           "Custom tipped tools made to your component drawing, for operations where a catalogue tool does not fit.",
           kicker="On enquiry &middot; Stage 1")}
{pcd_subnav("/special-pcd-tools/")}
<section class="section">
  <div class="wrap split">
    <div class="prose">
      <h2>What this covers</h2>
      <ul class="checks">
        <li>Form, step and combination tools.</li>
        <li>Designed with your process engineers.</li>
        <li>Made to your component drawing.</li>
      </ul>
      <p>Custom tools are specific to a component. They are useful where one tool can replace several operations, or where a catalogue tool cannot reach the geometry you need.</p>
    </div>
    <div>
      <h2>What we need to assess it</h2>
      <ul class="checks">
        <li>A drawing of the tool or the component feature.</li>
        <li>The work material, expected volume and machine.</li>
        <li>The tolerance and surface finish you must hold.</li>
        <li>Quantity and when you need it.</li>
      </ul>
      <div class="note"><p>Made-to-drawing tools are handled on enquiry. We will tell you whether we can make it before you commit to anything.</p></div>
    </div>
  </div>
</section>
{cta("Have a drawing?", "Send it with the material and volume, and we will review feasibility.", "Send a drawing", "/contact/?topic=special-pcd-tools")}
"""
add("/special-pcd-tools/", "Special PCD Tools Made to Drawing | JSK Technologies",
    "Custom form, step and combination PCD tools made to your component drawing in Bengaluru. Send a drawing and we will review feasibility.",
    special_body, priority="0.7",
    schema=[service_ld("Special PCD tools", "Custom tipped PCD tools made to a customer component drawing, on enquiry.", "/special-pcd-tools/")])

# ---- Industries ------------------------------------------------------------------
ind_body = f"""
{page_head("Industries", "Where PCD tools do the heavy lifting",
           "Our first customers will be machining shops around Bengaluru that cut non-ferrous and abrasive materials at volume.")}
<section class="section">
  <div class="wrap">
    <div class="grid three">
      <div class="card"><h3>Automotive components</h3><p>Aluminium housings, pistons, cylinder heads and wheels.</p><p class="help">Turning, boring and milling tools</p></div>
      <div class="card"><h3>Aerospace and composites</h3><p>Carbon fibre and glass fibre laminates, aluminium structures.</p><p class="help">Routers, drills and trimming tools</p></div>
      <div class="card"><h3>Electrical and electronics</h3><p>Aluminium enclosures, heat sinks and copper alloy parts.</p><p class="help">End mills and form tools</p></div>
      <div class="card"><h3>Wood and panel processing</h3><p>MDF, particle board and laminated panels.</p><p class="help">Saw blades, cutters and profile tools</p></div>
      <div class="card"><h3>Graphite and ceramics</h3><p>Electrodes, green ceramics and abrasive blanks.</p><p class="help">Milling and grooving tools</p></div>
      <div class="card"><h3>General precision machining</h3><p>Job shops running high-mix, non-ferrous work.</p><p class="help">Special tools to drawing</p></div>
    </div>
  </div>
</section>
{cta("Tell us what you machine", "We will reply with a recommendation for your tools and material.")}
"""
add("/industries/", "PCD Tooling for Automotive, Aerospace, Wood and Graphite | JSK Technologies",
    "PCD cutting tools are used for aluminium, composites, graphite and wood. See the industries JSK Technologies serves with PCD regrinding and retipping.",
    ind_body, priority="0.6")

# ---- Process & quality -------------------------------------------------------------
proc_body = f"""
{page_head("Process & quality", "Quality you can check, tool by tool",
           "Every tool follows the same route, so you know its condition when it arrives and its measured geometry when it leaves.")}
<section class="section">
  <div class="wrap">
    <h2>How a tool moves through our shop</h2>
    <ol class="steps">
      <li><h3>Receive</h3><p>Tool logged, tagged and photographed on arrival.</p></li>
      <li><h3>Inspect</h3><p>Wear and damage measured; regrind or retip decided with you.</p></li>
      <li><h3>Recondition</h3><p>Edge reground, or new PCD brazed and ground to size.</p></li>
      <li><h3>Measure</h3><p>Geometry checked against the drawing before release.</p></li>
      <li><h3>Return</h3><p>Packed safely, with an inspection report for your records.</p></li>
    </ol>
    <ul class="checks">
      <li>Measured before and after work, against your drawing or a reference tool.</li>
      <li>A tracking number for each tool, so you can see how many cycles it has had.</li>
      <li>A clear recommendation when a tool should be retired instead of reworked.</li>
    </ul>
  </div>
</section>
<section class="section soft">
  <div class="wrap split">
    <div>
      <h2>Tool inspection report</h2>
      <p>Each tool we return will carry its own record of what was done and what we measured. This is the layout; the values are samples to show it, not a real measurement.</p>
    </div>
    <div class="report">
      <div class="report-head"><span>Tool inspection report</span><span>Example format</span></div>
      <table>
        <caption>Sample values to show the report layout. Not a real measurement.</caption>
        <tr><th scope="row">Rake angle</th><td>Drawing 0&deg; &middot; Measured 0.1&deg; &middot; <span class="pass">Pass</span></td></tr>
        <tr><th scope="row">Clearance angle</th><td>Drawing 7&deg; &middot; Measured 7.0&deg; &middot; <span class="pass">Pass</span></td></tr>
        <tr><th scope="row">Corner radius</th><td>Drawing 0.40 mm &middot; Measured 0.40 mm &middot; <span class="pass">Pass</span></td></tr>
        <tr><th scope="row">Edge chipping</th><td>Drawing &le; 10 &micro;m &middot; Measured 6 &micro;m &middot; <span class="pass">Pass</span></td></tr>
        <tr><th scope="row">Regrind cycle</th><td>2 of est. 4</td></tr>
      </table>
    </div>
  </div>
</section>
{cta("Discuss a tool requirement", "Tell us about the tools you run and how you handle them today.", "Send an enquiry", "/contact/?topic=pcd-regrinding")}
"""
add("/process-quality/", "Process & Inspection Reports for PCD Tool Service | JSK Technologies",
    "How JSK Technologies receives, inspects, reconditions, measures and returns PCD tools, and what the inspection report returned with every tool contains.",
    proc_body, priority="0.7")

# ---- Wafer slicing ---------------------------------------------------------------
wafer_body = f"""
{page_head("Wafer slicing", "Silicon wafer slicing for 150 mm and 200 mm",
           "A planned independent wire-saw slicing service for semiconductor-grade silicon, based in Gujarat. In development.",
           kicker="In setup and validation &middot; not taking production orders", silicon=True)}
<section class="section">
  <div class="wrap split">
    <div class="prose">
      <span class="eyebrow silicon">The plan</span>
      <h2>Slicing as a service, not a captive line.</h2>
      <p>Most wafer slicing capacity sits inside large integrated manufacturers. Smaller buyers of semiconductor-grade wafers, including power-device makers, MEMS developers and research groups, can find it hard to get small lots sliced to their own specification. We plan to offer independent slicing of 150 mm and 200 mm silicon on diamond wire saws.</p>
      <h3>What we are validating</h3>
      <ul class="checks">
        <li>Wire selection and process settings for low kerf loss and low total thickness variation (TTV).</li>
        <li>Yield and repeatability across ingot lots.</li>
        <li>Ingot preparation and orientation handling.</li>
        <li>Measurement and reporting suited to semiconductor customers.</li>
      </ul>
    </div>
    <div>
      <span class="eyebrow silicon">Roadmap</span>
      <h2>Staged, with each step proved first.</h2>
      <ol class="steps">
        <li><h3>Validate</h3><p>Pilot cuts, wire trials and metrology on small lots.</p></li>
        <li><h3>Pilot lots</h3><p>Sliced wafers for early partners and research groups.</p></li>
        <li><h3>Commercial service</h3><p>Repeatable lots with quoted lead times, once the process is proven.</p></li>
      </ol>
      <div class="note silicon"><p><strong>Honest status:</strong> this division is not operating commercially yet. We are speaking with potential partners, customers and supporters.</p></div>
    </div>
  </div>
</section>
{cta("Partner, buy or support", "If you slice, polish or buy semiconductor wafers, or you back early industrial ventures, we would like to hear from you.", "Get in touch", "/contact/?topic=wafer-slicing")}
"""
add("/wafer-slicing/", "Silicon Wafer Slicing, 150 mm and 200 mm (In Development) | JSK Technologies",
    "JSK Technologies is developing an independent silicon wafer slicing service for 150 mm and 200 mm wafers in Gujarat. Partners and customers welcome.",
    wafer_body, priority="0.7", og_title="Silicon Wafer Slicing (In Development) | JSK Technologies")

# ---- About ------------------------------------------------------------------------
about_body = f"""
{page_head("About", "An engineering-led company, built in stages.",
           "JSK Technologies is a Bengaluru-based company working on precision diamond tooling and, separately, silicon wafer slicing.")}
<section class="section">
  <div class="wrap">
    <div class="prose narrow">
      <h2>Who we are</h2>
      <p>{escape(S["legal_name"])} is led by an engineer with a background in semiconductor equipment and new product introduction. That experience is why we focus on process control, measurement and documentation, the habits that matter when a customer needs the same result every time.</p>
      <p>We are starting with PCD tool regrinding and retipping because it is a clear, measurable service that machining shops need today. Wafer slicing is a longer project that builds on the same skills, and has its own <a href="/wafer-slicing/">page</a>.</p>
    </div>
  </div>
</section>
<section class="section soft">
  <div class="wrap">
    <span class="eyebrow">Roadmap</span>
    <h2>A staged path from tool services to semiconductor consumables</h2>
    <p class="lead">We grow one proven step at a time. Each stage starts only when the one before it has paying customers.</p>
    <ol class="steps">
      <li><h3>Stage 1 &middot; Now building</h3><p><strong>Industrial tool services.</strong> PCD retipping, regrinding and special tools for machining shops.</p></li>
      <li><h3>Stage 2 &middot; Next</h3><p><strong>Industrial tool manufacturing.</strong> Our own PCD tools and diamond grinding and polishing products.</p></li>
      <li><h3>Stage 3 &middot; Planned</h3><p><strong>Semiconductor consumables.</strong> Diamond-based consumables for wafer processing, such as pad conditioners and blades.</p></li>
      <li><h3>Stage 4 &middot; Long term</h3><p><strong>Advanced materials.</strong> CVD diamond heat spreaders and advanced packaging materials.</p></li>
    </ol>
    <p>Separately, we are developing an independent <a href="/wafer-slicing/">silicon wafer slicing</a> service in Gujarat.</p>
  </div>
</section>
{cta("Talk to us", "Customers, partners, suppliers and engineers who want to build with us are welcome.")}
"""
add("/about/", "About JSK Technologies | Precision Diamond Tooling, Bengaluru",
    "About JSK Technologies: precision diamond tooling services in Bengaluru, a staged roadmap, and a planned silicon wafer slicing facility in Gujarat.",
    about_body, priority="0.5")

# ---- Contact -----------------------------------------------------------------------
contact_items = [f'<li><strong>Email</strong><a href="mailto:{S["email"]}">{S["email"]}</a></li>']
if S["phone"]:
    _tel = re.sub(r"[^\d+]", "", S["phone"])
    contact_items.append('<li><strong>Phone</strong><a href="tel:' + _tel + '">' + escape(S["phone"]) + '</a></li>')
if S["whatsapp"]:
    contact_items.append(f'<li><strong>WhatsApp</strong><a href="https://wa.me/{S["whatsapp"]}" rel="noopener">Message us on WhatsApp</a></li>')
loc = ", ".join(x for x in [S["street"], S["city"], S["region"], S["postal"]] if x)
contact_items.append(f'<li><strong>Location</strong>{escape(loc)}</li>')
if S["linkedin"]:
    contact_items.append(f'<li><strong>LinkedIn</strong><a href="{S["linkedin"]}" rel="noopener">JSK Technologies on LinkedIn</a></li>')

contact_body = f"""
{page_head("Contact", "Tell us about the tools you run",
           "If your shop uses PCD or diamond tools, tell us which ones wear fastest and how you handle them today. Partners and engineers are welcome too.")}
<section class="section">
  <div class="wrap split">
    <div>
      <form id="enquiry-form" action="https://api.web3forms.com/submit" method="POST" data-mailto="{S["email"]}">
        <input type="hidden" name="access_key" value="{S["web3forms_key"]}">
        <input type="hidden" name="subject" value="New enquiry from jskt.in">
        <input type="hidden" name="from_name" value="jskt.in website">
        <div class="hp" aria-hidden="true"><label>Leave this box empty <input type="checkbox" name="botcheck" tabindex="-1" autocomplete="off"></label></div>
        <div class="row">
          <div class="field"><label for="f-name">Your name</label><input id="f-name" name="name" type="text" autocomplete="name" required></div>
          <div class="field"><label for="f-company">Company</label><input id="f-company" name="company" type="text" autocomplete="organization"></div>
        </div>
        <div class="row">
          <div class="field"><label for="f-email">Email</label><input id="f-email" name="email" type="email" autocomplete="email" required></div>
          <div class="field"><label for="f-phone">Phone or WhatsApp (optional)</label><input id="f-phone" name="phone" type="tel" autocomplete="tel"></div>
        </div>
        <div class="field">
          <label for="f-role">I am a</label>
          <select id="f-role" name="role">
            <option value="Machining shop / tool user">Machining shop / tool user</option>
            <option value="Tool or material supplier">Tool or material supplier</option>
            <option value="Engineer interested in joining">Engineer interested in joining</option>
            <option value="Investor">Investor</option>
            <option value="Other">Other</option>
          </select>
        </div>
        <div class="field">
          <label for="f-topic">What is this about?</label>
          <select id="f-topic" name="topic">
            <option value="pcd-regrinding">PCD regrinding</option>
            <option value="pcd-retipping">PCD retipping</option>
            <option value="special-pcd-tools">Special PCD tools</option>
            <option value="wafer-slicing">Wafer slicing: partner, customer or supporter</option>
            <option value="other">Something else</option>
          </select>
        </div>
        <div class="field">
          <label for="f-message">Your message</label>
          <textarea id="f-message" name="message" required></textarea>
          <span class="help">For tools: type, diameter, the material you machine, the wear you see and quantity.</span>
        </div>
        <p class="help">By sending this form you agree that we may use your details to reply to you. See our <a href="/privacy/">privacy policy</a>.</p>
        <div id="form-status" class="form-status" role="status" tabindex="-1" hidden></div>
        <div><button class="btn btn-primary" type="submit">Send enquiry</button></div>
      </form>
    </div>
    <div>
      <h2>Direct contact</h2>
      <ul class="contact-list">
        {"".join(contact_items)}
      </ul>
    </div>
  </div>
</section>
"""
add("/contact/", "Contact JSK Technologies | PCD Tool Enquiries, Bengaluru",
    "Send an enquiry to JSK Technologies about PCD tool regrinding, retipping, special PCD tools or wafer slicing.",
    contact_body, priority="0.8")

# ---- Privacy -----------------------------------------------------------------------
privacy_body = f"""
{page_head("Privacy policy", "Privacy policy", "How we handle the details you send us. Last updated 12 December 2026.")}
<section class="section">
  <div class="wrap narrow prose">
    <p>{escape(S["legal_name"])} ("we") runs this website. This notice explains what personal data we collect through it and why, in line with India's Digital Personal Data Protection Act, 2023.</p>
    <h2>What we collect</h2>
    <p>Only what you type into the enquiry form: your name, company, email address, phone number (optional) and message. We do not use advertising cookies or trackers.</p>
    <h2>Why we use it</h2>
    <p>To reply to your enquiry and to carry out any work you ask us to quote. We do not sell your data.</p>
    <h2>Who handles it</h2>
    <p>Form submissions are passed to our email through a form-processing service (Web3Forms). The website is hosted by Cloudflare, which may process technical data such as your IP address to deliver the site and keep it secure. If we switch on privacy-friendly visit statistics, they do not use cookies.</p>
    <h2>How long we keep it</h2>
    <p>We keep enquiry emails for as long as needed to deal with your request and our business records, and then delete them.</p>
    <h2>Your rights</h2>
    <p>You can ask us to show you the personal data we hold about you, correct it, or delete it, and you can withdraw your consent at any time. Email <a href="mailto:{S["email"]}">{S["email"]}</a> and we will respond within a reasonable time.</p>
    <h2>Grievances</h2>
    <p>Write to the same address with "Privacy" in the subject line.</p>
    <h2>Changes</h2>
    <p>If this notice changes, the new version will appear on this page with a new date.</p>
  </div>
</section>
"""
add("/privacy/", "Privacy Policy | JSK Technologies",
    "How JSK Technologies handles the personal data you send through its website enquiry form.",
    privacy_body, priority="0.2")

# ---- 404 ---------------------------------------------------------------------------
nf_body = """
<section class="section">
  <div class="wrap narrow">
    <span class="eyebrow">Error 404</span>
    <h1>We could not find that page.</h1>
    <p class="lead">The link may be out of date or mistyped. Try one of these instead.</p>
    <ul class="checks">
      <li><a href="/">Home</a></li>
      <li><a href="/pcd-regrinding/">PCD regrinding</a> and <a href="/pcd-retipping/">retipping</a></li>
      <li><a href="/wafer-slicing/">Wafer slicing</a></li>
      <li><a href="/contact/">Contact us</a></li>
    </ul>
  </div>
</section>
"""
write("404.html", layout("/404.html", "Page not found | JSK Technologies",
                         "The page you were looking for could not be found.", nf_body, noindex=True))

# =============================================================================
# robots, sitemap, headers
# =============================================================================
write("robots.txt", f"""User-agent: *
Allow: /

Sitemap: {S['url']}/sitemap.xml
""")

urls = "\n".join(
    f"  <url><loc>{S['url']}{p}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>" for p, pr in PAGES)
write("sitemap.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
""")

csp = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://static.cloudflareinsights.com",
    "style-src 'self'",
    "img-src 'self' data:",
    "font-src 'self'",
    "connect-src 'self' https://api.web3forms.com https://cloudflareinsights.com",
    "form-action 'self' https://api.web3forms.com",
    "base-uri 'self'",
    "frame-ancestors 'none'",
    "object-src 'none'",
    "upgrade-insecure-requests",
])
write("_headers", f"""/*
  Strict-Transport-Security: max-age=31536000
  Content-Security-Policy: {csp}
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()
  Cross-Origin-Opener-Policy: same-origin

/assets/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/assets/style.css
  Cache-Control: public, max-age=31536000, immutable

/assets/site.js
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  Cache-Control: public, max-age=86400
""")

print(f"Built {len(PAGES)} pages + 404, robots.txt, sitemap.xml, _headers into {OUT}")
