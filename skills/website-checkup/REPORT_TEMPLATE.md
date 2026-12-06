# Website Checkup: {site}

**Date:** {date} · **Phase:** {pre-launch | live} · **Pages covered:** {n} of {sitemap total} · **Checked by:** Website Checkup {version}

## Verdict

**{Ready | Ready after the P0 fixes | Not ready}.** {One or two sentences: the main reason, and the single most important thing to do next.}

**Assumptions:** {kind of site, audience country and privacy law, phase, anything inferred rather than told}.

## Scorecard

| Section | Result | Notes |
|---|---|---|
| Content & copy | ✅ / ⚠️ / ❌ | {one line} |
| Site essentials | | |
| Markup & code | | |
| Crawling & indexing | | |
| On-page SEO & structured data | | |
| GEO: AI search visibility | | |
| Social sharing | | |
| Accessibility | | |
| Performance & Core Web Vitals | | |
| Analytics, tags & consent | | |
| Forms & functionality | | |
| Responsive & cross-browser | | |
| Security | | |
| Launch day / After launch | | |

## Must fix before launch (P0)

For each problem:

### {ID} · {short title}
- **Problem:** {what is wrong, in plain words}
- **Where:** {URLs, or "every page"}
- **Fix:** {one or two concrete sentences; code snippet only if it saves time}
- **Reference:** [{source title}]({link from CHECKLIST.md})

## Fix soon (P1)

{same format}

## Improve (P2 and P3)

{a compact list: ID, problem, fix, where}

## What passed

{A short list of the checks that passed, grouped by section, so the owner knows what was verified.}

## Could not be checked

{Each check that was skipped or unverifiable, and why: needs a login, a real device, the old site's URL list, a PageSpeed API key…}

{Out of scope for this audit, when the site has them: databases and server code, logged-in areas, payment flows, penetration testing, load testing. Name which ones apply and the kind of test each needs.}

## Your to-do list (needs your logins or devices)

- [ ] {step} — {link}

## Measurements

| Metric | Mobile | Desktop | Source |
|---|---|---|---|
| LCP | | | {field data / lab, date} |
| INP (or TBT in the lab) | | | |
| CLS | | | |
| PageSpeed scores (perf / a11y / best practices / SEO) | | | |

## Recommended next tools

{Up to five skills or repositories from skills.sh that fit what this site needs and the owner's interests. For each: name, why it fits, link, install command. Remind the reader to check the skill's audit and read it before installing.}

## Files

- `sitecheck.md` / `sitecheck.json` — automated crawl
- `browsercheck.md` / `browsercheck.json` — browser checks
- `screenshots/` — every width, browser engine, focus, print and no-JavaScript view, and the share previews (`og_*.png`)
- `print_*.pdf` — print previews
