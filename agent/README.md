# CAR-T KOL Navigator

An academic, non-commercial demonstration. You type a question about CAR-T lymphoma clinicians (HCPs), treatment
centers or their co-authorship communities; a small local model (Qwen3.5-9B) answers by choosing views of the
published tables: a map of the United States on top, and charts, tables and short text below it.

The agent only shows views of the data and does simple arithmetic. It runs no code, has no commercial-insurance
data, and cannot show or discuss how the communities were validated.

**The tool holds no CMS Open Payments data.** Industry payments to clinicians, research payments and ownership
interests were taken out of the database, the queries, the skills and the map on 2026-12-13, and the pack's
checks fail if such a table comes back. A question about them is answered with "not in the database" by a
fixed rule in `loop.py` before the model is asked (`asks_about_industry_payments`): words such as "transfer of
value", "honoraria" or "funded" always, and "payments" or "paid" unless the question names Medicare, Medicaid
or claims, which are claims data the tool does hold. The
measurements further down were taken before that change, when the tool still had a payments skill; they have
not been repeated on the local model.

After the change both sets were asked once on 2026-12-13 with the OpenAI server (`gpt-4.1-mini`): every check
passed on 97% of the 105 working questions and 96% of the 75 held-out questions, and all 19 payment questions
were declined. The result files are `agent_routing_openai_gpt-4-1-mini.json` and
`agent_routing_holdout_openai_gpt-4-1-mini.json` in [`../evaluations/`](../evaluations/). The local Qwen model
has not been re-run.

**To install it, get its data and ask it questions, read [USAGE.md](USAGE.md).** This file explains how the tool
works and what was measured.

## Run it

Everything runs on this machine. The first, third and fourth steps are needed once. The third and fourth need
data that is not in Git: two CMS address files. [USAGE.md](USAGE.md) says where each
comes from, and how to install the model server.

```bash
brew install youssofal/mtplx/mtplx           # the model server (Apple Silicon); once
mtplx serve --model Youssofal/Qwen3.5-9B-MTPLX-Optimized-Speed --download --yes --no-auth --reasoning off --context-window 16384
uv run python -m kolproject.agent.geo        # map outlines and locations (see "Geography" below)
uv run kolproject-agent-pack                 # the data pack: about 12 seconds, 205 MB
uv run kolproject-agent-serve                # http://127.0.0.1:8790, in a second terminal
```

The model server is MTPLX by default since 2026-11-22. Ollama still works: `ollama pull qwen3.5:9b`, then
`uv run kolproject-agent-serve --engine ollama`.

On an Apple M5 Pro with MTPLX the map moves about 1.5 to 2 seconds after a question and the answer is complete
at about 6 to 8; with Ollama the map moves at about 3 seconds and the answer is complete at about 9 to 10 (see
"Speed and routing, measured" and "A second model server" below). The tool has the model read its instructions
when it starts, so the first question is not slower than the rest.

## What is where

| Path | Contents |
|---|---|
| [`prompts/system_prompt.md`](prompts/system_prompt.md) | The one system prompt. Its community table, product table, approval dates and skill list are filled in from the reference files each time, so prompt and database cannot disagree. |
| [`skills/`](skills/) | Eight short playbooks. The model loads exactly one per question; each lists the queries it may run. The three profile skills (community, center, HCP) may also run the ties, prescribing and referral queries, so a question about a hospital's prescribing still gets the prescribing view if the model opens the hospital's profile. |
| [`reference/communities.json`](reference/communities.json) | The 13 named communities with fixed ids, labels, colours and leaders by PageRank. |
| [`reference/cart_products.json`](reference/cart_products.json) | The seven approved CAR-T products from Kymriah (2017) on: every US approval and later indication, company, target, Medicare billing code, with the source of each date. |
| [`schemas/view_spec.schema.json`](schemas/view_spec.schema.json) | The shape of an answer: one map directive, up to six panels, a headline, text and caveat codes. |
| [`web/`](web/) | The page: map (MapLibre GL), charts and tables (D3). No outside map tiles. |
| [`eval/`](eval/) | Two sets of test questions with the skill, entity, queries, map and caveats a correct answer must use: a working set of 105 and a held-out set of 75. Questions about industry payments are in both sets as questions the tool must decline. |
| `pack/` (not in Git) | Built files: `kol.sqlite` (33 tables, full-text index, name aliases), `cards.jsonl` (21,861 text cards), `geo/` (points and outlines), `manifest.json`. |
| [`../src/kolproject/agent/`](../src/kolproject/agent/) | Pack builder, the 44 named queries with their panel headings, name search, the agent loop, the number check, map selection, the server, the scorer for the test questions. |
| [`USAGE.md`](USAGE.md) | How to install the tool, where each dataset is fetched from, and how to ask questions. |
| [`PLAN.md`](PLAN.md) | The design, what was built and what is still open. |

## How an answer is made

