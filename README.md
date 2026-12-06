# Website Checkup

**A website QA agent for Claude Code.** Give it a URL and it audits the site before or after launch against a 97-item checklist, runs a crawler and real browsers, reviews the content, and writes one prioritised report with fixes, references and the steps only you can do (Search Console, Bing, Cloudflare).

[Português](README.pt-BR.md)

## What it checks

| # | Section | Items | Automated |
|---|---|---|---|
| 1 | Content & copy: placeholders, spelling, fact-checking, authorship, legal pages, AI-tool traces | 10 | partly |
| 2 | Site essentials: favicon, device icons, 404 page, print styles | 4 | yes |
| 3 | Markup & code: HTML/CSS validation, JS errors, broken links, crawlable links, `#` routes, no-JS | 8 | yes |
| 4 | Crawling & indexing: SSR, robots.txt, sitemap, `noindex`, canonicals, redirects, soft 404, orphans, hreflang | 9 | yes |
| 5 | On-page SEO & structured data: titles, descriptions, H1, alt text, Organization/LocalBusiness + `sameAs` | 6 | yes |
| 6 | GEO (AI search): AI crawler policy, `llms.txt`, answer-ready content, entity consistency, Bing, Google AI features eligibility | 6 | partly |
| 7 | Social sharing: Open Graph, X cards, share images, social links | 4 | partly |
| 8 | Accessibility (WCAG 2.2 AA): axe scan, landmarks, keyboard focus, contrast, forms, touch targets | 7 | partly |
| 9 | Performance: LCP, INP, CLS, images, fonts, minification, compression, caching, PageSpeed | 9 | yes |
| 10 | Analytics & consent: tags installed, pixels after first interaction, consent banner | 5 | partly |
| 11 | Forms & functionality | 7 | partly |
| 12 | Responsive & cross-browser: 320–2560 px, Chromium, Firefox, WebKit, phone and tablet profiles | 3 | yes |
| 13 | Security: HTTPS, HSTS, headers, exposed `.git`/`.env`, CMS hardening | 6 | yes |
| 14 | Launch day | 7 | yes |
| 15 | After launch: Search Console, sitemap, URL Inspection, Bing, Cloudflare Web Analytics | 6 | hand-off |

The full list, with priorities, pass conditions and official references for every item, is in [CHECKLIST.md](skills/website-checkup/CHECKLIST.md). Section 16 of it explains what was merged, updated and added compared with the classic launch checklists (no more IE9, CSS Lint or "Google Webmaster Tools").

## What it does not check

Website Checkup audits the **public face of a site**: everything a visitor, a search engine or an AI crawler can reach without logging in. That covers simple sites, blogs, portfolios and landing pages completely, and the public pages of WordPress sites, shops and web apps too. It does **not** test what runs behind them:

