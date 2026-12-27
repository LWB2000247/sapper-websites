#!/usr/bin/env python3
"""Render the static site from site.config.json (the single place to change brand name,
domain, footer/DBA text, contact details, form_email, clarity_id, and nav_links).
Usage: python3 build.py
Writes index.html, thanks.html, terms.html, privacy.html, legal-notice.html, sitemap.xml, robots.txt
(and CNAME if write_cname is true).
terms.html, privacy.html and legal-notice.html keep the Lawyer's sentences. build.py only adds
heading ids, a contents line on Terms and Privacy, and the Legal Notice date if it is missing.
Those three pages are indexable and in the sitemap. thanks.html is noindex and not in the sitemap."""
import json, pathlib, re, urllib.parse, html
root = pathlib.Path(__file__).parent
cfg = json.loads((root / "site.config.json").read_text())
vals = {}
for k, v in cfg.items():
    if isinstance(v, (dict, list)):
        continue
    vals[k] = html.escape(str(v), quote=True)
vals["brand_name_url"] = urllib.parse.quote(cfg["brand_name"])
# The slogan is three short beats. The last one is the accent line in the hero.
beats = [part.strip() + "." for part in str(cfg.get("slogan", "")).split(".") if part.strip()]
while len(beats) < 3:
    beats.append("")
for i, beat in enumerate(beats[:3], start=1):
    vals["slogan_line_%d" % i] = html.escape(beat, quote=True)

def nav_html(prefix):
    parts = []
    for item in cfg.get("nav_links", []):
        href = str(item["href"])
        if prefix and href.startswith("#"):
            href = prefix + href
        parts.append('<a href="%s">%s</a>' % (html.escape(href, quote=True), html.escape(str(item["label"]))))
    return "".join(parts)

def page_nav(home):
    cta = str(cfg.get("nav_cta_href", "#start"))
    if not home and cta.startswith("#"):
        cta = "/" + cta
    return {"nav_html": nav_html("" if home else "/"), "nav_cta_href": html.escape(cta, quote=True)}

def render(t, extra=None):
    # {{#key}}...{{/key}} is omitted when that config value is empty.
    def keep(m):
        if str(cfg.get(m.group(1), "")).strip():
            return m.group(2)
        return ""
    t = re.sub(r"\{\{#(\w+)\}\}(.*?)\{\{/\1\}\}", keep, t, flags=re.S)
    data = dict(vals)
    if extra:
        data.update(extra)
    for k, v in data.items():
        t = t.replace("{{%s}}" % k, v)
    assert "{{" not in t, "unresolved placeholder"
    return t

def slugify(inner):
    text = html.unescape(re.sub(r"<[^>]+>", "", inner)).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "section"

def prepare_legal(body, fname):
    if fname == "legal-notice.html" and "Last updated:" not in body:
        body = body.replace("</h1>", "</h1>\n<p>Last updated: October 23, 2026</p>", 1)
    seen = {}
    heads = []
    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        sid = slugify(inner)
        n = seen.get(sid, 0) + 1
        seen[sid] = n
        if n > 1:
            sid = "%s-%d" % (sid, n)
        if "id=" not in attrs:
            attrs = attrs + ' id="%s"' % sid
        else:
            found = re.search(r'id="([^"]+)"', attrs)
            if found:
                sid = found.group(1)
        label = html.unescape(re.sub(r"<[^>]+>", "", inner))
        heads.append((sid, label))
        return "<h2%s>%s</h2>" % (attrs, inner)
    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, body, flags=re.S)
    if fname in ("terms.html", "privacy.html") and heads:
        items = "\n".join(
            '  <li><a href="#%s">%s</a></li>' % (html.escape(sid, quote=True), html.escape(label))
            for sid, label in heads)
        toc = '<nav class="legal-contents" aria-label="Contents">\n<p>Contents</p>\n<ul>\n%s\n</ul>\n</nav>' % items
        if "</h1>" in body:
            body = body.replace("</h1>", "</h1>\n" + toc, 1)
        else:
            body = toc + "\n" + body
    return body

(root / "index.html").write_text(render((root / "src/index.template.html").read_text(), page_nav(True)))
(root / "thanks.html").write_text(render((root / "src/thanks.template.html").read_text(), page_nav(False)))
legal_src = (root / "src/legal.template.html").read_text()
legal_pages = [
    ("terms.html", "Terms of Service", "The terms for using the Sapper Websites site and requesting a website from us."),
    ("privacy.html", "Privacy Policy", "How Sapper Websites collects, uses and shares personal information."),
    ("legal-notice.html", "Legal Notice", "Who operates Sapper Websites, and how to contact us."),
]
for fname, title, desc in legal_pages:
    body = prepare_legal((root / "src/legal" / fname).read_text().strip(), fname)
    page = render(legal_src.replace("{{legal_body}}", "@@LEGAL_BODY@@")
                  .replace("{{legal_title}}", html.escape(title, quote=True))
                  .replace("{{legal_description}}", html.escape(desc, quote=True))
                  .replace("{{legal_file}}", fname), page_nav(False))
    (root / fname).write_text(page.replace("@@LEGAL_BODY@@", body))
