"""
Criticalspeed.com static site generator.

Reads the original site's content (content/pages.json, content/posts.json — exported
from the WordPress REST API), cleans it, and renders every page into the new design.

    python build.py

Output: index.html, <slug>/index.html, blog/..., programs/, camps/, brand-kit/
No dependencies beyond the Python standard library.
"""
import html
import json
import os
import re
import shutil
import sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(ROOT, "assets", "img")
LOCAL_IMGS = set(os.listdir(IMG_DIR)) if os.path.isdir(IMG_DIR) else set()

# `python build.py --app` builds the Android app version into app/www (bottom tab bar,
# app header, "More" menu, bundled fonts) instead of the website.
APP = "--app" in sys.argv
OUT = os.path.join(ROOT, "app", "www") if APP else ROOT

# Where the site is hosted. GitHub Pages serves it under /coachcal/; change to "/" on a custom domain.
# Only the 404 page needs this (every other page uses relative links).
SITE_BASE = "/coachcal/"

PHONE = "403 660 7002"
PHONE_TEL = "+14036607002"
EMAIL = "coachcal@criticalspeed.com"
ADDRESS = "2628 19th Ave SW, Calgary, AB Canada T3E 7G1"
INSTAGRAM = "https://www.instagram.com/criticalspeedracing"
FACEBOOK = "https://www.facebook.com/CriticalSpeedRacingTeam/"

# --------------------------------------------------------------------------------------
# Navigation (mirrors the original site's menu)
# --------------------------------------------------------------------------------------
NAV = [
    ("About Cal", [
        ("CoachCal", "coachcal", "Bio, titles & coaching record"),
        ("Public Speaking", "public-speaking", "Book CoachCal for your event"),
        ("Published Work", "published-work", "Articles & research"),
        ("Advisory Board", "advisory-board", "The people behind CSR"),
    ]),
    ("Team", [
        ("Team CSR", "team-csr", "Join the Criticalspeed Racing team"),
        ("Criticalspeed", "criticalspeed", "Who we are"),
        ("CSR Uniqueness", "csr-uniqueness", "What makes CSR different"),
    ]),
    ("Programs", [
        ("All Programs", "programs", "Compare every option"),
        ("Bronze Program", "bronze-program", "Group triathlon training"),
        ("Silver Program", "silver-program", "Group + bimonthly 1-on-1"),
        ("Gold Program", "gold-program", "Full personal attention"),
        ("Monthly One-on-One Consultation", "monthly-one-on-one-consultation-program", "Meet CoachCal monthly"),
        ("Online Coaching", "online-coaching", "Train with CoachCal anywhere"),
        ("Learn to Cycle", "learn-to-cycle", "Road & gravel skills"),
        ("Group Running Programs", "group-running-programs", "Intervals, track & long runs"),
        ("Swimming Programs", "swimming-programs", "Coached swims at MRU"),
        ("Ultra Running Program", "ultra-running-program", "Road & trail ultras"),
        ("CSR Programs & Coaching Options", "csr-programs-and-coaching-options", "Evening & daytime schedules"),
        ("Daytime Fitness Triathlon", "daytime-fitness-triathlon-program", "For parents & shift workers"),
    ]),
    ("Health", [
        ("Fat Loss", "fat-loss", "Body composition coaching"),
        ("Personal Fitness", "personal-fitness", "Get fit, stay fit"),
    ]),
    ("Camps", [
        ("All Camps & Sessions", "camps", "Every camp in one place"),
        ("Coeur D'Alene Camp", "coeur-dalene-camp", "IronSpeed race-course camp"),
        ("High Altitude / Volume Camps", "high-altitude-volume-camps", "Train high in the Rockies"),
        ("Synergy IronSpeed Hawaii", "17th-annual-synergy-ironspeed-hawaii", "17th annual Kona camp"),
        ("Bike Training Session", "new-saturday-12-130pm-bike-training-session", "Saturdays 12–1:30pm"),
        ("Services", "services", "Testing, bike fit & more"),
        ("CSR BRICK Sessions", "csr-brick-sessions", "Bike-to-run training"),
        ("Snowshoeing / Hiking", "snowshoeing-hiking", "Winter mountain volume"),
    ]),
    ("Resources", [
        ("CSR Uniqueness", "csr-uniqueness", "Our coaching philosophy"),
        ("Online Zoom Bike & Conditioning", "online-zoom-bike-intervals-and-body-conditioning", "Train from home"),
        ("Consultation & Advanced Testing", "consultation-and-advanced-testing", "Know your numbers"),
        ("Drop-in", "drop-in", "Drop-in rates"),
        ("Policies", "policies", "Program policies"),
    ]),
]

FOOTER_COLS = [
    ("Coaching", [("CoachCal", "coachcal"), ("Public Speaking", "public-speaking"),
                  ("Published Work", "published-work"), ("Advisory Board", "advisory-board")]),
    ("Programs", [("Bronze Program", "bronze-program"), ("Silver Program", "silver-program"),
                  ("Gold Program", "gold-program"), ("Group Running Programs", "group-running-programs"),
                  ("Learn to Cycle", "learn-to-cycle"),
                  ("Monthly One-on-One", "monthly-one-on-one-consultation-program")]),
    ("Team", [("Criticalspeed", "criticalspeed"), ("CSR Uniqueness", "csr-uniqueness"), ("Team CSR", "team-csr")]),
    ("Resources", [("Consultation & Advanced Testing", "consultation-and-advanced-testing"),
                   ("CSR BRICK Sessions", "csr-brick-sessions"), ("Drop-in", "drop-in"),
                   ("Legal Policy", "legal-policy"), ("Policies", "policies")]),
]

# Section (eyebrow) + hero image for each content page
SECTION_OF = {}
for group, items in NAV:
    for _label, slug, _d in items:
        SECTION_OF.setdefault(slug, group)
SECTION_OF.update({
    "legal-policy": "Resources", "the-athlete": "Team", "online-distance-coaching": "Programs",
    "computrainer-time-trials-for-ironman": "Programs", "focus-tri-race-programs": "Programs",
    "ironspeed-penticton": "Camps", "womens-ironspeed-hawaii": "Camps",
    "11th-annual-ironspeed-hawaii-final-payment": "Camps", "program-application": "Start Today",
})

HERO_IMG = {
    "About Cal": "Calconfident.webp", "Team": "triathlonimage.webp", "Programs": "running.webp",
    "Health": "strength.webp", "Camps": "mountainbike.webp", "Resources": "Swimming.webp",
    "Blog": "triathlonimage.webp", "Start Today": "hyrox.webp",
}
HERO_IMG_SLUG = {
    "swimming-programs": "Swimming.webp", "learn-to-cycle": "mountainbike.webp",
    "group-running-programs": "running.webp", "ultra-running-program": "running.webp",
    "fat-loss": "strength.webp", "personal-fitness": "hyrox.webp",
    "online-zoom-bike-intervals-and-body-conditioning": "mountainbike.webp",
    "new-saturday-12-130pm-bike-training-session": "mountainbike.webp",
    "csr-brick-sessions": "triathlonimage.webp", "snowshoeing-hiking": "running.webp",
    "17th-annual-synergy-ironspeed-hawaii": "Swimming.webp",
    "womens-ironspeed-hawaii": "Swimming.webp",
}

TITLE_FIX = {"17th-annual-synergy-ironspeed-hawaii": "17th Annual Synergy IronSpeed Hawaii"}

SKIP_PAGES = {"home", "blog"}  # rendered by hand below

# Text that is clearly an editing note pasted onto the live site by mistake — removed.
STRIP_PHRASES = [
    r"<p>\s*One thing I would.*?</p>",
]


