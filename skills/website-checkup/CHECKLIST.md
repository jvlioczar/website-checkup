# Website Pre-launch & Post-launch Checklist

Every check has an **ID**, a **priority**, **who runs it**, a **pass condition** and the **references** the agent should open when it needs the rule.

| Icon | Who runs the check |
|---|---|
| 🤖 | `scripts/sitecheck.py` (crawler, no browser) |
| 🌐 | A real browser: `scripts/browsercheck.py` (Playwright), or the agent's own browser when the script cannot run |
| 🧭 | The agent itself: reading pages, using the browser, searching the web |
| 👤 | A human: needs a login, a real device, or a business decision |

| Priority | Meaning |
|---|---|
| **P0** | Blocks launch: the site is broken, invisible to search, insecure or illegal |
| **P1** | Fix before launch if at all possible |
| **P2** | Fix soon after launch |
| **P3** | Nice to have |

**Scope:** this checklist covers the public face of a site, what anyone can reach without logging in. It does not test databases, server code, APIs, logged-in areas, payment flows, penetration testing or load. Those need their own tools and reviews.

The groups follow the order of work: content first, then code, search, sharing, people, speed, data, security, and finally the launch day and the days after it.

## Contents

1. [Content & copy](#1-content--copy) · CON
2. [Site essentials](#2-site-essentials) · ESS
3. [Markup & code](#3-markup--code) · MKP
4. [Crawling & indexing](#4-crawling--indexing) · IDX
5. [On-page SEO & structured data](#5-on-page-seo--structured-data) · SEO
6. [GEO: AI search visibility](#6-geo-ai-search-visibility) · GEO
7. [Social sharing](#7-social-sharing) · SOC
8. [Accessibility](#8-accessibility) · A11Y
9. [Performance & Core Web Vitals](#9-performance--core-web-vitals) · PERF
10. [Analytics, tags & consent](#10-analytics-tags--consent) · ANL
11. [Forms & functionality](#11-forms--functionality) · FUN
12. [Responsive & cross-browser](#12-responsive--cross-browser) · CMP
13. [Security](#13-security) · SEC
14. [Launch day](#14-launch-day) · LCH
15. [After launch](#15-after-launch) · PST
16. [What changed from the original list](#16-what-changed-from-the-original-list)

---

## 1. Content & copy

### CON-01 · No placeholder content
**P0** · 🤖 🧭
- **Check:** search every page for lorem ipsum, "Your Company", "Company Name", "TODO", "FIXME", "Coming soon" on finished pages, `example.com`, dummy phone numbers and stock images still carrying watermarks.
- **Pass:** no placeholder text, image or link remains.

### CON-02 · Every page has real content
**P0** · 🤖 🧭
- **Check:** open every URL in the sitemap and in the navigation. Flag pages with almost no text, empty sections and menu items that lead nowhere.
- **Pass:** every page delivers what its title promises.

### CON-03 · Spelling and grammar
**P1** · 🧭
- **Check:** read the visible text of every page in every language, including buttons, alt text, form messages, the 404 page and meta descriptions.
- **Pass:** no spelling, grammar or punctuation errors; names and brand terms are spelled the same way everywhere.
- **Refs:** [LanguageTool](https://languagetool.org/) (supports Portuguese and English)

### CON-04 · Fact-check every claim
**P0** · 🧭 👤
- **Why:** Google asks for AI-assisted content to be accurate and reviewed; wrong facts also damage trust and can create legal risk.
- **Check:** list every factual claim (numbers, dates, names, prices, addresses, opening hours, quotes, legal or health statements) and confirm each one against a primary or reliable source. Text written with AI gets the same review as any other text.
- **Pass:** every claim is confirmed or removed; claims that need a source show one.
- **Refs:** [Google Search and AI-generated content](https://developers.google.com/search/blog/2023/02/google-search-and-ai-content) · [Creating helpful, reliable, people-first content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content)

### CON-05 · Consistent formatting on all pages
**P2** · 🧭 🌐
- **Check:** compare every page template (home, listing, article, contact, legal). Look at heading styles, spacing, lists, tables, quotes, line length and image captions.
- **Pass:** the same kind of content looks the same everywhere; nothing overflows or breaks the layout.

### CON-06 · Authorship is clear
**P1** · 🧭
- **Why:** it must be clear who wrote the content and who runs the site. This is part of how Google evaluates trust (E-E-A-T).
- **Check:** articles and posts credit the correct author; author names link to an author page or bio; the site has an About page saying who is behind it.
- **Pass:** correct author on every page that needs one, with a bio a reader can find.
- **Refs:** [Creating helpful content: "Who, How, Why"](https://developers.google.com/search/docs/fundamentals/creating-helpful-content#ask-who-how-why) · [Author markup best practices](https://developers.google.com/search/docs/appearance/structured-data/article#author-bp)

### CON-07 · No mass-produced pages
**P1** · 🤖 🧭
- **Why:** Google does not penalise content for being AI-generated. It penalises pages produced at scale mainly to manipulate rankings ("scaled content abuse").
- **Check:** look for many near-identical pages that only swap a city, keyword or product name, and for pages that exist only to rank.
- **Pass:** every page has its own purpose and its own substance.
- **Refs:** [Spam policies: scaled content abuse](https://developers.google.com/search/docs/essentials/spam-policies#scaled-content)

### CON-08 · Footer with copyright statement
**P2** · 🤖
- **Check:** the footer of every page shows © or "Copyright", the owner's name and an up-to-date year.
- **Pass:** present on every page and the year is current.

### CON-09 · Privacy policy and legal pages
**P0** · 🤖 🧭 👤
- **Check:** a privacy policy exists and is linked in the footer of every page. It names every tracker and third party the site really uses (see ANL-02). Add a cookie policy and terms of use when the site sells, collects accounts or runs ads. Check which laws apply: LGPD (Brazil), GDPR (EU/UK), Australian Privacy Act, CCPA (California).
- **Pass:** policy present, linked everywhere, consistent with the actual tags, with a contact for privacy requests.
- **Refs:** [GetTerms](https://getterms.io) (policy generator) · [LGPD (Lei 13.709/2018)](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm) · [GDPR overview](https://commission.europa.eu/law/law-topic/data-protection_en) · [OAIC: Australian Privacy Principles](https://www.oaic.gov.au/privacy/australian-privacy-principles)

### CON-10 · No traces of AI tooling in the code
**P2** · 🤖
- **Check:** search the HTML, CSS and JS for generator meta tags, comments and attributes left by builders and assistants (for example `data-lov-id`, "Generated by", "Created with Lovable / Bolt / v0 / Cursor", "As an AI", "Here's the updated code"), leftover badges such as "Edit with Lovable", and chatbot phrasing in the visible copy.
- **Pass:** no builder fingerprints, comments or badges remain unless the owner wants them.

---

## 2. Site essentials

### ESS-01 · Favicon, including high-density screens
**P1** · 🤖 🌐
- **Check:** `favicon.ico` at the root (with 16, 32 and 48 px), an SVG or 48×48+ PNG icon declared with `<link rel="icon">`, sharp on retina screens, visible in light and dark browser tabs.
- **Pass:** favicon loads on every page and in Google results.
- **Refs:** [Google: favicon in search results](https://developers.google.com/search/docs/appearance/favicon-in-search) · [RealFaviconGenerator](https://realfavicongenerator.net/)

### ESS-02 · Device icons and web manifest
**P2** · 🤖
- **Check:** `apple-touch-icon` 180×180 PNG; a `manifest.webmanifest` with 192×192 and 512×512 icons (one `maskable`), `name`, `short_name`, `theme_color`; `<meta name="theme-color">`.
- **Pass:** icons look right when the site is added to a phone home screen.
- **Refs:** [web.dev: Add a web app manifest](https://web.dev/articles/add-manifest) · [MDN: Web app manifests](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Manifest)

### ESS-03 · Helpful custom 404 page
**P1** · 🤖 🧭
- **Check:** visit a URL that does not exist. The page should keep the site's header and footer, explain the problem in plain words and offer links to the home page, main sections or search. The HTTP status is checked in IDX-07.
- **Pass:** branded, helpful 404 page.

### ESS-04 · Print stylesheet
**P3** · 🤖 🌐
- **Check:** an `@media print` block or a `media="print"` stylesheet exists. Print-preview a content page: navigation, banners and cookie bars are hidden, text is black on white, links show their URL where useful.
- **Pass:** a printed article is clean and readable.
- **Refs:** [MDN: Printing](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Media_queries/Printing)

---

## 3. Markup & code

### MKP-01 · HTML passes validation
**P2** · 🤖
- **Check:** run every page template through the W3C Nu validator.
- **Pass:** no errors, or each remaining error is listed in the report as a known issue with a reason.
- **Refs:** [W3C Nu HTML Checker](https://validator.w3.org/nu/)

### MKP-02 · CSS passes validation and linting
**P3** · 🤖 👤
- **Check:** validate the CSS with the W3C CSS validator. Lint the source with Stylelint (the maintained successor to CSS Lint).
- **Pass:** no errors, or known issues noted (vendor prefixes and modern features the validator does not know yet are acceptable).
- **Refs:** [W3C CSS Validator](https://jigsaw.w3.org/css-validator/) · [Stylelint](https://stylelint.io/)

### MKP-03 · No JavaScript errors or failed requests
**P1** · 🌐
- **Check:** load every template and watch the console and network panel.
- **Pass:** no uncaught errors, no 4xx/5xx responses for scripts, styles, fonts or images.

### MKP-04 · All links and media resolve
**P0** · 🤖
- **Check:** crawl every internal link, image, script and stylesheet; check external links too.
- **Pass:** no broken links (4xx/5xx), no links to the wrong place, no `href="#"` used as a real destination.
- **Refs:** [W3C Link Checker](https://validator.w3.org/checklink)

### MKP-05 · Real links for navigation
**P0** · 🤖
- **Why:** Google follows only `<a>` elements with an `href`. Buttons and `onclick` handlers are not followed.
- **Check:** every navigation item, card and pagination link is an `<a href="/real/url">`.
- **Pass:** no navigation that depends on `onclick`, `<div>` or `<button>`.
- **Refs:** [Google: Make your links crawlable](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)

### MKP-06 · No `#` routes for pages
**P0** · 🤖
- **Why:** Google ignores the part of a URL after `#`, so `site.com/#/about` and `site.com/#/contact` are the same page to it.
- **Check:** look for links and routes like `#/`, `#!` or single-page apps that change content by hash.
- **Pass:** each page has its own path, using the History API in single-page apps. Anchors to sections of the same page are fine.
- **Refs:** [Google: JavaScript SEO basics, "Use the History API instead of fragments"](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics#use-history-api)

### MKP-07 · Works without JavaScript
**P1** · 🌐
- **Check:** load pages with JavaScript disabled. Menus, links, main content and forms should still work or show a clear `<noscript>` alternative.
- **Pass:** a visitor without JavaScript can read every page and reach every page.

### MKP-08 · Document basics
**P1** · 🤖
- **Check:** `<!DOCTYPE html>`, `<html lang="…">` with the right language, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`.
- **Pass:** present on every page; `lang` matches the page language.

---

## 4. Crawling & indexing

### IDX-01 · Content is in the initial HTML
**P0** · 🤖 🌐
- **Why:** server-side rendering or static generation delivers content ready to read, without waiting for JavaScript. Google can render JavaScript, but later and not always; most AI crawlers do not render it at all.
- **Check:** compare the raw HTML with the rendered page. Titles, headings, main text and links must be in the raw HTML.
- **Pass:** main content and links present before JavaScript runs.
- **Refs:** [Google: JavaScript SEO basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) · [Google: Dynamic rendering is a workaround](https://developers.google.com/search/docs/crawling-indexing/javascript/dynamic-rendering)

### IDX-02 · robots.txt is correct
**P0** · 🤖
- **Check:** `/robots.txt` returns 200 at the root of the domain; it does not block the whole site, CSS, JavaScript or images; it lists the sitemap with an absolute URL.
- **Pass:** search engines can fetch every public page and its assets.
- **Refs:** [Google: Introduction to robots.txt](https://developers.google.com/search/docs/crawling-indexing/robots/intro) · [How Google interprets robots.txt](https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec)

### IDX-03 · XML sitemap
**P0** · 🤖
- **Check:** `/sitemap.xml` (or a sitemap index) at the root; valid XML; lists only canonical URLs that return 200 and are indexable; uses the live domain and HTTPS; `lastmod` reflects real changes.
- **Pass:** every important page listed; no redirects, 404s or `noindex` pages in it.
- **Refs:** [Google: Sitemaps overview](https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview) · [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)

### IDX-04 · No accidental `noindex`
**P0** · 🤖
- **Why:** a `noindex` left over from testing removes the whole page from Google.
- **Check:** look for `<meta name="robots" content="noindex">`, `nofollow`, and the `X-Robots-Tag` HTTP header on every public page. On WordPress, check "Discourage search engines" in Settings › Reading. Before launch, staging *should* be blocked: report it as expected, then confirm removal in LCH-01.
- **Pass:** no public page carries `noindex` or `nofollow` after launch.
- **Refs:** [Google: Block indexing with noindex](https://developers.google.com/search/docs/crawling-indexing/block-indexing) · [Robots meta tag specification](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag)

### IDX-05 · Canonical tags
**P1** · 🤖
- **Check:** every page has `<link rel="canonical">` with an absolute HTTPS URL on the live domain, pointing to itself unless it is a duplicate of another page.
- **Pass:** one canonical per page; it returns 200 and is not `noindex`.
- **Refs:** [Google: Consolidate duplicate URLs](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls)

### IDX-06 · Redirects: complete and without chains
**P0** · 🤖
- **Check:** when replacing an old site, map every old URL to its new URL with a 301 redirect. `http://` goes to `https://` and `www` and non-`www` resolve to one version, each in a single hop. No chains (A→B→C) and no loops.
- **Pass:** every old URL reaches its new page in one 301.
- **Refs:** [Google: Redirects and Google Search](https://developers.google.com/search/docs/crawling-indexing/301-redirects) · [Site moves with URL changes](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)

### IDX-07 · Correct status codes, no soft 404s
**P0** · 🤖
- **Why:** an empty or "not found" page that answers 200 is a "soft 404"; Google treats it as an error and wastes crawl time on it.
- **Check:** request a URL that does not exist; it must answer 404 or 410. Removed pages answer 404/410, or 301 when they have a replacement.
- **Pass:** missing pages answer 404/410; moved pages answer 301.
- **Refs:** [Google: Soft 404 errors](https://developers.google.com/crawling/docs/troubleshooting/http-status-codes)

### IDX-08 · No orphan pages
**P1** · 🤖
- **Check:** compare the sitemap with the pages reachable by following links from the home page.
- **Pass:** every important page has at least one internal link pointing to it.
- **Refs:** [Google: Link best practices](https://developers.google.com/search/docs/crawling-indexing/links-crawlable#internal-links)

### IDX-09 · Language versions (multilingual sites)
**P1** · 🤖
- **Check:** each language version has its own URL, the right `lang`, and `hreflang` links to every other version plus `x-default`, in both directions.
- **Pass:** `hreflang` sets are complete and reciprocal; no automatic redirect based on browser language.
- **Refs:** [Google: Localized versions of your pages](https://developers.google.com/search/docs/specialty/international/localized-versions)

---

## 5. On-page SEO & structured data

### SEO-01 · Unique, descriptive titles
**P0** · 🤖
- **Why:** the `<title>` is one of the main sources for the title Google shows in results.
- **Check:** every page has a `<title>` that describes that page, starts with the specific topic and ends with the brand. Guideline: roughly 25–60 characters, so it is not cut off.
- **Pass:** no missing, empty, generic ("Home", "Untitled") or duplicate titles.
- **Refs:** [Google: Influencing title links](https://developers.google.com/search/docs/appearance/title-link)

### SEO-02 · Meta descriptions
**P1** · 🤖
- **Check:** every page has a unique `<meta name="description">` that summarises it in plain language. Guideline: roughly 70–160 characters. Meta keywords are not needed: Google ignores them.
- **Pass:** present, unique and accurate on every page.
- **Refs:** [Google: Control your snippets](https://developers.google.com/search/docs/appearance/snippet) · [Meta tags Google supports](https://developers.google.com/search/docs/crawling-indexing/special-tags)

### SEO-03 · One H1 and a logical heading outline
**P1** · 🤖
- **Check:** exactly one `<h1>` per page, naming the page; `h2`–`h6` follow in order without skipping levels for styling.
- **Pass:** one H1 per page and no skipped levels. This also covers semantic headings for accessibility.
- **Refs:** [W3C WAI: Headings tutorial](https://www.w3.org/WAI/tutorials/page-structure/headings/)

### SEO-04 · Image alt text
**P1** · 🤖 🧭
- **Why:** alt text is the main way Google, AI crawlers and screen-reader users understand an image.
- **Check:** every meaningful image has an `alt` that describes it in context; decorative images use `alt=""`; no file names or keyword stuffing.
- **Pass:** no missing `alt`; descriptions are accurate.
- **Refs:** [Google: Image SEO best practices](https://developers.google.com/search/docs/appearance/google-images) · [W3C WAI: Alt decision tree](https://www.w3.org/WAI/tutorials/images/decision-tree/)

### SEO-05 · Organization or LocalBusiness schema with `sameAs`
**P1** (business sites) · 🤖
- **Why:** it tells Google this is a business, and `sameAs` links it to its official profiles (Instagram, LinkedIn, Google Business Profile, Wikipedia).
- **Check:** JSON-LD on the home page (or About page) with `Organization` or the most specific `LocalBusiness` subtype: `name`, `url`, `logo`, `sameAs`, plus `address`, `telephone` and `openingHoursSpecification` for local businesses. The data must match the visible page and the Google Business Profile.
- **Pass:** valid in the Rich Results Test and the Schema Markup Validator, no errors.
- **Refs:** [Google: Organization](https://developers.google.com/search/docs/appearance/structured-data/organization) · [Google: LocalBusiness](https://developers.google.com/search/docs/appearance/structured-data/local-business) · [Rich Results Test](https://search.google.com/test/rich-results) · [Schema Markup Validator](https://validator.schema.org/)

### SEO-06 · Other structured data where it fits
**P2** · 🤖
- **Check:** `WebSite` on the home page; `Article` or `BlogPosting` with `author` and `datePublished` on posts; `BreadcrumbList` on deep pages; `Product`, `Event`, `FAQPage`, `Recipe` only where the page really is that.
- **Pass:** valid, matches the visible content, no markup for content that is not on the page.
- **Refs:** [Google: Structured data gallery](https://developers.google.com/search/docs/appearance/structured-data/search-gallery) · [Structured data general guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies)

---

## 6. GEO: AI search visibility

GEO (Generative Engine Optimization) means making the site easy for AI search and assistants to find, understand and cite. There is no official standard. Google says that optimising for its generative AI features "is still SEO": they rest on the same ranking and quality systems, need no special files, markup or schema, and require the page to be indexed and eligible for a snippet. So sections 1, 4 and 5 are the foundation, and the items below add what other AI products need.

### GEO-01 · Deliberate AI crawler policy
**P1** · 🤖 👤
- **Check:** read the `robots.txt` rules for AI crawlers. Search and answer bots (`OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`) must be allowed if the owner wants to be cited. Training bots (`GPTBot`, `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`) are the owner's choice. Also check that Cloudflare's "Block AI bots" setting matches that choice.
- **Pass:** the policy is intentional and documented in the report.
- **Refs:** [OpenAI crawlers](https://developers.openai.com/api/docs/bots) · [Anthropic crawlers](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) · [Perplexity crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) · [Google common crawlers (Google-Extended)](https://developers.google.com/crawling/docs/crawlers-fetchers/google-common-crawlers)

### GEO-02 · `llms.txt`
**P3** · 🤖
- **Check:** `/llms.txt` exists and follows the proposed format: an H1 with the site name, a short summary in a blockquote, then sections of links to the most useful pages with one-line descriptions.
- **Note:** `llms.txt` is a community proposal. Google states that Google Search ignores it, so it neither helps nor harms rankings there. It is cheap to add and some other AI tools read it.
- **Refs:** [llmstxt.org](https://llmstxt.org/)

### GEO-03 · Answer-ready content
**P2** · 🧭
- **Check:** key pages answer their main question early and plainly; headings read like the questions people ask; facts carry sources and dates; pages show when they were last updated; the author and the business are named (CON-06).
- **Pass:** an assistant could quote a correct, self-contained answer from each key page.
- **Refs:** [Google: Optimizing for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)

### GEO-04 · Consistent entity data
**P2** · 🧭
- **Check:** the business name, address, phone, description and social profiles are identical on the site, in the structured data (SEO-05), on Google Business Profile and on the social profiles.
- **Pass:** no conflicting facts about the business across sources.

### GEO-05 · Bing Webmaster Tools and IndexNow
**P2** · 👤
- **Why:** Bing's index powers Microsoft Copilot and several other search engines.
- **Check:** the site is verified in Bing Webmaster Tools with the sitemap submitted; IndexNow is enabled if the host or CMS supports it (Cloudflare has a "Crawler Hints" option).
- **Refs:** [Bing Webmaster Tools](https://www.bing.com/webmasters) · [IndexNow](https://www.indexnow.org/)

### GEO-06 · Eligible for Google's AI features
**P1** · 🤖 👤
- **Why:** Google uses a page in AI Overviews and AI Mode only if it is indexed and eligible to show a snippet.
- **Check:** no `nosnippet` or `max-snippet:0` in the robots meta tag or `X-Robots-Tag`, and no `data-nosnippet` on the main content, unless the owner chose that; key pages are indexed (PST-03); in Search Console, confirm the site is included in generative AI features as Google's guide describes, and watch the generative AI performance report.
- **Pass:** key pages indexed, snippets allowed, site included.
- **Refs:** [Google: Optimizing for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) · [Robots meta tag: nosnippet and max-snippet](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag)

---

## 7. Social sharing

### SOC-01 · Open Graph and Twitter/X cards on every page
**P1** · 🤖 🌐
- **Check:** `og:title`, `og:description`, `og:image` (absolute URL), `og:image:alt`, `og:url`, `og:type`, `og:site_name`, `og:locale`; `twitter:card` set to `summary_large_image`. Values match each page, not the home page everywhere.
- **Text:** reads exactly as it should in a preview: no template leftovers (`{{ title }}`, `undefined`, `null`), no entities shown as text (`&amp;`, `&#39;`), no HTML tags; the title fits about two lines and the description starts with the point.
- **Image:** loads with status 200 for a normal visitor **and** for the platforms' crawlers (Facebook, X, LinkedIn), which bot protection such as Cloudflare can block; is a real JPG, PNG or WebP (not SVG, not AVIF, not an HTML page sent with status 200 for a missing file); is at least 200×200 and at most 8 MB (Facebook's limits), ideally 1200×630 and well under 1 MB; downloads quickly; and `og:image:width`/`og:image:height`, if present, match the real file.
- **Pass:** every page has a complete, clean set, and every share image loads as an image for the crawlers.
- **Refs:** [The Open Graph protocol](https://ogp.me/) · [Meta: images in link shares](https://developers.facebook.com/docs/sharing/webmasters/images/)

### SOC-02 · Share previews look right
**P1** · 🌐 🧭 👤
- **Why:** a share image that is cropped through its text, a title cut mid-word or a blank preview looks broken exactly where people first meet the site.
- **Check:** `browsercheck.py` renders each page's preview as a Facebook/LinkedIn card (1.91:1), an X large card (2:1) and a small square chat thumbnail, plus the full image with crop guides (`screenshots/og_<page>.png`). It also measures whether text or a logo crosses a crop line, sits outside a crop or reaches the outer 5% of the image. Look at every preview: text and logo inside the guides, nothing cut, overlapping or touching the edge, readable at thumbnail size, the brand's colours, type and logo, and the right image for each page. Then check the real preview in the platform debuggers, which also refresh their cached copy.
- **Pass:** nothing crosses or falls outside the 1.91:1 crop, important content stays inside the 2:1 and square crops, and the previews look right on Facebook, LinkedIn, WhatsApp and X.
- **Refs:** [Facebook Sharing Debugger](https://developers.facebook.com/tools/debug/) · [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/) · [OpenGraph.xyz preview](https://www.opengraph.xyz/)

### SOC-03 · Social links are correct
**P1** · 🤖 🧭
- **Check:** every social icon or link opens the right official profile in a new tab where appropriate, has an accessible name, and the same URLs appear in `sameAs` (SEO-05).
- **Pass:** no broken, generic (`instagram.com/`) or wrong-account links.

### SOC-04 · Social integrations use official APIs or embeds
**P3** · 🧭
- **Check:** feeds, reviews and share buttons use the platform's official API or embed, keep API tokens on the server (never in front-end code), and load lazily so they do not slow the page or shift the layout.
- **Pass:** no scraped feeds, no exposed tokens, no layout shift from embeds.

---

## 8. Accessibility

Target: **WCAG 2.2 level AA**, the level most laws reference.

### A11Y-01 · Automated scan
**P1** · 🌐 👤
- **Check:** run WAVE or axe on every page template; also run the Lighthouse accessibility audit.
- **Pass:** no errors, or each exception noted in the report. Automated tools catch only part of the problems, so A11Y-02 to A11Y-07 still apply.
- **Refs:** [WAVE](https://wave.webaim.org/) · [axe DevTools](https://www.deque.com/axe/devtools/) · [WCAG 2.2 quick reference](https://www.w3.org/WAI/WCAG22/quickref/)

### A11Y-02 · Landmarks and skip link
**P1** · 🤖
- **Check:** native landmark elements (`<header>`, `<nav>`, `<main>`, `<footer>`, `<aside>`) or ARIA roles; exactly one `<main>`; a "Skip to content" link as the first focusable element.
- **Pass:** a screen-reader user can jump between regions.
- **Refs:** [W3C WAI: Page regions](https://www.w3.org/WAI/tutorials/page-structure/regions/) · [ARIA landmarks example](https://www.w3.org/WAI/ARIA/apg/patterns/landmarks/)

### A11Y-03 · Keyboard and focus
**P0** · 🌐 👤
- **Check:** with the keyboard alone (Tab, Shift+Tab, Enter, Space, Esc), reach and use every link, button, menu, modal and form. Focus is always visible (`:focus-visible` style), follows a logical order and never gets trapped.
- **Pass:** everything usable without a mouse; focus always visible.
- **Refs:** [WCAG 2.4.7 Focus Visible](https://www.w3.org/WAI/WCAG22/Understanding/focus-visible.html) · [WCAG 2.1.1 Keyboard](https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html)

### A11Y-04 · Recognisable, descriptive links
**P1** · 🧭
- **Check:** links in body text are distinguishable without colour (underline or similar); link text makes sense out of context (no lone "click here"); links opening a new tab or a file say so.
- **Pass:** every link is recognisable and self-explanatory.
- **Refs:** [WCAG 1.4.1 Use of Color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) · [WCAG 2.4.4 Link Purpose](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

### A11Y-05 · Colour contrast
**P1** · 🌐 👤
- **Check:** body text at least 4.5:1; large text (24 px, or 18.66 px bold) at least 3:1. Input borders, icons that carry meaning and focus indicators also need 3:1 against what is next to them. Check text over images and every hover/focus state.
- **Pass:** every combination meets the ratio.
- **Refs:** [WebAIM Contrast Checker](https://webaim.org/resources/contrastchecker/) · [WCAG 1.4.3 Contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) · [WCAG 1.4.11 Non-text Contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

### A11Y-06 · Accessible forms
**P0** · 🤖 🧭
- **Check:** every control has an associated `<label>` (or `aria-label`); the layout follows a logical order; required fields are marked in text, not only by colour; errors are announced and say how to fix them; `autocomplete` attributes on personal-data fields.
- **Pass:** every form can be completed with a screen reader and a keyboard.
- **Refs:** [W3C WAI: Forms tutorial](https://www.w3.org/WAI/tutorials/forms/) · [WCAG 3.3.2 Labels or Instructions](https://www.w3.org/WAI/WCAG22/Understanding/labels-or-instructions.html)

### A11Y-07 · Zoom, reflow, motion and media
**P2** · 🌐 👤
- **Check:** at 200% zoom and at 320 px width nothing is cut off and there is no horizontal scrolling; touch targets are at least 24×24 px (or have enough space around them; inline links in text are exempt); text stays readable when users increase line, letter and word spacing; animations respect `prefers-reduced-motion`; videos have captions; no audio plays on its own.
- **Pass:** all of the above hold.
- **Refs:** [WCAG 1.4.10 Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) · [WCAG 2.5.8 Target Size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) · [WCAG 1.4.12 Text Spacing](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html) · [MDN: prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion)

---

## 9. Performance & Core Web Vitals

Google measures Core Web Vitals at the 75th percentile of real visits, on mobile and desktop separately.

| Metric | Good | Meaning |
|---|---|---|
| LCP (Largest Contentful Paint) | ≤ 2.5 s | The main content appears quickly |
| INP (Interaction to Next Paint) | ≤ 200 ms | The page reacts to taps and clicks at once |
| CLS (Cumulative Layout Shift) | ≤ 0.1 | Nothing jumps around on screen |

### PERF-01 · LCP under 2.5 s
**P1** · 🤖 🌐
- **Check:** find the LCP element (usually the hero image or heading). It must not be lazy-loaded; give it `fetchpriority="high"`, serve it from the first HTML, size it correctly.
- **Refs:** [web.dev: Optimize LCP](https://web.dev/articles/optimize-lcp)

### PERF-02 · INP under 200 ms
**P1** · 🤖 👤
- **Check:** field data from PageSpeed Insights or the Search Console report. Page-load lab tests such as Lighthouse cannot measure INP, because nobody clicks during them, so look at Total Blocking Time as a proxy: break up long JavaScript tasks and remove unused scripts.
- **Refs:** [web.dev: Optimize INP](https://web.dev/articles/optimize-inp)

### PERF-03 · CLS under 0.1
**P0** · 🤖 🌐
- **Check:** images and videos have `width` and `height` (or `aspect-ratio`); space is reserved for embeds, ads and cookie banners; web fonts do not cause big reflows; nothing is inserted above existing content after load.
- **Refs:** [web.dev: Optimize CLS](https://web.dev/articles/optimize-cls)

### PERF-04 · Optimised images
**P1** · 🤖
- **Check:** photos in WebP or AVIF (SVG for logos and icons); compressed; served at the size displayed, with `srcset`/`sizes` for responsive images; `loading="lazy"` on images below the fold, but never on the LCP image.
- **Pass:** no image much larger than its displayed size; no JPEG/PNG photos left without a reason.
- **Refs:** [web.dev: Choose the right image format](https://web.dev/articles/choose-the-right-image-format) · [web.dev: Browser-level lazy loading](https://web.dev/articles/browser-level-image-lazy-loading) · [Squoosh](https://squoosh.app/)

### PERF-05 · Fonts
**P2** · 🤖
- **Check:** only the families, weights, styles and character subsets the design uses; WOFF2; `font-display: swap` or `optional`; preload the one or two fonts used above the fold; self-host when possible.
- **Refs:** [web.dev: Best practices for fonts](https://web.dev/articles/font-best-practices)

### PERF-06 · Minified and lean CSS & JavaScript
**P2** · 🤖
- **Check:** CSS and JS are minified; unused code is removed; scripts use `defer` or `async`; files are bundled sensibly (with HTTP/2 and HTTP/3, combining everything into one file is no longer required).
- **Refs:** [Lighthouse: Minify CSS](https://developer.chrome.com/docs/lighthouse/performance/unminified-css) · [web.dev: Remove unused JavaScript](https://developer.chrome.com/docs/lighthouse/performance/unused-javascript)

### PERF-07 · Compression
**P1** · 🤖
- **Check:** HTML, CSS, JS, SVG and JSON are served with Brotli (`br`) or gzip.
- **Refs:** [MDN: Content-Encoding](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Encoding)

### PERF-08 · Caching and CDN
**P2** · 🤖
- **Check:** static files with hashed names get `Cache-Control: public, max-age=31536000, immutable`; HTML gets a short cache or revalidation; a CDN (for example Cloudflare) serves the site close to visitors.
- **Refs:** [web.dev: HTTP cache](https://web.dev/articles/http-cache)

### PERF-09 · Measure and record
**P1** · 🤖 👤
- **Check:** run PageSpeed Insights for mobile and desktop on the home page and each main template; run WebPageTest on the home page from a location near the audience.
- **Pass:** scores, Core Web Vitals and known issues recorded in the report with the date.
- **Refs:** [PageSpeed Insights](https://pagespeed.web.dev/) · [WebPageTest](https://www.webpagetest.org/) · [Lighthouse](https://developer.chrome.com/docs/lighthouse/overview)

---

## 10. Analytics, tags & consent

### ANL-01 · Analytics installed and recording
**P1** · 🤖 👤
- **Check:** the chosen tools are on every page (for example GA4, Cloudflare Web Analytics, Microsoft Clarity); each tag appears once; staging and internal traffic are excluded.
- **Pass:** visits show in each tool's real-time view.
- **Refs:** [GA4 setup](https://support.google.com/analytics/answer/9304153) · [Cloudflare Web Analytics](https://developers.cloudflare.com/web-analytics/) · [Microsoft Clarity](https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-setup)

### ANL-02 · Tracking pixels load after the first interaction and after consent
**P1** · 🤖 🌐
- **Why:** Google Ads, Meta Pixel, GA4 and Clarity scripts are heavy. Loading them only after the first scroll, tap, click or key press protects LCP and INP. Where privacy law requires consent (for example in the EU and UK, and in Brazil, where the data protection authority (ANPD) treats consent as the usual legal basis for non-essential cookies), they must also wait for consent.
- **Check:** load the page and do nothing: no request to `googletagmanager.com`, `google-analytics.com`, `googleadservices.com`, `connect.facebook.net` or `clarity.ms` should appear. Then interact: the tags load once. If a consent banner appears, the agent asks the owner before accepting it, or the owner accepts it during their own check.
- **Trade-off:** visitors who leave without interacting are not counted. If exact visit counts matter, keep a light cookieless counter (such as Cloudflare Web Analytics) loading normally.
- **Refs:** [Google Consent Mode v2](https://developers.google.com/tag-platform/security/guides/consent) · [Meta Pixel](https://developers.facebook.com/documentation/meta-pixel)

### ANL-03 · Consent banner matches the law and the policy
**P1** · 🌐 👤
- **Check:** where required, a banner lets visitors accept or reject non-essential cookies as easily as each other; the choice is respected and remembered; the banner does not cover content on mobile or cause layout shift; the trackers listed match CON-09.
- **Pass:** rejecting blocks every non-essential tag.

### ANL-04 · Conversions are tracked
**P2** · 🧭 👤
- **Check:** each form sends a trackable event or lands on a confirmation URL (for example `/thank-you`); key actions (phone, WhatsApp, email clicks, purchases) send events.
- **Pass:** a test conversion appears in the analytics tool.
- **Refs:** [GA4 events](https://support.google.com/analytics/answer/9322688)

### ANL-05 · Tags verified with each vendor's tool
**P2** · 👤
- **Check:** Google Tag Assistant for GA4 and Google Ads; Meta's Chrome extension (Meta Pixel Helper, now part of Meta Ads Data Advisor); Clarity's live view; GA4 DebugView.
- **Refs:** [Tag Assistant](https://tagassistant.google.com/) · [Meta Ads Data Advisor (Pixel Helper)](https://developers.facebook.com/documentation/meta-pixel/support/meta-ads-data-advisor)

---

## 11. Forms & functionality

Test forms on staging, or with clearly marked test data on the live site, and never on a site the owner has not approved for testing.

### FUN-01 · Forms submit end to end
**P0** · 🌐 👤
- **Check:** submit every form with valid data.
- **Pass:** a clear success message or confirmation page appears, and the data arrives.

### FUN-02 · Required fields and validation
**P1** · 🌐
- **Check:** submit empty required fields; test minimum and maximum lengths, character limits, email and phone formats, very long input and special characters (accents, emoji). Validation runs in the browser and again on the server.
- **Pass:** helpful error messages next to the field; bad data never gets through.

### FUN-03 · Submissions reach the right place
**P0** · 👤
- **Check:** messages arrive at the correct recipient, CRM or spreadsheet; auto-replies work; email does not land in spam (the sending domain has SPF, DKIM and DMARC).
- **Pass:** a test submission arrives in the right inbox.
- **Refs:** [Google: Email sender guidelines](https://support.google.com/mail/answer/81126)

### FUN-04 · Forms work without JavaScript
**P2** · 🌐
- **Check:** with JavaScript disabled, the form still submits through a normal `action`/`method`, or clearly explains what is needed.

### FUN-05 · Spam protection
**P2** · 🤖 🧭
- **Check:** a honeypot field, Cloudflare Turnstile or reCAPTCHA protects every public form, without blocking real people or keyboard users.
- **Refs:** [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/)

### FUN-06 · Site search
**P2** · 🌐
- **Check:** common terms return relevant results; no results shows a helpful message; accents and typos are handled reasonably.

### FUN-07 · Interactive components
**P1** · 🌐
- **Check:** menus, dropdowns, modals, tabs, carousels, filters, maps and video players work with mouse, touch and keyboard.

---

## 12. Responsive & cross-browser

### CMP-01 · Responsive layouts
**P0** · 🌐
- **Check:** widths 320, 375, 414, 768, 1024, 1280, 1440, 1920 and 2560 px, portrait and landscape. No horizontal scroll, no overlapping or cut-off text, readable line length on large screens, images not stretched or blurry.
- **Pass:** every template works at every width, including large resolutions.

### CMP-02 · Desktop browsers
**P1** · 🌐 👤
- **Check:** latest Chrome, Edge, Firefox (Windows and macOS) and Safari (macOS). Playwright covers the Chromium, Firefox and WebKit engines; real Safari on a Mac is still worth a pass.
- **Refs:** [Can I use](https://caniuse.com/) · [Playwright browsers](https://playwright.dev/docs/browsers)

### CMP-03 · Mobile and tablet browsers
**P0** · 🌐 👤
- **Check:** Safari on iPhone and iPad, Chrome on iOS, Chrome on Android phone and tablet, Samsung Internet. Use real devices or a device cloud such as BrowserStack for the final pass.
- **Pass:** displays and functions correctly on each.

---

## 13. Security

### SEC-01 · HTTPS everywhere
**P0** · 🤖
- **Check:** a valid certificate that is not close to expiry, on both the apex and `www`; `http://` redirects to `https://` in one 301; no mixed content (HTTP images, scripts or iframes); `Strict-Transport-Security` header.
- **Refs:** [SSL Labs Server Test](https://www.ssllabs.com/ssltest/) · [MDN: Mixed content](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Mixed_content)

### SEC-02 · Security headers
**P2** · 🤖
- **Check:** `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `frame-ancestors` (or `X-Frame-Options`), `Permissions-Policy`. Avoid revealing server and framework versions.
- **Refs:** [Mozilla HTTP Observatory](https://developer.mozilla.org/en-US/observatory) · [securityheaders.com](https://securityheaders.com/)

### SEC-03 · Private areas locked down
**P0** · 🧭 👤
- **Check:** admin, staging, members-only and draft areas require a login and send `noindex`. `robots.txt` alone does not hide them: it is public and lists the paths.
- **Pass:** private URLs are not reachable without a login and do not appear in search results.

### SEC-04 · CMS hardening
**P0** (CMS sites) · 🤖 👤
- **Check:** the default login URL (for example `/wp-admin`, `/wp-login.php`) is changed or protected; no account is called `admin` or similar; strong passwords and two-factor authentication; usernames are not exposed through the REST API or author archives; CMS, themes and plugins are up to date.
- **Refs:** [WordPress: Hardening WordPress](https://developer.wordpress.org/advanced-administration/security/hardening/)

### SEC-05 · Nothing sensitive exposed
**P0** · 🤖
- **Check:** `/.git/`, `/.env`, backup files (`.zip`, `.sql`, `.bak`), directory listings and source maps are not public; no API keys or secrets in front-end JavaScript.
- **Pass:** all return 403/404 and no secrets are in the served code.
- **Refs:** [OWASP Top 10:2025 A02 Security Misconfiguration](https://top10.owasp.org/2025/A02_2025-Security_Misconfiguration/)

### SEC-06 · Updates and backups
**P1** · 👤
- **Check:** automatic or scheduled updates for the CMS and dependencies; automatic backups stored off the server, with one restore tested.

---

## 14. Launch day

### LCH-01 · Search engines can see the site
**P0** · 🤖
- **Check:** remove every `noindex`, `nofollow`, `X-Robots-Tag` and `Disallow: /` left from staging; turn off the CMS "discourage search engines" setting; remove password protection from public pages.
- **Pass:** IDX-02 and IDX-04 pass on the live domain.

### LCH-02 · Everything points to the live domain
**P0** · 🤖
- **Check:** no links, images, media, canonicals, Open Graph URLs, sitemap entries or `hreflang` URLs pointing to staging, preview domains (`*.vercel.app`, `*.netlify.app`, `*.pages.dev`), `localhost` or IP addresses.
- **Pass:** every absolute URL uses the live HTTPS domain.

### LCH-03 · SSL certificate installed
**P0** · 🤖
- **Check:** SEC-01 passes on the live domain, both apex and `www`.

### LCH-04 · Redirects live
**P0** · 🤖
- **Check:** the 301 map from IDX-06 works on the live domain; test a sample of the old site's most-visited URLs.

### LCH-05 · Web fonts work in production
**P1** · 🌐 👤
- **Check:** fonts load on the live domain, with no console errors; Adobe Fonts or other licensed services list the live domain; production font licences are in place.

### LCH-06 · Fresh sitemap and robots.txt
**P0** · 🤖
- **Check:** regenerate `sitemap.xml` with live URLs and upload it to the root; `robots.txt` references it.

### LCH-07 · Analytics recording on the live site
**P1** · 👤
- **Check:** ANL-01 passes on the live domain (visits appear in real time).

---

## 15. After launch

These steps need the owner's logins. The agent prepares the exact steps and links (see `HUMAN_STEPS.md`) and never types passwords.

### PST-01 · Google Search Console
**P0** · 👤
- **Check:** add the site as a **Domain** property (verified through a DNS TXT record) so it covers `http`, `https`, `www` and subdomains.
- **Refs:** [Search Console](https://search.google.com/search-console) · [Add a property](https://support.google.com/webmasters/answer/34592)

### PST-02 · Sitemap submitted
**P0** · 👤
- **Check:** in Search Console › Sitemaps, submit the sitemap URL; status becomes "Success".
- **Refs:** [Manage sitemaps](https://support.google.com/webmasters/answer/7451001)

### PST-03 · URL Inspection on key pages
**P1** · 👤
- **Why:** URL Inspection shows the page as Google sees it: rendered HTML, screenshot, canonical chosen, indexability.
- **Check:** run a live test on the home page and each main template, check the rendered screenshot, then click "Request indexing".
- **Refs:** [URL Inspection tool](https://support.google.com/webmasters/answer/9012289)

### PST-04 · Bing Webmaster Tools
**P2** · 👤
- **Check:** import the site from Search Console (fastest) or verify it; submit the sitemap. See GEO-05.
- **Refs:** [Bing Webmaster Tools](https://www.bing.com/webmasters)

### PST-05 · Cloudflare Web Analytics
**P2** · 👤
- **Check:** add the site in the Cloudflare dashboard › Web Analytics; if the domain is proxied by Cloudflare it can be enabled automatically, otherwise paste the JS beacon before `</body>`. Free accounts have a limit on the number of sites.
- **Refs:** [Cloudflare Web Analytics: get started](https://developers.cloudflare.com/web-analytics/get-started/)

### PST-06 · Monitor the first weeks
**P1** · 👤 🤖
- **Check:** after 3–14 days, read the Search Console **Pages** report (why pages are not indexed), **Core Web Vitals**, and **Enhancements** (structured data errors); search `site:yourdomain.com`; set up uptime monitoring and certificate-expiry alerts; rerun this audit.
- **Refs:** [Page indexing report](https://support.google.com/webmasters/answer/7440203) · [Core Web Vitals report](https://support.google.com/webmasters/answer/9205520)

---

## 16. What changed from the original list

This checklist started from a launch checklist in common use by web teams, with items in English and Portuguese, many repeated across sections. This section shows where each of those items went, so nothing from it was lost.

**Merged duplicates** (one check now covers each):

| Original items | Now |
|---|---|
| "Pixel only loads after the first interaction" (listed twice) | ANL-02 |
| "Elements shifting incorrectly" + "CLS under 0.1" | PERF-03 |
| "Fact-checking of all content" + "Review AI-generated text" | CON-04 |
| "Correct author attributed" + "Author bio" | CON-06 |
| "Page titles descriptive" + "Titles unique" (×2) + "Meta tags" | SEO-01 |
| "Meta data included" + "Meta tags: description" | SEO-02 |
| "H1s" + "Semantic headings and structure" | SEO-03 |
| "Alt text" (SEO) + "Images use ALT text" (accessibility) | SEO-04 |
| "Schema: business" + "Organization/LocalBusiness with sameAs" | SEO-05 |
| "Accidental noindex" + "Remove noindex, nofollow" + "Remove noindex" (PT) + "Ensure site is visible" | IDX-04 and LCH-01 |
| "Sitemap in Search Console" + "XML sitemap generated" + "Generate new sitemap" + "Add the sitemap to Search Console" (PT) | IDX-03, LCH-06, PST-02 |
| "301 redirects prepared" + "Redirect chains" + "301 redirects working" | IDX-06 and LCH-04 |
| "Images compressed WebP + lazy" + "Images optimised" | PERF-04 |
| "Open Graph with visual identity" + "Open Graph tags included" | SOC-01 and SOC-02 |
| "SSL requested" + "SSL installed" | SEC-01 and LCH-03 |
| "Analytics installed" + "Analytics set up" | ANL-01 and LCH-07 |
| "Submit to Google" + "Google Webmaster Tools" + "Log in to Search Console" (PT) | PST-01 to PST-03 |
| "Forms have confirmation URL or event tracking" | ANL-04 |
| "Server-side rendering" + "Alternatives for JS disabled" | IDX-01 and MKP-07 |

**Updated** because the original was out of date:

- **Internet Explorer 9, 10 and 11** and the **Android stock browser** were removed. Microsoft retired IE in 2022 and the stock browser was replaced by Chrome years ago. Samsung Internet was added instead.
- **CSS Lint** was replaced by **Stylelint**; CSS Lint is no longer maintained.
- **Google Webmaster Tools** is now **Google Search Console**, and the old "submit URL" page no longer exists. URL Inspection replaces it.
- **Google speed test** now lives at **pagespeed.web.dev**.
- **gzip** became **Brotli or gzip**. "Combine CSS and JS" became "bundle sensibly", because HTTP/2 makes many small files cheap.
- **FID** is no longer a Core Web Vital; **INP** replaced it in March 2024.
- **Lazy loading** now comes with a warning: never lazy-load the LCP image.
- **Pixels after first interaction** now also waits for consent where privacy law requires it, and the measurement trade-off is noted.

**Added** because a modern launch needs them: GEO crawler policy (GEO-01), entity consistency (GEO-04), eligibility for Google's AI features (GEO-06), `hreflang` (IDX-09), document basics (MKP-08), keyboard and focus (A11Y-03), zoom and motion (A11Y-07), consent banner (ANL-03), spam protection (FUN-05), security headers and exposed files (SEC-02, SEC-05), updates and backups (SEC-06), staging URL leaks (LCH-02) and monitoring (PST-06).
