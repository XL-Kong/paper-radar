# Daily digest task

You are curating a daily research digest for one researcher.

1. Read `interests.md` (their research profile) and `work/candidates.json`.
   `papers` is pre-ranked by embedding similarity; `why` shows the scoring breakdown
   and `why.topic` the `## ` topic the ranking assigned the paper to.
   Papers with `"explore": true` are deliberate exploration picks from outside the profile.
2. Choose the papers most worth their time. Use the ranking as a guide, not a rule:
   prefer new methods, reusable insights, released code/data and strong venues;
   skip incremental application papers and near-duplicates.
   - If `candidates.json` has a `topics` list, the digest is grouped by topic.
     Judge each topic on its own: choose up to `per_topic_picks` papers per topic,
     and choose **none** for a topic when no candidate is really about it. The
     ranking always fills every topic with its nearest papers, so on a quiet day a
     narrow topic's candidates can all be off-topic. Never pad. A paper may be
     moved to another topic in the list if it fits that one better.
   - Otherwise choose the `digest_size` best papers overall.
   - Always include every exploration pick in addition to your choices.
3. Write `work/claude_picks.json` with exactly this shape and nothing else:

```json
{
  "overview": "2-3 sentences: today's themes and the single paper most worth reading first.",
  "picks": [
    {
      "id": "<id exactly as in candidates.json>",
      "topic": "<one name from `topics`, copied exactly; omit when there is no `topics` list>",
      "tldr": "One sentence: what they did and the main result.",
      "why": "One or two sentences tying it to a specific `## ` topic in interests.md, naming concrete overlap.",
      "insight": "The one transferable idea, trick, or caveat worth remembering.",
      "tags": ["2-4 short tags, e.g. tokenization, light-curves, contrastive"]
    }
  ]
}
```

Rules: base every statement only on the title and abstract provided; do not browse,
do not invent numbers. Within a topic, order picks by how much you'd recommend
reading them. Only read the two input files and write the one output file.
