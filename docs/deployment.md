# Deployment — Foster Sponsor demo

Status: deployment package ready, locally verified (see §4). **Not yet deployed
to any host.** No account has been registered for this project and nothing has
been pushed to GitHub yet (push after the competition work is done, per the
user's instruction).

## 1. What the package is

`web/` is a **pure static site** — no server, no build step, no database, no
API keys, no backend. All matching runs in the visitor's browser (`match.js`);
stay-risk scores were pre-computed offline and ship as JSON.

### Package manifest (20 files, ~812 KB total)

| File | Size | Role |
|---|---|---|
| `index.html` | 8 KB | Entry page: questionnaire, detail, shelter, cost, model views |
| `404.html` | <1 KB | Not-found page (Cloudflare Pages serves it for unknown paths) |
| `styles.css` | 4 KB | All styling (no external fonts) |
| `app.js` | 12 KB | UI: load data, rank, detail, SIMULATED checkout, sponsor card |
| `match.js` | 4 KB | 8-dimension matching formula (JS twin of `src/matching.py`) |
| `data-notice.md` | 3 KB | Data notice (linked from the Model view) |
| `public/data/pets.json` | 132 KB | 120 **synthetic** demo pets, pre-scored (no real competition records) |
| `public/data/metrics.json` | 4 KB | **Real** aggregate model metrics only (n=14,993, no pet records) |
| `public/data/cost.json` | 4 KB | Cost model + fundraising sensitivity (assumptions labelled) |
| `public/images/*.jpg` (10) | 632 KB | Unsplash illustration photos, downloaded once, served locally |
| `public/images/placeholder.svg` | <1 KB | Fallback if a local image ever fails to load |

### Self-containment check (2026-12-31)

- No external CSS/JS/fonts/CDN of any kind. The only absolute URL in the
  whole `web/` tree is the footer link to the GitHub repository — a plain
  hyperlink, not a loaded resource.
- No image is loaded from an external host. All 120 `photo_url` values in
  `pets.json` are `public/images/<id>.jpg`; every file exists and is a valid
  JPEG. Both `<img>` tags carry `onerror` fallback to `placeholder.svg`.
- Every photo is labelled in the UI: "Photo is an illustration, not the real
  pet. 示意图，非真实待领养宠物。"
- No real competition data in the package: `grep` confirms no `RescuerID` /
  `PetID` records in `web/` (the only `AdoptionSpeed` mention is the model
  definition text "P(AdoptionSpeed ≥ 3)" in `index.html`); `data/real/` is
  git-ignored and is **not** part of the deployment package.
- Paths are all relative (`public/data/...`, `public/images/...`), so the site
  works from any base path on either host below.

## 2. Route A (recommended): Cloudflare Pages

Why first: static requests are free and unlimited on the free plan, there is
no sleep/idle shutdown, and the demo must stay online from submission
(2027-02-28) through judging (~2027-04-30) with zero maintenance.

### Accounts / prerequisites

- A **Cloudflare account** (free; no card required for the free plan).
  Not yet created for this project.
- Node.js (only if using the CLI route; the dashboard route needs no tooling).
- The `web/` folder as-is. No build command, no environment variables.

### Deploy — dashboard (no CLI, ~5 minutes)

1. Sign in at dash.cloudflare.com → **Workers & Pages** → **Create** →
   **Pages** → **Upload assets** (Direct Upload — do **not** choose "Connect
   to Git" for this project, because the repo is not pushed yet and a Direct
   Upload project cannot be switched to Git later).
2. Project name: `foster-sponsor` (gives `https://foster-sponsor.pages.dev`).
   If taken, use `petfinder-foster-sponsor`.
3. Drag the whole `web/` folder (or a zip of its contents) into the upload
   area. 20 files, ~812 KB — well under the 1,000-file dashboard cap and the
   25 MiB per-file limit.
4. Deploy. Open `https://foster-sponsor.pages.dev` and run the §4 checklist.
5. Keep the production URL: this is the demo URL for the Kaggle Writeup.

### Deploy — CLI (repeatable updates)

```bash
npx wrangler login            # one-time: authorises your Cloudflare account in the browser
npx wrangler pages project create foster-sponsor --production-branch main   # first time only
npx wrangler pages deploy web --project-name=foster-sponsor --branch=main --commit-dirty=true
```

Every later update is just the last command. Each deploy gets its own
preview URL; deploying to the production branch updates `*.pages.dev`.

### Free-plan limits that matter (Cloudflare published limits, checked 2026-12-31)

- Static requests: **free, unlimited**; bandwidth unlimited.
- 20,000 files per site; 25 MiB max per file; 500 builds/month (Direct Upload
  runs no build, so this does not apply).
- No sleep: a static Pages site does not idle-shutdown. No keep-alive ping
  is needed or wanted.

## 3. Route B (backup): Hugging Face Static Space

Why backup: also free and also never sleeps (static Spaces are served
directly without running on compute, so unlike Gradio/Docker Spaces they
never require a paid plan and have no 48-hour idle sleep).

### Accounts / prerequisites

- A **Hugging Face account** (free). Not yet created/confirmed for this
  project. The Space must be **Public** (the demo URL goes in the Writeup).
- No build step. Do **not** set `app_build_command` (it requires billing).

### Deploy

1. huggingface.co → **New Space** → owner = your username, name e.g.
   `foster-sponsor`, SDK = **Static**, visibility **Public**, licence MIT.
2. Upload the contents of `web/` (Files → Add file / Upload files), or push
   the same folder with git to `https://huggingface.co/spaces/<you>/foster-sponsor`.
3. The Space needs a `README.md` at its root with frontmatter:
   ```yaml
   ---
   title: Foster Sponsor
   emoji: 🐾
   colorFrom: blue
   colorTo: green
   sdk: static
   app_file: index.html
   pinned: false
   ---
   ```
   (Keep this README **inside the Space only** — it is Space metadata, not
   the project's README.md. Do not overwrite the project README.)
4. Live at `https://huggingface.co/spaces/<you>/foster-sponsor`
   (served at `https://<you>-foster-sponsor.hf.space`).

### Notes

- Static Spaces resolve `/` to `index.html`; all our asset paths are
  relative, so nothing needs changing.
- `data-notice.md` is served as a plain file at `/data-notice.md` — fine.
- Do not use a Gradio/Streamlit Space for this demo: compute Spaces sleep
  after 48 h idle on the free tier and (as of late 2026) creating one can
  require a PRO plan. The static route avoids both problems.

## 4. Local verification (2026-12-31, this machine)

```bash
cd web && python3 -m http.server 8123
# then: curl each asset (all HTTP 200 — see STATUS.md for the full list)
```

- All 20 files return HTTP 200 from `python -m http.server`, including all
  10 local images, `placeholder.svg`, `data-notice.md` and `404.html` (an
  unknown path correctly returns 404).
- Full user flow exercised in Node with a DOM stub against the real
  `pets.json`/`metrics.json`/`cost.json` served locally: questionnaire →
  ranked matches → pet detail (risk, reasons, funding split) → SIMULATED
  checkout → sponsor card → shelter view (sorted by stay risk) → cost page
  → model page. All steps produced output; no step threw.
- `pytest`: 11 passed (re-run after the photo changes).
- No Unsplash URL is loaded anywhere: the word "Unsplash" appears only as
  attribution prose in `data-notice.md`. The only "http" strings left are
  ICC-profile bytes inside the JPEGs and the GitHub footer link (a plain
  hyperlink, loaded only if clicked).

## 5. What is still missing before the demo can go live

1. **A Cloudflare account** (Route A) or **Hugging Face account** (Route B)
   — neither has been created; creating one is the user's decision (free,
   email sign-up). No account, token or payment method exists in this repo.
2. **Project name choice**: `foster-sponsor` (first choice) or
   `petfinder-foster-sponsor` if taken.
3. **The deployed URL**, once live, must be pasted into the Kaggle Writeup,
   the GitHub README and the demo video end card — and re-checked from an
   incognito window.
4. **After deployment**: run the §4 checklist against the live URL (not just
   localhost), confirm the site loads with no external requests (browser
   DevTools → Network, filter to non-local origins: expect none except the
   GitHub link, which is only followed on click), and leave the deployment
   alone — do not delete or rename the project before ~2027-04-30.