# --------------------------------------------------------------------------------------
# Content cleaning
# --------------------------------------------------------------------------------------
ALLOWED = {"h2", "h3", "h4", "h5", "h6", "p", "ul", "ol", "li", "a", "img", "strong", "b",
           "em", "i", "br", "table", "thead", "tbody", "tr", "td", "th", "blockquote",
           "figure", "figcaption", "hr"}
VOID = {"br", "img", "hr"}
DROP_WITH_CONTENT = {"script", "style", "form", "noscript", "iframe", "svg", "select", "button"}
RENAME = {"h1": "h2", "b": "strong", "i": "em"}


class Cleaner(HTMLParser):
    def __init__(self, slugs, post_slugs, prefix):
        super().__init__(convert_charrefs=False)
        self.out = []
        self.skip = 0
        self.slugs = slugs
        self.post_slugs = post_slugs
        self.prefix = prefix
        self.stack = []

    def handle_starttag(self, tag, attrs):
        if tag in DROP_WITH_CONTENT:
            self.skip += 1
            return
        if self.skip:
            return
        tag = RENAME.get(tag, tag)
        if tag not in ALLOWED:
            return
        a = dict(attrs)
        attr = ""
        if tag == "a":
            href = a.get("href") or ""
            new, external = rewrite_link(href, self.slugs, self.post_slugs, self.prefix)
            if not new:
                self.stack.append(None)
                return
            attr = f' href="{html.escape(new, quote=True)}"'
            if external:
                attr += ' target="_blank" rel="noopener"'
        elif tag == "img":
            src = rewrite_img(a.get("src") or "", self.prefix)
            if not src:
                return
            alt = a.get("alt") or ""
            attr = f' src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}" loading="lazy"'
        elif tag in ("td", "th") and a.get("colspan"):
            attr = f' colspan="{html.escape(a["colspan"])}"'
        self.out.append(f"<{tag}{attr}>")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        tag = RENAME.get(tag, tag)
        if tag not in ALLOWED or tag in VOID:
            return
        if tag == "a" and self.stack and self.stack[-1] is None:
            self.stack.pop()
            return
        if tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                if t:
                    self.out.append(f"</{t}>")
                if t == tag:
                    break

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)

    def handle_entityref(self, name):
        if not self.skip:
            self.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self.skip:
            self.out.append(f"&#{name};")

    def result(self):
        while self.stack:
            t = self.stack.pop()
            if t:
                self.out.append(f"</{t}>")
        return "".join(self.out)


def rewrite_link(href, slugs, post_slugs, prefix):
    href = html.unescape(href).strip()
    if not href or href == "#":
        return None, False
    if href.startswith(("mailto:", "tel:")):
        if href.startswith("tel:"):
            return "tel:" + PHONE_TEL, False
        return href, False
    if "index.php" in href:
        # Links left over from the old Joomla site (broken on the live site too)
        for key, target in (("high-altitude", "high-altitude-volume-camps"), ("computrainer", "computrainer-time-trials-for-ironman"),
                            ("coachcal", "coachcal"), ("ironspirit", "camps")):
            if key in href:
                return f"{prefix}{target}/", False
        return None, False
    m = re.match(r"^(?:https?://(?:www\.)?criticalspeed\.com)?/([^?#]*)", href)
    if m and ("criticalspeed.com" in href or href.startswith("/")):
        path = m.group(1).strip("/")
        if path == "":
            return prefix + "", False
        last = path.split("/")[-1]
        if last in slugs:
            return f"{prefix}{last}/", False
        if last in post_slugs:
            return f"{prefix}blog/{last}/", False
        if path == "blog":
            return f"{prefix}blog/", False
        return "https://criticalspeed.com/" + path + ("/" if "." not in path else ""), True
    if href.startswith("http"):
        return href, True
    if href.startswith("www."):
        return "https://" + href, True
    return href, False


def rewrite_img(src, prefix):
    src = html.unescape(src)
    name = os.path.basename(src.split("?")[0])
    full = re.sub(r"-\d+x\d+(\.\w+)$", r"\1", name)
    for cand in (full, name):
        if cand in LOCAL_IMGS:
            return f"{prefix}assets/img/{cand}"
    return src if src.startswith("http") else ""


