# Audit: GovTech Nepal repository

Date: 30 December 2026. Scope: whole repository, all files. Severity: Critical / High / Medium / Low.

## 1. GitHub repository structure

- Critical: No `LICENSE` file. The project says "open-source" but has no license, so reuse is unclear. Added MIT license. (Note: data and fonts keep their own terms: fonts are OFL.)
- High: No `.gitignore`. Python caches and editor files can be committed. Added.
- High: No `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`. Added.
- High: No `.github/` directory: no issue templates, no pull request template, no CI workflow, no Dependabot. Added templates and a build workflow.
- Medium: No tests for the build scripts or the front-end. The build pipeline is the only check. Added a CI job that runs the three build steps.
- Decision: keep the generated HTML files committed (GitHub Pages serves from the branch). CI verifies they rebuild cleanly. If the project later switches to Actions-based deploy, they can be gitignored.
- Low: No changelog or release notes.
- Low: Branch naming uses `freebuff/` prefixes in worktrees; not a repo issue.

## 2. README for general users

- High: Root `README.md` is 34 lines. It does not explain how to run the site, prerequisites, or where to find docs. Domain is now consistent (`govtechnepal.com`).
- Medium: No screenshots or demo link in the README.
- Medium: No badges (build status, license).
- Medium: `directory/README.md` is excellent but long; a short "start here" section would help.
- Low: Fonts and asset licenses are documented only inside `directory/README.md`.

## 3. Documentation for contributors and developers

- High: No developer setup guide. Dependencies (`fonttools`, `brotli`) are mentioned only inside a script docstring. Added to `CONTRIBUTING.md`.
- Medium: No architecture overview. `merge.py`, `build.py`, `units.py`, `reads.py` are large and undocumented at module level.
- Medium: No coding standards or linting config.
- Low: `METHOD.md` is thorough and good. Keep it.
- Low: No API or data schema document beyond the README table.

## 4. Contributors visible on the website

- High: The site shows no contributors. The footer credits "Niraj Bhusal" only, and the privacy page says "GovTech Nepal is an independent, open-source community project" with no names.
- Medium: No `CONTRIBUTORS.md` file. Added one with a link to the GitHub contributors graph.
- Medium: No all-contributors or similar automation.
- Fix applied: added a "Contributors" link in the footer of the directory pages, the landing page and the privacy page (via build scripts, then rebuilt).

## 5. Verification of facts

- Resolved: the project owner is `nirajbhusal` (this repository is a contributor fork). GitHub links to `https://github.com/nirajbhusal/GovTech` are correct and should stay.
- Resolved: canonical home page is `https://govtechnepal.com/`. Updated README, build scripts (SITE) and og:image to use it everywhere.
- High: Footer credits "Niraj Bhusal" while the repository owner is "ashokrimal". Verify the maintainer name.
- Medium: Landing page stats say 1307 offices in one build log line, but the directory lists 3317 total (1307 is the count of offices on the directory index page after filtering). Check that user-facing numbers are labelled clearly.
- Medium: `READ_ON` in `merge.py` is set to `2026-12-28` while the directory README says checked 28 and 29 December 2026 and `meta.read_on` is `2026-12-29`. Verify which date is correct for each data slice.
- Low: `SITE` in `build_landing.py` is marked "the landing page address NB gave on 28 Dec 2026", a note that should be removed once confirmed.

## 6. UI / UX flaws

- Fixed: mobile menu (hamburger) added; nav links collapse into a dropdown on small screens.
- Medium: No mobile hamburger menu at all.
- Medium: Sticky search bar (`position: sticky; top: 0`) can overlap content on small screens; test.
- Medium: The phone list table has many columns; on very small screens it relies on horizontal scroll. Acceptable, but add a hint.
- Medium: No "back to top" control on very long pages (5 MB of cards).
- Medium: No loading or skeleton states, but the page is static, so this is minor.
- Low: Color contrast of muted text on dark backgrounds should be checked with a tool.
- Low: No `lang` attribute switching for Nepali-only pages; `lang="ne"` is used on spans, good.
- Low: Poll is hidden when not every option has a real vote place. This is by design, but there is no explanation on the page.

## 7. Automations

- High: No CI/CD. Builds are run by hand. Added a GitHub Actions workflow that runs the three build steps.
- High: No automated tests. At minimum, a smoke test that the build scripts run and produce non-empty files.
- Medium: No linting or formatting checks for Python.
- Medium: No Dependabot. Added for GitHub Actions.
- Medium: No release or deploy automation. GitHub Pages deploys from the branch; document this.
- Low: No pre-commit hooks.

## 8. Security issues

- Fixed: CSP meta tag added to directory and landing pages.
- Medium: `poll.js` calls `innerHTML` with a value from the GitHub API. The value is a number (reaction count), checked with `typeof n === 'number'`, so risk is low, but it should use `textContent` to be safe.
- Low: No rate-limit handling for the GitHub API call in `poll.js` (60 requests per hour unauthenticated). If exceeded, counts are hidden; acceptable.
- Low: External links use `rel="noopener nofollow"` and `target="_blank"`, good.
- Low: Build scripts escape all values with `html.escape`, good.
- Low: No cookies, no tracking, no analytics on the site, good.
- Low: `.nojekyll` is present, good.
- Low: The extension privacy page claims "govtechnepal.com is hosted by GitHub"; verify.
- Info: No secrets found in the repository.

## 9. Recommended order

1. Fix the GitHub owner and domain facts (section 5).
2. Fix mobile navigation (section 6).
3. Add the license and community files (done).
4. Add CI (done).
5. Add contributors visibility (done, footer link).
6. Add CSP and harden poll.js.
7. Add tests.

## Notes

- Fixes applied in this audit: `.gitignore`, `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CONTRIBUTORS.md`, `.github/` templates and workflow, dependabot, and a Contributors link in the footer (rebuilt pages).
- Not applied (needs a decision): domain and GitHub owner, mobile menu, CSP, poll.js innerHTML. These are listed for the maintainers.
" instructions">
Comprehensive audit report.