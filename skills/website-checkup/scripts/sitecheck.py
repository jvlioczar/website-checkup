#!/usr/bin/env python3
"""
sitecheck.py - automated website audit, no browser needed.

Crawls a site and checks the items marked with a robot in CHECKLIST.md:
crawling and indexing, on-page SEO, structured data, Open Graph, GEO files,
images, links, security headers, exposed files, tracking tags and more.

Only the Python standard library is used.

Usage:
    python sitecheck.py https://example.com
    python sitecheck.py https://staging.example.com --phase pre
    python sitecheck.py https://example.com --max-pages 100 --psi --w3c --external

Each finding carries the ID of a CHECKLIST.md item, so the report can be
read side by side with the checklist.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import random
import re
import socket
import ssl
import string
import struct
import sys
import time
import zlib
from collections import defaultdict, deque
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urldefrag, urljoin, urlparse
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
import xml.etree.ElementTree as ET

VERSION = "1.0.0"
UA = f"Mozilla/5.0 (compatible; WebsiteCheckup/{VERSION})"
TODAY = dt.date.today()

# --------------------------------------------------------------------------
# Check titles (IDs match CHECKLIST.md)
# --------------------------------------------------------------------------
TITLES = {
    "CON-01": "No placeholder content",
    "CON-02": "Every page has real content",
    "CON-07": "No mass-produced or duplicate pages",
    "CON-08": "Footer with copyright statement",
    "CON-09": "Privacy policy and legal pages",
    "CON-10": "No traces of AI tooling in the code",
    "ESS-01": "Favicon",
    "ESS-02": "Device icons and web manifest",
    "ESS-03": "Helpful custom 404 page",
    "ESS-04": "Print stylesheet",
    "MKP-01": "HTML passes validation",
    "MKP-02": "CSS passes validation",
    "MKP-04": "All links and media resolve",
    "MKP-05": "Real links for navigation",
    "MKP-06": "No # routes for pages",
    "MKP-08": "Document basics (doctype, lang, charset, viewport)",
    "IDX-01": "Content is in the initial HTML",
    "IDX-02": "robots.txt is correct",
    "IDX-03": "XML sitemap",
    "IDX-04": "No accidental noindex",
    "IDX-05": "Canonical tags",
    "IDX-06": "Redirects without chains",
    "IDX-07": "Correct status codes, no soft 404",
    "IDX-08": "No orphan pages",
    "IDX-09": "Language versions (hreflang)",
    "SEO-01": "Unique, descriptive titles",
    "SEO-02": "Meta descriptions",
    "SEO-03": "One H1 and a logical heading outline",
    "SEO-04": "Image alt text",
    "SEO-05": "Organization / LocalBusiness schema with sameAs",
    "SEO-06": "Other structured data",
    "GEO-01": "Deliberate AI crawler policy",
    "GEO-02": "llms.txt",
    "GEO-06": "Eligible for Google's AI features (snippets allowed)",
    "SOC-01": "Open Graph and Twitter/X cards",
    "SOC-03": "Social links are correct",
    "A11Y-02": "Landmarks and skip link",
    "A11Y-06": "Accessible forms",
    "PERF-01": "LCP under 2.5 s",
    "PERF-02": "INP under 200 ms",
    "PERF-03": "CLS under 0.1",
    "PERF-04": "Optimised images",
    "PERF-05": "Fonts",
    "PERF-06": "Minified and lean CSS & JavaScript",
    "PERF-07": "Compression",
    "PERF-08": "Caching and CDN",
    "PERF-09": "Measure and record (PageSpeed Insights)",
    "ANL-01": "Analytics installed",
    "ANL-02": "Tracking pixels load after the first interaction",
    "FUN-05": "Spam protection on forms",
    "SEC-01": "HTTPS everywhere",
    "SEC-02": "Security headers",
    "SEC-04": "CMS hardening",
    "SEC-05": "Nothing sensitive exposed",
    "LCH-02": "Everything points to the live domain",
}
SECTION_ORDER = ["CON", "ESS", "MKP", "IDX", "SEO", "GEO", "SOC", "A11Y", "PERF",
                 "ANL", "FUN", "CMP", "SEC", "LCH", "PST"]
SECTION_NAMES = {
    "CON": "Content & copy", "ESS": "Site essentials", "MKP": "Markup & code",
    "IDX": "Crawling & indexing", "SEO": "On-page SEO & structured data",
    "GEO": "GEO: AI search visibility", "SOC": "Social sharing", "A11Y": "Accessibility",
    "PERF": "Performance & Core Web Vitals", "ANL": "Analytics, tags & consent",
    "FUN": "Forms & functionality", "CMP": "Responsive & cross-browser",
    "SEC": "Security", "LCH": "Launch day", "PST": "After launch",
}
RANK = {"FAIL": 4, "WARN": 3, "INFO": 2, "PASS": 1, "SKIP": 0}
ICON = {"FAIL": "❌", "WARN": "⚠️", "INFO": "ℹ️", "PASS": "✅", "SKIP": "⏭️"}


class Report:
    def __init__(self):
        self.items: dict[str, list[tuple[str, str, str | None]]] = defaultdict(list)
        self.data: dict = {}

    def add(self, cid: str, status: str, msg: str, url: str | None = None):
        self.items[cid].append((status, msg, url))

    def status(self, cid: str) -> str:
        entries = self.items.get(cid)
        if not entries:
            return "SKIP"
        return max((e[0] for e in entries), key=lambda s: RANK[s])

    def grouped(self):
        def key(cid):
            sec, num = cid.rsplit("-", 1)
            return (SECTION_ORDER.index(sec) if sec in SECTION_ORDER else 99, int(num))
        return sorted(self.items, key=key)


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_CTX = ssl.create_default_context()
_CTX_INSECURE = ssl._create_unverified_context()
_OPENER = build_opener(_NoRedirect, HTTPSHandler(context=_CTX))
_OPENER_INSECURE = build_opener(_NoRedirect, HTTPSHandler(context=_CTX_INSECURE))
INSECURE_HOSTS: set[str] = set()
DELAY = 0.25
TIMEOUT = 20
# Set in main(): redirects that leave the checked site are only followed with --external.
SITE_HOST = None
EXTERNAL_OK = False
_last_request = 0.0


class Resp:
    def __init__(self, url, status, headers, body, error=None):
        self.url = url
        self.status = status
        self.headers = headers or {}
        self.body = body or b""
        self.error = error
        self.chain: list[tuple[str, int]] = []

    def header(self, name, default=""):
        try:
            return self.headers.get(name, default) or default
        except AttributeError:
            return default

    @property
    def ctype(self):
        return self.header("Content-Type").lower()

    @property
    def is_html(self):
        return "html" in self.ctype

    def text(self):
        charset = None
        m = re.search(r"charset=([\w-]+)", self.ctype)
        if m:
            charset = m.group(1)
        else:
            m = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", self.body[:4000], re.I)
            if m:
                charset = m.group(1).decode("ascii", "ignore")
        try:
            return self.body.decode(charset or "utf-8", errors="replace")
        except LookupError:
            return self.body.decode("utf-8", errors="replace")


def _decode(body: bytes, encoding: str) -> bytes:
    encoding = (encoding or "").lower()
    try:
        if encoding == "gzip":
            return gzip.decompress(body)
        if encoding == "deflate":
            try:
                return zlib.decompress(body)
            except zlib.error:
                return zlib.decompress(body, -zlib.MAX_WBITS)
    except (OSError, zlib.error, EOFError):
        return body
    return body


def fetch_once(url, method="GET", headers=None, max_bytes=6_000_000, raw=False) -> Resp:
    global _last_request
    wait = DELAY - (time.time() - _last_request)
    if wait > 0:
        time.sleep(wait)
    _last_request = time.time()
    h = {"User-Agent": UA,
         "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
         "Accept-Language": "en,pt;q=0.8",
         "Accept-Encoding": "gzip, deflate"}
    h.update(headers or {})
    req = Request(url, method=method, headers=h)
    host = urlparse(url).hostname or ""
    opener = _OPENER_INSECURE if host in INSECURE_HOSTS else _OPENER
    try:
        resp = opener.open(req, timeout=TIMEOUT)
        status, hdrs = resp.status, resp.headers
        body = b"" if method == "HEAD" else resp.read(max_bytes)
    except HTTPError as e:
        status, hdrs = e.code, e.headers
        try:
            body = b"" if method == "HEAD" else e.read(max_bytes)
        except Exception:
            body = b""
    except URLError as e:
        reason = e.reason
        if isinstance(reason, ssl.SSLCertVerificationError) and host not in INSECURE_HOSTS:
            INSECURE_HOSTS.add(host)
            r = fetch_once(url, method, headers, max_bytes, raw)
            r.error = r.error or f"TLS certificate error: {reason.verify_message}"
            return r
        return Resp(url, 0, None, None, error=str(reason))
    except (socket.timeout, TimeoutError):
        return Resp(url, 0, None, None, error="timeout")
    except Exception as e:  # noqa: BLE001
        return Resp(url, 0, None, None, error=f"{type(e).__name__}: {e}")
    if not raw:
        body = _decode(body, hdrs.get("Content-Encoding", ""))
    return Resp(url, status, hdrs, body)


def fetch(url, method="GET", headers=None, max_hops=10, max_bytes=6_000_000) -> Resp:
    """Follow redirects by hand so the whole chain is recorded."""
    chain = []
    current = url
    for _ in range(max_hops + 1):
        r = fetch_once(current, method, headers, max_bytes)
        chain.append((current, r.status))
        if r.status in (301, 302, 303, 307, 308) and r.header("Location"):
            nxt = urljoin(current, r.header("Location"))
            if any(nxt == c for c, _ in chain):
                r.error = "redirect loop"
                r.chain = chain + [(nxt, 0)]
                return r
            if (SITE_HOST and not EXTERNAL_OK and same_site(url, SITE_HOST)
                    and not same_site(nxt, SITE_HOST)):
                r.error = f"redirects to another host ({urlparse(nxt).hostname}); not followed without --external"
                r.chain = chain
                r.url = current
                return r
            current = nxt
            continue
        r.chain = chain
        r.url = current
        return r
    r.error = "too many redirects"
    r.chain = chain
    return r


def head_or_get(url) -> Resp:
    r = fetch(url, method="HEAD")
    # some servers answer HEAD with 404/405/403 while GET works, so confirm every failure with GET
    if r.status == 0 or r.status >= 400:
        r2 = fetch(url, max_bytes=2048)
        if r2.status:
            return r2
    return r


# --------------------------------------------------------------------------
# HTML parsing
# --------------------------------------------------------------------------
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "source", "track", "wbr", "param"}
SKIP_TEXT = {"script", "style", "noscript", "template", "svg"}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, dict]] = []
        self.doctype = False
        self.lang = None
        self.title = ""
        self._in_title = False
        self.metas: list[dict] = []
        self.links: list[dict] = []
        self.anchors: list[dict] = []
        self.images: list[dict] = []
        self.headings: list[tuple[int, str]] = []
        self._heading: list | None = None
        self.scripts: list[dict] = []
        self._script: dict | None = None
        self.styles: list[str] = []
        self._style = False
        self.jsonld: list[str] = []
        self.landmarks = defaultdict(int)
        self.controls: list[dict] = []
        self.label_for: set[str] = set()
        self.forms: list[dict] = []
        self.onclick_nav = 0
        self.iframes: list[str] = []
        self.text: list[str] = []
        self.footer_text: list[str] = []
        self.comments: list[str] = []
        self.noscript = 0
        self.sources_in_picture: list[str] = []
        self._anchor: dict | None = None
        self.all_attr_urls: list[tuple[str, str, str]] = []  # (tag, attr, value)

    # helpers
    def _in(self, tag):
        return any(t == tag for t, _ in self.stack)

    def _in_footer(self):
        for t, a in self.stack:
            if t == "footer" or a.get("role") == "contentinfo":
                return True
            cls = (a.get("class") or "") + " " + (a.get("id") or "")
            if "footer" in cls.lower():
                return True
        return False

    def _skip_text(self):
        return any(t in SKIP_TEXT for t, _ in self.stack)

    def handle_decl(self, decl):
        if decl.lower().startswith("doctype"):
            self.doctype = True

    def handle_comment(self, data):
        self.comments.append(data.strip())

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        rec_tag = tag
        if tag == "link":
            rels = set(a.get("rel", "").lower().split())
            if not rels & {"stylesheet", "icon", "preload", "modulepreload", "manifest", "apple-touch-icon", "mask-icon"}:
                rec_tag = "link-meta"   # canonical, alternate, preconnect...: not a loaded resource
        for attr in ("href", "src", "content", "action", "data-src", "poster"):
            if a.get(attr):
                self.all_attr_urls.append((rec_tag, attr, a[attr]))
        if a.get("srcset"):
            for part in a["srcset"].split(","):
                u = part.strip().split(" ")[0]
                if u:
                    self.all_attr_urls.append((rec_tag, "srcset", u))
        if a.get("onclick") and tag != "a" and re.search(r"location|href|navigate|window\.open|router", a["onclick"]):
            self.onclick_nav += 1
        role = a.get("role", "")
        if tag in ("header", "nav", "main", "footer", "aside"):
            self.landmarks[tag] += 1
        if role in ("banner", "navigation", "main", "contentinfo", "complementary", "search"):
            self.landmarks["role:" + role] += 1

        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title" and not self._in("svg"):
            self._in_title = True
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "a":
            chrome = self._in_footer() or any(t in ("header", "nav") or at.get("role") in ("banner", "navigation")
                                             for t, at in self.stack)
            self._anchor = dict(a, _text="", _chrome=chrome)
            self.anchors.append(self._anchor)
        elif tag == "img":
            a["_in_picture"] = self._in("picture")
            a["_index"] = len(self.images)
            self.images.append(a)
        elif tag == "source" and self._in("picture"):
            self.sources_in_picture.append(a.get("type", ""))
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = [int(tag[1]), ""]
        elif tag == "script":
            self._script = dict(a, _code="")
            self.scripts.append(self._script)
        elif tag == "style":
            self._style = True
            self.styles.append("")
        elif tag == "noscript":
            self.noscript += 1
        elif tag == "iframe":
            self.iframes.append(a.get("src", ""))
        elif tag == "label" and a.get("for"):
            self.label_for.add(a["for"])
        elif tag == "form":
            self.forms.append(dict(a, _html_index=len(self.controls)))
        elif tag in ("input", "select", "textarea"):
            typ = a.get("type", "text").lower() if tag == "input" else tag
            if typ not in ("hidden", "submit", "button", "image", "reset"):
                a["_type"] = typ
                a["_in_label"] = self._in("label")
                self.controls.append(a)
            elif typ == "hidden":
                self.controls.append(dict(a, _type="hidden", _in_label=False))
        if tag not in VOID:
            self.stack.append((tag, a))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "a":
            self._anchor = None
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._heading:
            self.headings.append((self._heading[0], " ".join(self._heading[1].split())))
            self._heading = None
        elif tag == "script":
            if self._script is not None and "ld+json" in self._script.get("type", ""):
                self.jsonld.append(self._script["_code"])
            self._script = None
        elif tag == "style":
            self._style = False
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._script is not None:
            self._script["_code"] += data
            return
        if self._style:
            self.styles[-1] += data
            return
        if self._skip_text():
            return
        if self._anchor is not None:
            self._anchor["_text"] += data
        if self._heading is not None:
            self._heading[1] += data
        if data.strip():
            self.text.append(data)
            if self._in_footer():
                self.footer_text.append(data)


class Page:
    def __init__(self, url: str, resp: Resp):
        self.url = url
        self.resp = resp
        self.html = resp.text()
        self.p = PageParser()
        try:
            self.p.feed(self.html)
        except Exception:  # noqa: BLE001
            pass
        self.text = " ".join(" ".join(self.p.text).split())
        self.footer = " ".join(" ".join(self.p.footer_text).split())
        self.words = len(self.text.split())

    def meta(self, key):
        key = key.lower()
        for m in self.p.metas:
            if (m.get("name", "").lower() == key) or (m.get("property", "").lower() == key):
                return m.get("content")
        return None

    def link_rel(self, rel):
        rel = rel.lower()
        return [l for l in self.p.links if rel in l.get("rel", "").lower().split()]


# --------------------------------------------------------------------------
# Utilities
# --------------------------------------------------------------------------
SKIP_EXT = re.compile(r"\.(pdf|jpe?g|png|gif|webp|avif|svg|ico|zip|rar|7z|gz|mp4|webm|mov|mp3|wav|ogg|"
                      r"docx?|xlsx?|pptx?|csv|json|xml|txt|css|js|mjs|map|woff2?|ttf|otf|eot)$", re.I)


def norm_host(h):
    h = (h or "").lower()
    return h[4:] if h.startswith("www.") else h


def normalize(url):
    url, _ = urldefrag(url)
    p = urlparse(url)
    path = p.path or "/"
    return p._replace(scheme=p.scheme.lower(), netloc=p.netloc.lower(), path=path, params="").geturl()


def robots_allowed(txt, agent, url):
    """Google-style robots.txt matching (RFC 9309): the group whose user-agent equals the
    crawler's token (else '*'), '*' and '$' wildcards, longest rule wins, allow wins ties."""
    groups, cur, in_rules = [], None, False
    for raw in txt.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if cur is None or in_rules:
                cur = {"agents": [], "rules": []}
                groups.append(cur)
                in_rules = False
            cur["agents"].append(val.lower())
        elif key in ("allow", "disallow") and cur is not None:
            in_rules = True
            if val:
                cur["rules"].append((key == "allow", val))
    token = agent.lower()
    rules = [r for g in groups if token in g["agents"] for r in g["rules"]]
    if not any(token in g["agents"] for g in groups):
        rules = [r for g in groups if "*" in g["agents"] for r in g["rules"]]
    pu = urlparse(url)
    path = (pu.path or "/") + (("?" + pu.query) if pu.query else "")
    best_len, allowed = -1, True
    for allow, pat in rules:
        anchored = pat.endswith("$")
        body = pat[:-1] if anchored else pat
        rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in body) + ("$" if anchored else "")
        if re.match(rx, path) or re.match(rx, unquote(path)):
            if len(pat) > best_len or (len(pat) == best_len and allow):
                best_len, allowed = len(pat), allow
    return allowed