The model works in three replies, and the page draws each piece as soon as the model has written the tool call
for it, without waiting for the rest.

1. **Choose and look up.** The model picks one skill and calls `find_entity` for each name in the question.
   Equally good matches end the turn with a question back to the user. Otherwise the map moves at once to the
   skill's usual view of that entity.
2. **Read and show.** It calls named queries (`run_query`), several in one call when they share their
   parameters. There is no code tool and no free SQL: a query is a fixed statement with typed parameters, and a
   skill can only run the queries listed for it. Each result is drawn as that query's standard panel, with a
   heading written in the query file; the model calls `add_panel` only to draw a result another way. It sets the
   map (`set_map`: where to look, what stays visible, which links to draw, what to highlight) when the usual
   view is not what the question needs. Data values never pass through the model.
3. **Answer.** It writes a headline and one or two sentences as plain text. Each sentence is shown as soon as it
   is complete and the number check has accepted it; a sentence containing a number that no query result
   supports is never shown. At the end code attaches the caveat sentences and validates the whole answer against
   the schema.

Map links are one of two kinds, chosen per question, each with its own legend:

| Links | Drawn as | Width |
|---|---|---|
| Co-authorship | line between two HCPs | shared papers |
| Shared patients | arrow from an HCP to a center, one year from 2017 to 2022 | shared Medicare patients |

## Speed and routing, measured

These runs predate the removal of the Open Payments data (see the top of this file): the sets then held 106 and 83
questions and included payment questions the tool answered.

Measured on 2026-11-21 with `uv run kolproject-agent-eval`, each question asked once per run, on an Apple M5 Pro,
with Ollama as the model server (the default at the time).
"Before" is the agent as first built; "after" is the agent described above.

| | Before | After, working set | After, held-out set |
|---|---|---|---|
| Questions | 102 | 106 | 83 |
| Routed correctly (right outcome, skill and entity) | 90% | 100% | 98% |
| Every check passed (also queries, parameters, map, caveats) | 89% | 100% | 98% |
| Seconds per answer, median | 18.4 | 9.8 | 8.9 |
| Seconds per answer, 90th percentile | 34.2 | 14.5 | 11.2 |
| Seconds per answer, slowest | 44.6 | 19.2 | 15.8 |
| Answers within 10 seconds | 17% | 55% | 80% |
| Seconds to the first map or panel, median | 18.4 | 2.8 | 2.5 |
| Seconds to the first words of the answer, median | 18.4 | 8.5 | 7.6 |

How to read this:

- **The working set flatters the agent.** The prompt, the skills and the loop were adjusted against its failures
  over several runs, so 100% says the known failures are fixed, not that the agent is always right.
- **The held-out figure to quote is 21 of 22.** Held-out questions are written before the agent is run on them
  and are never tuned against. They came in three groups, each added after fixes prompted by the one before:
  the newest 22 were asked once and 21 were routed correctly. The two earlier groups scored 39 of 40 and 18 of
  21 when first asked, and 40 of 40 and 20 of 21 in the last run, after the fixes.
- **Twenty-two questions is a small sample**, and every question was written by the same author as the skills,
  in the same vocabulary. Expect more misses on questions phrased very differently.
- **What the misses look like now.** One question about a person was answered from their community's view (the
  answer was correct). One question outside the database (survival rates) was correctly said to be missing, but
  with a product panel shown beside the refusal.
- **A wrong skill no longer means a wrong view.** The community, hospital and clinician skills can also run the
  payment, ties, prescribing and referral queries. In the last held-out run three answers were given that way.
- **The slower working-set answers** are its heavier questions (full profiles, five-query referral views). On
  either set the map moves at about 3 seconds, panels appear at about 5, and the headline at about 8.
- **Streaming the answer bought about one second**, and in about one answer in ten the model's first sentence is
  too long for a headline, so the panel's heading is shown instead.
- **Routing is not correctness of the text.** The scorer checks which skill, entity, queries, map and caveats
  were used. The model's sentences are checked only by the number check.
- The model's choices vary a little between runs, so a rerun can differ by a question or two.

The questions are in [`eval/routing_set.json`](eval/routing_set.json) and
[`eval/routing_holdout.json`](eval/routing_holdout.json). The result files of these runs were deleted on
2026-12-13 because their recorded answers held payment figures. A held-out question stays useful only while nobody tunes against it: after fixing
something a held-out run revealed, add new held-out questions before measuring again.

## A second model server: MTPLX

