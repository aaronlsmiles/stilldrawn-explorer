# Redeploy

## Preview (private; for gates such as G4)

```bash
tools/deploy-preview.sh
```

It runs `tools/stage-preview.sh` (checks the media host answers a ranged clip request with 206, builds the app against the contract's `media_base`, and stages `deploy/preview/` with the app and its data only), links `deploy/preview` to the project `stilldrawn-explorer` on the personal Hobby team once, and deploys a preview. It deploys with `--target=preview`: without it, the first deploy of a new project went to production and was aliased to the public `<project>.vercel.app` (28 Oct; alias removed). Never `--prod`, never an alias, never the company team.

Needs two gitignored files:
- `~/projects/studio/tools/stilldrawn-explorer.env.op` (in the hub: files with 1Password references never sit in a prototype repo): `VERCEL_TOKEN=` followed by the 1Password secret reference the rating study's REDEPLOY.md uses (vault and item IDs). Never a raw value, never `--token`.
- `.env.local` at this repo's root: `VERCEL_SCOPE=` the personal team's slug.

The preview URL is behind Vercel's deployment protection: only the team's logged-in members can open it.

### What the staged folder holds (`deploy/preview/`)

| Path | What |
|---|---|
| `public/` | the built app (`web/dist`), including `data/blindpanel/stilldrawn/{study,reveal}.json` |
| `api/` | `submit.ts`, `tally.ts`, `keepwarm.ts` and `_lib.ts` from `web/api/` (tests excluded) |
| `package.json`, `package-lock.json`, `vendor/blindpanel-<v>.tgz` | Vercel runs `npm install` here and builds the functions against the vendored kit |
| `vercel.json` | SPA rewrite (except `api/`, `assets/`, `data/`, `favicon`), the study shipped with each function, a daily cron for `/api/keepwarm`, `noindex` |

`tools/check-stage.mjs` checks this layout at the end of every stage. Vercel Cron calls **production** deployments only, so on a preview `/api/keepwarm` is called by hand with `Authorization: Bearer $CRON_SECRET`.

### The kit (blindpanel)

```bash
tools/vendor-blindpanel.sh      # needs ../blindpanel at a clean commit
```

It builds and packs the kit, builds the StillDrawn study into `web/public/data/blindpanel/stilldrawn/`, writes `web/vendor/blindpanel.lock.json` (version, tag, commit, sha256 of the tarball and the study files) and reinstalls the tarball in `web/`. A unit test holds the lock, the tarball and the study files together.

### Environment variables (Vercel project, preview environment)

`SUPABASE_URL`, `SUPABASE_SECRET_KEY` (the `sb_secret_…` key; server only) and `CRON_SECRET`. Each value is piped from `op read` into `vercel env add <NAME> preview`, never typed or echoed. Production gets the same three at G5.

## Masked-drift results (Phases 6 and 12)

`/tax/masked` is dark until the release has published A9's outputs. It needs `web/public/data/v1/masked.json` and `index.json` with `masked: true`; until both exist the route says "not published yet" and links to it do not show. The committed `index.json` has `masked: false`, and the synthetic fixtures under `web/src/views/Tax/__fixtures__/` never ship.

After the results are public (A9's `analysis/out/a9_masked_drift.json` and `a9_adherence.json` on the release's `origin/main`), and again when the second rater's ratings land:

```bash
STILLDRAWN_ROOT=~/projects/stilldrawn tools/refresh-masked.sh
```

It refuses a release checkout that is dirty or not at `origin/main`, exports `masked.json` (a re-shape, no statistic computed), sets `index.masked`, runs the pipeline tests and the web tests, and prints a diff of what the page will say (verdicts, rho, p, s and its interval) against the previous file. Rehearse it any time with `STILLDRAWN_ROOT=pipeline/tests/fixtures/masked/release tools/refresh-masked.sh --allow-fixture`, which builds into a scratch folder and never touches `web/public/data/v1`.

A plain `stilldrawn_web.export` never builds `masked.json`: it keeps an existing file and its `index.masked` as they are (no file, flag false), and `tools/check-stage.mjs` refuses any staged `masked.json` that is synthetic or carries the fixture mark.

What to read in the diff: the Test 1 state (`pending`, `two-rater`, `fallback`; a `fallback` with R7's late files keeps R7's ratings and kappa, labelled author-rated, still with no verdict) and its verdict, the Test 2 verdict, and each figure that moved. The facts tests (`maskedFacts.test.ts`) fail on any figure in `MASKED-DRIFT.md` that `masked.json` no longer holds, and on a placeholder write-up while `index.masked` is true. Then update `MASKED-DRIFT.md` and the thesis sentence, run `cd web && npm run e2e`, preview, and wait for Aaron's word.

`tools/check-stage.mjs` refuses a staged `masked.json` that is synthetic, or one that disagrees with `index.masked`, in a preview and in production.

## Media (R2)

```bash
cd pipeline
op run --env-file=$HOME/projects/studio/tools/stilldrawn-r2.env.op -- uv run python -m stilldrawn_web.media upload
uv run python -m stilldrawn_web.media verify
```

Uploads everything under `pipeline/out/media` (run `uv run python -m stilldrawn_web.media` first) to `stilldrawn-media/stilldrawn/v1.0.0/` with `Cache-Control: public, max-age=31536000, immutable`, the content type and each object's sha256 as metadata, plus `robots.txt` (AI crawlers disallowed) at the bucket root. Clips are hashed against `CLIP-HASHES.csv` first; any mismatch stops the run before anything is sent. Re-runs skip objects whose size and hash match. The R2 key is object read/write on this bucket only; it cannot change bucket settings (CORS is not needed: the player loads media without `crossOrigin`).

## Production (gate G5: every step needs Aaron's word at the time)

Public. `tools/stage-preview.sh production` stages `deploy/production/`: the same layout as a preview, without the noindex header (`check-stage.mjs` demands noindex on a preview and forbids it in production).

1. **Env vars, production environment:** `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `CRON_SECRET`. Each value is piped from `op read` into `vercel env add <NAME> production`, as for the preview; never typed or echoed.
   - **Shared with Ink Under Motion (30 Nov 2026):** the public rating at inkundermotion.studionephele.com (Vercel project `inkundermotion-rate`) stores its submissions in this Supabase project's `blindpanel` schema and uses the same `SUPABASE_URL`, `SUPABASE_SECRET_KEY` and `CRON_SECRET`. Rotating either secret means updating both Vercel projects, or the other one stops saving answers without warning. The insert caps (500 a day, 20,000 in all) are database-wide, so the two studies share them.
2. **Domain:** `vercel domains add stilldrawn.studionephele.com stilldrawn-explorer --scope "$VERCEL_SCOPE"`, then in Cloudflare (Aaron) a CNAME `stilldrawn` → `cname.vercel-dns.com`, DNS only (grey cloud), so Vercel issues the certificate.
3. **Deploy:** `G5_GO_LIVE=yes tools/deploy-production.sh` (it refuses without the variable). Vercel registers the daily cron from `vercel.json` on production deploys only.
4. **Aliases:** a production deploy also gets Vercel's default `stilldrawn-explorer.vercel.app`, which is public. Share only `stilldrawn.studionephele.com`.
5. **Check, live:**
   - `curl -sIL https://stilldrawn.studionephele.com` → 200, and no `x-robots-tag`; `/about` and `/og.png` → 200
   - a ranged GET of one clip on the media host → 206, and its sha256 matches `CLIP-HASHES.csv`
   - `curl -sI https://stilldrawn.studionephele.com/api/tally` → 200 with `s-maxage`
   - Lighthouse (`tools/lighthouse-preview.mjs` against the public URL; no bypass cookie needed)
