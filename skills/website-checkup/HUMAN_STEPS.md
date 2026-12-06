# Steps that need the owner

The agent never logs in, types passwords or accepts terms for you. These are the steps it hands over, with exact paths. Menus change over time; when a path below no longer matches, follow the linked official guide.

## Before launch

### Turn off "hide from search engines" (LCH-01)
- **WordPress:** Settings › Reading › untick "Discourage search engines from indexing this site" › Save.
- **Webflow:** Site settings › SEO › "Disable Webflow subdomain indexing" applies only to `*.webflow.io`; make sure the custom domain has no `noindex` in page settings.
- **Wix / Squarespace / Shopify:** check the SEO settings for "hide from search engines" or a site password, and remove it.
- **Static sites and frameworks:** remove `<meta name="robots" content="noindex">` from the templates, the `X-Robots-Tag` header from the host's config (`_headers`, `vercel.json`, `netlify.toml`, server config) and `Disallow: /` from `robots.txt`.
- Then ask the agent to rerun `sitecheck.py --phase post`.

### Real devices and Safari (CMP-02, CMP-03)
Open the site on an iPhone (Safari), an Android phone (Chrome), a tablet, and Safari on a Mac. Scroll every main page, open the menu, fill a form without sending it. A free alternative for devices you do not own: a device cloud trial such as [BrowserStack](https://www.browserstack.com/).

### Form delivery (FUN-01, FUN-03)
Send one test message through each form, with "TEST" in the name. Confirm it arrives at the right inbox or CRM, is not in spam, and that any auto-reply arrives. Delete the test entries afterwards.

### Tags (ANL-05)
- GA4 and Google Ads: [Tag Assistant](https://tagassistant.google.com/) › Add domain › browse the site › check each tag fires once.
- Meta Pixel: install Meta's Chrome extension ([Meta Ads Data Advisor, formerly Pixel Helper](https://developers.facebook.com/documentation/meta-pixel/support/meta-ads-data-advisor)) and browse the site.
- Clarity: open your project › Recordings or Live, and check your visit appears.
- GA4: Reports › Realtime, and Admin › DebugView.

### Accessibility pass (A11Y-01, A11Y-03)
- Run [WAVE](https://wave.webaim.org/) on the home page and each page template.
- Unplug the mouse for five minutes: use only Tab, Shift+Tab, Enter, Space and Esc.
- Optional: listen to the home page with a screen reader ([NVDA](https://www.nvaccess.org/) on Windows, VoiceOver on Mac/iPhone).

### PageSpeed Insights API key (optional, PERF-09)
Lets the agent run PageSpeed Insights itself. [Get a key](https://developers.google.com/speed/docs/insights/v5/get-started#APIKey) (free, needs a Google account), then set it before starting the agent:

```powershell
$env:PSI_API_KEY = "your-key"
```

```bash
export PSI_API_KEY="your-key"
```

Never paste the key into a chat or commit it to a repository.

## After launch

### 1. Google Search Console (PST-01)
1. Open [Search Console](https://search.google.com/search-console) and sign in with the Google account that should own the site.
2. Add property › choose **Domain** › type the domain without `https://` or `www` (for example `example.com`).
3. Copy the TXT record Google shows.
4. At your DNS provider (Cloudflare, Hostinger, Registro.br, GoDaddy…), add a **TXT** record on the root (`@`) with that value.
5. Back in Search Console, click **Verify**. DNS can take minutes to hours; retry later if it fails.
6. If you cannot edit DNS, use a **URL prefix** property instead and verify with the HTML file or meta tag.

Guide: [Add a website property](https://support.google.com/webmasters/answer/34592)

### 2. Submit the sitemap (PST-02)
Search Console › **Sitemaps** › type `sitemap.xml` (or the path the agent found) › **Submit**. The status should become "Success" within a day.

Guide: [Manage your sitemaps](https://support.google.com/webmasters/answer/7451001)

### 3. Inspect and request indexing (PST-03)
1. Paste the home page URL into the search bar at the top of Search Console.
2. Click **Test live URL**, then **View tested page**: check the screenshot and the HTML look right.
3. Click **Request indexing**.
4. Repeat for each main page (there is a daily limit).

Guide: [URL Inspection tool](https://support.google.com/webmasters/answer/9012289)

### 4. Bing Webmaster Tools (PST-04, GEO-05)
1. Open [Bing Webmaster Tools](https://www.bing.com/webmasters) and sign in.
2. Choose **Import from Google Search Console** (fastest; it brings the sites and sitemaps), or add the site and verify it.
3. Check that the sitemap appears under Sitemaps.
4. Optional: enable IndexNow (in Cloudflare it is "Crawler Hints"; many CMS plugins support it).

### 5. Cloudflare Web Analytics (PST-05)
1. Open the [Cloudflare dashboard](https://dash.cloudflare.com/) › **Web Analytics** › **Add a site**.
2. Type the hostname.
3. If the domain is proxied through Cloudflare (orange cloud), choose automatic setup. Otherwise copy the JavaScript snippet and paste it just before `</body>` on every page (or in the site's footer template), then publish.
4. Visit the site and check the dashboard after a few minutes.
5. Free accounts can add a limited number of sites; if the account is full, use another account or remove an old site.

Guide: [Cloudflare Web Analytics: get started](https://developers.cloudflare.com/web-analytics/get-started/)

### 6. Google's AI features (GEO-06)
1. Make sure the key pages are indexed (step 3). A page that is not indexed cannot appear in AI Overviews or AI Mode.
2. If the report lists `nosnippet`, `max-snippet:0` or `data-nosnippet`, decide whether that is intended: these keep the page, or that part of it, out of Google's AI features.
3. Follow Google's guide to confirm the site is included in generative AI features, and watch the generative AI performance data in Search Console once it appears.

Guide: [Optimizing for generative AI features on Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)

### 7. Check and refresh the share previews (SOC-02)
Platforms keep a cached copy of each preview, so a fixed image or title can still show the old version.
1. Open the [Facebook Sharing Debugger](https://developers.facebook.com/tools/debug/), paste the URL and click **Scrape Again**. Check the image, title and description.
2. Paste the same URL into the [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/).
3. Send the link to yourself in WhatsApp (it builds its own preview when you paste the link) and paste it into a draft post on X to see the real cards.
4. Repeat for each main page whose share image or title changed.

### 8. Watch the first weeks (PST-06)
- After 3–14 days: Search Console › **Pages** (why pages are not indexed), **Core Web Vitals**, **Enhancements**.
- Search Google for `site:example.com`.
- Set up uptime and certificate-expiry alerts (for example [UptimeRobot](https://uptimerobot.com/) or your host's monitoring).
- Ask the agent for a re-check.