def clean(raw, slugs, post_slugs, prefix):
    c = Cleaner(slugs, post_slugs, prefix)
    c.feed(raw)
    out = c.result()
    for pat in STRIP_PHRASES:
        out = re.sub(pat, "", out, flags=re.S | re.I)
    out = re.sub(r"<(p|li|h\d|strong|em)>\s*(?:<br>\s*)*</\1>", "", out)
    out = re.sub(r"(<br>\s*)+</p>", "</p>", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    # Highlight price lines
    def price(m):
        tag, body = m.group(1), m.group(2)
        text = re.sub(r"<[^>]+>", "", body)
        if re.search(r"(\$\s?\d|\d+\.00|per month|plus gst)", text, re.I) and len(text) < 240:
            return f'<{tag} class="price-line">{body}</{tag}>'
        return m.group(0)
    out = re.sub(r"<(h3|h4)>(.*?)</\1>", price, out, flags=re.S)
    # Wrap tables for horizontal scroll on mobile
    out = out.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    return out.strip()


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


# --------------------------------------------------------------------------------------
# Layout pieces
# --------------------------------------------------------------------------------------
def e(s):
    return html.escape(s, quote=True)


STRIPES = '<span class="stripes" aria-hidden="true"><i></i><i></i><i></i></span>'

ICON = {
    "arrow": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "chev": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "phone": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 7l9 6 9-6" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="10" r="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17.5" cy="6.5" r="1.2" fill="currentColor"/></svg>',
    "fb": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v3H7v4h3v7h4v-7h3l1-4h-4V8.5c0-.3.2-.5.5-.5z" fill="currentColor"/></svg>',
    "check": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "menu": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h10" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    "close": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    "back": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "next": '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}


def _tab_svg(inner):
    return ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>')


TABS = [
    ("home", "Home", "", _tab_svg('<path d="M3.5 10.5L12 4l8.5 6.5V20a1 1 0 0 1-1 1H15v-6H9v6H4.5a1 1 0 0 1-1-1z"/>')),
    ("programs", "Programs", "programs/", _tab_svg('<path d="M6.5 7v10M3.5 9.5v5M17.5 7v10M20.5 9.5v5M6.5 12h11"/>')),
    ("camps", "Camps", "camps/", _tab_svg('<path d="M2.5 20l6.5-11 4 6.5 2.5-3.5 6 8z"/><circle cx="17" cy="6" r="2"/>')),
    ("blog", "Blog", "blog/", _tab_svg('<rect x="4" y="3.5" width="16" height="17" rx="2.5"/><path d="M8 8.5h8M8 12h8M8 15.5h5"/>')),
    ("more", "More", "more/", _tab_svg('<rect x="4" y="4" width="6.5" height="6.5" rx="1.6"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.6"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.6"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.6"/>')),
]


def active_tab(section, body_class):
    if body_class == "home":
        return "home"
    return {"Programs": "programs", "Camps": "camps", "Blog": "blog"}.get(section, "more")


def app_header(p, is_home):
    left = (f'<a class="app-icon-btn" href="tel:{PHONE_TEL}" aria-label="Call CoachCal">{ICON["phone"]}</a>' if is_home
            else f'<button class="app-icon-btn app-back" type="button" aria-label="Go back">{ICON["back"]}</button>')
    return f'''<header class="app-bar" id="top"><div class="app-bar-in">
  {left}
  <a class="app-logo" href="{p}" aria-label="Criticalspeed.com home"><img src="{p}assets/img/cslogofinalwhitered2026.webp" alt="Criticalspeed.com" width="700" height="198"></a>
  <a class="app-start" href="{p}program-application/">Start</a>
</div></header>'''


def tabbar(p, active):
    items = "".join(
        f'<a class="tab{" is-on" if k == active else ""}" href="{p}{href}"{" aria-current=page" if k == active else ""}>{svg}<span>{label}</span></a>'
        for k, label, href, svg in TABS)
    return f'<nav class="tabbar" aria-label="App sections">{items}</nav>'


def app_footer(p, active):
    return cta_band(p) + f'''<footer class="app-foot">
  <img src="{p}assets/img/cslogofinalwhitered2026.webp" alt="Criticalspeed.com" width="700" height="198" loading="lazy">
  <p>Expert coaching. Proven results.<br>Stronger athletes. Better people.</p>
  <div class="app-foot-links">
    <a href="tel:{PHONE_TEL}" aria-label="Call">{ICON["phone"]}</a><a href="mailto:{EMAIL}" aria-label="Email">{ICON["mail"]}</a>
    <a href="{INSTAGRAM}" aria-label="Instagram">{ICON["ig"]}</a><a href="{FACEBOOK}" aria-label="Facebook">{ICON["fb"]}</a>
  </div>
  <small>© 2026 Criticalspeed. All Rights Reserved.</small>
</footer>
{tabbar(p, active)}'''


def btn(label, href, kind="primary", extra=""):
    return f'<a class="btn btn-{kind}{(" " + extra) if extra else ""}" href="{e(href)}"><span>{e(label)}</span>{ICON["arrow"]}</a>'


def header(p, current_section=None):
    groups = []
    for group, items in NAV:
        links = "".join(
            f'<li><a href="{p}{slug}/"><strong>{e(label)}</strong><small>{e(desc)}</small></a></li>'
            for label, slug, desc in items)
        active = " is-active" if group == current_section else ""
        groups.append(
            f'<li class="nav-item has-menu{active}"><button class="nav-link" aria-expanded="false">{e(group)}{ICON["chev"]}</button>'
            f'<div class="mega"><ul class="mega-list{" cols-2" if len(items) > 6 else ""}">{links}</ul></div></li>')
    blog_active = " is-active" if current_section == "Blog" else ""
    return f'''<a class="skip" href="#main">Skip to content</a>
<div class="topbar"><div class="wrap topbar-in">
  <span class="topbar-tag">Professional Endurance Coaching · Calgary, Canada</span>
  <span class="topbar-links"><a href="tel:{PHONE_TEL}">{ICON["phone"]}{PHONE}</a><a href="mailto:{EMAIL}">{ICON["mail"]}{EMAIL}</a>
  <a class="soc" href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram">{ICON["ig"]}</a><a class="soc" href="{FACEBOOK}" target="_blank" rel="noopener" aria-label="Facebook">{ICON["fb"]}</a></span>
</div></div>
<header class="site-header" id="top"><div class="wrap header-in">
  <a class="brand" href="{p or './'}" aria-label="Criticalspeed.com home"><img src="{p}assets/img/cslogofinal2026.webp" alt="Criticalspeed.com — Professional Endurance Coaching" width="700" height="198"></a>
  <nav class="nav" aria-label="Main"><ul class="nav-list">{"".join(groups)}<li class="nav-item{blog_active}"><a class="nav-link" href="{p}blog/">Blog</a></li></ul></nav>
  <div class="header-cta">{btn("Start Today", p + "program-application/", "primary", "btn-sm")}</div>
  <button class="burger" aria-label="Open menu" aria-expanded="false">{ICON["menu"]}</button>
</div></header>'''


def cta_band(p):
    return f'''<section class="cta-band"><div class="wrap cta-in reveal">
  <div><p class="eyebrow light">{STRIPES}Your next race starts here</p>
  <h2>Ready to see what <span class="hl">you're capable of?</span></h2>
  <p>Whether you want to finish your first race or stand on the world podium, we'll help you get there.</p></div>
  <div class="cta-actions">{btn("Get Started Today", p + "program-application/", "primary")}{btn("Call " + PHONE, "tel:" + PHONE_TEL, "ghost-light")}</div>
</div></section>'''


def footer(p):
    cols = "".join(
        f'<div class="f-col"><h4>{e(t)}</h4><ul>' + "".join(f'<li><a href="{p}{s}/">{e(l)}</a></li>' for l, s in links) + "</ul></div>"
        for t, links in FOOTER_COLS)
    return cta_band(p) + f'''
<footer class="site-footer"><div class="wrap">
  <div class="f-top">
    <div class="f-brand">
      <img src="{p}assets/img/cslogofinalwhitered2026.webp" alt="Criticalspeed.com" width="700" height="198" loading="lazy">
      <p>Expert coaching. Proven results.<br>Stronger athletes. Better people.</p>
      <ul class="f-contact">
        <li><a href="tel:{PHONE_TEL}">{ICON["phone"]}[403] 660-7002</a></li>
        <li><a href="mailto:{EMAIL}">{ICON["mail"]}{EMAIL}</a></li>
        <li><span>{ICON["pin"]}Calgary, Alberta, Canada</span></li>
      </ul>
      <div class="f-social"><a href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram">{ICON["ig"]}</a><a href="{FACEBOOK}" target="_blank" rel="noopener" aria-label="Facebook">{ICON["fb"]}</a></div>
    </div>
    {cols}
  </div>
  <div class="f-bottom"><span>Copyright © 2026 Criticalspeed. All Rights Reserved.</span><img src="{p}assets/img/CSRTeamlogo.png" alt="CSR Team" width="60" height="55" loading="lazy"></div>
</div></footer>
<a class="to-top" href="#top" aria-label="Back to top">{ICON["chev"]}</a>'''


def page(title, body, p, section=None, description="", body_class=""):
    desc = description or "CoachCal (Calvin Zaryski) — world-class coaching for triathlon, running, cycling & HYROX in Calgary and online. 35+ years, 19 World Championship medals."
    if APP:
        viewport = "width=device-width, initial-scale=1, viewport-fit=cover"
        fonts = f'<link rel="stylesheet" href="{p}assets/fonts/fonts.css">'
        css = f'<link rel="stylesheet" href="{p}assets/css/style.css">\n<link rel="stylesheet" href="{p}assets/css/app.css">'
        top = app_header(p, body_class == "home" or "tab-root" in body_class)
        bottom = app_footer(p, active_tab(section, body_class))
        scripts = f'<script src="{p}assets/js/main.js" defer></script>\n<script src="{p}assets/js/app.js" defer></script>'
        body_class = (body_class + " is-app").strip()
    else:
        viewport = "width=device-width, initial-scale=1"
        fonts = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                 '<link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Roboto+Condensed:wght@500;700&family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">')
        css = f'<link rel="stylesheet" href="{p}assets/css/style.css">'
        top = header(p, section)
        bottom = footer(p)
        scripts = f'<script src="{p}assets/js/main.js" defer></script>'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="{viewport}">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{p}assets/img/Coachcal.webp">
<meta name="theme-color" content="#011E46">
<link rel="icon" href="{p}assets/img/CSRTeamlogo.png">
{fonts}
{css}
</head>
<body class="{body_class}">
{top}
<main id="main">
{body}
</main>
{bottom}
{scripts}
</body>
</html>
'''


def page_hero(title, section, p, img, sub=""):
    crumbs = f'<a href="{p or "./"}">Home</a><span>/</span>'
    if section and section not in ("Start Today",):
        crumbs += f'<span>{e(section)}</span><span>/</span>'
    crumbs += f'<span aria-current="page">{e(title)}</span>'
    return f'''<section class="page-hero"><div class="page-hero-bg" style="background-image:url('{p}assets/img/{img}')"></div>
  <div class="wrap page-hero-in">
    <nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>
    <p class="eyebrow light">{STRIPES}{e(section or "Criticalspeed")}</p>
    <h1 class="split">{e(title)}</h1>
    {f'<p class="page-hero-sub">{sub}</p>' if sub else ""}
  </div>
  <div class="hero-streaks" aria-hidden="true"><i></i><i></i><i></i></div>
</section>'''


def sidebar(slug, section, p):
    related = []
    for group, items in NAV:
        if group == section:
            related = [(l, s) for l, s, _ in items if s != slug]
    rel = ""
    if related:
        rel = '<div class="side-card"><h3>More in ' + e(section) + '</h3><ul class="side-links">' + "".join(
            f'<li><a href="{p}{s}/">{e(l)}{ICON["arrow"]}</a></li>' for l, s in related[:8]) + "</ul></div>"
    return f'''<aside class="side">
  <div class="side-card side-cta">
    <img src="{p}assets/img/Coachcal.webp" alt="CoachCal" loading="lazy">
    <h3>Train with CoachCal</h3>
    <p>35+ years coaching Olympians, world champions and everyday athletes.</p>
    {btn("Start Today", p + "program-application/", "primary", "btn-block")}
    <ul class="side-contact">
      <li><a href="tel:{PHONE_TEL}">{ICON["phone"]}{PHONE}</a></li>
      <li><a href="mailto:{EMAIL}">{ICON["mail"]}{EMAIL}</a></li>
    </ul>
  </div>
  {rel}
</aside>'''


def write(rel_path, content):
    if APP:
        # The app's local web server does not map folders to index.html, so link to the file itself.
        content = re.sub(r'href="((?!https?:|mailto:|tel:|#|javascript:)[^"]*/)"', r'href="\1index.html"', content)
        content = content.replace('href=""', 'href="index.html"')
    out = os.path.join(OUT, rel_path)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# --------------------------------------------------------------------------------------
# Home page
# --------------------------------------------------------------------------------------
STATS = [
    ("cup.webp", 12, "", "World Championships"),
    ("star.webp", 38, "", "National Champions"),
    ("racer.webp", 36, "", "Ironman Hawaii Qualifiers"),
    ("medal.webp", 2, "", "Olympians Coached"),
    ("mountain.webp", 3, "", "Athletes Summited Mt. Everest"),
    ("group.webp", 1000, "+", "Athletes Transformed"),
]

DISCIPLINES = [
    ("Triathlon", "Swim. Bike. Run. One sport, endless possibilities.", "triathlonimage.webp", "17th-annual-synergy-ironspeed-hawaii"),
    ("Running", "From 5K to ultramarathon. Run stronger, smarter, farther.", "running.webp", "ultra-running-program"),
    ("Cycling", "Build power, endurance and confidence on the bike.", "mountainbike.webp", "learn-to-cycle"),
    ("Hybrid / HYROX", "Run. Functional fitness. Sleds. Strength. Train for more.", "hyrox.webp", "program-application"),
    ("Swimming", "Technique. Endurance. Confidence in every stroke.", "Swimming.webp", "swimming-programs"),
    ("Strength & Conditioning", "Move better. Get stronger. Perform at your best.", "strength.webp", "personal-fitness"),
]

WHY = [
    ("Personalized Coaching", "Training built for you. Your life. Your goals."),
    ("Team Environment", "Train with a supportive community."),
    ("Science + Experience", "Data-driven. Athlete tested. Proven results."),
    ("Test & Analysis", "Know your numbers. Track your progress."),
    ("Camps & Clinics", "Train. Learn. Connect. Elevate your potential."),
]

ATHLETES = [
    ("Carol Montgomery", "Triathlon Commonwealth Gold Medalist / Olympian"),
    ("Jill Savege", "Triathlon Pan Am Champion, Olympian"),
    ("Tate Haugan", "XTERRA Pan American Amateur Champion / World 15-19 XTERRA Champion"),
    ("Bev Watson", "World 60-64 2013 Ironman (World Record) and XTERRA Champion"),
    ("Chuckie V", "1999 Ironman Canada Champion"),
    ("Tom Evans", "Ironman Champion"),
    ("Myron Tetreault", "2012 Ironman Texas AG 45-49 Champion"),
    ("Susanne Boyd", "2012 Ironman Canada AG 35-39 Champion, 3X Kona Participant"),
    ("Danelle Kabush", "2nd Pro Female 2008, 5th Pro 2011 XTERRA Worlds"),
    ("Jaden Porte", "3rd Overall, 2023 Victoria 70.3 / 2nd Overall Calgary 2023"),
    ("Emily Wagner", "Junior Elite Triathlete (7th at the World Junior Championships)"),
    ("Rosemarie Gerspacher", "Top Female Amateur IMCan 2006 and IMCdA 2007"),
]

TIERS = [
    ("Bronze", "bronze-program", "$400", "/mo + GST", "Group triathlon training built around your goal race.",
     ["Weekly training email updates", "3 coached swims / week", "3 group runs incl. intervals",
      "2 Zoom bike & conditioning / week", "BRICKs, snowshoe & simulated tris", "Mini volume camps every 6 weeks"], False),
    ("Silver", "silver-program", "$650", "/mo + GST", "Everything in Bronze plus more personal attention.",
     ["One-on-one meeting with CoachCal bimonthly", "2 advanced testing sessions over 8 months",
      "Coached swims, group runs & cycling", "BRICK sessions & mini volume camps",
      "Married couples discount of 10%", "Unlimited phone & email access"], True),
    ("Gold", "gold-program", "$1000", "/mo + GST", "The full CoachCal experience — monthly one-on-one.",
     ["One-on-one meeting with CoachCal monthly", "4 advanced testing sessions over 12 months",
      "2 Computrainer MultiRider sessions / week", "All group swims, runs & BRICKs",
      "Mini volume camps every 6 weeks", "Married couples discount of 10%"], False),
]


def home(pages, posts):
    p = ""
    stats = "".join(
        f'<div class="stat reveal" style="--d:{i * 80}ms"><img src="assets/img/{img}" alt="" width="64" height="64" loading="lazy">'
        f'<div class="stat-num"><span class="count" data-to="{n}">0</span>{s}</div><div class="stat-label">{e(l)}</div></div>'
        for i, (img, n, s, l) in enumerate(STATS))
    disc = "".join(
        f'<a class="disc-card reveal" style="--d:{(i % 3) * 90}ms" href="{slug}/">'
        f'<img src="assets/img/{img}" alt="" loading="lazy"><div class="disc-body"><span class="disc-num">0{i + 1}</span>'
        f'<h3>{e(t)}</h3><p>{e(d)}</p><span class="disc-more">Learn more {ICON["arrow"]}</span></div></a>'
        for i, (t, d, img, slug) in enumerate(DISCIPLINES))
    why = "".join(
        f'<div class="why-item reveal" style="--d:{i * 70}ms"><span class="why-num">0{i + 1}</span><h3>{e(t)}</h3><p>{e(d)}</p></div>'
        for i, (t, d) in enumerate(WHY))
    tiers = "".join(tier_card(t, p, i) for i, t in enumerate(TIERS))
    athletes = "".join(
        f'<li class="ath"><span class="ath-name">{e(n)}</span><span class="ath-res">{e(r)}</span></li>' for n, r in ATHLETES)
    latest = posts[:3]
    blog_cards = "".join(post_card(x, p) for x in latest)
    ticker_words = ["Triathlon", "Ironman", "HYROX", "Running", "Cycling", "Swimming", "Ultra", "XTERRA", "Strength"]
    ticker = "".join(f"<span>{w}</span>" for w in ticker_words) * 2

    body = f'''
<section class="hero">
  <div class="hero-bg" style="background-image:url('assets/img/triathlonimage.webp')"></div>
  <div class="hero-streaks" aria-hidden="true"><i></i><i></i><i></i></div>
  <div class="wrap hero-in">
    <div class="hero-copy">
      <p class="eyebrow light">{STRIPES}World-class endurance coaching</p>
      <h1 class="hero-title"><span class="line">Better Athletes,</span><span class="line">Stronger People.</span><span class="line hl">Extraordinary Results.</span></h1>
      <p class="hero-sub">World-class coaching for triathlon, running, cycling &amp; HYROX. From the first race to the world stage, we help you perform at your best and enjoy the journey.</p>
      <div class="hero-actions">{btn("Join the Team", "team-csr/", "primary")}{btn("Book a Consultation", "program-application/", "ghost-light")}</div>
      <ul class="hero-proof">
        <li><strong>35+</strong><span>Years coaching</span></li>
        <li><strong>19</strong><span>World Championship medals</span></li>
        <li><strong>1000+</strong><span>Athletes transformed</span></li>
      </ul>
    </div>
    <div class="hero-visual"><div class="hero-figure">
      <div class="hero-disc" aria-hidden="true"></div>
      <img class="hero-cal" src="assets/img/Coachcal.webp" alt="CoachCal, Calvin Zaryski" width="680" height="883">
      <div class="float-chip chip-a"><img src="assets/img/CSRTeamlogo.png" alt="" width="36" height="33"><div><strong>CoachCal</strong><span>Calvin Zaryski, MKin</span></div></div>
      <div class="float-chip chip-b"><strong>#1</strong><span>World-ranked IRONMAN 70.3 (AG)</span></div>
    </div></div>
  </div>
</section>

<div class="ticker" aria-hidden="true"><div class="ticker-track">{ticker}</div></div>

<section class="features">
  <div class="wrap feat-grid">
    <a class="feat reveal" href="learn-to-cycle/"><img class="feat-img" src="assets/img/mountainbike.webp" alt="" loading="lazy">
      <span class="feat-tag">Come out and ride</span><h3>Learn to Cycle</h3>
      <p>Whether you're new to cycling or looking to ride with more confidence, CoachCal will teach you to ride safely, smoothly, and with greater control.</p>
      <span class="disc-more">Learn more {ICON["arrow"]}</span></a>
    <a class="feat reveal" href="ultra-running-program/" style="--d:90ms"><img class="feat-img" src="assets/img/running.webp" alt="" loading="lazy">
      <span class="feat-tag">Run like never before</span><h3>Ultra Running</h3>
      <p>If you seek guidance on how to complete and even race an ultra marathon, road or trail, CoachCal can customize a program for your lifestyle.</p>
      <span class="disc-more">Learn more {ICON["arrow"]}</span></a>
    <a class="feat reveal" href="program-application/" style="--d:180ms"><img class="feat-img" src="assets/img/hyrox.webp" alt="" loading="lazy">
      <span class="feat-tag">Hybrid race training</span><h3>HYROX with CoachCal</h3>
      <p>Running, strength, functional movement and high-intensity conditioning — the endurance, power and mental toughness to perform when fatigue sets in.</p>
      <span class="disc-more">Apply now {ICON["arrow"]}</span></a>
  </div>
</section>

<section class="stats">
  <div class="wrap">
    <div class="sec-head center reveal"><p class="eyebrow">{STRIPES}The record</p><h2>Real experience. <span class="hl">Real results.</span></h2><p>35+ years of coaching at the highest level.</p></div>
    <div class="stat-grid">{stats}</div>
  </div>
</section>

<section class="meet">
  <div class="wrap meet-in">
    <div class="meet-visual reveal">
      <div class="meet-frame"><img src="assets/img/IMG_9465.webp" alt="CoachCal racing" loading="lazy"></div>
      <div class="meet-badge"><span class="big">19</span><span>World Championship Medals<br><small>11 Gold · 6 Silver · 2 Bronze</small></span></div>
    </div>
    <div class="meet-copy reveal" style="--d:120ms">
      <p class="eyebrow">{STRIPES}Meet CoachCal</p>
      <h2>Athlete. Scientist. <span class="hl">Coach. Mentor.</span></h2>
      <p class="lead">With over 35 years of racing and coaching at the highest level, CoachCal [Calvin Zaryski] blends real-world experience with exercise science to bring out the best in every athlete.</p>
      <ul class="checks">
        <li>{ICON["check"]}Master's in Exercise Physiology / Kinesiology</li>
        <li>{ICON["check"]}Certified Exercise Physiologist</li>
        <li>{ICON["check"]}35+ years of coaching and racing</li>
        <li>{ICON["check"]}Coached Olympians, World Champions &amp; everyday athletes just like you</li>
        <li>{ICON["check"]}Known for individualized coaching &amp; genuine care</li>
      </ul>
      <blockquote class="quote">"My mission is simple: to help you become the strongest, fastest, most confident version of yourself." <cite>— CoachCal</cite></blockquote>
      {btn("Learn More About CoachCal", "coachcal/", "dark")}
    </div>
  </div>
</section>

<section class="disciplines">
  <div class="wrap">
    <div class="sec-head reveal"><p class="eyebrow light">{STRIPES}What we coach</p><h2>Training that fits <span class="hl">your goals</span></h2></div>
    <div class="disc-grid">{disc}</div>
  </div>
</section>

<section class="tiers">
  <div class="wrap">
    <div class="sec-head center reveal"><p class="eyebrow">{STRIPES}Team CSR programs</p><h2>Choose your <span class="hl">level</span></h2><p>Calgary group programs are a 4-month commitment. Save up to 20% with 8, 10 or 12-month commitments.</p></div>
    <div class="tier-grid">{tiers}</div>
    <div class="tiers-more reveal">{btn("Compare all programs", "programs/", "outline")}{btn("Online coaching", "online-coaching/", "outline")}</div>
  </div>
</section>

<section class="why">
  <div class="wrap why-in">
    <div class="sec-head reveal"><p class="eyebrow">{STRIPES}Why train</p><h2>With <span class="hl">Criticalspeed?</span></h2>
      <p>CoachCal is the only coach in Canada to combine 12 World Triathlon Titles, multiple National Titles and top world rankings with advanced education in exercise science.</p>
      {btn("CSR Uniqueness", "csr-uniqueness/", "dark")}</div>
    <div class="why-grid">{why}</div>
  </div>
</section>

<section class="athletes">
  <div class="wrap">
    <div class="sec-head reveal"><p class="eyebrow light">{STRIPES}Real athletes</p><h2>Real <span class="hl">transformations.</span></h2><p>A few of the athletes CoachCal has coached.</p></div>
  </div>
  <div class="ath-rail reveal"><ul class="ath-track">{athletes}{athletes}</ul></div>
</section>

<section class="camps-strip">
  <div class="wrap camps-in">
    <div class="camps-copy reveal"><p class="eyebrow">{STRIPES}Camps &amp; clinics</p><h2>Train. Learn. <span class="hl">Connect.</span></h2>
      <p>From the 17th Annual Synergy IronSpeed Hawaii to Coeur D'Alene race-course camps, high-altitude volume weekends and EPIC Sunday BRICKs in the Rockies.</p>
      {btn("See all camps", "camps/", "primary")}</div>
    <div class="camps-list reveal" style="--d:120ms">
      {camp_row("Synergy IronSpeed Hawaii", "17th-annual-synergy-ironspeed-hawaii", "Kona, Hawaii", p)}
      {camp_row("Coeur D'Alene Camp", "coeur-dalene-camp", "Idaho, USA", p)}
      {camp_row("High Altitude / Volume Camps", "high-altitude-volume-camps", "Canadian Rockies", p)}
      {camp_row("CSR BRICK Sessions", "csr-brick-sessions", "Calgary", p)}
      {camp_row("Snowshoeing / Hiking", "snowshoeing-hiking", "Kananaskis & Banff", p)}
    </div>
  </div>
</section>

<section class="latest">
  <div class="wrap">
    <div class="sec-head row reveal"><div><p class="eyebrow">{STRIPES}From the blog</p><h2>Race reports &amp; <span class="hl">training tips</span></h2></div>{btn("All posts", "blog/", "outline")}</div>
    <div class="post-grid">{blog_cards}</div>
  </div>
</section>
'''
    return page("Criticalspeed.com | CoachCal — Professional Endurance Coaching", body, p, None, body_class="home")


def camp_row(title, slug, where, p):
    return f'<a class="camp-row" href="{p}{slug}/"><span class="camp-t">{e(title)}</span><span class="camp-w">{e(where)}</span>{ICON["arrow"]}</a>'


def tier_card(t, p, i=0):
    name, slug, price, per, desc, feats, featured = t
    li = "".join(f"<li>{ICON['check']}{e(f)}</li>" for f in feats)
    return f'''<article class="tier reveal{" featured" if featured else ""}" style="--d:{i * 90}ms">
  {'<span class="tier-flag">Most popular</span>' if featured else ""}
  <h3>{e(name)}</h3><p class="tier-desc">{e(desc)}</p>
  <div class="tier-price"><span class="amt">{price}</span><span class="per">{per}</span></div>
  <ul class="tier-feats">{li}</ul>
  {btn("View " + name + " Program", p + slug + "/", "primary" if featured else "dark", "btn-block")}
</article>'''


def post_card(x, p):
    title = strip_tags(x["title"]["rendered"])
    ex = strip_tags(x.get("excerpt", {}).get("rendered", ""))
    ex = re.sub(r"\s*\[(?:&hellip;|…)\]\s*$", "…", ex)
    if len(ex) > 150:
        ex = ex[:147].rsplit(" ", 1)[0] + "…"
    img = first_img(x["content"]["rendered"], p)
    media = f'<img src="{e(img)}" alt="" loading="lazy">' if img else f'<div class="post-ph">{STRIPES}<span>{e(title[:1])}</span></div>'
    return f'''<a class="post-card reveal" href="{p}blog/{x["slug"]}/">
  <div class="post-media">{media}</div>
  <div class="post-body"><h3>{e(title)}</h3><p>{e(ex)}</p><span class="disc-more">Read more {ICON["arrow"]}</span></div>
</a>'''


def first_img(raw, p):
    m = re.search(r'<img[^>]+src="([^"]+)"', raw or "")
    if not m:
        return ""
    return rewrite_img(m.group(1), p)


# --------------------------------------------------------------------------------------
# Overview pages
# --------------------------------------------------------------------------------------
OTHER_PROGRAMS = [
    ("Monthly One-on-One Consultation", "monthly-one-on-one-consultation-program", "$225 / month",
     "Meet CoachCal to outline your program, body composition, nutrition, race selection and strategy."),
    ("Online Coaching", "online-coaching", "$450 USD first 2 months, then $200 USD / month",
     "One program, one rate: monthly plans, nutrition analysis, testing, race strategy and unlimited contact."),
    ("Daytime Fitness Triathlon", "daytime-fitness-triathlon-program", "$400 / month",
     "For moms, dads, entrepreneurs and shift workers. M–F daytime training. Limited to 10 athletes."),
    ("CSR Programs & Coaching Options", "csr-programs-and-coaching-options", "$350 / month",
     "Evening and daytime triathlon program schedules, plus Sunday EPIC BRICK sessions."),
    ("Group Running Programs", "group-running-programs", "From $125 + GST / month",
     "Long intervals, track sessions and long runs every week with the CSR running group."),
    ("Swimming Programs", "swimming-programs", "From $100 / month",
     "Coached pool sessions at Mount Royal University and open-water swims from mid-June."),
    ("Ultra Running Program", "ultra-running-program", "From $200 + GST / month",
     "Personal program design or group ultra training weekends — road or trail."),
    ("Learn to Cycle", "learn-to-cycle", "$200 private lesson (90 min)",
     "Bike handling, safety, shifting, climbing, descending and maintenance on road or gravel."),
]

CAMPS = [
    ("17th Annual Synergy IronSpeed Hawaii", "17th-annual-synergy-ironspeed-hawaii", "Swimming.webp"),
    ("Coeur D'Alene Camp", "coeur-dalene-camp", "triathlonimage.webp"),
    ("High Altitude / Volume Camps", "high-altitude-volume-camps", "mountainbike.webp"),
    ("Women's IronSpeed Hawaii", "womens-ironspeed-hawaii", "Swimming.webp"),
    ("Ironspeed Penticton", "ironspeed-penticton", "triathlonimage.webp"),
    ("CSR BRICK Sessions", "csr-brick-sessions", "running.webp"),
    ("Saturday Bike Training Session", "new-saturday-12-130pm-bike-training-session", "mountainbike.webp"),
    ("Snowshoeing / Hiking", "snowshoeing-hiking", "running.webp"),
    ("Online Zoom Bike & Conditioning", "online-zoom-bike-intervals-and-body-conditioning", "strength.webp"),
    ("Services", "services", "hyrox.webp"),
]


def programs_page():
    p = "../"
    tiers = "".join(tier_card(t, p, i) for i, t in enumerate(TIERS))
    others = "".join(
        f'<a class="prog-card reveal" style="--d:{(i % 2) * 80}ms" href="{p}{s}/"><div><h3>{e(t)}</h3><p>{e(d)}</p></div>'
        f'<div class="prog-foot"><span class="prog-price">{e(pr)}</span>{ICON["arrow"]}</div></a>'
        for i, (t, s, pr, d) in enumerate(OTHER_PROGRAMS))
    body = page_hero("All Programs", "Programs", p, "running.webp",
                     "Group team programs in Calgary, one-on-one coaching, and online coaching wherever you train.")
    body += f'''<section class="section"><div class="wrap">
  <div class="sec-head center reveal"><p class="eyebrow">{STRIPES}Team CSR · Calgary</p><h2>Bronze, Silver <span class="hl">or Gold</span></h2>
  <p>4-month minimum commitment. 10% off for 8 months · 15% off for 10 months · 20% off for 12 months. Prices include normal facility fees.</p></div>
  <div class="tier-grid">{tiers}</div>
</div></section>
<section class="section alt"><div class="wrap">
  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}More ways to train</p><h2>Find the right <span class="hl">fit</span></h2></div>
  <div class="prog-grid">{others}</div>
  <p class="fine reveal">All prices are subject to GST. Visa / Mastercard transactions are subject to a 5% surcharge. Please review our <a href="{p}policies/">policies</a>.</p>
