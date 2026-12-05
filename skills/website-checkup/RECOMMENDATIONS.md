# Recommended skills and repositories

At the end of a check, suggest up to five of these, chosen by **what the site needs** (failed sections) and **what the owner cares about** (their interests). Source: [skills.sh](https://www.skills.sh), the open directory of agent skills. List compiled on 2026-12-05; the catalog changes, so open each page to confirm it still exists before recommending it, and search skills.sh for newer options.

## How to install

```bash
# a whole repository of skills
npx skills add <owner>/<repo>

# one skill from a repository
npx skills add https://github.com/<owner>/<repo> --skill <skill-name>
```

Skill pages follow `https://www.skills.sh/<owner>/<repo>/<skill-name>`. Before installing, read the skill's `SKILL.md` and look at its security audit on [skills.sh/audits](https://www.skills.sh/audits): a skill can run code on your machine.

## By need or interest

### SEO and search visibility
| Skill | Why | Page |
|---|---|---|
| `seo-audit` (coreyhaines31/marketingskills) | Deeper technical and on-page SEO audit with a prioritised action plan; pairs well with failures in sections 4 and 5. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/seo-audit) |
| `schema-markup` (coreyhaines31/marketingskills) | Writing structured data for rich results and AI search; for SEO-05 and SEO-06. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/schema-markup) |
| `programmatic-seo` (coreyhaines31/marketingskills) | Large page programs done with quality; only for sites that really need many similar pages (see CON-07). | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/programmatic-seo) |

### GEO / AI search
| Skill | Why | Page |
|---|---|---|
| `ai-seo` (coreyhaines31/marketingskills) | Optimising content for AI Overviews, Perplexity and answer engines; for section 6. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/ai-seo) |

### Design and interface quality
| Skill | Why | Page |
|---|---|---|
| `frontend-design` (anthropics/skills) | Frontend design patterns and visual polish; for weak layouts in CON-05 or CMP-01. | [skills.sh](https://www.skills.sh/anthropics/skills/frontend-design) |
| `web-design-guidelines` (vercel-labs/agent-skills) | Vercel's interface guidelines: spacing, typography, interaction and accessibility. | [skills.sh](https://www.skills.sh/vercel-labs/agent-skills/web-design-guidelines) |
| `design-taste-frontend` (leonxlnx/taste-skill) | Opinionated design taste with explicit reasoning; for sites that look generic or templated. | [skills.sh](https://www.skills.sh/leonxlnx/taste-skill/design-taste-frontend) |
| `ui-taste` (uizze.sh) | Anti-"UI slop" playbooks for building and polishing interfaces. | [skills.sh](https://www.skills.sh/site/uizze.sh/ui-taste) |
| `ui-ux-pro-max` (nextlevelbuilder/ui-ux-pro-max-skill) | UI/UX patterns for complex interfaces and interactions. | [skills.sh](https://www.skills.sh/nextlevelbuilder/ui-ux-pro-max-skill/ui-ux-pro-max) |
| `critique`, `polish` (pbakaus/impeccable) | Structured design critique and a polishing pass. | [skills.sh](https://www.skills.sh/pbakaus/impeccable/critique) |
| `extract-design-system` (arvindrk/extract-design-system) | Pulls tokens, components and patterns out of an existing codebase; useful before a redesign. | [skills.sh](https://www.skills.sh/arvindrk/extract-design-system/extract-design-system) |

### Copy, content and marketing (all from coreyhaines31/marketingskills)
| Skill | Why | Page |
|---|---|---|
| `copywriting` | Headlines, landing pages, email and ads; for weak or unclear copy found in section 1. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/copywriting) |
| `content-strategy` | Topic planning and editorial calendars; for thin sites or blogs (CON-02, GEO-03). | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/content-strategy) |
| `page-cro` | Conversion review of landing and product pages; for business sites with forms or sales. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/page-cro) |
| `social-content`, `launch-strategy`, `email-sequence`, `paid-ads` | Launch and promotion once the site is ready. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills) |

### Analytics
| Skill | Why | Page |
|---|---|---|
| `analytics-tracking` (coreyhaines31/marketingskills) | Event tracking plans, GA4 setup and attribution; for ANL-01 to ANL-05. | [skills.sh](https://www.skills.sh/coreyhaines31/marketingskills/analytics-tracking) |

### Testing in real browsers
| Skill | Why | Page |
|---|---|---|
| `webapp-testing` (anthropics/skills) | Testing patterns for web apps, unit to end-to-end. | [skills.sh](https://www.skills.sh/anthropics/skills/webapp-testing) |
| `playwright-cli` (microsoft/playwright-cli) | Drive a live browser through the Playwright CLI to record and replay interactions; extends `browsercheck.py`. | [skills.sh](https://www.skills.sh/microsoft/playwright-cli/playwright-cli) |
| `playwright-best-practices` (currents-dev/playwright-best-practices-skill) | Selectors, fixtures and CI for a permanent test suite. | [skills.sh](https://www.skills.sh/currents-dev/playwright-best-practices-skill/playwright-best-practices) |
| `agent-browser` (vercel-labs/agent-browser) | Browser automation for agents. | [skills.sh](https://www.skills.sh/vercel-labs/agent-browser/agent-browser) |

### Cleaner code (sites with their own source code)
| Skill | Why | Page |
|---|---|---|
| `untangle-codebase` (caldoai/skills) | A whole-codebase refactor: finds duplicated logic, hidden dependencies and dead code, redesigns, then fixes and checks until done. Suggest it when the owner has the site's source code (not a hosted builder like Wix or Squarespace) and the audit points to code problems: many HTML errors (MKP-01), JavaScript errors (MKP-03), repeated markup or unused CSS/JS (PERF-06), or a site the owner keeps changing with agents. It only starts when the user types `/untangle-codebase`, and it changes a lot of files: run it on a separate branch, after the launch blockers are fixed, then run Website Checkup again. | [skills.sh](https://www.skills.sh/caldoai/skills/untangle-codebase) |

### React and Next.js sites
| Skill | Why | Page |
|---|---|---|
| `vercel-react-best-practices` (vercel-labs/agent-skills) | 69 prioritised React performance rules; for poor INP or heavy JavaScript (PERF-02, PERF-06). | [skills.sh](https://www.skills.sh/vercel-labs/agent-skills/vercel-react-best-practices) |
| `next-best-practices` (vercel-labs/next-skills) | Next.js conventions, server components, data and metadata; for IDX-01 problems in Next.js. | [skills.sh](https://www.skills.sh/vercel-labs/next-skills/next-best-practices) |
| `next-cache-components` (vercel-labs/next-skills) | Caching and partial prerendering in Next.js; for slow LCP. | [skills.sh](https://www.skills.sh/vercel-labs/next-skills/next-cache-components) |
| `shadcn` (shadcn-ui/ui) | shadcn/ui components with Tailwind. | [skills.sh](https://www.skills.sh/shadcn-ui/ui/shadcn) |

## Gaps on skills.sh (as of 2026-12-05)

No dedicated skill was found for accessibility audits, website security, WordPress or Vue. For those, search skills.sh again, and point the owner to the free tools in `CHECKLIST.md` (WAVE, axe, Mozilla HTTP Observatory, the WordPress hardening guide).
