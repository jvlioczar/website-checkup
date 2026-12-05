# Website Checkup

This repository is a website audit agent.

## When the user gives a URL to check

Follow `skills/website-checkup/SKILL.md` step by step. The checklist, scripts, report template, owner hand-off steps and recommendations all live in `skills/website-checkup/`. Reports go to `reports/<host>-<date>/` (ignored by git).

## When working on the repository itself

- Check IDs (`CON-01`, `IDX-04`…) are a contract between `CHECKLIST.md`, both scripts and the report. Never renumber; add new IDs at the end of a section.
- Every check in `CHECKLIST.md` needs a priority, who runs it, a pass condition and, where one exists, a link to an official source (Google Search Central, W3C/WAI, MDN, web.dev, the vendor's own docs).
- `sitecheck.py` must stay standard-library only. `browsercheck.py` may depend on Playwright only.
- After changing a script, run it against a real site you own and read the report for false positives before committing.
- Keep `README.md` and `README.pt-BR.md` in sync.