</div></section>'''
    write("programs/index.html", page("All Programs | Criticalspeed.com", body, p, "Programs", body_class="tab-root"))


def camps_page():
    p = "../"
    cards = "".join(
        f'<a class="camp-card reveal" style="--d:{(i % 3) * 80}ms" href="{p}{s}/"><img src="{p}assets/img/{img}" alt="" loading="lazy">'
        f'<div class="camp-card-body"><h3>{e(t)}</h3><span class="disc-more">View details {ICON["arrow"]}</span></div></a>'
        for i, (t, s, img) in enumerate(CAMPS))
    body = page_hero("Camps & Sessions", "Camps", p, "mountainbike.webp",
                     "Train. Learn. Connect. Elevate your potential — on race courses, at altitude and in the Rockies.")
    body += f'<section class="section"><div class="wrap"><div class="camp-grid">{cards}</div></div></section>'
    write("camps/index.html", page("Camps & Sessions | Criticalspeed.com", body, p, "Camps", body_class="tab-root"))


# --------------------------------------------------------------------------------------
# Content pages
# --------------------------------------------------------------------------------------
def coachcal_intro(p):
    facts = [("19", "World Championship medals"), ("35+", "Years coaching professionally"),
             ("10", "World XTERRA titles"), ("2", "Olympians coached")]
    f = "".join(f'<div class="fact"><strong>{a}</strong><span>{e(b)}</span></div>' for a, b in facts)
    return f'''<section class="cal-intro"><div class="wrap cal-intro-in">
  <div class="cal-photo reveal"><img src="{p}assets/img/Coachcal.webp" alt="CoachCal, Calvin Zaryski" loading="lazy"></div>
  <div class="cal-copy reveal" style="--d:120ms">
    <p class="eyebrow">{STRIPES}Calvin "CoachCal" Zaryski</p>
    <h2>Athlete. Scientist. <span class="hl">Coach. Mentor.</span></h2>
    <p class="lead">Master's degree in Exercise Physiology specializing in endurance performance, certified Exercise Physiologist, and the race experience and psychological strategies for beginners, developing age groupers and aging athletes.</p>
    <div class="facts">{f}</div>
    <div class="hero-actions">{btn("Work with CoachCal", p + "program-application/", "primary")}{btn("Book a Talk", p + "public-speaking/", "outline")}</div>
  </div>
