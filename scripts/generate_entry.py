#!/usr/bin/env python3
"""
Ecom Signal - autonomous research + publish pipeline.

Runs on a schedule (via GitHub Actions). Each run:
  1. Calls Claude with web search enabled to research a defined tracked
     data point (NOT a news rewrite - a structured, repeatable signal).
  2. Appends the structured result to data/tracker.json (the running,
     compounding dataset that is the actual moat).
  3. Writes a new dated markdown entry for the site build step to render.

Design principle: this script must never just summarize/rewrite existing
articles. Every entry has to add a data point to the running tracker that
did not exist before this run. That's what keeps this out of Google's
"scaled content abuse" pattern - see planning notes in README.md.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import anthropic

REPO_ROOT = Path(__file__).resolve().parents[1]
TRACKER_PATH = REPO_ROOT / "data" / "tracker.json"
ENTRIES_DIR = REPO_ROOT / "site" / "entries"

# The specific, narrow signal this instance tracks. Keep this tightly
# scoped - one well-maintained tracker beats five shallow ones.
TRACKER_PROMPT = """
You are maintaining a running, structured dataset called the "DTC Ad Spend
Signal" - a weekly tracked estimate of major direct-to-consumer ecommerce
brands' advertising channel mix shifts (Meta vs. TikTok vs. CTV vs. Google),
sourced from publicly available ad transparency libraries and earnings
commentary.

Research this week's data using web search. Produce STRICT JSON only, no
prose outside the JSON, matching this schema:

{
  "week_of": "YYYY-MM-DD",
  "brands_tracked": [
    {
      "brand": "string",
      "notable_shift": "one sentence, specific, sourced",
      "channel_mix_estimate": {"meta": "pct or null", "tiktok": "pct or null", "ctv": "pct or null", "google": "pct or null"},
      "source_note": "what public source this estimate is grounded in"
    }
  ],
  "headline_takeaway": "2-3 sentences of original analysis - not a summary of any single article, a synthesis across the brands tracked this week"
}

Only include brands where you found genuine, specific signal via search this
week. Do not fabricate numbers - use "null" and a qualitative note if precise
figures aren't publicly available. Quality and accuracy over volume.
"""


def load_tracker() -> dict:
    if TRACKER_PATH.exists():
        return json.loads(TRACKER_PATH.read_text())
    return {"weeks": []}


def save_tracker(tracker: dict) -> None:
    TRACKER_PATH.parent.mkdir(parents=True, exist_ok=True)
    TRACKER_PATH.write_text(json.dumps(tracker, indent=2))


def run() -> dict:
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("ANTHROPIC_API_KEY not set - aborting run.", file=sys.stderr)
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": TRACKER_PROMPT}],
    )

    # Pull the final text block (after any tool-use turns) and parse JSON.
    text_blocks = [b.text for b in response.content if b.type == "text"]
    raw = "\n".join(text_blocks).strip()
    raw = raw.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    entry = json.loads(raw)
    return entry


def write_entry(entry: dict) -> Path:
    tracker = load_tracker()
    tracker["weeks"].append(entry)
    save_tracker(tracker)

    ENTRIES_DIR.mkdir(parents=True, exist_ok=True)
    slug = entry["week_of"]
    out_path = ENTRIES_DIR / f"{slug}.md"

    lines = [
        f"# DTC Ad Spend Signal — Week of {entry['week_of']}",
        "",
        f"*Published {datetime.now(timezone.utc).strftime('%Y-%m-%d')} — Ecom Signal*",
        "",
        "## This week's takeaway",
        "",
        entry["headline_takeaway"],
        "",
        "## Brands tracked this week",
        "",
    ]
    for b in entry["brands_tracked"]:
        mix = b["channel_mix_estimate"]
        lines.append(f"### {b['brand']}")
        lines.append(f"- **Shift:** {b['notable_shift']}")
        lines.append(
            f"- **Estimated mix:** Meta {mix.get('meta')} · TikTok {mix.get('tiktok')} · "
            f"CTV {mix.get('ctv')} · Google {mix.get('google')}"
        )
        lines.append(f"- **Source basis:** {b['source_note']}")
        lines.append("")

    out_path.write_text("\n".join(lines))
    print(f"Wrote {out_path}")
    return out_path


if __name__ == "__main__":
    entry = run()
    write_entry(entry)
