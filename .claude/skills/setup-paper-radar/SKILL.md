---
name: setup-paper-radar
description: Set up or retune this paper-radar repository for one researcher. Interviews them about their field, writes interests.md and config.yaml, adds seed papers, adjusts the schedule, and walks them through the GitHub secrets and settings until the first digest issue arrives. Use when someone has just created a copy of this repo, or asks to change what the radar tracks.
---

# Set up paper radar

You are configuring this repository for one researcher. The code under `radar/`
and the prompts under `prompts/` are generic: change only the files named here
unless they ask for more.

How it works (explain briefly if they ask): each weekday a GitHub Action reads
the day's arXiv announcement (and optionally NASA ADS journals), ranks new
papers by SPECTER2 embedding similarity to the topics in `interests.md` and to
papers they liked, has Claude pick and summarize the best few of each topic,
and opens a GitHub issue with one section per topic. Ticking 👍/👎 boxes in the issue trains the ranking. A weekly
job proposes `interests.md` edits as a pull request.

Work through the steps in order. Ask the questions of a step together, in one
message, and wait for the answers. If they already gave something (a pasted
CV, a paper list, a lab web page), use it instead of asking again.

## 1. Interview

Ask:
1. Their field and the 2–5 research topics they want to follow. For each topic,
   the specific methods, model names, datasets, instruments or phrases that
   mark a paper as relevant, and what they want to avoid.
2. Venues they trust most (conferences, journals, workshops).
3. A few papers they consider spot-on: arXiv ids or links (3–10 is ideal).
4. Their time zone and when they want the digest (default: early morning on
   weekdays).
5. Whether they want refereed astronomy/physics journals from NASA ADS
   (needs a free ADS token; skip for other fields).

## 2. Write `interests.md`

Replace the example profile. Keep the intro paragraph at the top and drop the
`<!-- EXAMPLE PROFILE ... -->` comment. Then:

- One `## ` section per topic, each one dense paragraph (60–120 words). This
  text is embedded, so concrete terms rank far better than general
  descriptions: name the methods, models, datasets, surveys and phrases they
  gave you. Don't pad with words like "novel" or "state-of-the-art".
- Keep topics distinct. Two sections that read alike split their weight.
- End with a `## Preferences` section: preferred venues and paper types, and
  what to skip. It is not embedded; Claude reads it when choosing papers.

Show them the draft and revise it until they are happy.

## 3. Edit `config.yaml`

- `arxiv.full_categories`: small categories where they want every paper.
  Categories with more than about 100 new papers a day (most `cs.*` ones, such
  as cs.LG, cs.CV, cs.CL and cs.AI) belong in `filtered_categories` instead.
- `arxiv.filtered_categories` and `arxiv.filter_phrases`: large categories,
  kept only when the title or abstract contains a phrase (whole word,
  case-insensitive, plural allowed). Choose phrases that are specific enough;
  "learning" alone keeps almost everything. Either list may be empty.
- Check category codes against https://arxiv.org/category_taxonomy; never
  invent one. A wrong code returns an empty feed rather than an error.
- `ads`: delete the whole section unless they work in astronomy or physics
  and want it. If kept, set `journals` (ADS bibstems such as ApJ, MNRAS, A&A,
  PhRvD) and `query_terms`.
- `venue_tiers`: put their trusted venues in the 1.0, 0.8 and 0.6 tiers.
  Matching is a case-insensitive substring match on the venue string, so add
  both short and long names (e.g. `MNRAS` and `Monthly Notices`).
- Leave `weights`, `embedding_model` and the other numbers alone unless they
  ask. The settings people commonly change are `per_topic_picks` (default 2:
  the most papers shown per topic) and, for a single ranked list instead of one
  section per topic, `group_by_topic: false` with `digest_size` (default 8).

## 4. Seed papers

Append their papers' arXiv ids (bare, like `1706.03762`, no version suffix)
to `state/seed_ids.txt`, one per line. The next run fetches their abstracts
and treats them as strong likes. If they keep PDFs named by arXiv id in a
folder, `scripts/sync_local_papers.sh <folder>` adds those ids too.

## 5. Schedule

Cron in `.github/workflows/*.yml` is in UTC. arXiv announces new papers at
20:00 US Eastern, Sunday to Thursday: 00:00 UTC in summer, 01:00 UTC in
winter. Each run reads the latest announcement, so the daily job must start
after it and before the next one: days `1-5`, hour between 02 and about 20
UTC. The default `17 2 * * 1-5` is the earliest safe time. Convert their
preferred local time to UTC; if it falls outside that window, pick the
nearest time inside it and tell them. Use a minute other than 0: GitHub
starts scheduled jobs late, often by hours at busy times, and the top of the
hour is the busiest. A late start is harmless as long as it lands before the
next announcement.

## 6. Secrets and repository settings

Never ask them to paste a secret into the chat. They enter secrets
themselves, either on GitHub (Settings → Secrets and variables → Actions →
New repository secret) or with `gh secret set NAME`, which prompts for the
value.

| Secret | Needed? | How to get it |
| --- | --- | --- |
| `CLAUDE_CODE_OAUTH_TOKEN` | Recommended (or the API key) | Run `claude setup-token` on their own machine; uses a Claude Pro/Max subscription |
| `ANTHROPIC_API_KEY` | Alternative to the token | console.anthropic.com → API keys; pay-per-use |
| `ADS_API_TOKEN` | Only if `ads:` is kept | ui.adsabs.harvard.edu → Account → Settings → API Token |

Without a Claude secret the radar still works: it ranks by embeddings only and
shows abstract snippets instead of summaries.

Then have them check, under Settings → Actions → General:
- Actions are allowed for the repository, and the Actions tab shows the
  three workflows (enable them there if GitHub asks).
- Workflow permissions: "Allow GitHub Actions to create and approve pull
  requests" is ticked; without it the weekly job cannot open its PR.

Digest issues @-mention the repository owner. For them to arrive as email,
GitHub notification email must be on for "Participating" (Settings →
Notifications on github.com).

## 7. Commit and first run

1. Show a short summary of the changes, then commit them, with a message such
   as "Configure paper radar", and push (ask first if you have not been told
   you may push).
2. Have them run **Diagnostics** from the Actions tab (tick "email test") to
   check the secrets and notification email, then **Daily paper radar** with
   "Run workflow". The first run downloads the embedding model and takes a few
   minutes; later runs usually take 2–7 minutes.
3. When the issue appears, ask whether the picks look right. If not, sharpen
   `interests.md` (most problems come from vague topic text) or the arXiv
   filters, and run it again.

If a run fails, read its log with `gh run view --log-failed` when `gh` is
available, or ask them to paste the failing step's output.