</div></section>'''


def application_page():
    p = "../"
    opts = ["Triathlon Program", "HYROX Programs", "Ultra Marathons", "Running Program", "Swim Program", "Bike Program", "Fitness Program"]
    chips = "".join(f'<label class="chip"><input type="checkbox" name="programs" value="{e(o)}"><span>{e(o)}</span></label>' for o in opts)
    body = page_hero("Start Today", "Start Today", p, "hyrox.webp",
                     "Thank you for your interest in one of our programs. Fill out the form below so that CoachCal can get back to you.")
    body += f'''<section class="section"><div class="wrap content-grid">
  <div class="form-card reveal">
    <h2>Program Application</h2>
    <form id="apply" class="apply" novalidate data-email="{EMAIL}">
      <div class="f-row two">
        <label>First Name *<input name="first" required autocomplete="given-name"></label>
        <label>Last Name *<input name="last" required autocomplete="family-name"></label>
      </div>
      <div class="f-row two">
        <label>Email Address *<input type="email" name="email" required autocomplete="email"></label>
        <label>Phone Number *<input type="tel" name="phone" required autocomplete="tel"></label>
      </div>
      <fieldset class="f-row"><legend>Programs you are interested in *</legend><div class="chips">{chips}</div></fieldset>
      <label class="f-row">Where are you now in your health goals? *<textarea name="now" maxlength="180" required></textarea><small class="count-chars">0 / 180</small></label>
      <label class="f-row">What would you like to achieve with our coaching? *<textarea name="goal" required></textarea></label>
      <label class="f-row">Are there any competitions you would like to compete in? *<textarea name="races" required></textarea></label>
      <p class="form-msg" role="status" aria-live="polite"></p>
      <button class="btn btn-primary" type="submit"><span>Submit Application</span>{ICON["arrow"]}</button>
    </form>
  </div>
  {sidebar("program-application", "Start Today", p)}