The loop can talk to two local model servers running the same model: Ollama, and
[MTPLX](https://www.mtplx.com/models/qwen3.5-9b/), an Apache-2.0 server for Apple Silicon that lets the model
draft several tokens at once and checks them. MTPLX is the default since 2026-11-22, on the strength of the runs
below. Choose the other with `--engine ollama` on `kolproject-agent-serve` and `kolproject-agent-eval`, or with
`KOL_AGENT_ENGINE=ollama`. [USAGE.md](USAGE.md) has the setup.

Both question sets were asked once on MTPLX 2.13.2 on 2026-11-22, with no change to the prompt or the skills:

| | Ollama, 2026-11-21 | MTPLX, 2026-11-22 |
|---|---|---|
| Working set (106): every check passed | 100% | 98% (104) |
| Working set: seconds per answer, median | 9.8 | 8.0 |
| Working set: answers within 10 seconds | 55% | 80% |
| Working set: seconds to the first map or panel, median | 2.8 | 1.8 |
| Held-out set (83): routed correctly | 98% (81) | 99% (82) |
| Held-out set: seconds per answer, median | 8.9 | 6.0 |
| Held-out set: answers within 10 seconds | 80% | 92% |
| Held-out set: seconds to the first map or panel, median | 2.5 | 1.5 |

How to read this:

- **The two columns were measured on different days, and the Mac was short of memory on the second.** On
  2026-11-22 other apps left about 3 GB free with 15 to 19 GB in swap. Ollama was therefore asked 40 of the
  working questions again that day: its median was 12.6 seconds against 8.9 for MTPLX on the same 40, and the
  first map or panel came at 3.8 seconds against 1.8. That same-day pair is the fairer comparison.
- **With memory free MTPLX is faster still.** Its first 16 working questions, asked before memory ran short,
  had a median of 6.2 seconds (Ollama on the same 16 the day before: 10.9).
- **MTPLX refuses a request it cannot find memory for, where Ollama lets the Mac swap.** Its default budget is
  three quarters of the Mac's memory. On this 48 GB Mac it had to be started with a 12 GB limit, and it still
  hit 16 failed allocations during the working run. Each time it dropped its saved copy of the prompt and read
  it again, which costs about 5 seconds, and the loop waits 4 seconds and asks once more after a refusal. No
  answer in the two full runs was lost, but this is why the working-set median is 8.0 and not near 6.
- **The weights are not the same file.** The MTPLX pack stores them at 6 bits, so a few choices differ. Two
  working questions that pass on Ollama failed: research payments were answered with general payments
  (`pay-05`), and a question about conferences was answered from a clinician's profile instead of being declined
  (`out-05`). On the held-out set the one miss is the same on both servers.
- **Answer text is only a little faster.** In three sampled answers the model wrote tool calls at 96 to 160
  tokens a second and answer sentences at 45 to 51 (Ollama: about 40 for both). Most of the gain is in the first
  two replies, which is why the map moves about a second sooner.

The result files of these two runs were deleted on 2026-12-13 for the same reason. A full run writes
`agent_routing_<server>.json` and `agent_routing_holdout_<server>.json` in [`../evaluations/`](../evaluations/);
a run on Ollama writes the files without a suffix.

## What the data can and cannot say

- **Referral views are not CAR-T referrals.** They are Medicare fee-for-service patients shared between
  clinicians for any condition, 2017 to 2022 (CareSet Systems DocGraph, CC BY-NC-SA 4.0 with a non-commercial
  addendum). The legend and a caveat say so on every referral view. Commercial use would need a licence from
  CareSet.
- **Claims are Medicare and Medicaid only**, and physician and hospital claims do not identify the CAR-T product.
  Only national spending is split by product. Approval dates can be drawn as vertical
  markers on any time chart.
- **Communities and PageRank are defined for the 500 core HCPs.** Other HCPs and centers are attached to the
  community they are most linked to (co-authors first, then their center, then their main center in the referral
  data). The basis is stored for each one.
- **Not in the pack on purpose:** commercial-insurance tables, community stability and backtesting outputs,
  composite scores, conference data (we hold none), and anything restricted by source terms.
- Locations and division labels (core, affiliate, referring) are 2024 facts.

## Geography

`uv run python -m kolproject.agent.geo` downloads two Census boundary files (state outlines, and ZIP Code
Tabulation Areas, 67 MB) and geocodes each distinct practice or hospital address with the free Census Geocoder.
Only the street line, city, state and ZIP are sent, under a running row number: no name, NPI or hospital number
leaves this machine. An address that does not match falls back to the centroid of its ZIP area. All 173 centers and
99.4% of HCPs have a point. The coordinates stay in the git-ignored `pack/` folder.

## Checks

```bash
uv run pytest tests/test_agent_*.py          # queries against known answers, search, map selection, the loop with a scripted model
uv run kolproject-agent-pack --check         # re-run the pack's own checks on the built file
uv run kolproject-agent-eval --check         # the test questions name only skills, queries and ids that exist
uv run kolproject-agent-eval                 # ask the 105 working questions with the model and score them (about 17 minutes)
uv run kolproject-agent-eval --set holdout   # the 75 held-out questions (about 13 minutes)
```

The pack build stops if any table carries a column from the restricted list (street address, phone, email,
statement text, manufacturer locator fields).