- **Databases and server code:** data integrity, queries, business logic, APIs, background jobs.
- **Logged-in areas:** accounts, dashboards, member areas and admin panels. It only checks that they are not public and not indexed.
- **Payments and checkout:** carts, payment gateways, order and refund flows.
- **Penetration testing:** SQL injection, XSS, authentication flaws, rate limiting. It reads public signals only (HTTPS, headers, exposed files). Run a dedicated scanner such as [OWASP ZAP](https://www.zaproxy.org/), with authorisation, or hire a security review.
- **Load and stress:** how the site behaves under heavy traffic. Use a tool such as [k6](https://grafana.com/oss/k6/).
- **Server operations:** backups, restores, server hardening and monitoring. It lists them as questions for the owner.
- **Very large sites in full:** the crawler checks 60 pages by default. Raise `--max-pages`, or treat the report as a sample.

The full audit runs the Python scripts, so it needs Claude Code (or another agent that can run commands) on a machine with Python. Where scripts cannot run, the agent can still work through the checklist by reading pages, with less coverage.

## Install

### As a Claude Code plugin (recommended)

```
/plugin marketplace add jvlioczar/website-checkup
/plugin install website-checkup@website-checkup
```

Then ask in plain words:

```
Check https://example.com — it launches next week.
```

or call the skill directly: `/website-checkup:website-checkup https://example.com`.

### With the skills CLI (Claude Code and other agents)

Installs only the `website-checkup` skill, listed on [skills.sh](https://www.skills.sh). Needs Node.js.

```bash
npx skills add jvlioczar/website-checkup -a claude-code
```

### Clone and open

```bash
git clone https://github.com/jvlioczar/website-checkup
cd website-checkup
claude
```

`CLAUDE.md` tells Claude to follow the skill when you give it a URL.

### Scripts only (no agent)

```bash
python skills/website-checkup/scripts/sitecheck.py https://example.com --external --w3c
python skills/website-checkup/scripts/browsercheck.py https://example.com --from reports/example.com-<date>/sitecheck.json
```

## Requirements

- Python 3.9 or newer. `sitecheck.py` uses only the standard library.
- For `browsercheck.py`: `pip install playwright` and `python -m playwright install chromium firefox webkit`.
- Optional: a free [PageSpeed Insights API key](https://developers.google.com/speed/docs/insights/v5/get-started#APIKey) in `PSI_API_KEY` for Core Web Vitals field data (the keyless quota is shared and often exhausted).

## How it works

1. **Scope.** Works out the phase (staging or live), the kind of site, the privacy law that applies and your interests.
2. **`sitecheck.py`** crawls up to 60 pages (configurable) and checks robots.txt, sitemap, status codes, redirects, metadata, structured data, Open Graph, images, links, tags, security headers and exposed files. Optional: W3C validators, PageSpeed Insights, external links.
3. **`browsercheck.py`** opens the pages in real browsers: nine widths from 320 to 2560 px, console errors, lab LCP and CLS, which tracking requests fire before any interaction, the page with JavaScript off, print view, Tab-key focus, touch-target sizes, web fonts, oversized images, an axe-core accessibility scan, share previews as they appear on Facebook, LinkedIn, X and chat apps (with crop guides, and a check that no text or logo is cut), and a pass in Chromium, Firefox and WebKit with phone and tablet profiles. Saves screenshots and print PDFs.
4. **Judgment.** The agent looks at the screenshots and reviews the content with the `content-reviewer` agent: spelling in every language, fact-checking with sources, authorship, titles, alt text, link text, AI-search readiness.
5. **Hand-off.** Lists the steps that need your logins or devices, with exact paths ([HUMAN_STEPS.md](skills/website-checkup/HUMAN_STEPS.md)).
6. **Report.** `reports/<host>-<date>/REPORT.md`: a verdict, P0 to P3 fixes with references, what passed, what could not be checked, your to-do list, measurements, and up to five recommended skills from [skills.sh](https://www.skills.sh) that fit the site and your interests ([RECOMMENDATIONS.md](skills/website-checkup/RECOMMENDATIONS.md)).

## Safety

- Audit only sites you own or are allowed to test. The crawler sends one request at a time with a short pause, and probes for exposed files such as `/.git/HEAD` and `/.env`. It reads `robots.txt` to report on it but does not obey its `Disallow` rules for its own crawl, because it is checking your site on your behalf.
- The agent never logs in, types passwords, accepts cookie banners or terms, or submits forms without your go-ahead.
- It does not change the site unless you ask it to fix things in the site's code.
- `browsercheck.py` loads axe-core from cdnjs into the page under test; use `--no-axe` to skip it.

## Network activity and data

Everything the plugin runs is readable Python and Markdown in this repository. Nothing is minified, and nothing is sent anywhere except the services listed here.

| When | Destination | What is sent |
|---|---|---|
| Always | The website you ask it to check | Ordinary HTTP requests (pages, robots.txt, sitemap, assets, a few probes such as `/.git/HEAD` and `/.env` to detect exposed files), plus a few requests with the Facebook, X and LinkedIn crawler user agents to check that link previews are not blocked |
| `--external` | The external sites that page links to, and other hosts the site points to | One HEAD or GET request per link; also follows redirects to other hosts and downloads sitemaps and `og:image` files hosted elsewhere (without the flag these are listed, not fetched) |
| `--w3c` | `validator.w3.org`, `jigsaw.w3.org` | The URLs of the pages being validated |
| `--psi` | `www.googleapis.com` (PageSpeed Insights API) | The page URL, and your `PSI_API_KEY` if set |
| `browsercheck.py` | Every third party the checked pages load | The browser loads each page as a visitor would, so the site's own fonts, CDNs, embeds and analytics or ad tags run and may record the visit |
| `browsercheck.py` | `cdnjs.cloudflare.com` | Downloads axe-core 4.10.2 into the page under test (skip with `--no-axe`) |
| Setup, once | `pypi.org` and Microsoft's Playwright CDN | `pip install playwright` and `python -m playwright install` download Playwright and its browsers; nothing is installed without your go-ahead |
| Content review | Web search and the sources it cites | Search queries about the claims on the site |
| Recommendations | `www.skills.sh` | Requests for the skill pages it suggests |

Reports, screenshots and PDFs are written only to `reports/` on your machine. The plugin collects no personal data, stores nothing remotely, has no telemetry, does not change Claude Code settings, and installs nothing on its own.

## Repository layout

```
.claude-plugin/          plugin.json and marketplace.json
agents/                  website-auditor, content-reviewer
skills/website-checkup/
  SKILL.md               the workflow the agent follows
  CHECKLIST.md           97 checks with priorities and references
  HUMAN_STEPS.md         Search Console, Bing, Cloudflare and other owner-only steps
  REPORT_TEMPLATE.md     structure of the final report
  RECOMMENDATIONS.md     skills.sh skills to suggest by interest
  scripts/sitecheck.py   crawler (standard library only)
  scripts/browsercheck.py  Playwright checks
CLAUDE.md                instructions when the repo is opened directly
```

## Contributing

Keep check IDs stable: the scripts, the report and the checklist all refer to them. When you add a check, add it to `CHECKLIST.md` with a reference to an official source, then to the `TITLES` map of the script that runs it.

## License

[MIT](LICENSE)