</div></section>'''
    write("program-application/index.html", page("Start Today — Program Application | Criticalspeed.com", body, p, "Start Today"))


def content_pages(pages, slugs, post_slugs):
    for x in pages:
        slug = x["slug"]
        if slug in SKIP_PAGES or slug == "program-application":
            continue
        p = "../"
        title = TITLE_FIX.get(slug) or strip_tags(x["title"]["rendered"])
        section = SECTION_OF.get(slug, "Criticalspeed")
        img = HERO_IMG_SLUG.get(slug) or HERO_IMG.get(section, "triathlonimage.webp")
        content = clean(x["content"]["rendered"], slugs, post_slugs, p)
        desc = strip_tags(content)[:155]
        body = page_hero(title, section, p, img)
        if slug == "coachcal":
            body += coachcal_intro(p)
        body += f'''<section class="section"><div class="wrap content-grid">
  <article class="prose reveal">{content}</article>
  {sidebar(slug, section, p)}
</div></section>'''
        write(f"{slug}/index.html", page(f"{title} | Criticalspeed.com", body, p, section, desc,
                                         body_class=f"page-{slug}"))


def blog(posts, slugs, post_slugs):
    p = "../"
    cards = "".join(post_card(x, p) for x in posts)
    body = page_hero("Blog", "Blog", p, "triathlonimage.webp", "Race reports, team results and training advice from CoachCal and Team CSR.")
    body += f'<section class="section"><div class="wrap"><div class="post-grid">{cards}</div></div></section>'
    write("blog/index.html", page("Blog | Criticalspeed.com", body, p, "Blog", body_class="tab-root"))
    for i, x in enumerate(posts):
        pp = "../../"
        title = strip_tags(x["title"]["rendered"])
        content = clean(x["content"]["rendered"], slugs, post_slugs, pp)
        nxt = posts[(i + 1) % len(posts)]
        prv = posts[i - 1]
        nav = f'''<nav class="post-nav">
  <a href="{pp}blog/{prv["slug"]}/"><small>Previous</small>{e(strip_tags(prv["title"]["rendered"]))}</a>
  <a href="{pp}blog/{nxt["slug"]}/"><small>Next</small>{e(strip_tags(nxt["title"]["rendered"]))}</a></nav>'''
        body = page_hero(title, "Blog", pp, "triathlonimage.webp")
        body += f'''<section class="section"><div class="wrap content-grid">
  <article class="prose reveal">{content}{nav}</article>
  {sidebar(x["slug"], "Blog", pp)}