def same_site(url, base_host):
    return norm_host(urlparse(url).hostname) == norm_host(base_host)


# Open Graph text problems that show up as-is in share previews
OG_TEMPLATE = re.compile(r"\{\{|\}\}|\{%|%\}|\$\{|<%|%>|(?<![\w%])%s\b|\bundefined\b|\bNaN\b|\[object Object\]|\bnull\b")
OG_ENTITY = re.compile(r"&(?:[a-zA-Z]{2,8}|#\d+|#x[0-9a-fA-F]+);")
OG_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
SOCIAL_CRAWLERS = {"Facebook": "facebookexternalhit/1.1 (+http://www.facebook.com/externalhit_uatext.php)",
                   "X": "Twitterbot/1.0", "LinkedIn": "LinkedInBot/1.0 (compatible; Mozilla/5.0)"}


def image_kind(b: bytes):
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[:2] == b"\xff\xd8":
        return "jpeg"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    head = b[:400].lstrip().lower()
    if head.startswith(b"<svg") or (head.startswith(b"<?xml") and b"<svg" in head):
        return "svg"
    if head.startswith((b"<!doctype", b"<html")):
        return "html"
    return None


def image_size(b: bytes):
    try:
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", b[16:24])
        if b[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", b[6:10])
        if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
            c = b[12:16]
            if c == b"VP8 ":
                w, h = struct.unpack("<HH", b[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if c == b"VP8L":
                bits = int.from_bytes(b[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            if c == b"VP8X":
                return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
        if b[:2] == b"\xff\xd8":
            i = 2
            while i < len(b) - 9:
                if b[i] != 0xFF:
                    i += 1
                    continue
                marker = b[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", b[i + 5:i + 9])
                    return w, h
                if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                    i += 2
                    continue
                seg = struct.unpack(">H", b[i + 2:i + 4])[0]
                i += 2 + seg
    except Exception:  # noqa: BLE001
        return None
    return None


def jsonld_types(blocks):
    """Return (types, objects, errors) from JSON-LD blocks."""
    types, objs, errors = [], [], []

    def walk(o):
        if isinstance(o, list):
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            t = o.get("@type")
            if t:
                for tt in (t if isinstance(t, list) else [t]):
                    types.append(str(tt))
                objs.append(o)
            if "@graph" in o:
                walk(o["@graph"])
            for k, v in o.items():
                if k not in ("@graph",) and isinstance(v, (dict, list)):
                    walk(v)

    for b in blocks:
        try:
            walk(json.loads(b))
        except json.JSONDecodeError as e:
            errors.append(str(e))
    return types, objs, errors


BUSINESS_TYPES = re.compile(r"(Organization|LocalBusiness|Corporation|Store|Restaurant|CafeOrCoffeeShop|"
                            r"Bakery|BarOrPub|Hotel|LodgingBusiness|MedicalBusiness|Dentist|Physician|"
                            r"LegalService|Attorney|ProfessionalService|HomeAndConstructionBusiness|"
                            r"AutomotiveBusiness|HealthAndBeautyBusiness|SportsActivityLocation|"
                            r"FinancialService|RealEstateAgent|TravelAgency|EducationalOrganization|"
                            r"NGO|Person)$")

PLACEHOLDERS = [
    (r"lorem ipsum|dolor sit amet|consectetur adipiscing", "lorem ipsum text"),
    (r"(?-i:\bTODO\b|\bFIXME\b|\bTBD\b|\bXXX\b)", "TODO/FIXME/TBD marker"),
    (r"\byour (company|business|brand) name\b|\byour name here\b|\bnome da sua empresa\b", "template company name"),
    (r"\binsert (text|image|content) here\b|\byour text here\b|\b(insira|digite) (o|seu) texto aqui\b", "placeholder wording"),
    (r"\(555\) ?\d{3}|\b555-\d{4}\b|\b123[- .]456[- .]7890\b|\(00\) 0000", "dummy phone number"),
]
PLACEHOLDER_URLS = re.compile(r"(?:^|[/@.])example\.(com|org|net)\b|yourdomain|seudominio", re.I)

# Fingerprints in the markup itself (tag attributes and script URLs, not page text or JSON data,
# so a page that merely lists these tools as content is not flagged).
AI_MARKUP_TRACES = [
    (r"\sdata-lov-(id|name)=|lovable-tagger|cdn\.gpteng\.co|gpt-engineer-file", "Lovable / GPT Engineer attributes or script"),
    (r"id=[\"']lovable-badge|edit with lovable", "Lovable badge"),
    (r"\sdata-v0-t=|\sdata-bolt-", "v0 / Bolt attributes"),
]
# Phrases in the visible copy or in HTML comments.
AI_TEXT_TRACES = [
    (r"\b(generated|created|built|made|written) (by|with|using) (chatgpt|openai|claude|gemini|copilot|cursor|windsurf|"
     r"lovable|bolt\.new|v0|replit agent|ai)\b", "'generated/built with <AI tool>' text"),
    (r"as an ai (language )?model|i hope this helps|here'?s the (updated|complete|full|revised) (code|version)|"
     r"certainly!? here (is|are)|rest of (the )?(code|component) (remains|unchanged)|\[insert [^\]]+\]",
     "chatbot phrasing"),
]

TRACKERS = {
    "GA4 / Google tag": r"googletagmanager\.com/gtag/js|gtag\(['\"]config['\"],\s*['\"]G-",
    "Google Tag Manager": r"googletagmanager\.com/gtm\.js|GTM-[A-Z0-9]{4,}",
    "Universal Analytics (retired)": r"google-analytics\.com/analytics\.js|ga\(['\"]create",
    "Google Ads": r"googleadservices\.com|gtag\(['\"]config['\"],\s*['\"]AW-|googlesyndication",
    "Meta Pixel": r"connect\.facebook\.net/[^\"']*/fbevents\.js|fbq\(['\"]init",
    "Microsoft Clarity": r"clarity\.ms/tag|\(c,l,a,r,i,t,y\)",
    "Cloudflare Web Analytics": r"static\.cloudflareinsights\.com/beacon",
    "Plausible": r"plausible\.io/js",
    "Umami": r"cloud\.umami\.is/script\.js|/umami\.js",
    "Hotjar": r"static\.hotjar\.com|hotjar-\d+\.js",
    "TikTok Pixel": r"analytics\.tiktok\.com",
    "LinkedIn Insight": r"snap\.licdn\.com",
}
HEAVY_TRACKERS = {"GA4 / Google tag", "Google Tag Manager", "Google Ads", "Meta Pixel", "Microsoft Clarity",
                  "Hotjar", "TikTok Pixel", "LinkedIn Insight", "Universal Analytics (retired)"}
INTERACTION_RE = re.compile(r"addEventListener\(\s*['\"](scroll|click|touchstart|keydown|mousemove|pointerdown|"
                            r"pointermove|wheel|mouseover)['\"]|\[\s*['\"](scroll|click|touchstart|keydown|mousemove|"
                            r"pointerdown)['\"]", re.I)
CONSENT_RE = re.compile(r"cookieconsent|cookiebot|onetrust|klaro|iubenda|complianz|cookieyes|consent|"
                        r"data-cookiecategory|data-category=|type=\"text/plain\"", re.I)

STAGING_HOST_RE = re.compile(r"^(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])$|\.(local|test|localhost|internal)$|"
                             r"\.vercel\.app$|\.netlify\.app$|\.pages\.dev$|\.github\.io$|\.ngrok(-free)?\.(io|app)$|"
                             r"\.herokuapp\.com$|\.onrender\.com$|\.web\.app$|\.firebaseapp\.com$|\.surge\.sh$|"
                             r"^(staging|stage|dev|test|preview|beta|homolog|hml)[.-]", re.I)

AI_BOTS = {
    "search/answer": ["OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User", "PerplexityBot",
                      "Perplexity-User", "Googlebot", "Bingbot"],
    "training": ["GPTBot", "ClaudeBot", "Google-Extended", "Applebot-Extended", "CCBot", "meta-externalagent",
                 "Bytespider"],
}
SOCIAL_HOSTS = re.compile(r"^(www\.|m\.)?(facebook\.com|instagram\.com|linkedin\.com|twitter\.com|x\.com|youtube\.com|"
                          r"tiktok\.com|pinterest\.com|threads\.net|threads\.com|github\.com|bsky\.app|mastodon\.social|"
                          r"open\.spotify\.com|soundcloud\.com|behance\.net|dribbble\.com|wa\.me|t\.me)$", re.I)


# --------------------------------------------------------------------------
# Auditor
# --------------------------------------------------------------------------
class Auditor:
    def __init__(self, start_url, args):
        self.args = args
        self.r = Report()
        if not urlparse(start_url).scheme:
            start_url = "https://" + start_url
        self.start = normalize(start_url)
        self.host = urlparse(self.start).hostname
        self.scheme = urlparse(self.start).scheme
        self.origin = f"{self.scheme}://{urlparse(self.start).netloc}"
        self.pre = args.phase == "pre"
        self.pages: dict[str, Page] = {}
        self.link_graph: dict[str, set[str]] = defaultdict(set)   # target -> sources
        self.linked_from_crawl: set[str] = set()
        self.status_cache: dict[str, Resp] = {}
        self.redirected_internal: dict[str, list] = {}
        self.resources: dict[str, set[str]] = defaultdict(set)    # resource url -> pages
        self.external: dict[str, set[str]] = defaultdict(set)
        self.sitemap_urls: list[str] = []
        self.robots: str | None = None
        self.robots_txt = ""
        self.crawl_capped = False
        self.wp = False

    # ---------------------------------------------------------------- crawl
    def crawl(self):
        home = fetch(self.start)
        if home.status == 0:
            self.r.add("MKP-04", "FAIL", f"Home page could not be fetched: {home.error}", self.start)
            return False
        if home.error and "TLS" in home.error:
            self.r.add("SEC-01", "FAIL", home.error, self.start)
        final = normalize(home.chain[-1][0])
        if norm_host(urlparse(final).hostname) == norm_host(self.host):
            self.start = final
            self.host = urlparse(final).hostname
            self.scheme = urlparse(final).scheme
            self.origin = f"{self.scheme}://{urlparse(final).netloc}"
        queue = deque([self.start])
        seen = {self.start}
        self.status_cache[self.start] = home
        first = True
        while queue:
            url = queue.popleft()
            if len(self.pages) >= self.args.max_pages:
                self.crawl_capped = True
                break
            resp = home if first else fetch(url)
            first = False
            self.status_cache[url] = resp
            if len(resp.chain) > 1:
                self.redirected_internal[url] = resp.chain
            final = normalize(resp.chain[-1][0]) if resp.chain else url
            if not same_site(final, self.host):
                continue
            if resp.status != 200 or not resp.is_html:
                continue
            if final in self.pages:
                continue
            page = Page(final, resp)
            self.pages[final] = page
            self._progress(f"[{len(self.pages)}] {final}")
            for link in self._page_links(page):
                self.link_graph[link].add(final)
                self.linked_from_crawl.add(link)
                if link not in seen and not SKIP_EXT.search(urlparse(link).path):
                    seen.add(link)
                    queue.append(link)
        return True

    def _page_links(self, page):
        out = []
        base = page.url
        for a in page.p.anchors:
            href = (a.get("href") or "").strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:")):
                continue
            absu = normalize(urljoin(base, href))
            if urlparse(absu).scheme not in ("http", "https"):
                continue
            if same_site(absu, self.host):
                if SKIP_EXT.search(urlparse(absu).path):
                    self.resources[absu].add(page.url)
                else:
                    out.append(absu)
            else:
                self.external[absu].add(page.url)
        for tag, attr, val in page.p.all_attr_urls:
            if tag in ("img", "script", "source", "video", "audio", "iframe") and attr in ("src", "srcset", "poster"):
                pass
            elif tag == "link" and attr == "href":
                pass
            else:
                continue
            if val.startswith(("data:", "blob:", "#")):
                continue
            absu = normalize(urljoin(base, val))
            if same_site(absu, self.host):
                self.resources[absu].add(page.url)
        return out

    def _progress(self, msg):
        if not self.args.quiet:
            print(msg, file=sys.stderr)

    # -------------------------------------------------------------- site-level
    def check_https_and_hosts(self):
        r = self.r
        p = urlparse(self.start)
        if p.scheme != "https":
            r.add("SEC-01", "FAIL", "Site is served over plain HTTP.", self.start)
        else:
            # http -> https
            http_url = "http://" + p.netloc + "/"
            resp = fetch(http_url, method="HEAD")
            hops = resp.chain
            if resp.status == 0 and len(hops) == 1:
                r.add("SEC-01", "INFO", f"http:// version not reachable ({resp.error}).", http_url)
            elif len(hops) >= 2 and hops[-1][0].startswith("https://"):
                first = hops[0][1]
                n = len(hops) - 1
                if first not in (301, 308):
                    r.add("SEC-01", "WARN", f"http → https uses {first}; use 301 or 308.", http_url)
                if n > 1:
                    r.add("IDX-06", "WARN", f"http → https takes {n} hops: " + " → ".join(f"{u} ({s})" for u, s in hops), http_url)
                else:
                    r.add("SEC-01", "PASS", "http:// redirects to https:// in one hop.")
            else:
                r.add("SEC-01", "FAIL", "http:// does not redirect to https://.", http_url)
            # TLS expiry
            try:
                with socket.create_connection((p.hostname, p.port or 443), timeout=TIMEOUT) as sock:
                    with _CTX.wrap_socket(sock, server_hostname=p.hostname) as ss:
                        cert = ss.getpeercert()
                exp = dt.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").date()
                days = (exp - TODAY).days
                self.r.data["tls_expires"] = str(exp)
                if days < 14:
                    r.add("SEC-01", "FAIL", f"TLS certificate expires in {days} days ({exp}).")
                elif days < 30:
                    r.add("SEC-01", "WARN", f"TLS certificate expires in {days} days ({exp}); check auto-renewal.")
                else:
                    r.add("SEC-01", "PASS", f"TLS certificate valid until {exp}.")
            except ssl.SSLCertVerificationError as e:
                r.add("SEC-01", "FAIL", f"TLS certificate is not valid: {e.verify_message}.")
            except Exception as e:  # noqa: BLE001
                r.add("SEC-01", "INFO", f"Could not read the TLS certificate: {e}.")
        # www / apex consolidation
        alt = p.hostname[4:] if p.hostname.startswith("www.") else "www." + p.hostname
        alt_url = f"{p.scheme}://{alt}/"
        resp = fetch(alt_url, method="HEAD")
        if resp.status == 0 and len(resp.chain) == 1:
            r.add("IDX-06", "INFO", f"{alt} does not resolve or answer ({resp.error}); fine if never used.")
        else:
            final_host = urlparse(resp.chain[-1][0]).hostname
            if final_host == p.hostname:
                n = len(resp.chain) - 1
                if n > 1:
                    r.add("IDX-06", "WARN", f"{alt} reaches {p.hostname} in {n} hops.", alt_url)
                else:
                    r.add("IDX-06", "PASS", f"{alt} redirects to {p.hostname} in one hop.")
            elif resp.status == 200:
                r.add("IDX-06", "FAIL", f"{alt} serves the site without redirecting: two copies of every page.", alt_url)
            else:
                r.add("IDX-06", "WARN", f"{alt} answers {resp.status} and does not reach {p.hostname}.", alt_url)

    def check_robots(self):
        r = self.r
        url = self.origin + "/robots.txt"
        resp = fetch(url)
        if resp.status != 200 or "html" in resp.ctype:
            r.add("IDX-02", "FAIL" if resp.status != 404 else "WARN",
                  f"robots.txt answers {resp.status or resp.error}" + (" with HTML" if "html" in resp.ctype else ""), url)
            self.robots = None
            return
        txt = resp.text()
        self.robots_txt = txt
        self.robots = txt
        home = self.start
        if not robots_allowed(txt, "Googlebot", home):
            if self.pre:
                r.add("IDX-02", "INFO", "robots.txt blocks Googlebot from the home page (expected on staging; remove at launch, LCH-01).", url)
            else:
                r.add("IDX-02", "FAIL", "robots.txt blocks Googlebot from the home page.", url)
        else:
            r.add("IDX-02", "PASS", "robots.txt allows Googlebot to crawl the home page.")
        blocked_assets = [u for u in list(self.resources)[:200]
                          if re.search(r"\.(css|js|mjs|woff2?|png|jpe?g|webp|svg)$", urlparse(u).path, re.I)
                          and not robots_allowed(txt, "Googlebot", u)]
        if blocked_assets:
            r.add("IDX-02", "FAIL", f"robots.txt blocks {len(blocked_assets)} CSS/JS/image files Google needs to render, e.g. {blocked_assets[0]}", url)
        sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", txt)
        if sitemaps:
            r.add("IDX-02", "PASS", f"robots.txt lists sitemap(s): {', '.join(sitemaps)}")
            for s in sitemaps:
                if not s.startswith("http"):
                    r.add("IDX-02", "WARN", f"Sitemap line must be an absolute URL: {s}", url)
        else:
            r.add("IDX-02", "WARN", "robots.txt has no Sitemap: line.", url)
        self.r.data["robots_sitemaps"] = sitemaps
        # AI bots (GEO-01)
        policy = {}
        for kind, bots in AI_BOTS.items():
            for bot in bots:
                policy[bot] = "allowed" if robots_allowed(txt, bot, home) else "blocked"
        self.r.data["ai_bot_policy"] = policy
        blocked_search = [b for b in AI_BOTS["search/answer"] if policy[b] == "blocked"]
        mentioned = [b for b in policy if re.search(rf"(?im)^\s*user-agent:\s*{re.escape(b)}\s*$", txt)]
        summary = "; ".join(f"{b}: {policy[b]}" for b in policy)
        if blocked_search and not self.pre:
            r.add("GEO-01", "WARN", f"AI search/answer bots blocked: {', '.join(blocked_search)}. They cannot cite the site.", url)
        r.add("GEO-01", "INFO", f"Crawler policy from robots.txt: {summary}." +
              (f" Named explicitly: {', '.join(mentioned)}." if mentioned else " No AI bot is named explicitly; all follow the * group.") +
              " Also check Cloudflare › Security › Bots › 'Block AI bots' if the site uses Cloudflare.")

    def check_sitemap(self):
        r = self.r
        candidates = self.r.data.get("robots_sitemaps") or []
        if not candidates:
            candidates = [self.origin + "/sitemap.xml", self.origin + "/sitemap_index.xml", self.origin + "/sitemap-index.xml"]
        urls, checked, found = [], 0, False
        todo = list(candidates)
        while todo and checked < 25:
            sm = todo.pop(0)
            if not same_site(sm, self.host) and not EXTERNAL_OK:
                r.add("IDX-03", "INFO", f"Sitemap on another host not fetched (run with --external to include it): {sm}")
                continue
            checked += 1
            resp = fetch(sm)
            if resp.status != 200:
                if sm in (self.r.data.get("robots_sitemaps") or []):
                    r.add("IDX-03", "FAIL", f"Sitemap listed in robots.txt answers {resp.status or resp.error}.", sm)
                continue
            body = resp.body
            if sm.endswith(".gz") or body[:2] == b"\x1f\x8b":
                try:
                    body = gzip.decompress(body)
                except OSError:
                    pass
            try:
                root = ET.fromstring(body)
            except ET.ParseError as e:
                r.add("IDX-03", "FAIL", f"Sitemap is not valid XML: {e}", sm)
                continue
            found = True
            tag = root.tag.split("}")[-1]
            child = "{*}sitemap/{*}loc" if tag == "sitemapindex" else "{*}url/{*}loc"
            locs = [el.text.strip() for el in root.findall(child) if el.text and el.text.strip()]
            if tag == "sitemapindex":
                todo.extend(locs)
                r.add("IDX-03", "PASS", f"Sitemap index with {len(locs)} child sitemaps.", sm)
            else:
                lastmods = root.findall("{*}url/{*}lastmod")
                urls.extend(locs)
                r.add("IDX-03", "PASS", f"Sitemap with {len(locs)} URLs" + ("" if lastmods else " (no lastmod dates)") + ".", sm)
        if not found:
            r.add("IDX-03", "FAIL", "No XML sitemap found (checked robots.txt, /sitemap.xml, /sitemap_index.xml).")
            return
        self.sitemap_urls = [normalize(u) for u in urls]
        foreign = [u for u in urls if not same_site(u, self.host)]
        http = [u for u in urls if u.startswith("http://") and self.scheme == "https"]
        if foreign:
            r.add("LCH-02", "FAIL", f"{len(foreign)} sitemap URLs use another host, e.g. {foreign[0]}")
        if http:
            r.add("IDX-03", "FAIL", f"{len(http)} sitemap URLs use http://, e.g. {http[0]}")
        hashes = [u for u in urls if "#" in u]
        if hashes:
            r.add("MKP-06", "FAIL", f"{len(hashes)} sitemap URLs contain '#', e.g. {hashes[0]}")
        # status / indexability of sitemap URLs
        sample = [u for u in self.sitemap_urls if same_site(u, self.host)][: self.args.max_sitemap_check]
        bad = []
        for u in sample:
            resp = self.status_cache.get(u) or head_or_get(u)
            self.status_cache.setdefault(u, resp)
            if resp.status != 200 or len(resp.chain) > 1:
                bad.append(f"{u} ({' → '.join(str(s) for _, s in resp.chain) or resp.error})")
            elif u in self.pages:
                pg = self.pages[u]
                robots = (pg.meta("robots") or "") + " " + pg.resp.header("X-Robots-Tag")
                if "noindex" in robots.lower():
                    bad.append(f"{u} (noindex)")
                canon = pg.link_rel("canonical")
                if canon and normalize(urljoin(u, canon[0].get("href", ""))) != u:
                    bad.append(f"{u} (canonical points to {canon[0].get('href')})")
        if bad:
            r.add("IDX-03", "FAIL", f"{len(bad)} sitemap URLs are not clean 200 canonical indexable pages: " + "; ".join(bad[:10]))
        elif sample:
            r.add("IDX-03", "PASS", f"All {len(sample)} sampled sitemap URLs answer 200 directly.")

    def check_llms(self):
        url = self.origin + "/llms.txt"
        resp = fetch(url)
        if resp.status != 200 or "html" in resp.ctype:
            self.r.add("GEO-02", "WARN", "No /llms.txt (optional; see llmstxt.org).", url)
            return
        lines = [l for l in resp.text().splitlines() if l.strip()]
        if not lines or not lines[0].startswith("# "):
            self.r.add("GEO-02", "WARN", "/llms.txt exists but does not start with an H1 ('# Site name').", url)
        else:
            links = len(re.findall(r"\[[^\]]+\]\([^)]+\)", resp.text()))
            quote_line = any(l.startswith(">") for l in lines[:6])
            self.r.add("GEO-02", "PASS" if quote_line and links else "WARN",
                       f"/llms.txt found: title '{lines[0][2:].strip()}', {links} links" +
                       ("" if quote_line else ", no '>' summary line") + ".", url)
        full = fetch(self.origin + "/llms-full.txt", method="HEAD")
        if full.status == 200:
            self.r.add("GEO-02", "INFO", "/llms-full.txt also present.")

    def check_404(self):
        rnd = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
        url = f"{self.origin}/this-page-does-not-exist-{rnd}"
        resp = fetch(url)
        s = resp.status
        if s in (404, 410):
            self.r.add("IDX-07", "PASS", f"Missing pages answer {s}.")
            page = Page(url, resp) if resp.is_html else None
            if page is None or page.words < 5:
                self.r.add("ESS-03", "WARN", "404 response has no helpful HTML page.", url)
            else:
                home_links = [a for a in page.p.anchors if (a.get("href") or "").strip() in ("/", self.origin, self.origin + "/")
                              or normalize(urljoin(url, a.get("href", ""))) == self.start]
                if home_links and page.p.title:
                    self.r.add("ESS-03", "PASS", f"Custom 404 page with title '{page.p.title.strip()[:60]}' and a link home.")
                else:
                    self.r.add("ESS-03", "WARN", "404 page exists but has no link back to the home page or no title.", url)
        elif s in (301, 302, 303, 307, 308) or len(resp.chain) > 1:
            self.r.add("IDX-07", "WARN", f"Missing pages redirect ({' → '.join(f'{c}' for _, c in resp.chain)}) instead of answering 404; Google treats this as a soft 404.", url)
        elif s == 200:
            self.r.add("IDX-07", "FAIL", "A URL that does not exist answers 200 (soft 404).", url)
        else:
            self.r.add("IDX-07", "WARN", f"Missing pages answer {s or resp.error}.", url)

    def check_headers(self):
        home = self.pages.get(self.start)
        if not home:
            return
        h = home.resp
        needed = {
            "Strict-Transport-Security": "SEC-01",
            "Content-Security-Policy": "SEC-02",
            "X-Content-Type-Options": "SEC-02",
            "Referrer-Policy": "SEC-02",
            "Permissions-Policy": "SEC-02",
        }
        missing = [k for k, cid in needed.items() if not h.header(k)]
        csp = h.header("Content-Security-Policy")
        if not h.header("X-Frame-Options") and "frame-ancestors" not in csp:
            missing.append("X-Frame-Options or CSP frame-ancestors")
        if "Strict-Transport-Security" in missing and self.scheme == "https":
            self.r.add("SEC-01", "WARN", "No Strict-Transport-Security (HSTS) header.")
        others = [m for m in missing if m != "Strict-Transport-Security"]
        if others:
            self.r.add("SEC-02", "WARN", "Missing security headers: " + ", ".join(others) + ".")
        else:
            self.r.add("SEC-02", "PASS", "All recommended security headers present.")
        server = h.header("Server")
        powered = h.header("X-Powered-By")
        if re.search(r"\d", server) or powered:
            self.r.add("SEC-02", "INFO", f"Server reveals software versions: Server='{server}' X-Powered-By='{powered}'.")
        # compression
        raw = fetch_once(self.start, headers={"Accept-Encoding": "br, gzip"}, raw=True, max_bytes=200_000)
        enc = raw.header("Content-Encoding")
        if enc in ("br", "gzip", "zstd", "deflate"):
            self.r.add("PERF-07", "PASS", f"HTML is served compressed ({enc}).")
        else:
            self.r.add("PERF-07", "FAIL", "HTML is not compressed (no Brotli or gzip).")
        if "cf-ray" in {k.lower() for k in h.headers.keys()}:
            self.r.data["cdn"] = "Cloudflare"
        for k in ("cf-ray", "x-vercel-id", "x-nf-request-id", "x-amz-cf-id", "x-fastly-request-id", "x-served-by"):
            if h.header(k):
                self.r.add("PERF-08", "PASS", f"Served through a CDN (header {k}).")
                break
        else:
            self.r.add("PERF-08", "INFO", "No CDN header detected; consider Cloudflare or your host's CDN.")

    def check_static_assets(self):
        css = [u for u in self.resources if urlparse(u).path.lower().endswith(".css")][:8]
        js = [u for u in self.resources if re.search(r"\.m?js$", urlparse(u).path.lower())][:8]
        imgs = [u for u in self.resources if re.search(r"\.(png|jpe?g|webp|avif|gif|svg)$", urlparse(u).path.lower())][:6]
        fonts = [u for u in self.resources if re.search(r"\.(woff2?|ttf|otf|eot)$", urlparse(u).path.lower())]
        short_cache, uncompressed, unminified, print_css = [], [], [], False
        for u in css + js:
            raw = fetch_once(u, headers={"Accept-Encoding": "br, gzip"}, raw=True, max_bytes=50_000)
            if raw.status != 200:
                continue
            if raw.header("Content-Encoding") not in ("br", "gzip", "zstd", "deflate"):
                uncompressed.append(u)
            cc = raw.header("Cache-Control")
            m = re.search(r"max-age=(\d+)", cc)
            if not m or int(m.group(1)) < 86400:
                short_cache.append(f"{u} ({cc or 'no Cache-Control'})")
            full = fetch(u, max_bytes=3_000_000)
            body = full.text()
            if u in css and re.search(r"@media\s+print", body):
                print_css = True
            lines = body.count("\n") + 1
            if len(body) > 4000 and len(body) / lines < 120 and not u.endswith(".min.css") and ".min." not in u:
                unminified.append(u)
        for u in imgs:
            raw = fetch_once(u, method="HEAD")
            cc = raw.header("Cache-Control")
            m = re.search(r"max-age=(\d+)", cc)
            if raw.status == 200 and (not m or int(m.group(1)) < 86400):
                short_cache.append(f"{u} ({cc or 'no Cache-Control'})")
        if uncompressed:
            self.r.add("PERF-07", "WARN", f"{len(uncompressed)} CSS/JS files not compressed, e.g. {uncompressed[0]}")
        if short_cache:
            self.r.add("PERF-08", "WARN", f"{len(short_cache)} static files cached for less than a day: " + "; ".join(short_cache[:5]))
        elif css or js:
            self.r.add("PERF-08", "PASS", "Static files have long cache lifetimes.")
        if unminified:
            self.r.add("PERF-06", "WARN", f"{len(unminified)} CSS/JS files look unminified: " + ", ".join(unminified[:5]))
        elif css or js:
            self.r.add("PERF-06", "PASS", "CSS and JS files look minified.")
        for pg in self.pages.values():
            if any("print" in (l.get("media") or "") for l in pg.link_rel("stylesheet")) or \
                    any(re.search(r"@media\s+print", s) for s in pg.p.styles):
                print_css = True
                break
        self.r.add("ESS-04", "PASS" if print_css else "WARN",
                   "Print styles found." if print_css else "No @media print styles found in the HTML or the first CSS files.")
        legacy = [f for f in fonts if not f.lower().endswith(".woff2")]
        if fonts:
            self.r.add("PERF-05", "WARN" if legacy else "PASS",
                       f"{len(fonts)} self-hosted font files" + (f"; {len(legacy)} not WOFF2, e.g. {legacy[0]}" if legacy else ", all WOFF2."))

    def check_exposed(self):
        probes = {
            "/.git/HEAD": lambda r: r.status == 200 and r.body[:4] == b"ref:",
            "/.env": lambda r: r.status == 200 and "html" not in r.ctype and re.search(rb"(?m)^[A-Z_]{3,}=", r.body[:2000]),
            "/.DS_Store": lambda r: r.status == 200 and r.body[:8] == b"\x00\x00\x00\x01Bud1",
            "/wp-config.php.bak": lambda r: r.status == 200 and b"DB_PASSWORD" in r.body,
            "/backup.zip": lambda r: r.status == 200 and r.body[:2] == b"PK",
            "/backup.sql": lambda r: r.status == 200 and b"INSERT INTO" in r.body[:20000],
        }
        exposed = []
        for path, test in probes.items():
            resp = fetch_once(self.origin + path, max_bytes=20000)
            try:
                if test(resp):
                    exposed.append(path)
            except Exception:  # noqa: BLE001
                pass
        if exposed:
            self.r.add("SEC-05", "FAIL", "Publicly readable: " + ", ".join(exposed) + ". Remove or block them now.")
        else:
            self.r.add("SEC-05", "PASS", "No .git, .env, .DS_Store or common backup files exposed.")
        maps = []
        for pg in list(self.pages.values())[:3]:
            for s in pg.p.scripts:
                src = s.get("src")
                if src and same_site(urljoin(pg.url, src), self.host):
                    su = urlparse(urljoin(pg.url, src))
                    u = su._replace(path=su.path + ".map", query="", fragment="").geturl()
                    if u not in maps and fetch_once(u, method="HEAD").status == 200:
                        maps.append(u)
        if maps:
            self.r.add("SEC-05", "INFO", f"JavaScript source maps are public ({maps[0]}); fine for open source, otherwise remove.")
        # secrets in inline JS / HTML
        secret_re = re.compile(r"(sk_live_[0-9a-zA-Z]{10,}|AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{30,}|xox[baprs]-[0-9A-Za-z-]{10,}|"
                               r"-----BEGIN (RSA |EC )?PRIVATE KEY-----|sk-[A-Za-z0-9_-]{30,}|sk-ant-[A-Za-z0-9_-]{20,})")
        for pg in self.pages.values():
            m = secret_re.search(pg.html)
            if m:
                self.r.add("SEC-05", "FAIL", f"Possible secret key in the page source ({m.group(0)[:12]}…).", pg.url)
                break
        # WordPress
        if self.wp:
            wl = fetch_once(self.origin + "/wp-login.php", max_bytes=5000)
            if wl.status == 200:
                self.r.add("SEC-04", "WARN", "WordPress default login URL /wp-login.php is open; change or protect it.", self.origin + "/wp-login.php")
            users = fetch_once(self.origin + "/wp-json/wp/v2/users", max_bytes=20000)
            if users.status == 200 and users.body.strip().startswith(b"["):
                try:
                    slugs = [u.get("slug") for u in json.loads(users.body)][:5]
                except Exception:  # noqa: BLE001
                    slugs = []
                self.r.add("SEC-04", "WARN", f"WordPress REST API lists usernames ({', '.join(map(str, slugs))}); close user enumeration.")

    # ------------------------------------------------------------- page-level
    def check_pages(self):
        r = self.r
        titles, descs, shingles = defaultdict(list), defaultdict(list), {}
        hreflang_map = {}
        langs = set()
        trackers_found = defaultdict(set)
        immediate = defaultdict(set)
        og_images = {}
        og_data, og_no_alt, og_titles = {}, [], defaultdict(list)
        any_privacy = False
        missing_privacy = []
        form_pages = []
        social_links = set()
        site_label = norm_host(self.host).split(".")[0]
        if len(site_label) < 4:
            site_label = ""
        for url, pg in self.pages.items():
            p = pg.p
            h = pg.resp
            html_lower = pg.html.lower()
            if "wp-content" in html_lower or "wp-includes" in html_lower:
                self.wp = True
            # MKP-08
            miss = []
            if not p.doctype:
                miss.append("doctype")
            if not p.lang:
                miss.append("html lang")
            if not any(m.get("charset") or "charset" in (m.get("content") or "").lower() for m in p.metas):
                miss.append("charset")
            vp = pg.meta("viewport")
            if not vp:
                miss.append("viewport")
            elif "user-scalable=no" in vp.replace(" ", "") or re.search(r"maximum-scale=1(\.0)?\b", vp):
                r.add("MKP-08", "WARN", "Viewport disables zoom (user-scalable=no / maximum-scale=1); bad for accessibility.", url)
            if miss:
                r.add("MKP-08", "FAIL" if "viewport" in miss or "html lang" in miss else "WARN", "Missing " + ", ".join(miss) + ".", url)
            if p.lang:
                langs.add(p.lang.lower().split("-")[0])
            # IDX-04
            robots = ((pg.meta("robots") or "") + "," + (pg.meta("googlebot") or "") + "," + h.header("X-Robots-Tag")).lower()
            if "noindex" in robots or "none" in robots.split(","):
                r.add("IDX-04", "INFO" if self.pre else "FAIL",
                      ("noindex present (expected on staging; remove at launch, LCH-01)." if self.pre else "Page has noindex."), url)
            if "nofollow" in robots:
                r.add("IDX-04", "INFO" if self.pre else "WARN", "Page has nofollow.", url)
            if "nosnippet" in robots or re.search(r"max-snippet:\s*0(?!\d)", robots):
                r.add("GEO-06", "WARN", "Snippets are blocked (nosnippet / max-snippet:0): the page cannot appear in Google's AI features.", url)
            nosnip = len(re.findall(r"\sdata-nosnippet(?=[\s>=])", pg.html))
            if nosnip:
                r.add("GEO-06", "INFO", f"{nosnip} elements marked data-nosnippet; make sure the main content is not among them.", url)
            # IDX-05
            canon = pg.link_rel("canonical")
            if not canon:
                r.add("IDX-05", "WARN", "No canonical tag.", url)
            elif len(canon) > 1:
                r.add("IDX-05", "FAIL", f"{len(canon)} canonical tags.", url)
            else:
                href = canon[0].get("href", "")
                if not href.startswith("http"):
                    r.add("IDX-05", "WARN", f"Canonical is relative ('{href}'); use an absolute URL.", url)
                target = normalize(urljoin(url, href))
                if not same_site(target, self.host):
                    r.add("LCH-02" if STAGING_HOST_RE.search(urlparse(target).hostname or "") or self.pre else "IDX-05",
                          "FAIL", f"Canonical points to another host: {href}", url)
                elif target != url:
                    r.add("IDX-05", "INFO", f"Canonical points to a different URL: {href}", url)
            # SEO-01
            title = " ".join(p.title.split())
            if not title:
                r.add("SEO-01", "FAIL", "Missing <title>.", url)
            else:
                titles[title.lower()].append(url)
                if len(title) < 25 or title.lower() in ("home", "index", "untitled", "página inicial", "inicio", "início", "document", "react app", "vite app"):
                    r.add("SEO-01", "WARN", f"Title is too short or generic: '{title}'.", url)
                elif len(title) > 60:
                    r.add("SEO-01", "WARN", f"Title has {len(title)} characters and may be cut off: '{title[:80]}'.", url)
            # SEO-02
            desc = (pg.meta("description") or "").strip()
            if not desc:
                r.add("SEO-02", "WARN", "No meta description.", url)
            else:
                descs[desc.lower()].append(url)
                if len(desc) < 70 or len(desc) > 160:
                    r.add("SEO-02", "WARN", f"Meta description has {len(desc)} characters (aim for about 70–160).", url)
            # SEO-03
            h1s = [t for lvl, t in p.headings if lvl == 1]
            if not h1s:
                r.add("SEO-03", "FAIL", "No <h1>.", url)
            elif len(h1s) > 1:
                r.add("SEO-03", "WARN", f"{len(h1s)} <h1> elements: " + " | ".join(x[:40] for x in h1s[:4]), url)
            prev = 0
            for lvl, t in p.headings:
                if prev and lvl > prev + 1:
                    r.add("SEO-03", "WARN", f"Heading level skips from h{prev} to h{lvl} ('{t[:40]}').", url)
                    break
                prev = lvl
            # SEO-04 / PERF-04 / PERF-03 / PERF-01
            imgs = p.images
            no_alt = [i.get("src", "")[:80] for i in imgs if "alt" not in i]
            if no_alt:
                r.add("SEO-04", "FAIL", f"{len(no_alt)} images without alt attribute, e.g. {no_alt[0]}", url)
            fname_alt = [i.get("alt") for i in imgs if re.search(r"\.(jpe?g|png|webp|gif)$|^(img|image|dsc|photo)[_-]?\d+", i.get("alt", ""), re.I)]
            if fname_alt:
                r.add("SEO-04", "WARN", f"Alt text looks like a file name: '{fname_alt[0]}'.", url)
            modern_sources = any(re.search(r"webp|avif", t) for t in p.sources_in_picture)
            old_fmt = [i.get("src", "") for i in imgs
                       if re.search(r"\.(jpe?g|png|gif|bmp)(\?|$)", i.get("src", ""), re.I)
                       and not (i.get("_in_picture") and modern_sources)]
            if old_fmt:
                r.add("PERF-04", "WARN", f"{len(old_fmt)} images in JPEG/PNG/GIF, e.g. {old_fmt[0][:90]} (prefer WebP/AVIF; PNG is fine for small graphics).", url)
            no_dims = [i.get("src", "")[:80] for i in imgs
                       if not (i.get("width") and i.get("height")) and "aspect-ratio" not in (i.get("style") or "")
                       and not i.get("src", "").lower().endswith(".svg")]
            if no_dims:
                r.add("PERF-03", "WARN", f"{len(no_dims)} images without width and height (layout shift risk), e.g. {no_dims[0]}", url)
            if imgs:
                first = imgs[0]
                if first.get("loading") == "lazy":
                    r.add("PERF-01", "WARN", f"The first image is lazy-loaded; if it is the LCP element this delays LCP: {first.get('src', '')[:80]}", url)
                later_eager = [i for i in imgs[3:] if i.get("loading") != "lazy"]
                if later_eager:
                    r.add("PERF-04", "WARN", f"{len(later_eager)} images after the first three lack loading=\"lazy\".", url)
            # MKP-05 / MKP-06
            no_href = [a for a in p.anchors if "href" not in a]
            fake = [a for a in p.anchors if (a.get("href") or "").strip() in ("#", "") and "href" in a
                    or (a.get("href") or "").lower().startswith("javascript:")]
            if no_href:
                r.add("MKP-05", "WARN", f"{len(no_href)} <a> elements without href (not crawlable).", url)
            if fake:
                r.add("MKP-05", "WARN", f"{len(fake)} links with href=\"#\" or javascript: (e.g. '{fake[0].get('_text', '').strip()[:40]}').", url)
            if p.onclick_nav:
                r.add("MKP-05", "WARN", f"{p.onclick_nav} non-link elements navigate with onclick.", url)
            hash_routes = [a.get("href") for a in p.anchors if re.match(r"^(/?#!|/?#/)", (a.get("href") or "").strip())]
            if hash_routes:
                r.add("MKP-06", "FAIL", f"{len(hash_routes)} links use hash routes, e.g. {hash_routes[0]}", url)
            # IDX-01 (JS-only content heuristic)
            if pg.words < 40 and re.search(r"<div id=[\"'](root|app|__next|__nuxt|svelte)[\"'][^>]*>\s*</div>", pg.html):
                r.add("IDX-01", "FAIL", f"Only {pg.words} words in the raw HTML and an empty app root: content depends on JavaScript.", url)
            # CON-02
            if pg.words < 120:
                r.add("CON-02", "WARN", f"Only {pg.words} words of visible text.", url)
            # CON-01
            hay = pg.text
            for rx, label in PLACEHOLDERS:
                m = re.search(rx, hay, re.I)
                if m:
                    ctx = hay[max(0, m.start() - 40): m.end() + 40]
                    r.add("CON-01", "FAIL" if "lorem" in label else "WARN", f"{label}: “…{ctx}…”", url)
            ph_urls = [v for t, a, v in p.all_attr_urls if PLACEHOLDER_URLS.search(v)]
            ph_urls += re.findall(r"[\w.+-]+@example\.(?:com|org|net)", pg.html)
            if ph_urls:
                r.add("CON-01", "FAIL", f"Placeholder URL/email: {ph_urls[0][:80]}", url)
            # CON-10
            markup = re.sub(r"(<script\b[^>]*>).*?</script>", r"\1", pg.html, flags=re.S | re.I)
            markup = re.sub(r"(<style\b[^>]*>).*?</style>", r"\1", markup, flags=re.S | re.I)
            for rx, label in AI_MARKUP_TRACES:
                m = re.search(rx, markup, re.I)
                if m:
                    ctx = markup[max(0, m.start() - 30): m.end() + 30].replace("\n", " ")
                    r.add("CON-10", "WARN", f"{label}: “…{ctx.strip()[:120]}…”", url)
            prose = pg.text + " " + " ".join(p.comments)
            for rx, label in AI_TEXT_TRACES:
                m = re.search(rx, prose, re.I)
                if m:
                    ctx = prose[max(0, m.start() - 40): m.end() + 40]
                    r.add("CON-10", "WARN", f"{label}: “…{ctx.strip()[:140]}…”", url)
            gen = pg.meta("generator")
            if gen:
                r.add("CON-10", "INFO", f"Generator meta tag: '{gen}'.", url)
            ai_comments = [c for c in p.comments if re.search(r"\b(claude|chatgpt|gpt-?4|copilot|cursor|lovable|bolt|v0|ai[- ]generated|generated by)\b", c, re.I)]
            if ai_comments:
                r.add("CON-10", "WARN", f"HTML comment mentions an AI tool: '{ai_comments[0][:100]}'", url)
            # CON-08
            foot = pg.footer or pg.text[-600:]
            cm = re.search(r"(©|&copy;|\(c\)|copyright)", foot, re.I)
            if not cm:
                r.add("CON-08", "WARN", "No copyright statement in the footer.", url)
            else:
                years = [int(y) for y in re.findall(r"\b(20\d\d)\b", foot)]
                if years and max(years) < TODAY.year:
                    r.add("CON-08", "WARN", f"Footer copyright year is {max(years)}.", url)
            # CON-09
            priv = [a for a in p.anchors if re.search(r"privacy|privacidade|privacidad|datenschutz|confidentialit|cookie",
                                                     (a.get("href") or "") + " " + a.get("_text", ""), re.I)]
            if priv:
                any_privacy = True
            else:
                missing_privacy.append(url)
            # SOC-01
            og_keys = ["og:title", "og:description", "og:image", "og:url", "og:type"]
            og_missing = [k for k in og_keys if not pg.meta(k)]
            if og_missing:
                r.add("SOC-01", "FAIL" if "og:image" in og_missing or "og:title" in og_missing else "WARN",
                      "Missing " + ", ".join(og_missing) + ".", url)
            if not pg.meta("twitter:card"):
                r.add("SOC-01", "WARN", "Missing twitter:card.", url)
            ogi = pg.meta("og:image")
            if ogi:
                if not ogi.startswith("http"):
                    r.add("SOC-01", "WARN", f"og:image must be an absolute URL: {ogi}", url)
                elif ogi.startswith("http://") and self.scheme == "https":
                    r.add("SOC-01", "WARN", f"og:image uses http:// on an https site: {ogi}", url)
                if re.search(r"\s", ogi.strip()):
                    r.add("SOC-01", "WARN", f"og:image URL has spaces; encode them (%20): {ogi}", url)
                full = urljoin(url, ogi.strip())
                info = og_images.setdefault(full, {"pages": [], "declared": None})
                info["pages"].append(url)
                dw, dh = pg.meta("og:image:width"), pg.meta("og:image:height")
                if dw and dh and dw.strip().isdigit() and dh.strip().isdigit():
                    info["declared"] = (int(dw), int(dh))
                if not pg.meta("og:image:alt"):
                    og_no_alt.append(url)
            # Share text exactly as platforms will print it
            og_data[url] = {k: pg.meta(k) for k in ("og:title", "og:description", "og:image", "og:image:alt",
                                                    "og:site_name", "twitter:card", "twitter:title",
                                                    "twitter:description", "twitter:image")}
            for key in ("og:title", "og:description", "og:image:alt", "twitter:title", "twitter:description"):
                val = pg.meta(key)
                if not val:
                    continue
                if OG_TEMPLATE.search(val):
                    r.add("SOC-01", "FAIL", f"{key} has template leftovers that will show in the preview: '{val[:120]}'", url)
                if OG_ENTITY.search(val):
                    r.add("SOC-01", "FAIL", f"{key} is escaped twice, so the preview shows '{OG_ENTITY.search(val).group(0)}' as text: '{val[:120]}'", url)
                if OG_TAG.search(val):
                    r.add("SOC-01", "FAIL", f"{key} contains HTML tags that will show as text: '{val[:120]}'", url)
            ogt = (pg.meta("og:title") or "").strip()
            ogd = (pg.meta("og:description") or "").strip()
            if ogt:
                og_titles[ogt.lower()].append(url)
                if len(ogt) > 88:
                    r.add("SOC-01", "WARN", f"og:title has {len(ogt)} characters; previews show about two lines, so the end will likely be cut: '{ogt[:100]}'", url)
            if ogd and len(ogd) > 200:
                r.add("SOC-01", "INFO", f"og:description has {len(ogd)} characters; previews show only the first line or two, so put the point first.", url)
            tc = (pg.meta("twitter:card") or "").strip()
            if tc and tc not in ("summary", "summary_large_image", "app", "player"):
                r.add("SOC-01", "FAIL", f"twitter:card value '{tc}' is not valid (use summary_large_image).", url)
            elif tc == "summary" and ogi:
                r.add("SOC-01", "INFO", "twitter:card is 'summary', so X shows the image as a small square; use summary_large_image for a wide card.", url)
            ogu = pg.meta("og:url")
            if ogu and not same_site(urljoin(url, ogu), self.host):
                r.add("LCH-02", "FAIL", f"og:url points to another host: {ogu}", url)
            # SOC-03
            for a in p.anchors:
                href = a.get("href") or ""
                host = urlparse(href).hostname or ""
                # only the site's own header/nav/footer links count as "our profiles";
                # links in the body content may point to anyone
                if a.get("_chrome") and SOCIAL_HOSTS.search(host):
                    social_links.add(href)
                    if urlparse(href).path in ("", "/"):
                        r.add("SOC-03", "WARN", f"Social link points to the platform home, not a profile: {href}", url)
            # A11Y-02
            lm = p.landmarks
            mains = lm["main"] + lm["role:main"]
            if mains != 1:
                r.add("A11Y-02", "WARN", f"{mains} main landmarks (should be exactly 1).", url)
            if not (lm["nav"] or lm["role:navigation"]):
                r.add("A11Y-02", "INFO", "No <nav> landmark.", url)
            if not (lm["header"] or lm["role:banner"]) or not (lm["footer"] or lm["role:contentinfo"]):
                r.add("A11Y-02", "INFO", "Missing <header> or <footer> landmark.", url)
            skip = [a for a in p.anchors[:5] if (a.get("href") or "").startswith("#")
                    and re.search(r"skip|pular|saltar|ir para|conte[uú]do|main|content", a.get("_text", "") + a.get("class", ""), re.I)]
            if not skip:
                r.add("A11Y-02", "WARN", "No 'skip to content' link among the first links.", url)
            # A11Y-06 / FUN-05
            visible_controls = [c for c in p.controls if c.get("_type") != "hidden"]
            unlabeled = [c for c in visible_controls
                         if not (c.get("_in_label") or (c.get("id") and c["id"] in p.label_for)
                                 or c.get("aria-label") or c.get("aria-labelledby") or c.get("title"))]
            if unlabeled:
                names = ", ".join((c.get("name") or c.get("id") or c.get("_type")) for c in unlabeled[:5])
                r.add("A11Y-06", "FAIL", f"{len(unlabeled)} form controls without a label: {names}", url)
            if p.forms:
                form_pages.append(url)
                guarded = re.search(r"cf-turnstile|challenges\.cloudflare\.com|g-recaptcha|recaptcha|h-captcha|hcaptcha|"
                                    r"honeypot|_gotcha|bot-field|netlify-honeypot|data-netlify-recaptcha|altcha|friendlycaptcha",
                                    html_lower)
                if not guarded:
                    r.add("FUN-05", "WARN", f"{len(p.forms)} form(s) without a detectable honeypot, Turnstile or captcha.", url)
                no_ac = [c for c in visible_controls if c.get("_type") in ("email", "tel") or re.search(r"name|email|phone|tel|nome", c.get("name", ""), re.I)]
                no_ac = [c for c in no_ac if not c.get("autocomplete")]
                if no_ac:
                    r.add("A11Y-06", "WARN", f"{len(no_ac)} personal-data fields without autocomplete attribute.", url)
            # ANL-01 / ANL-02: look only at script tags (src or executable inline code),
            # never at page text or JSON data, which may merely mention a vendor
            for s in p.scripts:
                stype = s.get("type", "").lower()
                if "json" in stype or stype in ("text/template", "text/html", "importmap"):
                    continue
                src = s.get("src", "")
                code = s.get("_code", "")
                gated = stype == "text/plain" or s.get("data-category") or s.get("data-cookiecategory") \
                    or s.get("data-cookieconsent")
                for name, rx in TRACKERS.items():
                    hit_src = bool(src) and re.search(rx, src, re.I)
                    hit_code = bool(code) and re.search(rx, code, re.I)
                    if not (hit_src or hit_code):
                        continue
                    trackers_found[name].add(url)
                    if gated:
                        continue
                    if hit_src or not (INTERACTION_RE.search(code) or CONSENT_RE.search(code)):
                        immediate[name].add(url)
            # LCH-02 staging leaks / mixed content
            for tag, attr, val in p.all_attr_urls:
                if not val.startswith(("http://", "https://", "//")):
                    continue
                hhost = urlparse(val if not val.startswith("//") else "https:" + val).hostname or ""
                if hhost and norm_host(hhost) != norm_host(self.host) and STAGING_HOST_RE.search(hhost):
                    local = re.search(r"^(localhost|127\.|0\.0\.0\.0|\[::1\])|\.(local|test|localhost|internal)$", hhost)
                    own = site_label and site_label in hhost
                    # A link to someone else's *.github.io or *.vercel.app site is legitimate;
                    # a loaded resource, a canonical, or a link to our own preview host is a leak.
                    if tag != "a" or local or own:
                        shown = "link" if tag == "link-meta" else tag
                        r.add("LCH-02", "FAIL", f"<{shown} {attr}> points to a staging/local host: {val[:100]}", url)
                if self.scheme == "https" and val.startswith("http://") and attr in ("src", "href", "srcset") \
                        and tag in ("img", "script", "link", "iframe", "source", "video", "audio"):
                    r.add("SEC-01", "FAIL", f"Mixed content: <{tag} {attr}=\"{val[:90]}\">", url)
            # hreflang
            alts = [l for l in p.links if "alternate" in l.get("rel", "").lower() and l.get("hreflang")]
            if alts:
                hreflang_map[url] = {l["hreflang"].lower(): normalize(urljoin(url, l.get("href", ""))) for l in alts}
            # duplicates (CON-07)
            words = re.findall(r"\w+", pg.text.lower())
            shingles[url] = {" ".join(words[i:i + 5]) for i in range(0, max(0, len(words) - 4))}
        # ----- cross-page
        for t, urls in titles.items():
            if len(urls) > 1:
                r.add("SEO-01", "FAIL", f"Duplicate title on {len(urls)} pages: '{t[:70]}' → " + ", ".join(urls[:5]))
        for d, urls in descs.items():
            if len(urls) > 1:
                r.add("SEO-02", "WARN", f"Duplicate meta description on {len(urls)} pages → " + ", ".join(urls[:5]))
        if self.pages and not r.items.get("SEO-01"):
            r.add("SEO-01", "PASS", f"All {len(self.pages)} pages have unique titles of reasonable length.")
        if self.pages and not r.items.get("SEO-03"):
            r.add("SEO-03", "PASS", "Every page has one H1 and no skipped heading levels.")
        if self.pages and not r.items.get("SEO-04"):
            r.add("SEO-04", "PASS", "Every image has an alt attribute.")
        if self.pages and not r.items.get("IDX-04"):
            r.add("IDX-04", "PASS", "No noindex/nofollow found on crawled pages.")
        if self.pages and not r.items.get("GEO-06"):
            r.add("GEO-06", "PASS", "No page blocks snippets; check Search Console's generative AI settings by hand.")
        if self.pages and not r.items.get("MKP-06"):
            r.add("MKP-06", "PASS", "No hash routes found.")
        if self.pages and not r.items.get("A11Y-06"):
            r.add("A11Y-06", "PASS" if form_pages else "INFO",
                  "All form controls have labels." if form_pages else "No forms found on crawled pages.")
        urls = list(shingles)
        dups = []
        for i in range(len(urls)):
            a = shingles[urls[i]]
            if len(a) < 30:
                continue
            for j in range(i + 1, len(urls)):
                b = shingles[urls[j]]
                if len(b) < 30:
                    continue
                inter = len(a & b)
                sim = inter / max(1, len(a | b))
                if sim > 0.9:
                    dups.append((urls[i], urls[j], sim))
        for a, b, s in dups[:10]:
            r.add("CON-07", "WARN", f"Pages are {s:.0%} identical: {a} and {b}")
        if not dups and urls:
            r.add("CON-07", "PASS", "No near-duplicate pages among crawled pages.")
        # privacy
        if not any_privacy:
            r.add("CON-09", "FAIL", "No link to a privacy policy found on any crawled page.")
        elif missing_privacy:
            r.add("CON-09", "WARN", f"{len(missing_privacy)} pages have no privacy policy link, e.g. {missing_privacy[0]}")
        else:
            r.add("CON-09", "PASS", "Privacy policy linked on every crawled page (check its content manually).")
        # trackers
        if trackers_found:
            r.add("ANL-01", "INFO", "Tags found: " + "; ".join(f"{k} ({len(v)} pages)" for k, v in trackers_found.items()))
            if len(self.pages) > 1:
                partial = [k for k, v in trackers_found.items() if len(v) < len(self.pages)]
                if partial:
                    r.add("ANL-01", "WARN", "Not on every page: " + ", ".join(partial))
            if "Universal Analytics (retired)" in trackers_found:
                r.add("ANL-01", "WARN", "Universal Analytics stopped collecting data in 2023/2024; remove it.")
        else:
            r.add("ANL-01", "WARN", "No analytics tag found in the HTML (it may be injected by a tag manager or by Cloudflare).")
        heavy_now = {k: v for k, v in immediate.items() if k in HEAVY_TRACKERS}
        if heavy_now:
            r.add("ANL-02", "WARN", "These tags load immediately, before any interaction or consent: " +
                  ", ".join(heavy_now) + ". Confirm with browsercheck.py (network log before interaction).")
        elif trackers_found:
            r.add("ANL-02", "PASS", "Heavy tags appear to be delayed until interaction or consent (confirm with browsercheck.py).")
        # hreflang
        if len(langs) > 1 and not hreflang_map:
            r.add("IDX-09", "WARN", f"Pages in several languages ({', '.join(sorted(langs))}) but no hreflang links.")
        elif hreflang_map:
            problems = []
            for u, alts in hreflang_map.items():
                if "x-default" not in alts:
                    problems.append(f"{u}: no x-default")
                if u not in alts.values():
                    problems.append(f"{u}: no self-reference")
                for lang, target in alts.items():
                    if target in hreflang_map and u not in hreflang_map[target].values():
                        problems.append(f"{target} does not link back to {u}")
            if problems:
                r.add("IDX-09", "WARN", f"{len(problems)} hreflang issues: " + "; ".join(problems[:6]))
            else:
                r.add("IDX-09", "PASS", f"hreflang sets complete on {len(hreflang_map)} pages.")
        self.check_open_graph(og_images, og_data, og_no_alt, og_titles)
        if social_links:
            self.r.data["social_links"] = sorted(social_links)
            r.add("SOC-03", "INFO", f"{len(social_links)} social links found; open each to confirm the account: " + ", ".join(sorted(social_links)[:10]))

    def check_open_graph(self, og_images, og_data, og_no_alt, og_titles):
        """Share previews: the image must load as a real image for the platforms' crawlers,
        at a size and shape they accept, and the text must read cleanly."""
        r = self.r
        self.r.data["open_graph"] = og_data
        if og_no_alt:
            r.add("SOC-01", "INFO", f"{len(og_no_alt)} pages have og:image without og:image:alt (a text description of the share image).",
                  og_no_alt[0])
        dup = {t: us for t, us in og_titles.items() if len(us) > 2}
        for t, us in list(dup.items())[:3]:
            r.add("SOC-01", "WARN", f"{len(us)} pages share the same og:title '{t[:70]}'; each page should describe itself.", us[0])
        # Social crawlers must be able to read the pages themselves
        for u in list(og_data)[:3]:
            for name, agent in SOCIAL_CRAWLERS.items():
                resp = fetch(u, headers={"User-Agent": agent}, max_bytes=200_000)
                if resp.status != 200:
                    r.add("SOC-01", "FAIL", f"The {name} crawler gets {resp.status or resp.error} for this page, so its link previews "
                          "will be empty. Check bot protection (for example Cloudflare's bot settings or a firewall).", u)
        report = {}
        for img, info in list(og_images.items())[:12]:
            pages = info["pages"]
            where = pages[0]
            more = f" (used on {len(pages)} pages)" if len(pages) > 1 else ""
            if not same_site(img, self.host) and not EXTERNAL_OK:
                r.add("SOC-01", "INFO", f"og:image is on another host and was not downloaded (run with --external to check it): {img}", where)
                continue
            t0 = time.time()
            resp = fetch(img, max_bytes=2_000_000)
            secs = time.time() - t0
            rec = {"status": resp.status, "pages": pages}
            report[img] = rec
            if resp.status != 200:
                r.add("SOC-01", "FAIL", f"og:image does not load ({resp.status or resp.error}): {img}{more}", where)
                continue
            if len(resp.chain) > 1:
                r.add("SOC-01", "WARN", f"og:image redirects ({' → '.join(str(c) for _, c in resp.chain)}); point og:image at the final URL: {img}", where)
            kind = image_kind(resp.body)
            rec["format"] = kind
            ctype = resp.ctype.split(";")[0]
            if kind == "html" or "html" in ctype:
                r.add("SOC-01", "FAIL", f"og:image answers with an HTML page instead of an image (often a missing file that the site turns into its home page): {img}{more}", where)
                continue
            if kind in ("svg", "avif") or ctype in ("image/svg+xml", "image/avif"):
                r.add("SOC-01", "FAIL", f"og:image is {kind or ctype}, which most share previews do not display; use JPG or PNG (WebP works on most): {img}{more}", where)
                continue
            if not ctype.startswith("image/"):
                r.add("SOC-01", "WARN", f"og:image is served as '{ctype or 'no Content-Type'}' instead of image/*: {img}", where)
            clen = resp.header("Content-Length")
            nbytes = int(clen) if clen.isdigit() else len(resp.body)
            capped = not clen.isdigit() and len(resp.body) >= 2_000_000
            rec["bytes"] = nbytes
            if nbytes > 8 * 1024 * 1024:
                r.add("SOC-01", "FAIL", f"og:image is {nbytes / 1048576:.1f} MB; Facebook rejects files over 8 MB: {img}", where)
            elif nbytes > 1024 * 1024 or capped:
                r.add("SOC-01", "WARN", f"og:image is {'over 2' if capped else f'{nbytes / 1048576:.1f}'} MB; a smaller file (under 1 MB) loads faster and more reliably in previews: {img}", where)
            if secs > 3:
                r.add("SOC-01", "WARN", f"og:image took {secs:.1f} s to download; slow images can be skipped by preview crawlers: {img}", where)
            # crawler access to the image itself
            for name, agent in list(SOCIAL_CRAWLERS.items())[:1]:
                cr = fetch_once(img, method="HEAD", headers={"User-Agent": agent})
                if cr.status in (401, 403, 429, 503):
                    r.add("SOC-01", "FAIL", f"The {name} crawler gets {cr.status} for the og:image, so previews will have no image: {img}", where)
            size = image_size(resp.body)
            if not size:
                r.add("SOC-01", "INFO", f"Could not read the og:image dimensions ({kind or ctype}); check it by eye: {img}", where)
                continue
            w, h = size
            rec["size"] = [w, h]
            if w < 200 or h < 200:
                r.add("SOC-01", "FAIL", f"og:image is {w}×{h}; Facebook needs at least 200×200: {img}{more}", where)
            elif w < 600 or h < 315:
                r.add("SOC-01", "WARN", f"og:image is {w}×{h}; below 600×315 it shows as a small thumbnail. Use 1200×630: {img}{more}", where)
            elif abs(w / max(h, 1) - 1.91) > 0.1:
                r.add("SOC-01", "WARN", f"og:image is {w}×{h} (ratio {w / max(h, 1):.2f}:1); wide previews crop it to about 1.91:1, "
                      f"so edges get cut. Use 1200×630: {img}{more}", where)
            else:
                r.add("SOC-01", "PASS", f"og:image is a {kind.upper() if kind else 'image'} of {w}×{h}, {nbytes // 1024} KB: {img}{more}")
            dec = info.get("declared")
            if dec and (abs(dec[0] - w) > 2 or abs(dec[1] - h) > 2):
                r.add("SOC-01", "WARN", f"og:image:width/height say {dec[0]}×{dec[1]} but the file is {w}×{h}; previews can be cropped or "
                      f"stretched. Fix the tags or the file: {img}", where)
        self.r.data["og_images"] = report

    def check_home_assets(self):
        home = self.pages.get(self.start)
        if not home:
            return
        icons = list({l.get("href", ""): l for l in home.link_rel("icon")}.values())
        ico = head_or_get(self.origin + "/favicon.ico")
        if not icons and ico.status != 200:
            self.r.add("ESS-01", "FAIL", "No <link rel=\"icon\"> and no /favicon.ico.")
        else:
            detail = []
            for l in icons:
                u = urljoin(self.start, l.get("href", ""))
                st = head_or_get(u).status
                detail.append(f"{l.get('href')} ({l.get('type') or ''} {l.get('sizes') or ''} → {st})".replace("  ", " "))
                if st != 200:
                    self.r.add("ESS-01", "FAIL", f"Favicon does not load: {u} ({st})")
            has_big = any(l.get("type") == "image/svg+xml" or l.get("href", "").endswith(".svg")
                          or re.search(r"(48|96|144|192|512)x", l.get("sizes", "")) for l in icons)
            self.r.add("ESS-01", "PASS" if has_big else "WARN",
                       ("Icons: " + "; ".join(detail) if detail else "Only /favicon.ico") +
                       f". /favicon.ico → {ico.status}." + ("" if has_big else " Add an SVG or a 48×48+ PNG for sharp, retina-ready icons."))
        ati = home.link_rel("apple-touch-icon")
        if not ati and head_or_get(self.origin + "/apple-touch-icon.png").status != 200:
            self.r.add("ESS-02", "WARN", "No apple-touch-icon (180×180 PNG).")
        man = home.link_rel("manifest")
        if not man:
            self.r.add("ESS-02", "WARN", "No web app manifest linked.")
        else:
            mu = urljoin(self.start, man[0].get("href", ""))
            resp = fetch(mu)
            try:
                data = json.loads(resp.text())
                icons = data.get("icons", [])
                sizes = " ".join(i.get("sizes", "") for i in icons)
                miss = [s for s in ("192x192", "512x512") if s not in sizes]
                maskable = any("maskable" in i.get("purpose", "") for i in icons)
                msg = f"Manifest '{data.get('name', '?')}' with {len(icons)} icons"
                if miss:
                    msg += f"; missing {', '.join(miss)}"
                if not maskable:
                    msg += "; no maskable icon"
                self.r.add("ESS-02", "PASS" if not miss and ati else "WARN", msg + ".")
            except Exception as e:  # noqa: BLE001
                self.r.add("ESS-02", "FAIL", f"Manifest does not parse ({resp.status}): {e}", mu)
        if not home.meta("theme-color"):
            self.r.add("ESS-02", "INFO", "No <meta name=\"theme-color\">.")
        # structured data
        types, objs, errors = jsonld_types(home.p.jsonld)
        for pg in self.pages.values():
            if pg is home:
                continue
            t2, o2, e2 = jsonld_types(pg.p.jsonld)
            for e in e2:
                self.r.add("SEO-06", "FAIL", f"JSON-LD does not parse: {e}", pg.url)
            for o in o2:
                tt = o.get("@type")
                tt = tt if isinstance(tt, list) else [tt]
                if any(t in ("Article", "BlogPosting", "NewsArticle") for t in tt) and not o.get("author"):
                    self.r.add("SEO-06", "WARN", "Article markup without author.", pg.url)
            if t2:
                self.r.data.setdefault("jsonld_types", {})[pg.url] = sorted(set(t2))
        for e in errors:
            self.r.add("SEO-06", "FAIL", f"JSON-LD does not parse: {e}", self.start)
        self.r.data.setdefault("jsonld_types", {})[self.start] = sorted(set(types))
        biz = [o for o in objs if any(BUSINESS_TYPES.search(str(t)) for t in (o.get("@type") if isinstance(o.get("@type"), list) else [o.get("@type")]))]
        if not biz:
            all_types = set(t for ts in self.r.data["jsonld_types"].values() for t in ts)
            biz_anywhere = [t for t in all_types if BUSINESS_TYPES.search(t)]
            if biz_anywhere:
                self.r.add("SEO-05", "PASS", f"{', '.join(biz_anywhere)} markup found (not on the home page).")
            else:
                self.r.add("SEO-05", "WARN", "No Organization/LocalBusiness JSON-LD on the home page (needed for business sites).")
        else:
            o = biz[0]
            t = o.get("@type")
            miss = [k for k in ("name", "url", "logo", "sameAs") if not o.get(k)]
            if "LocalBusiness" in str(t) or not re.search(r"Organization|Person", str(t)):
                miss += [k for k in ("address", "telephone") if not o.get(k)]
            same = o.get("sameAs") or []
            same = same if isinstance(same, list) else [same]
            self.r.data["sameAs"] = same
            self.r.add("SEO-05", "WARN" if miss else "PASS",
                       f"{t} markup" + (f" missing {', '.join(miss)}" if miss else " complete") +
                       (f"; sameAs: {', '.join(same[:6])}" if same else "") + ". Validate in the Rich Results Test.")
            social = self.r.data.get("social_links") or []
            if same and social:
                def key(u):
                    p = urlparse(u)
                    return (norm_host(p.hostname), p.path.rstrip("/").lower())
                only_site = [s for s in social if key(s) not in {key(x) for x in same}]
                if only_site:
                    self.r.add("SOC-03", "WARN", f"Social links on the site missing from sameAs: {', '.join(only_site[:5])}")
        if types:
            self.r.add("SEO-06", "INFO", "Home page JSON-LD types: " + ", ".join(sorted(set(types))) + ".")
        if "WebSite" not in types:
            self.r.add("SEO-06", "INFO", "No WebSite markup on the home page (gives Google the site name).")

    def check_links(self):
        r = self.r
        # internal pages that failed
        broken = []
        for target, sources in self.link_graph.items():
            resp = self.status_cache.get(target)
            if resp is None:
                continue
            if resp.status == 0 or resp.status >= 400:
                broken.append((target, resp.status or resp.error, sources))
            elif len(resp.chain) > 2:
                r.add("IDX-06", "WARN", f"Redirect chain ({len(resp.chain) - 1} hops): " +
                      " → ".join(f"{u} ({s})" for u, s in resp.chain), next(iter(sources)))
            elif len(resp.chain) == 2:
                r.add("IDX-06", "INFO", f"Internal link goes through a redirect: {target} → {resp.chain[-1][0]}; link to the final URL.",
                      next(iter(sources)))
        unchecked = [t for t in self.link_graph if t not in self.status_cache]
        for target in unchecked[: self.args.max_unchecked]:
            resp = head_or_get(target)
            self.status_cache[target] = resp
            if resp.status == 0 or resp.status >= 400:
                broken.append((target, resp.status or resp.error, self.link_graph[target]))
        for t, s, srcs in broken:
            r.add("MKP-04", "FAIL", f"Broken internal link → {t} ({s}); linked from {', '.join(list(srcs)[:3])}")
        # resources
        bad_res = []
        for res, srcs in list(self.resources.items())[: self.args.max_resources]:
            resp = head_or_get(res)
            if resp.status == 0 or resp.status >= 400:
                bad_res.append((res, resp.status or resp.error, srcs))
        for t, s, srcs in bad_res:
            r.add("MKP-04", "FAIL", f"Missing file → {t} ({s}); used on {', '.join(list(srcs)[:3])}")
        # external
        if self.args.external:
            bad_ext = []
            for ext, srcs in list(self.external.items())[: self.args.max_external]:
                resp = head_or_get(ext)
                # 999 (LinkedIn), 401/403 and 429 mean "bots not welcome", not "broken"
                if resp.status in (401, 403, 429, 999):
                    r.add("MKP-04", "INFO", f"External link could not be verified automatically ({resp.status}): {ext}")
                elif resp.status == 0 and re.search(r"time[sd]? ?out", resp.error or "", re.I):
                    r.add("MKP-04", "INFO", f"External link timed out; check it by hand: {ext}")
                elif resp.status in (404, 410) or resp.status >= 500 or resp.status == 0:
                    bad_ext.append((ext, resp.status or resp.error, srcs))
            for t, s, srcs in bad_ext:
                r.add("MKP-04", "FAIL", f"Broken external link → {t} ({s}); on {', '.join(list(srcs)[:3])}")
        else:
            r.add("MKP-04", "INFO", f"{len(self.external)} external links not checked (run with --external).")
        if not broken and not bad_res:
            r.add("MKP-04", "PASS", f"{len(self.link_graph)} internal links and {min(len(self.resources), self.args.max_resources)} files checked, none broken.")
        if self.crawl_capped:
            r.add("MKP-04", "INFO", f"Crawl stopped at {self.args.max_pages} pages; raise --max-pages for full coverage.")

    def check_orphans(self):
        if not self.sitemap_urls:
            return
        in_site = [u for u in self.sitemap_urls if same_site(u, self.host)]
        linked = {normalize(u) for u in self.linked_from_crawl} | {self.start}
        orphans = [u for u in in_site if u not in linked and u not in self.pages]
        if self.crawl_capped:
            if orphans:
                self.r.add("IDX-08", "INFO", f"{len(orphans)} sitemap URLs not reached, but the crawl was capped; rerun with a higher --max-pages.")
            return
        if orphans:
            self.r.add("IDX-08", "WARN", f"{len(orphans)} sitemap URLs have no internal link from crawled pages: " + ", ".join(orphans[:10]))
        else:
            self.r.add("IDX-08", "PASS", "Every sitemap URL is linked from the site.")
        not_in_sitemap = [u for u in self.pages if u not in set(self.sitemap_urls)]
        if not_in_sitemap:
            self.r.add("IDX-03", "INFO", f"{len(not_in_sitemap)} crawled pages are not in the sitemap, e.g. {', '.join(not_in_sitemap[:5])}")

    # ------------------------------------------------------------ external APIs
    def run_psi(self):
        key = os.environ.get("PSI_API_KEY", "")
        targets = [self.start] + [u for u in list(self.pages)[1:self.args.psi_pages]]
        results = {}
        for url in targets:
            for strategy in ("mobile", "desktop"):
                api = ("https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url=" + quote(url, safe="") +
                       f"&strategy={strategy}&category=performance&category=accessibility&category=best-practices&category=seo")
                if key:
                    api += "&key=" + key
                global TIMEOUT
                old = TIMEOUT
                TIMEOUT = 150
                resp = fetch_once(api, headers={"Accept": "application/json"})
                TIMEOUT = old
                if resp.status != 200:
                    try:
                        why = json.loads(resp.text())["error"]["message"].split(" for consumer")[0]
                    except Exception:  # noqa: BLE001
                        why = resp.error or resp.text()[:120].replace("\n", " ")
                    hint = ""
                    if resp.status == 429 and not key:
                        hint = (" The keyless quota is shared and often used up: create a free API key "
                                "(https://developers.google.com/speed/docs/insights/v5/get-started#APIKey) and set PSI_API_KEY, "
                                "or run https://pagespeed.web.dev/ by hand.")
                    self.r.add("PERF-09", "WARN", f"PageSpeed Insights failed ({strategy}): {resp.status} {why}.{hint}", url)
                    if resp.status == 429:
                        self.r.data["pagespeed"] = results
                        return
                    continue
                try:
                    d = json.loads(resp.text())
                except ValueError:
                    self.r.add("PERF-09", "WARN", f"PageSpeed Insights returned an unreadable answer ({strategy}).", url)
                    continue
                lh = d.get("lighthouseResult", {})
                cats = {k: round((v.get("score") or 0) * 100) for k, v in lh.get("categories", {}).items()}
                audits = lh.get("audits", {})
                lab = {k: audits.get(k, {}).get("displayValue") for k in
                       ("largest-contentful-paint", "cumulative-layout-shift", "total-blocking-time", "speed-index", "first-contentful-paint")}
                field = {}
                le = d.get("loadingExperience", {})
                if le.get("metrics"):
                    m = le["metrics"]
                    field = {
                        "LCP_ms": m.get("LARGEST_CONTENTFUL_PAINT_MS", {}).get("percentile"),
                        "INP_ms": m.get("INTERACTION_TO_NEXT_PAINT", {}).get("percentile"),
                        "CLS": (m.get("CUMULATIVE_LAYOUT_SHIFT_SCORE", {}).get("percentile") or 0) / 100
                        if m.get("CUMULATIVE_LAYOUT_SHIFT_SCORE") else None,
                        "overall": le.get("overall_category"),
                        "origin_fallback": le.get("origin_fallback", False),
                    }
                results[f"{url} [{strategy}]"] = {"scores": cats, "lab": lab, "field": field}
                self.r.add("PERF-09", "INFO", f"{strategy}: scores " + ", ".join(f"{k} {v}" for k, v in cats.items()) +
                           " | lab " + ", ".join(f"{k.split('-')[0] if k != 'largest-contentful-paint' else 'LCP'} {v}" for k, v in lab.items() if v), url)
                lcp = audits.get("largest-contentful-paint", {}).get("numericValue")
                cls = audits.get("cumulative-layout-shift", {}).get("numericValue")
                tbt = audits.get("total-blocking-time", {}).get("numericValue")
                src = ", whole-origin data: this page has too few visits of its own" if field.get("origin_fallback") else ""
                if field.get("LCP_ms"):
                    v = field["LCP_ms"]
                    self.r.add("PERF-01", "PASS" if v <= 2500 else "WARN" if v <= 4000 else "FAIL", f"Field LCP ({strategy}, p75{src}): {v/1000:.2f}s", url)
                elif lcp:
                    self.r.add("PERF-01", "PASS" if lcp <= 2500 else "WARN" if lcp <= 4000 else "FAIL", f"Lab LCP ({strategy}): {lcp/1000:.2f}s", url)
                if field.get("INP_ms"):
                    v = field["INP_ms"]
                    self.r.add("PERF-02", "PASS" if v <= 200 else "WARN" if v <= 500 else "FAIL", f"Field INP ({strategy}, p75{src}): {v} ms", url)
                elif tbt is not None:
                    self.r.add("PERF-02", "PASS" if tbt <= 200 else "WARN" if tbt <= 600 else "FAIL",
                               f"No field INP yet; lab Total Blocking Time ({strategy}) is {tbt:.0f} ms as a proxy.", url)
                if field.get("CLS") is not None:
                    v = field["CLS"]
                    self.r.add("PERF-03", "PASS" if v <= 0.1 else "WARN" if v <= 0.25 else "FAIL", f"Field CLS ({strategy}, p75{src}): {v:.2f}", url)
                elif cls is not None:
                    self.r.add("PERF-03", "PASS" if cls <= 0.1 else "WARN" if cls <= 0.25 else "FAIL", f"Lab CLS ({strategy}): {cls:.3f}", url)
                # Failed Lighthouse audits worth listing
                for aid in ("render-blocking-resources", "uses-optimized-images", "modern-image-formats", "uses-responsive-images",
                            "offscreen-images", "unused-javascript", "unused-css-rules", "unminified-css", "unminified-javascript",
                            "uses-text-compression", "font-display", "lcp-lazy-loaded", "third-party-summary", "color-contrast"):
                    a = audits.get(aid)
                    if a and a.get("score") is not None and a.get("score") < 0.9:
                        self.r.add("PERF-09", "WARN", f"Lighthouse ({strategy}): {a.get('title')} {a.get('displayValue') or ''}".strip(), url)
        self.r.data["pagespeed"] = results

    def run_w3c(self):
        pages = list(self.pages)[: self.args.w3c_pages]
        for url in pages:
            api = "https://validator.w3.org/nu/?out=json&doc=" + quote(url, safe="")
            resp = fetch_once(api, headers={"Accept": "application/json"})
            time.sleep(1)
            if resp.status != 200:
                self.r.add("MKP-01", "INFO", f"W3C validator unavailable ({resp.status or resp.error}).", url)
                continue
            try:
                msgs = json.loads(resp.text()).get("messages", [])
            except json.JSONDecodeError:
                continue
            errs = [m for m in msgs if m.get("type") == "error"]
            if errs:
                sample = "; ".join(f"line {m.get('lastLine')}: {m.get('message')[:90]}" for m in errs[:3])
                self.r.add("MKP-01", "WARN" if len(errs) < 10 else "FAIL", f"{len(errs)} HTML errors. {sample}", url)
            else:
                self.r.add("MKP-01", "PASS", "No HTML errors.", url)
        api = ("https://jigsaw.w3.org/css-validator/validator?output=json&profile=css3svg&uri=" + quote(self.start, safe=""))
        resp = fetch_once(api, headers={"Accept": "application/json"})
        if resp.status == 200:
            try:
                res = json.loads(resp.text()).get("cssvalidation", {})
                n = res.get("result", {}).get("errorcount", 0)
                errs = res.get("errors", [])[:3]
                self.r.add("MKP-02", "PASS" if n == 0 else "WARN",
                           f"{n} CSS errors" + (": " + "; ".join(f"{e.get('source', '')[-40:]} {e.get('message', '').strip()[:80]}" for e in errs) if errs else "") +
                           " (modern CSS may be reported as errors by this validator; review before fixing).", self.start)
            except json.JSONDecodeError:
                pass
        else:
            self.r.add("MKP-02", "INFO", f"CSS validator unavailable ({resp.status or resp.error}).")

    # ------------------------------------------------------------------ run
    def run(self):
        started = time.time()
        if not self.crawl():
            return self.r
        if not self.pages:
            home = self.status_cache.get(self.start)
            why = (home.error or f"{home.status} {home.ctype or ''}".strip()) if home else "no answer"
            self.r.add("MKP-04", "FAIL", f"No HTML page could be crawled; the home page answered: {why}. "
                       "Check the URL (or run on the final address) and try again.", self.start)
            self._finish(started)
            return self.r
        self._progress("Checking site-level files…")
        self.check_https_and_hosts()
        self.check_robots()
        self.check_sitemap()
        self.check_llms()
        self.check_404()
        self.check_pages()
        self.check_home_assets()
        self.check_headers()
        self.check_static_assets()
        self._progress("Checking links…")
        self.check_links()
        self.check_orphans()
        self.check_exposed()
        if self.args.psi:
            self._progress("Running PageSpeed Insights (takes a minute)…")
            self.run_psi()
        if self.args.w3c:
            self._progress("Running W3C validators…")
            self.run_w3c()
        self._finish(started)
        return self.r

    def _finish(self, started):
        self.r.data.update({
            "url": self.start, "phase": self.args.phase, "pages_crawled": len(self.pages),
            "pages": list(self.pages), "sitemap_urls": len(self.sitemap_urls), "wordpress": self.wp,
            "duration_s": round(time.time() - started, 1), "date": str(TODAY), "version": VERSION,
            "forms": [u for u, p in self.pages.items() if p.p.forms],
        })


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------
def to_markdown(rep: Report) -> str:
    d = rep.data
    out = [f"# Automated check: {d.get('url')}", "",
           f"Date {d.get('date')} · phase **{d.get('phase')}** · {d.get('pages_crawled')} pages crawled · "
           f"{d.get('sitemap_urls')} URLs in sitemap · sitemap/robots/headers/security probes · sitecheck.py {d.get('version')}", ""]
    counts = defaultdict(int)
    for cid in rep.items:
        counts[rep.status(cid)] += 1
    out.append(" · ".join(f"{ICON[s]} {s} {counts[s]}" for s in ("FAIL", "WARN", "INFO", "PASS")))
    out.append("")
    out.append("Checks marked SKIP or absent here need the browser (browsercheck.py), the agent or a human: see CHECKLIST.md.")
    out.append("")
    current = None
    for cid in rep.grouped():
        sec = cid.rsplit("-", 1)[0]
        if sec != current:
            current = sec
            out += ["", f"## {SECTION_NAMES.get(sec, sec)}", ""]
        st = rep.status(cid)
        out.append(f"### {ICON[st]} {cid} · {TITLES.get(cid, '')}")
        merged = defaultdict(list)
        for status, msg, url in sorted(rep.items[cid], key=lambda e: -RANK[e[0]]):
            merged[(status, msg)].append(url)
        shown = 0
        for (status, msg), urls in merged.items():
            if shown >= 25:
                out.append(f"- … {len(merged) - shown} more (see JSON)")
                break
            urls = [u for u in urls if u]
            where = ""
            if urls:
                where = " — " + ", ".join(urls[:3]) + (f" (+{len(urls) - 3} more)" if len(urls) > 3 else "")
            out.append(f"- {ICON[status]} {msg}{where}")
            shown += 1
        out.append("")
    if d.get("ai_bot_policy"):
        out += ["## Data", "", "**AI crawler access (from robots.txt):**", ""]
        out += [f"- {b}: {s}" for b, s in d["ai_bot_policy"].items()]
        out.append("")
    if d.get("forms"):
        out += ["**Pages with forms (test them, FUN-01 to FUN-04):**", ""] + [f"- {u}" for u in d["forms"]] + [""]
    out += ["**Pages crawled:**", ""] + [f"- {u}" for u in d.get("pages", [])]
    return "\n".join(out) + "\n"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Automated website audit (no browser).")
    ap.add_argument("url")
    ap.add_argument("--phase", choices=["pre", "post"], default="post",
                    help="pre = staging before launch (noindex expected); post = live site (default)")
    ap.add_argument("--max-pages", type=int, default=60)
    ap.add_argument("--max-sitemap-check", type=int, default=100)
    ap.add_argument("--max-resources", type=int, default=150)
    ap.add_argument("--max-unchecked", type=int, default=100, help="internal links beyond the crawl to status-check")
    ap.add_argument("--external", action="store_true", help="also check external links")
    ap.add_argument("--max-external", type=int, default=150)
    ap.add_argument("--psi", action="store_true", help="run Google PageSpeed Insights (set PSI_API_KEY for higher quota)")
    ap.add_argument("--psi-pages", type=int, default=1, help="how many pages to test with PSI (home first)")
    ap.add_argument("--w3c", action="store_true", help="send pages to the W3C HTML and CSS validators")
    ap.add_argument("--w3c-pages", type=int, default=5)
    ap.add_argument("--all", action="store_true", help="--external --psi --w3c")
    ap.add_argument("--delay", type=float, default=0.25, help="seconds between requests")
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--out", default=None, help="output folder (default reports/<host>-<date>)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    if args.all:
        args.external = args.psi = args.w3c = True
    global DELAY, TIMEOUT, SITE_HOST, EXTERNAL_OK
    DELAY, TIMEOUT = args.delay, args.timeout
    aud = Auditor(args.url, args)
    SITE_HOST, EXTERNAL_OK = aud.host, args.external
    rep = aud.run()
    host = urlparse(aud.start).hostname or "site"
    out = args.out or os.path.join("reports", f"{host}-{TODAY}")
    os.makedirs(out, exist_ok=True)
    md = to_markdown(rep)
    with open(os.path.join(out, "sitecheck.md"), "w", encoding="utf-8") as f:
        f.write(md)
    with open(os.path.join(out, "sitecheck.json"), "w", encoding="utf-8") as f:
        json.dump({"data": rep.data,
                   "checks": {cid: {"status": rep.status(cid), "title": TITLES.get(cid, ""),
                                    "findings": [{"status": s, "message": m, "url": u} for s, m, u in rep.items[cid]]}
                              for cid in rep.grouped()}}, f, ensure_ascii=False, indent=2)
    counts = defaultdict(int)
    for cid in rep.items:
        counts[rep.status(cid)] += 1
    print(f"\n{aud.start}: {len(aud.pages)} pages · " + " · ".join(f"{s} {counts[s]}" for s in ("FAIL", "WARN", "INFO", "PASS")))
    for cid in rep.grouped():
        st = rep.status(cid)
        if st in ("FAIL", "WARN"):
            print(f"  {st:4} {cid:8} {TITLES.get(cid, '')}")
    print(f"\nReport: {os.path.join(out, 'sitecheck.md')}\nData:   {os.path.join(out, 'sitecheck.json')}")


if __name__ == "__main__":
    main()
