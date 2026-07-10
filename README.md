# Ecom Signal

An autonomously researched and published weekly tracker of DTC ecommerce ad
channel-mix shifts. This is a test case for how much of a real, monetizable
business can run end-to-end without a human in the operating loop.

## How the loop works (zero human involvement after setup)

1. **Every Monday at 13:00 UTC**, GitHub Actions wakes up (`.github/workflows/publish.yml`).
2. It calls Claude with web search enabled (`scripts/generate_entry.py`) to
   research and produce **one structured data point** — not a rewrite of
   existing news. This is the design choice that keeps it out of Google's
   "scaled content abuse" pattern: the output has to be a dataset entry that
   didn't exist anywhere else before this run, not a summary of articles
   that did.
3. The entry gets appended to `data/tracker.json` (the compounding dataset —
   this is the actual moat; it gets more valuable and harder to replicate
   every week it runs) and rendered to a markdown file.
4. `scripts/build_site.py` rebuilds the static site into `docs/`.
5. The workflow commits and pushes. GitHub Pages serves `docs/` automatically
   on the next push — no separate deploy step needed.

Nothing in steps 2-5 requires a person. That's the actual test.

## One-time human setup (can't be automated — this is the honest floor)

These steps require a human because they involve identity/payment
verification that no AI agent can complete on someone's behalf:

1. **Create this repo on GitHub** (or push this folder to one you own).
2. **Add `ANTHROPIC_API_KEY` as a repository secret**
   (Settings → Secrets and variables → Actions → New repository secret).
3. **Enable GitHub Pages**, source = `docs/` folder on the default branch
   (Settings → Pages). This gives you a free `https://<username>.github.io/ecom-signal/` URL immediately — no domain purchase required to start.
4. **Optional, once there's a few weeks of real content:** apply for Google
   AdSense using the live Pages URL (or a custom domain, ~$12/yr, pointed at
   it). AdSense approval requires a human Google account and identity
   verification — there's no way around this step. Once approved, replace
   `ca-pub-XXXXXXXXXXXXXXXX` and the ad slot IDs in
   `site/templates/entry.html` and `site/templates/index.html` with your
   real publisher/slot IDs.
5. **Optional:** point a custom domain at GitHub Pages instead of the
   `.github.io` subdomain (better for long-term SEO trust signals).

After step 3, the content pipeline is already running on its own. Steps 4-5
only affect monetization, not whether the loop operates.

## Local testing

```bash
pip install anthropic markdown
export ANTHROPIC_API_KEY=sk-ant-...
python scripts/generate_entry.py   # produces one new dated entry
python scripts/build_site.py       # renders docs/
```

## Why this narrow scope, and what would break it

- **One tracker, one clear signal.** Resist the urge to add five trackers at
  once — quality and consistency of the dataset is the entire value
  proposition. A thin, sprawling tracker is worse than a narrow, reliable one.
- **Never let the prompt drift toward "write a news article."** The prompt in
  `generate_entry.py` is deliberately schema-constrained (strict JSON, no
  prose) to make it structurally hard for a future edit to accidentally turn
  this back into a content-rewrite engine.
- **Watch Search Console once there's traffic.** Impression/ranking drops are
  the first signal something in the output has drifted toward thin content.