</div></section>'''
        write(f"blog/{x['slug']}/index.html", page(f"{title} | Criticalspeed.com Blog", body, pp, "Blog", strip_tags(content)[:155]))


# --------------------------------------------------------------------------------------
# Brand kit page
# --------------------------------------------------------------------------------------
BRAND_COLORS = [
    ("Speed Red", "#DB141D", "Primary action, logo word “critical”, highlights", "red"),
    ("Hot Red", "#FF464F", "Hover states, accents on dark backgrounds", "red2"),
    ("Racing Blue", "#243972", "Logo word “speed”, secondary buttons, links", "blue"),
    ("Deep Navy", "#011E46", "Dark sections, hero, footer", "navy"),
    ("Ink", "#1C2733", "Body text and headings on light backgrounds", "ink"),
    ("Slate", "#667085", "Secondary text, captions", "slate"),
    ("Mist", "#F5F7FA", "Alternate light section background", "mist"),
    ("Line", "#DFE4EA", "Borders and dividers", "line"),
]


def brand_page():
    p = "../"
    sw = "".join(
        f'<div class="swatch reveal" style="--d:{i * 50}ms"><div class="sw-chip" style="background:{hx}"></div>'
        f'<div class="sw-meta"><strong>{e(n)}</strong><code>{hx}</code><span>{e(u)}</span></div></div>'
        for i, (n, hx, u, _v) in enumerate(BRAND_COLORS))
    body = page_hero("Brand Kit", "Criticalspeed", p, "triathlonimage.webp",
                     "Logo, colors, type and UI patterns for Criticalspeed.com / CoachCal.")
    body += f'''<section class="section"><div class="wrap brand">
  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}01 — Logo</p><h2>Logo <span class="hl">usage</span></h2>
  <p>The Criticalspeed.com wordmark is used exactly as supplied — never recolored, stretched or re-typed. Use the full-color version on white and light backgrounds and the white/red version on navy or photography. The CSR Team crest is the secondary mark (favicon, merch, social avatars).</p></div>
  <div class="logo-grid">
    <div class="logo-tile light reveal"><img src="{p}assets/img/cslogofinal2026.webp" alt="Primary logo"><span>Primary — on light</span></div>
    <div class="logo-tile dark reveal"><img src="{p}assets/img/cslogofinalwhitered2026.webp" alt="Reversed logo"><span>Reversed — on navy / photos</span></div>
    <div class="logo-tile light reveal"><img src="{p}assets/img/CSRTeamlogo.png" alt="CSR Team crest" style="max-width:150px"><span>Secondary — CSR Team crest</span></div>
  </div>

  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}02 — Color</p><h2>Color <span class="hl">palette</span></h2>
  <p>Taken straight from the logo and the current site. Red is the energy (calls to action, highlights), blue and navy carry the brand. Rule of thumb: ~60% white/mist, ~30% navy/blue, ~10% red.</p></div>
  <div class="swatch-grid">{sw}</div>

  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}03 — Type</p><h2>Typo<span class="hl">graphy</span></h2></div>
  <div class="type-grid">
    <div class="type-tile reveal"><span class="type-label">Display — Bebas Neue</span><p class="type-display">Better Athletes, Stronger People.</p><small>Headlines, numbers, big statements. Always uppercase, tight leading.</small></div>
    <div class="type-tile reveal"><span class="type-label">Label — Roboto Condensed Bold</span><p class="type-label-demo">WORLD-CLASS ENDURANCE COACHING</p><small>Eyebrows, buttons, navigation, tags. Uppercase with letter-spacing.</small></div>
    <div class="type-tile reveal"><span class="type-label">Body — Roboto</span><p>With over 35 years of racing and coaching at the highest level, CoachCal blends real-world experience with exercise science to bring out the best in every athlete.</p><small>Paragraphs and lists, 17px / 1.7.</small></div>
  </div>

  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}04 — Elements</p><h2>UI <span class="hl">patterns</span></h2>
  <p>The three “speed stripes” from the logo are the brand's signature motif — used on eyebrows, hero streaks and hover sweeps.</p></div>
  <div class="el-row reveal">{btn("Primary Button", "#", "primary")}{btn("Dark Button", "#", "dark")}{btn("Outline Button", "#", "outline")}<p class="eyebrow">{STRIPES}Eyebrow label</p></div>

  <div class="sec-head reveal"><p class="eyebrow">{STRIPES}05 — Voice</p><h2>Brand <span class="hl">voice</span></h2></div>
  <div class="voice-grid reveal">
    <div><h3>We sound</h3><ul class="checks"><li>{ICON["check"]}Direct and confident — "Better athletes, stronger people."</li><li>{ICON["check"]}Proof-driven — real titles, real numbers</li><li>{ICON["check"]}Science-backed but human</li><li>{ICON["check"]}Inclusive — first race to world stage</li></ul></div>
    <div><h3>Tagline system</h3><ul class="checks"><li>{ICON["check"]}Better Athletes, Stronger People. Extraordinary Results.</li><li>{ICON["check"]}Expert coaching. Proven results.</li><li>{ICON["check"]}Athlete. Scientist. Coach. Mentor.</li><li>{ICON["check"]}Professional Endurance Coaching</li></ul></div>
  </div>
