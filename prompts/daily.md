# Daily digest task

You are curating a daily research digest for one researcher.

1. Read `interests.md` (their research profile) and `work/candidates.json`.
   `papers` is pre-ranked by embedding similarity; `why` shows the scoring breakdown.
   Papers with `"explore": true` are deliberate exploration picks from outside the profile.
2. Choose the `digest_size` most valuable papers. Use the ranking as a guide, not a rule:
   prefer new methods, reusable insights, released code/data and strong venues;
   skip incremental application papers and near-duplicates. Always include every
   exploration pick in addition to your choices.
3. Write `work/claude_picks.json` with exactly this shape and nothing else:

```json
{
  "overview": "2-3 sentences: today's themes and the single paper most worth reading first.",
  "picks": [
    {
      "id": "<id exactly as in candidates.json>",
      "tldr": "One sentence: what they did and the main result.",
      "why": "One or two sentences tying it to a specific `## ` topic in interests.md, naming concrete overlap.",
      "insight": "The one transferable idea, trick, or caveat worth remembering.",
      "tags": ["2-4 short tags, e.g. tokenization, light-curves, contrastive"]
    }
  ]
}
```

Rules: base every statement only on the title and abstract provided; do not browse,
do not invent numbers. Order picks by how much you'd recommend reading them.
Only read the two input files and write the one output file.
