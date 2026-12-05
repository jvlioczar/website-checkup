#!/usr/bin/env python3
"""
browsercheck.py - website checks that need a real browser (Playwright).

Covers the items marked with a globe in CHECKLIST.md:
responsive layouts, console errors, lab Core Web Vitals, tracking pixels
before interaction, JavaScript disabled, print styles, keyboard focus,
touch-target size, web fonts, oversized images, axe-core accessibility
scan, and a pass in Chromium, Firefox and WebKit (Safari's engine).

Setup (once):
    pip install playwright
    python -m playwright install chromium firefox webkit

Usage:
    python browsercheck.py https://example.com
    python browsercheck.py https://example.com --pages https://example.com/about https://example.com/contact
    python browsercheck.py https://example.com --from reports/example.com-2026-12-05/sitecheck.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from collections import defaultdict
from urllib.parse import urlparse

try:
    from playwright.sync_api import Error as PWError
    from playwright.sync_api import TimeoutError as PWTimeout
    from playwright.sync_api import sync_playwright
except ImportError:
    print("Playwright is not installed. Run:\n  pip install playwright\n  python -m playwright install chromium firefox webkit",
          file=sys.stderr)
    sys.exit(2)

VERSION = "1.0.0"
TODAY = dt.date.today()
AXE_URL = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js"
WIDTHS = [320, 375, 414, 768, 1024, 1280, 1440, 1920, 2560]
SHOT_WIDTHS = {375, 768, 1440, 2560}
TRACKER_HOSTS = {
    "googletagmanager.com": "Google tag / GTM",
    "google-analytics.com": "GA4",
    "analytics.google.com": "GA4",
    "googleadservices.com": "Google Ads",
    "googlesyndication.com": "Google Ads",
    "doubleclick.net": "Google Ads",
    "connect.facebook.net": "Meta Pixel",
    "facebook.com/tr": "Meta Pixel",
    "clarity.ms": "Microsoft Clarity",
    "hotjar.com": "Hotjar",
    "analytics.tiktok.com": "TikTok Pixel",
    "snap.licdn.com": "LinkedIn Insight",
    "cloudflareinsights.com": "Cloudflare Web Analytics (light, cookieless)",
}
TITLES = {
    "MKP-03": "No JavaScript errors or failed requests",
    "MKP-07": "Works without JavaScript",
    "IDX-01": "Content is in the initial HTML",
    "ESS-04": "Print stylesheet",
    "SEO-04": "Image alt text",
    "A11Y-01": "Automated accessibility scan (axe-core)",
    "A11Y-02": "Landmarks and skip link",
    "A11Y-03": "Keyboard and focus",
    "A11Y-04": "Recognisable, descriptive links",
    "A11Y-05": "Colour contrast",
    "A11Y-06": "Accessible forms",
    "A11Y-07": "Zoom, reflow, motion and media",
    "PERF-01": "LCP under 2.5 s (lab)",
    "PERF-03": "CLS under 0.1 (lab)",
    "PERF-04": "Optimised images",
    "PERF-05": "Fonts",
    "ANL-02": "Tracking pixels load after the first interaction",
    "CMP-01": "Responsive layouts",
    "CMP-02": "Desktop browsers",
    "CMP-03": "Mobile and tablet browsers",
    "LCH-05": "Web fonts work in production",
}
ORDER = ["ESS", "MKP", "IDX", "SEO", "A11Y", "PERF", "ANL", "CMP", "LCH"]
RANK = {"FAIL": 4, "WARN": 3, "INFO": 2, "PASS": 1, "SKIP": 0}
ICON = {"FAIL": "❌", "WARN": "⚠️", "INFO": "ℹ️", "PASS": "✅", "SKIP": "⏭️"}

INIT_JS = r"""
window.__wc = {lcp: null, lcpEl: null, lcpLazy: false, cls: 0, shifts: []};
window.__wcWin = {v: 0, first: 0, last: 0};
window.__wcDesc = function (el) {
  if (!el || !el.tagName) return '?';
  let s = el.tagName.toLowerCase();
  if (el.id) s += '#' + el.id;
  else if (typeof el.className === 'string' && el.className.trim())
    s += '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.');
  const t = (el.innerText || el.getAttribute('aria-label') || el.getAttribute('alt') || '').trim().replace(/\s+/g, ' ');
  if (t) s += ' "' + t.slice(0, 30) + '"';
  return s;
};
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) {
    window.__wc.lcp = e.startTime;
    window.__wc.lcpEl = e.element ? window.__wcDesc(e.element) : null;
    window.__wc.lcpUrl = e.url || null;
    window.__wc.lcpLazy = !!(e.element && e.element.getAttribute && e.element.getAttribute('loading') === 'lazy');
  }}).observe({type: 'largest-contentful-paint', buffered: true});
} catch (e) {}
try {
  new PerformanceObserver(l => { for (const e of l.getEntries()) {
    if (e.hadRecentInput) continue;
    const w = window.__wcWin;
    if (w.v && e.startTime - w.last < 1000 && e.startTime - w.first < 5000) { w.v += e.value; }
    else { w.v = e.value; w.first = e.startTime; }
    w.last = e.startTime;
    if (w.v > window.__wc.cls) window.__wc.cls = w.v;
    window.__wc.shifts.push({v: e.value, src: (e.sources || []).map(s => s.node ? window.__wcDesc(s.node) : '?').slice(0, 3)});
  }}).observe({type: 'layout-shift', buffered: true});
} catch (e) {}
"""

OVERFLOW_JS = r"""() => {
  const w = document.documentElement.clientWidth, sw = document.documentElement.scrollWidth, off = [];
  if (sw > w + 1) {
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.right > w + 1 && getComputedStyle(el).position !== 'fixed') {
        off.push((window.__wcDesc ? window.__wcDesc(el) : el.tagName) + ' (right edge ' + Math.round(r.right) + 'px)');
        if (off.length >= 4) break;
      }
    }
  }
  return {w, sw, off};
}"""

TAP_JS = r"""() => {
  const out = [];
  for (const el of document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button],[tabindex]:not([tabindex="-1"])')) {
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (!r.width || !r.height || cs.visibility === 'hidden' || cs.display === 'none') continue;
    if (el.tagName === 'A' && el.closest('p, li p, td, blockquote, figcaption')) continue; // inline-link exception (WCAG 2.5.8)
    if (r.width < 24 || r.height < 24) out.push(window.__wcDesc(el) + ' ' + Math.round(r.width) + '×' + Math.round(r.height));
  }
  return out;
}"""

FOCUS_JS = r"""() => {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) return null;
  const cs = getComputedStyle(el), r = el.getBoundingClientRect();
  return {
    d: window.__wcDesc(el),
    outline: cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0,
    shadow: cs.boxShadow && cs.boxShadow !== 'none',
    visible: r.width > 0 && r.height > 0,
    href: el.getAttribute('href') || '',
    tag: el.tagName.toLowerCase(),
  };
}"""

IMG_JS = r"""() => [...document.images].filter(i => i.complete && i.naturalWidth && i.clientWidth)
  .map(i => ({src: (i.currentSrc || i.src).slice(0, 140), nw: i.naturalWidth, cw: i.clientWidth, lazy: i.loading === 'lazy',
              above: i.getBoundingClientRect().top < innerHeight}))"""

FONTS_JS = r"""async () => { await document.fonts.ready;
  return [...document.fonts].map(f => ({family: f.family.replace(/["']/g, ''), weight: f.weight, style: f.style, status: f.status})); }"""

PRINT_JS = r"""() => {
  const vis = sel => [...document.querySelectorAll(sel)].filter(e => { const s = getComputedStyle(e);
    return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().height > 0; }).length;
  const body = getComputedStyle(document.body);
  return {nav: vis('nav, [role=navigation]'), banners: vis('[class*=cookie], [id*=cookie], [class*=consent], [id*=consent]'),
          bg: body.backgroundColor, color: body.color};
}"""


class Report:
    def __init__(self):
        self.items = defaultdict(list)
        self.data = {}

    def add(self, cid, status, msg, url=None):
        self.items[cid].append((status, msg, url))

    def status(self, cid):
        e = self.items.get(cid)
        return max((x[0] for x in e), key=lambda s: RANK[s]) if e else "SKIP"

    def ordered(self):
        def key(cid):
            sec, n = cid.rsplit("-", 1)
            return (ORDER.index(sec) if sec in ORDER else 99, int(n))
        return sorted(self.items, key=key)


def safe(r: Report, cid: str, url: str):
    """Decorator-ish helper: run a check and record SKIP with the error if it crashes."""
    def wrap(fn):
        try:
            return fn()
        except (PWError, PWTimeout) as e:
            r.add(cid, "SKIP", f"Check could not run: {str(e).splitlines()[0][:160]}", url)
        except Exception as e:  # noqa: BLE001
            r.add(cid, "SKIP", f"Check crashed: {type(e).__name__}: {e}", url)
        return None
    return wrap


LAST_GOTO_ERROR = {"msg": ""}


def goto(page, url, timeout=45000):
    LAST_GOTO_ERROR["msg"] = ""
    try:
        resp = page.goto(url, wait_until="load", timeout=timeout)
    except PWTimeout:
        LAST_GOTO_ERROR["msg"] = f"did not load within {timeout // 1000} s"
        return None
    except PWError as e:
        LAST_GOTO_ERROR["msg"] = str(e).splitlines()[0][:160]
        return None
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except PWTimeout:
        pass
    return resp


def same_host(u, site):
    h = (urlparse(u).hostname or "").removeprefix("www.")
    return h == site or h.endswith("." + site)


def slug(url):
    p = urlparse(url)
    s = (p.path.strip("/") or "home").replace("/", "_")
    return re.sub(r"[^\w.-]", "_", s)[:60]


class BrowserCheck:
    def __init__(self, args):
        self.args = args
        self.r = Report()
        self.home = args.url if urlparse(args.url).scheme else "https://" + args.url
        host = urlparse(self.home).hostname
        if args.out:
            self.out = args.out
        elif args.from_json:
            self.out = os.path.dirname(os.path.abspath(args.from_json))
        else:
            self.out = os.path.join("reports", f"{host}-{TODAY}")
        self.loc = {"locale": args.locale} if args.locale else {}
        self.shots = os.path.join(self.out, "screenshots")
        os.makedirs(self.shots, exist_ok=True)
        pages = [self.home]
        if args.from_json and os.path.exists(args.from_json):
            with open(args.from_json, encoding="utf-8") as f:
                data = json.load(f).get("data", {})
            pages += data.get("pages", []) + data.get("forms", [])
        pages += args.pages or []
        seen, uniq = set(), []
        for p in pages:
            if not urlparse(p).path:
                p += "/"
            if p not in seen:
                seen.add(p)
                uniq.append(p)
        self.home = uniq[0]
        self.pages = uniq[: args.max_pages]

    def log(self, msg):
        if not self.args.quiet:
            print(msg, file=sys.stderr)

    # ------------------------------------------------------------- per page
    def check_page(self, browser, url, deep):
        r = self.r
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, ignore_https_errors=True, **self.loc)
        ctx.add_init_script(INIT_JS)
        page = ctx.new_page()
        errors, failed, requests = [], [], []
        t0 = time.time()
        # "Failed to load resource" console lines duplicate the network failures recorded below
        page.on("console", lambda m: errors.append(m.text[:200])
                if m.type == "error" and not m.text.startswith("Failed to load resource") else None)
        page.on("pageerror", lambda e: errors.append(f"Uncaught: {str(e)[:200]}"))
        page.on("requestfailed", lambda q: failed.append((q.url, str(q.failure)))
                if "ERR_ABORTED" not in str(q.failure) else None)
        page.on("response", lambda s: failed.append((s.url, str(s.status)))
                if s.status >= 400 and s.request.resource_type in ("script", "stylesheet", "image", "font", "fetch", "xhr", "document") else None)
        page.on("request", lambda q: requests.append((time.time() - t0, q.url)))
        resp = goto(page, url)
        if resp is None:
            r.add("MKP-03", "FAIL", f"Page did not load: {LAST_GOTO_ERROR['msg'] or 'no answer'}.", url)
            ctx.close()
            return
        page.wait_for_timeout(2500)

        # MKP-03
        errs = sorted(set(errors))
        site = (urlparse(url).hostname or "").removeprefix("www.")
        own = sorted({f"{u[:120]} ({why})" for u, why in failed if same_host(u, site)})
        third = sorted({f"{u[:120]} ({why})" for u, why in failed if not same_host(u, site)})
        if errs:
            r.add("MKP-03", "FAIL", f"{len(errs)} console errors: " + " | ".join(errs[:4]), url)
        if own:
            r.add("MKP-03", "FAIL", f"{len(own)} failed requests on this site: " + " | ".join(own[:4]), url)
        if third:
            r.add("MKP-03", "WARN", f"{len(third)} failed third-party requests: " + " | ".join(third[:3]), url)
        if not errs and not own and not third:
            r.add("MKP-03", "PASS", "No console errors or failed requests on load.", url)

        if deep:
            # ANL-02: trackers before interaction
            def trackers_before_after():
                before = {name for _, u in requests for h, name in TRACKER_HOSTS.items() if h in u}
                n = len(requests)
                page.mouse.move(300, 300)
                page.mouse.wheel(0, 400)
                page.keyboard.press("Tab")
                page.wait_for_timeout(3500)
                after = {name for _, u in requests[n:] for h, name in TRACKER_HOSTS.items() if h in u} - before
                heavy_before = {b for b in before if "Cloudflare" not in b}
                if heavy_before:
                    r.add("ANL-02", "WARN", "Loaded before any interaction: " + ", ".join(sorted(heavy_before)) +
                          ". Delay them until the first interaction (and consent where required).", url)
                elif after:
                    r.add("ANL-02", "PASS", "Tracking tags waited for the first interaction: " + ", ".join(sorted(after)) + ".", url)
                elif before:
                    r.add("ANL-02", "PASS", "Only light, cookieless analytics load up front: " + ", ".join(sorted(before)) + ".", url)
                else:
                    r.add("ANL-02", "INFO", "No tracking requests seen before or after a simulated interaction "
                          "(tags may wait for a consent click, or none are installed).", url)
                self.r.data.setdefault("trackers", {})[url] = {"before": sorted(before), "after_interaction": sorted(after)}
            safe(r, "ANL-02", url)(trackers_before_after)

            # PERF-01 / PERF-03 lab vitals (desktop) after scrolling
            def vitals():
                page.evaluate("async () => { for (let y = 0, i = 0; y < document.body.scrollHeight && i < 30; y += 600, i++) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } scrollTo(0, 0); }")
                page.wait_for_timeout(800)
                wc = page.evaluate("() => window.__wc")
                if wc.get("lcp"):
                    lcp = wc["lcp"] / 1000
                    st = "PASS" if lcp <= 2.5 else "WARN" if lcp <= 4 else "FAIL"
                    r.add("PERF-01", st, f"Lab LCP (desktop, this machine) {lcp:.2f}s on {wc.get('lcpEl')}"
                          + (" — the LCP image is lazy-loaded!" if wc.get("lcpLazy") else ""), url)
                    if wc.get("lcpLazy"):
                        r.add("PERF-04", "FAIL", f"LCP image has loading=lazy: {wc.get('lcpUrl')}", url)
                cls = wc.get("cls") or 0
                st = "PASS" if cls <= 0.1 else "WARN" if cls <= 0.25 else "FAIL"
                culprits = sorted(wc.get("shifts") or [], key=lambda s: -s["v"])[:3]
                r.add("PERF-03", st, f"Lab CLS (desktop, load + scroll) {cls:.3f}" +
                      (". Biggest shifts: " + "; ".join(f"{s['v']:.3f} {', '.join(s['src'])}" for s in culprits) if culprits and cls > 0.01 else ""), url)
            safe(r, "PERF-03", url)(vitals)

            # PERF-04 oversized images
            def images():
                imgs = page.evaluate(IMG_JS)
                big = [i for i in imgs if i["nw"] > max(2.5 * i["cw"], 500)]
                if big:
                    r.add("PERF-04", "WARN", f"{len(big)} images much larger than displayed (desktop 1440 px): " +
                          "; ".join(f"{i['src']} {i['nw']}px shown at {i['cw']}px" for i in big[:4]), url)
                lazy_above = [i for i in imgs if i["lazy"] and i["above"]]
                if lazy_above:
                    r.add("PERF-04", "WARN", f"{len(lazy_above)} images above the fold are lazy-loaded: {lazy_above[0]['src']}", url)
            safe(r, "PERF-04", url)(images)

            # PERF-05 / LCH-05 fonts
            def fonts():
                fl = page.evaluate(FONTS_JS)
                loaded = [f for f in fl if f["status"] == "loaded"]
                errored = [f for f in fl if f["status"] == "error"]
                fams = sorted({f["family"] for f in loaded})
                if errored:
                    r.add("LCH-05", "FAIL", "Fonts failed to load: " + ", ".join(sorted({f'{f["family"]} {f["weight"]}' for f in errored})), url)
                elif loaded:
                    r.add("LCH-05", "PASS", f"{len(loaded)} font faces loaded.", url)
                if loaded:
                    r.add("PERF-05", "WARN" if len(loaded) > 6 else "INFO",
                          f"{len(fams)} families, {len(loaded)} faces in use: " +
                          ", ".join(f"{fam} ({', '.join(sorted({f['weight'] + ('i' if f['style'] == 'italic' else '') for f in loaded if f['family'] == fam}))})" for fam in fams), url)
            safe(r, "PERF-05", url)(fonts)

            # A11Y-03 keyboard focus
            def keyboard():
                page.evaluate("() => { scrollTo(0, 0); const b = document.body; b.setAttribute('tabindex', '-1'); "
                              "b.focus(); b.removeAttribute('tabindex'); }")
                seen, no_ring, steps = [], [], []
                for _ in range(self.args.tab_steps):
                    page.keyboard.press("Tab")
                    page.wait_for_timeout(60)
                    f = page.evaluate(FOCUS_JS)
                    if not f:
                        continue
                    steps.append(f["d"])
                    if f["d"] in seen[-2:]:
                        continue
                    seen.append(f["d"])
                    if not f["outline"] and not f["shadow"]:
                        no_ring.append(f["d"])
                    if not f["visible"]:
                        no_ring.append(f["d"] + " (focused but invisible)")
                if not steps:
                    r.add("A11Y-03", "FAIL", "Tab key never moved focus to an element.", url)
                    return
                first = steps[0]
                if not re.search(r"skip|pular|saltar|conte[uú]do|content|main", first, re.I):
                    r.add("A11Y-02", "WARN", f"First Tab stop is {first}, not a skip link.", url)
                else:
                    r.add("A11Y-02", "PASS", f"First Tab stop is a skip link: {first}", url)
                if no_ring:
                    r.add("A11Y-03", "WARN", f"{len(set(no_ring))} of {len(set(seen))} focused elements show no outline or box-shadow "
                          f"(they may use another style; confirm on the screenshot): " + "; ".join(list(dict.fromkeys(no_ring))[:5]), url)
                else:
                    r.add("A11Y-03", "PASS", f"All {len(set(seen))} elements reached by Tab show a focus outline.", url)
                if len(set(steps)) <= 2 and len(steps) > 5:
                    r.add("A11Y-03", "FAIL", f"Focus seems trapped on {', '.join(set(steps))}.", url)
                page.screenshot(path=os.path.join(self.shots, f"{slug(url)}_focus.png"))
            safe(r, "A11Y-03", url)(keyboard)

            # axe-core
            if not self.args.no_axe:
                def axe():
                    actx = browser.new_context(viewport={"width": 1440, "height": 900}, bypass_csp=True,
                                               ignore_https_errors=True, **self.loc)
                    try:
                        apage = actx.new_page()
                        if goto(apage, url) is None:
                            r.add("A11Y-01", "SKIP", f"axe-core could not load the page: {LAST_GOTO_ERROR['msg']}", url)
                            return
                        apage.add_script_tag(url=AXE_URL)
                        v = apage.evaluate("""async () => { const r = await axe.run(document, {runOnly: {type: 'tag',
                        values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']}});
                        return r.violations.map(v => ({id: v.id, impact: v.impact, help: v.help, nodes: v.nodes.length,
                        helpUrl: v.helpUrl, sample: v.nodes.slice(0, 2).map(n => n.target.join(' '))})); }""")
                    finally:
                        actx.close()
                    mapping = {"color-contrast": "A11Y-05", "label": "A11Y-06", "select-name": "A11Y-06",
                               "autocomplete-valid": "A11Y-06", "form-field-multiple-labels": "A11Y-06",
                               "image-alt": "SEO-04", "role-img-alt": "SEO-04", "input-image-alt": "SEO-04",
                               "link-name": "A11Y-04", "link-in-text-block": "A11Y-04",
                               "bypass": "A11Y-02", "landmark-one-main": "A11Y-02", "region": "A11Y-02",
                               "meta-viewport": "A11Y-07", "target-size": "A11Y-07", "video-caption": "A11Y-07"}
                    if not v:
                        r.add("A11Y-01", "PASS", "axe-core found no WCAG 2.2 A/AA violations (automated checks only).", url)
                    for x in v:
                        st = "FAIL" if x["impact"] in ("critical", "serious") else "WARN"
                        cid = mapping.get(x["id"], "A11Y-01")
                        r.add(cid, st, f"axe {x['id']} ({x['impact']}, {x['nodes']} elements): {x['help']}. "
                              f"e.g. {' | '.join(x['sample'])} — {x['helpUrl']}", url)
                        if cid != "A11Y-01":
                            r.add("A11Y-01", st, f"axe {x['id']}: see {cid}", url)
                    self.r.data.setdefault("axe", {})[url] = v
                safe(r, "A11Y-01", url)(axe)

        # CMP-01 responsive sweep (resize in place)
        def sweep():
            bad = []
            for w in WIDTHS:
                page.set_viewport_size({"width": w, "height": 900})
                page.wait_for_timeout(250)
                o = page.evaluate(OVERFLOW_JS)
                if o["sw"] > o["w"] + 1:
                    bad.append(f"{w}px: page is {o['sw']}px wide ({'; '.join(o['off'][:2])})")
                if deep and w in SHOT_WIDTHS:
                    page.screenshot(path=os.path.join(self.shots, f"{slug(url)}_{w}.png"), full_page=w <= 768)
                if w == 375:
                    taps = page.evaluate(TAP_JS)
                    if taps:
                        r.add("A11Y-07", "WARN", f"{len(taps)} touch targets smaller than 24×24 px at 375 px: " + "; ".join(taps[:5]), url)
            if bad:
                r.add("CMP-01", "FAIL", "Horizontal scrolling: " + " | ".join(bad[:4]), url)
            else:
                r.add("CMP-01", "PASS", f"No horizontal overflow at {', '.join(map(str, WIDTHS))} px.", url)
        safe(r, "CMP-01", url)(sweep)

        # ESS-04 print
        if deep:
            def print_check():
                page.set_viewport_size({"width": 1024, "height": 900})
                scr = page.evaluate(PRINT_JS)
                page.emulate_media(media="print")
                pr = page.evaluate(PRINT_JS)
                page.screenshot(path=os.path.join(self.shots, f"{slug(url)}_print.png"), full_page=True)
                try:
                    page.pdf(path=os.path.join(self.out, f"print_{slug(url)}.pdf"), format="A4", print_background=False)
                except PWError:
                    pass
                page.emulate_media(media="screen")
                issues = []
                if pr["nav"]:
                    issues.append(f"{pr['nav']} navigation blocks still visible")
                if pr["banners"]:
                    issues.append("cookie/consent banner still visible")
                if issues:
                    r.add("ESS-04", "WARN", "In print: " + ", ".join(issues) + f". See print_{slug(url)}.pdf", url)
                elif not scr["nav"] and not scr["banners"]:
                    r.add("ESS-04", "INFO", f"No navigation or banners to hide; check the print layout in print_{slug(url)}.pdf", url)
                else:
                    r.add("ESS-04", "PASS", f"Print view hides navigation and banners. See print_{slug(url)}.pdf", url)
            safe(r, "ESS-04", url)(print_check)
        ctx.close()

        # MKP-07 / IDX-01: JavaScript disabled
        def nojs():
            c1 = browser.new_context(viewport={"width": 1280, "height": 900}, ignore_https_errors=True, **self.loc)
            try:
                p1 = c1.new_page()
                if goto(p1, url) is None:
                    r.add("MKP-07", "SKIP", f"Page did not load: {LAST_GOTO_ERROR['msg']}", url)
                    return
                on = p1.evaluate("() => ({t: document.body.innerText.length, a: document.querySelectorAll('a[href]').length})")
            finally:
                c1.close()
            c2 = browser.new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False,
                                     ignore_https_errors=True, **self.loc)
            try:
                p2 = c2.new_page()
                goto(p2, url)
                text = p2.inner_text("body") if p2.query_selector("body") else ""
                links = len(p2.query_selector_all("a[href]"))
                if deep:
                    p2.screenshot(path=os.path.join(self.shots, f"{slug(url)}_nojs.png"))
            finally:
                c2.close()
            ratio = len(text) / max(on["t"], 1)
            if ratio < 0.3:
                r.add("IDX-01", "FAIL", f"Without JavaScript only {ratio:.0%} of the text appears: content is rendered client-side.", url)
                r.add("MKP-07", "FAIL", f"Without JavaScript the page shows {len(text)} characters and {links} links "
                      f"(with JavaScript: {on['t']} characters, {on['a']} links).", url)
            elif ratio < 0.8 or links < on["a"] * 0.5:
                r.add("MKP-07", "WARN", f"Without JavaScript: {ratio:.0%} of the text and {links} of {on['a']} links.", url)
            else:
                r.add("MKP-07", "PASS", f"Without JavaScript: {ratio:.0%} of the text and {links} of {on['a']} links remain.", url)
        safe(r, "MKP-07", url)(nojs)

    # ------------------------------------------------------------- engines
    def engines(self, pw):
        devices = pw.devices
        plan = [
            ("chromium", "Chrome/Edge desktop", {"viewport": {"width": 1440, "height": 900}}, "CMP-02"),
            ("chromium", "Chrome Android (Pixel 7)", devices.get("Pixel 7", {}), "CMP-03"),
            ("chromium", "Chrome Android tablet (Galaxy Tab S4)", devices.get("Galaxy Tab S4", {}), "CMP-03"),
            ("firefox", "Firefox desktop", {"viewport": {"width": 1440, "height": 900}}, "CMP-02"),
            ("webkit", "Safari desktop (WebKit)", {"viewport": {"width": 1440, "height": 900}}, "CMP-02"),
            ("webkit", "Safari iPhone (WebKit, iPhone 13)", devices.get("iPhone 13", {}), "CMP-03"),
            ("webkit", "Safari iPad (WebKit, iPad Pro 11)", devices.get("iPad Pro 11", {}), "CMP-03"),
        ]
        open_browsers = {}
        targets = self.pages[: self.args.engine_pages]
        for engine, label, opts, cid in plan:
            if engine not in self.args.engines:
                continue
            try:
                if engine not in open_browsers:
                    open_browsers[engine] = getattr(pw, engine).launch()
                b = open_browsers[engine]
            except PWError as e:
                self.r.add(cid, "SKIP", f"{label}: browser not installed ({str(e).splitlines()[0][:100]}). "
                           f"Run: python -m playwright install {engine}")
                continue
            for url in targets:
                self.log(f"  {label}: {url}")
                ctx = None
                try:
                    ctx = b.new_context(ignore_https_errors=True, **{**self.loc, **opts})
                    page = ctx.new_page()
                    errs = []
                    page.on("pageerror", lambda e: errs.append(str(e)[:150]))
                    page.on("console", lambda m: errs.append(m.text[:150]) if m.type == "error" else None)
                    resp = goto(page, url)
                    page.wait_for_timeout(1200)
                    o = page.evaluate("() => ({w: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth})")
                    name = re.sub(r"[^\w]+", "_", label).strip("_").lower()
                    page.screenshot(path=os.path.join(self.shots, f"{slug(url)}__{name}.png"))
                    problems = []
                    if resp is None or (resp and resp.status >= 400):
                        problems.append(f"status {resp.status}" if resp else f"did not load ({LAST_GOTO_ERROR['msg']})")
                    if o["sw"] > o["w"] + 1:
                        problems.append(f"horizontal overflow ({o['sw']}px in {o['w']}px)")
                    if errs:
                        problems.append(f"{len(set(errs))} JS errors: {' | '.join(sorted(set(errs))[:2])}")
                    if problems:
                        self.r.add(cid, "FAIL" if resp is None or "JS" in " ".join(problems) else "WARN",
                                   f"{label}: " + "; ".join(problems), url)
                    else:
                        self.r.add(cid, "PASS", f"{label}: loads without errors or overflow (screenshot {slug(url)}__{name}.png).", url)
                except (PWError, PWTimeout) as e:
                    self.r.add(cid, "SKIP", f"{label}: {str(e).splitlines()[0][:120]}", url)
                finally:
                    if ctx:
                        try:
                            ctx.close()
                        except PWError:
                            pass
        for b in open_browsers.values():
            b.close()
        self.r.add("CMP-02", "INFO", "Playwright engines approximate real browsers. Do a final pass in real Safari on a Mac "
                   "and on real iOS/Android devices or a device cloud such as BrowserStack.")

    def run(self):
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except PWError as e:
                print("Chromium is not installed: python -m playwright install chromium\n" + str(e), file=sys.stderr)
                sys.exit(2)
            for i, url in enumerate(self.pages):
                self.log(f"[{i + 1}/{len(self.pages)}] {url}")
                self.check_page(browser, url, deep=i < self.args.deep_pages)
            browser.close()
            if not self.args.no_engines:
                self.log("Cross-browser pass…")
                self.engines(pw)
        self.r.data.update({"url": self.home, "pages": self.pages, "date": str(TODAY), "version": VERSION})
        return self.r


def to_markdown(rep: Report, out: str) -> str:
    d = rep.data
    lines = [f"# Browser check: {d['url']}", "",
             f"Date {d['date']} · {len(d['pages'])} pages · browsercheck.py {d['version']} · screenshots in `screenshots/`", "",
             "Lab numbers come from this machine and network. Google ranks on field data from real visitors "
             "(PageSpeed Insights / Search Console).", ""]
    counts = defaultdict(int)
    for cid in rep.items:
        counts[rep.status(cid)] += 1
    lines.append(" · ".join(f"{ICON[s]} {s} {counts[s]}" for s in ("FAIL", "WARN", "INFO", "PASS", "SKIP")))
    for cid in rep.ordered():
        st = rep.status(cid)
        lines += ["", f"### {ICON[st]} {cid} · {TITLES.get(cid, '')}"]
        merged = defaultdict(list)
        for s, m, u in sorted(rep.items[cid], key=lambda e: -RANK[e[0]]):
            merged[(s, m)].append(u)
        for (s, m), urls in list(merged.items())[:30]:
            urls = [u for u in urls if u]
            where = (" — " + ", ".join(urls[:3]) + (f" (+{len(urls) - 3})" if len(urls) > 3 else "")) if urls else ""
            lines.append(f"- {ICON[s]} {m}{where}")
    return "\n".join(lines) + "\n"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Browser-based website checks (Playwright).")
    ap.add_argument("url")
    ap.add_argument("--pages", nargs="*", help="extra page URLs to check")
    ap.add_argument("--from", dest="from_json", help="sitecheck.json to take page URLs from")
    ap.add_argument("--max-pages", type=int, default=8, help="pages to check (home first)")
    ap.add_argument("--deep-pages", type=int, default=3, help="pages that get the full set of checks")
    ap.add_argument("--engine-pages", type=int, default=2, help="pages loaded in every browser engine")
    ap.add_argument("--engines", default="chromium,firefox,webkit")
    ap.add_argument("--no-engines", action="store_true", help="skip the cross-browser pass")
    ap.add_argument("--no-axe", action="store_true", help="skip the axe-core scan (loaded from cdnjs)")
    ap.add_argument("--tab-steps", type=int, default=25)
    ap.add_argument("--out", default=None, help="output folder (default: the folder of --from, else reports/<host>-<date>)")
    ap.add_argument("--locale", default=None, help="browser language, e.g. pt-BR (default en-US)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    args.engines = [e.strip() for e in args.engines.split(",")]
    bc = BrowserCheck(args)
    rep = bc.run()
    md = to_markdown(rep, bc.out)
    with open(os.path.join(bc.out, "browsercheck.md"), "w", encoding="utf-8") as f:
        f.write(md)
    with open(os.path.join(bc.out, "browsercheck.json"), "w", encoding="utf-8") as f:
        json.dump({"data": rep.data, "checks": {c: {"status": rep.status(c), "title": TITLES.get(c, ""),
                   "findings": [{"status": s, "message": m, "url": u} for s, m, u in rep.items[c]]} for c in rep.ordered()}},
                  f, ensure_ascii=False, indent=2)
    counts = defaultdict(int)
    for c in rep.items:
        counts[rep.status(c)] += 1
    print(f"\n{bc.home}: {len(bc.pages)} pages · " + " · ".join(f"{s} {counts[s]}" for s in ("FAIL", "WARN", "INFO", "PASS", "SKIP")))
    for c in rep.ordered():
        if rep.status(c) in ("FAIL", "WARN"):
            print(f"  {rep.status(c):4} {c:8} {TITLES.get(c, '')}")
    print(f"\nReport:      {os.path.join(bc.out, 'browsercheck.md')}\nScreenshots: {bc.shots}")


if __name__ == "__main__":
    main()