</div></section>'''
    write("brand-kit/index.html", page("Brand Kit | Criticalspeed.com", body, p, None, body_class="page-brand"))


# --------------------------------------------------------------------------------------
def main():
    with open(os.path.join(ROOT, "content", "pages.json"), encoding="utf-8") as f:
        pages = json.load(f)
    with open(os.path.join(ROOT, "content", "posts.json"), encoding="utf-8") as f:
        posts = json.load(f)
    slugs = {x["slug"] for x in pages} | {"programs", "camps", "brand-kit", "more"}
    post_slugs = {x["slug"] for x in posts}
    if APP:
        if os.path.isdir(OUT):
            shutil.rmtree(OUT)
        shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    write("index.html", home(pages, posts))
    content_pages(pages, slugs, post_slugs)
    application_page()
    programs_page()
    camps_page()
    blog(posts, slugs, post_slugs)
    if APP:
        more_page()
        print(f"Built Android app web bundle in {OUT}")
        return
    brand_page()
    write("404.html", page("Page not found | Criticalspeed.com",
                           page_hero("Page not found", "Criticalspeed", SITE_BASE, "triathlonimage.webp",
                                     f'Looks like you took a wrong turn on the course. <a href="{SITE_BASE}">Head back home</a>.'),
                           SITE_BASE, None))
    print(f"Built home + {len(pages)} pages + {len(posts)} posts + overview pages")


# --------------------------------------------------------------------------------------
# App-only: "More" tab (replaces the website's menus and footer links)
# --------------------------------------------------------------------------------------
def more_page():
    p = "../"
    groups = ""
    for group, items in NAV:
        rows = "".join(
            f'<li><a href="{p}{slug}/"><span><strong>{e(label)}</strong><small>{e(desc)}</small></span>{ICON["next"]}</a></li>'
            for label, slug, desc in items)
        groups += f'<section class="more-group"><h2 class="more-h">{e(group)}</h2><ul class="more-list">{rows}</ul></section>'
    contact = [
        (ICON["phone"], "Call CoachCal", "[403] 660-7002", f"tel:{PHONE_TEL}"),
        (ICON["mail"], "Email", EMAIL, f"mailto:{EMAIL}"),
        (ICON["ig"], "Instagram", "@criticalspeedracing", INSTAGRAM),
        (ICON["fb"], "Facebook", "Critical Speed Racing Team", FACEBOOK),
        (ICON["pin"], "Office", ADDRESS, "https://maps.google.com/?q=2628+19th+Ave+SW+Calgary+AB"),
    ]
    crows = "".join(
        f'<li><a href="{href}"><span class="more-ico">{ico}</span><span><strong>{e(t)}</strong><small>{e(s)}</small></span>{ICON["next"]}</a></li>'
        for ico, t, s, href in contact)
    info = "".join(
        f'<li><a href="{p}{slug}/"><span><strong>{e(l)}</strong></span>{ICON["next"]}</a></li>'
        for l, slug in (("Policies", "policies"), ("Legal Policy", "legal-policy"), ("Drop-in Rates", "drop-in")))
    body = f'''<section class="more-profile">
  <div class="more-avatar"><img src="{p}assets/img/Coachcal.webp" alt="CoachCal"></div>
  <p class="eyebrow light">{STRIPES}CoachCal</p>
  <h1>Calvin Zaryski</h1>
  <p class="more-sub">Professional Endurance Coaching · Calgary, Canada</p>
  <div class="more-actions">{btn("Start Today", p + "program-application/", "primary")}{btn("Call", "tel:" + PHONE_TEL, "ghost-light")}</div>
</section>
<div class="more-wrap">
{groups}
<section class="more-group"><h2 class="more-h">Contact</h2><ul class="more-list">{crows}</ul></section>
<section class="more-group"><h2 class="more-h">Info</h2><ul class="more-list">{info}</ul></section>
</div>'''
    write("more/index.html", page("More | Criticalspeed.com", body, p, "More", body_class="page-more tab-root"))


if __name__ == "__main__":
    main()
