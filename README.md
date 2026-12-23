# 📡 Paper radar

A personal daily paper digest that runs entirely on GitHub Actions. Every
weekday it reads the new arXiv announcement (plus refereed journals from NASA
ADS, if you work in astronomy), ranks the papers against your research profile,
has Claude pick and summarize the few worth your time, and opens a GitHub issue
that lands in your inbox. Tick 👍 / 👎 in the issue and tomorrow's ranking
learns from it.

No server, no database: state lives in the repo as small JSON files.

```
arXiv RSS + NASA ADS (optional)
        │  new papers, deduplicated against everything already seen
        ▼
SPECTER2 ranking ── your topics, 👍 papers, 👎 papers, venue tiers
        │  best 8 of each topic + 2 random "exploration" picks
        ▼
Claude picks up to 2 per topic and writes TL;DR / why it matters / key insight
        │
        ▼
GitHub issue in your inbox ── tick 👍 / 👎 ── feeds tomorrow's ranking
```

## What a digest looks like

> **3. [Paper title](https://arxiv.org/abs/…)**
> <sub>A. Author, B. Author et al. · NeurIPS · score 1.84 · best topic: Simulation-based inference</sub> `sbi` `flows`
>
> **TL;DR** What they did and the main result, in one sentence.
>
> **Why it matters to you** Ties the paper to a specific topic in your profile.
>
> **Key insight** The one transferable idea, trick or caveat.
>
> - [ ] 👍 more like this
> - [ ] 👎 less like this

Each digest also includes two **exploration picks**, random papers from further
down the ranking, so the profile doesn't narrow into a filter bubble.

## How it works

| When | Workflow | What happens |
| --- | --- | --- |
| Mon–Fri | **Daily paper radar** | Fetch → rank → Claude picks → issue. Commits `state/` and `digests/`. Closes digests older than 7 days. |
| Saturday | **Weekly interests update** | Reads the week's 👍/👎, and Claude proposes `interests.md` edits as a pull request. Merge to accept, close to reject. |
| On demand | **Diagnostics** | Checks the ADS and Claude secrets; optionally opens a test issue to check that notification email works. |

**Ranking.** Each paper's title and abstract is embedded with
[SPECTER2](https://huggingface.co/allenai/specter2_base). Its score combines
similarity to your best-matching topic in `interests.md`, similarity to papers
you liked (decaying with a 60-day half-life), a penalty for resembling papers
you disliked, and a bonus for venues you rank highly. All weights are in
`config.yaml`.

**Grouped by topic.** With two or more topics in `interests.md`, every paper is
assigned to the topic it stands out in, each topic is ranked separately, and the
digest has one section per topic. A field with three relevant papers a week then
gets its place beside a field with thirty a day. Claude leaves a topic out when
nothing that day is really about it, and the digest says so in one line. Set
`group_by_topic: false` in `config.yaml` for a single ranked list.

**Claude is optional.** Without a Claude secret, or when the Claude step fails
or hits a usage limit, the digest still arrives, ranked by embeddings alone and
showing abstract snippets.

## Set up your own

1. Click **Use this template → Create a new repository**. Make it **private**
   if you'd rather keep your interests and likes to yourself (see
   [Privacy](#privacy)).
2. Configure it for your field. Either:
   - **With Claude Code** (recommended): clone your new repo, run `claude` in it
     and type `/setup-paper-radar`. Claude asks about your research, writes
     `interests.md` and `config.yaml`, adds your seed papers, sets the
     schedule, and walks you through the secrets below.
   - **By hand**: edit the files described in [Customize](#customize).
3. Add repository secrets under *Settings → Secrets and variables → Actions*:

   | Secret | Needed? | Where to get it |
   | --- | --- | --- |
   | `CLAUDE_CODE_OAUTH_TOKEN` | Recommended | Run `claude setup-token` (uses your Claude Pro/Max subscription) |
   | `ANTHROPIC_API_KEY` | Alternative to the token | [console.anthropic.com](https://console.anthropic.com) (pay per use) |
   | `ADS_API_TOKEN` | Astronomy only | [ADS](https://ui.adsabs.harvard.edu) → Account → Settings → API Token |

4. Under *Settings → Actions → General → Workflow permissions*, tick **Allow
   GitHub Actions to create and approve pull requests**. The weekly job needs
   it to open its PR.
5. In the **Actions** tab, run **Diagnostics** with "email test" ticked, then
   run **Daily paper radar**. The first run downloads the model and takes a few
   minutes.

Issues @-mention you, so they reach your inbox as long as GitHub email
notifications for *Participating* are on.

## Customize

| File | What to change |
| --- | --- |
| `interests.md` | Your research profile. Each `## ` section is a topic and is embedded for ranking, so write one dense paragraph full of concrete methods, models, datasets and phrases. `## Preferences` is read by Claude only. |
| `config.yaml` | arXiv categories (`full_categories` takes everything; `filtered_categories` keeps papers that match `filter_phrases`), ADS journals and query (delete the `ads:` section outside astronomy), venue tiers, ranking weights, grouping by topic and digest size. |
| `state/seed_ids.txt` | arXiv ids of papers you love, one per line. They count as strong likes from day one. `scripts/sync_local_papers.sh ~/Papers` adds the ids of PDFs named like `1706.03762v2.pdf`. |
| `.github/workflows/daily.yml` | Schedule (UTC). Keep it on Mon–Fri, after 02:00 UTC, so it runs after each arXiv announcement. |
| `prompts/daily.md`, `prompts/weekly.md` | What Claude is asked to do each day and each week. |

## Cost

- **GitHub Actions**: a daily run usually takes 2–7 minutes (CPU-only PyTorch,
  with the model cached), so roughly 100–150 minutes a month. That fits within
  the free quota for private repositories; public repositories don't use quota.
- **Claude**: one Sonnet call a day, with 8 abstracts per topic (32 in all when
  not grouped), plus one call a week. With a subscription token this counts towards your normal usage
  limits.

## Privacy

Your copy's `interests.md`, `state/` (which papers you liked) and `digests/`
are committed to the repository, and issues show your 👍/👎. In a public
repository anyone can read them; in a private one only you can. Only
collaborators can edit your issues, so strangers can't tick your boxes. The
workflows run only on a schedule or by hand, never on outside events, so
nobody else can spend your Claude usage.

## Run locally

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -m radar.main prepare                 # writes work/candidates.json
DRY_RUN=1 python -m radar.main publish       # prints the digest, opens no issue
```

`prepare` reads feedback from your issues through the `gh` CLI, so log in with
`gh auth login` first.

## License

MIT