OFFER = "First 10 clients: $0 build, then $50/month for 6 months ($300 total minimum). We build your preview page first, targeting 48 hours after you send us your business details. If you don't like it, you pay nothing and walk away. Once you approve it to go live, the 6-month plan covers hosting, a standard domain and reasonable text or photo updates, then continues month-to-month at $50/month with 30 days' email notice to cancel. Standard pricing after the first 10 clients: $450 build and $100/month management. Prices in US dollars, plus any sales tax that applies."
PORTFOLIO = "We are offering this to our first 10 clients to build our client portfolio and show what we can do. If you are happy with the live site, an honest testimonial is appreciated, never required."
OWNERSHIP = "The preview stays our property until you sign the written agreement and make your first monthly payment, and nothing goes live before then."
BUILD_LINE = "I build each site with modern tools, including AI, and check and finish every page myself."
COST = OFFER + " " + OWNERSHIP + " " + PORTFOLIO + " 2 rounds of revisions included. Full terms, including payment and cancellation, are in the written agreement we send you by email before you commit."
WRITE = "No. You tell us about your business. " + BUILD_LINE
trades = [
    {
        "slug": "websites-for-plumbers",
        "title": "Websites for Plumbers",
        "h1": "Websites for plumbers",
        "demo": "/demos/plumbing-hvac.html",
        "lead": "A plumber needs a page that says what work you do and how a customer can call.",
        "description": "A 1-page website for plumbers, with services, service area, and a phone number or contact form. First 10 clients: $0 build, then $50/month for 6 months.",
        "blocks": [
            ("Getting calls", "The page puts your phone number and contact form where a visitor can find them, so a person with a leak can call or write."),
            ("Mobile speed", "The page is one column on a phone, with the services and the contact details near the top."),
            ("Local search visibility", "The page names the services and the area you serve, with clear headings a search engine can read."),
        ],
        "faqs": [
            ("How much does a website cost?", COST),
            ("What should a plumber's site include?", "A plumber's site should list the services you offer, the area you serve, your hours, and a phone number or contact form. The layout should work on a phone first."),
            ("Do I need to write the text myself?", WRITE),
            ("Will it work on phones?", "Yes. The page is checked on a phone first, and it works on tablets and desktops too."),
        ],
    },
    {
        "slug": "websites-for-roofers",
        "title": "Websites for Roofers",
        "h1": "Websites for roofers",
        "demo": "/demos/roofing.html",
        "lead": "A roofer needs a page that says what roof work you do and how a customer can ask for an estimate.",
        "description": "A 1-page website for roofers, with services, service area, and a phone number or contact form. First 10 clients: $0 build, then $50/month for 6 months.",
        "blocks": [
            ("Getting estimate requests", "The page puts your phone number and contact form where a visitor can find them, so a homeowner can ask for an estimate."),
            ("Mobile speed", "The page is one column on a phone, with the services and the contact details near the top."),
            ("Local search visibility", "The page names the services and the area you serve, with clear headings a search engine can read."),
        ],
        "faqs": [
            ("How much does a website cost?", COST),
            ("Can I show photos of my roofing work?", "Yes. You can send photos of your roofing work, and we place them on the page."),
            ("Can you redo my old roofing website?", "Yes. Add your current site or domain to the form, and we will tell you what we would build in its place."),
            ("Will it show up on Google?", "We build the page so search engines can read it: a clear heading, the services, the service area, and a layout that works on phones. Nobody can guarantee a ranking, and we do not."),
        ],
    },
    {
        "slug": "websites-for-dentists",
        "title": "Websites for Dentists",
        "h1": "Websites for dentists",
        "demo": "/demos/dental.html",
        "lead": "A dentist needs a page that says what care you offer and how a patient can ask for an appointment.",
        "description": "A 1-page website for dentists, with services, service area, and a phone number or contact form. First 10 clients: $0 build, then $50/month for 6 months.",
        "blocks": [
            ("Getting appointment requests", "The page puts your phone number and contact form where a visitor can find them, so a patient can ask for an appointment."),
            ("Mobile speed", "The page is one column on a phone, with the services and the contact details near the top."),
            ("Local search visibility", "The page names the services and the area you serve, with clear headings a search engine can read."),
        ],
        "faqs": [
            ("How much does a website cost?", COST),
            ("What should a dentist's site include?", "A dentist's site should list the care you offer, the area you serve, your hours, and a phone number or contact form. The layout should work on a phone first."),
            ("Can patients book appointments through the website?", "The page can include a contact form so a patient can ask for an appointment. We do not add a separate booking system unless you ask for one in the agreement."),
            ("Do I need to write the text myself?", WRITE),
        ],
    },
]
trade_src = (root / "src/trade.template.html").read_text()
for trade in trades:
    faqs = trade["faqs"]
    faq_html = "\n".join(
        "          <details>\n            <summary>%s</summary>\n            <p>%s</p>\n          </details>" % (html.escape(q), html.escape(a))
        for q, a in faqs
    )
    faq_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faqs
        ],
    }, ensure_ascii=False, separators=(",", ":"))
    blocks = "\n".join(
        "        <h2>%s</h2>\n        <p>%s</p>" % (html.escape(h), html.escape(p))
        for h, p in trade["blocks"]
    )
    page = render(trade_src, {
        **page_nav(False),
        "trade_slug": trade["slug"],
        "trade_title": html.escape(trade["title"]),
        "trade_h1": html.escape(trade["h1"]),
        "trade_lead": html.escape(trade["lead"]),
        "trade_description": html.escape(trade["description"], quote=True),
        "demo_href": trade["demo"],
        "trade_blocks": blocks,
        "trade_faq_html": faq_html,
        "trade_faq_json": faq_json,
    })
    out = root / trade["slug"]
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page)

d = cfg["domain"]
# Indexable pages: home, the three trade pages, plus the three legal pages. thanks.html is noindex and not listed.
urls = [f"https://{d}/"] + [f"https://{d}/{t['slug']}/" for t in trades] + [f"https://{d}/{f}" for f, _, _ in legal_pages]
entries = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
(root / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n')
(root / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: https://{d}/sitemap.xml\n")
cname = root / "CNAME"
if cfg.get("write_cname"):
    cname.write_text(d + "\n")
elif cname.exists():
    cname.unlink()
print("built for", d)
