# Austin 311 | A field guide to forecasting and AI

[Explore the dashboard](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html) · [Run the project](README.md) · [Inspect the test results](results.json)

## 1. What decision are we helping with?

A city operations planner wants to know how many service requests might arrive tomorrow. Underestimating demand could leave a backlog. Overestimating could reserve capacity unnecessarily. We compare three ways of anticipating demand, then give a planner a way to ask about the evidence.

**Why this matters** — A forecast helps someone prepare. A model comparison shows whether the extra work of fitting a model pays off. The question-answering layer helps people check the result without reading thousands of rows.

## 2. Definitions in context

| Term | What it means | How we use it and why |
|---|---|---|
| Time series | Counts in date order | Preserve the order so a forecast cannot look ahead. |
| Target | The quantity to predict | The number of Austin 311 service requests created on one date. Several reports may describe the same issue. |
| Seasonality | A pattern that repeats | Tuesdays averaged 876 requests and Sundays 406 during the test. Compare Fridays with earlier Fridays. |
| Feature engineering | Turning raw records into model inputs | SQL gets counts from 7, 14, 21 and 28 days earlier. These are called lags. |
| Seasonal naïve baseline | Repeat the most recent matching day | A simple reference point for deciding whether other methods help. |
| Moving average | Average a recent window of observations | Average the last four matching weekdays to soften the effect of an unusual week. |
| Supervised machine learning | Learn a relationship from examples with known outcomes | Fit a straight line for each weekday. Each line adjusts the four-week estimate using a learned slope and intercept. |
| Backtest | Replay historical dates as if making a decision at the time | Compare all three approaches on the same 92 dates using earlier information. |
| Data leakage | Information unavailable at prediction time enters the model | Calendar checks, lagged features and a training cutoff reduce this risk. Revised source data can still affect the replay. |
| MAE | Mean absolute error, the average size of a miss | A miss of 20 too high and 10 too low averages 15 requests. The signs cannot cancel out. |
| Decision intelligence | Connecting evidence to a specific choice | Use a demand estimate to decide when to prepare backup capacity. Handling times and shift data would be needed to size that capacity. |
| AI agent | Software that selects an action to meet a goal | The Python assistant is a small, single-step rule-based agent. It selects a summary, looks up a date or declines. It cannot schedule staff or change records. |
| Retrieval | Select relevant evidence for a question | Keyword matching selects one of five calculated summaries. An exact date selects a daily result. No vector database is needed for this small collection. |
| LLM | Large language model, software that generates text | Optionally rephrase the selected evidence locally. The numerical calculations stay in Python and SQL. |
| RAG | Retrieval-augmented generation | Retrieve a fact, then provide it to the local model as context for an explanation. Without a model the assistant returns evidence directly. |
| Hallucination | A plausible but unsupported statement | A generated explanation might invent a cause for a spike. Check its claims against the evidence printed alongside it. |

## 3. How the process works

1. **Prepare the data.** Count distinct service request IDs by published creation date. The [daily snapshot](daily.json) covers January 2023 through October 2026. Verify dates are continuous and counts nonnegative.
2. **Create the inputs.** [SQLite](features.sql) uses LAG to reach earlier rows. Checking for missing dates first ensures seven rows really means seven days.
3. **Fit and freeze.** [Python](forecast.py) fits seven weekday regressions using eligible outcomes through July 29, 2026. For a target day D, assume counts available through D minus three days. Even the newest predictor is seven days old.
4. **Replay August through October.** Earlier test dates can supply later lags. The regression coefficients stay fixed. Each results row stores date, actual count, weekly baseline, four-week forecast and regression forecast, in that order.
5. **Evaluate before rounding.** Take the absolute gap for each day, then average those gaps. Compare by month and check the largest underestimates separately.
6. **Explain the results.** The static dashboard expands prepared answers. The [Python assistant](assistant311.py) calculates the same evidence and accepts short questions. Optional local generation requires Ollama and an installed model. See [setup](README.md).

## 4. What did we find?

Average daily error in requests, where smaller is better.

| Test period | Last week | Four-week average | Weekday regression |
|---|---:|---:|---:|
| August | 46.68 | **34.80** | 58.65 |
| September | 84.57 | **55.11** | 84.99 |
| October | 64.97 | **48.90** | 76.70 |
| All 92 days | 65.20 | **46.17** | 73.32 |

**How to read 29.2%** — Subtract 46.17 from 65.20, then divide by 65.20. The average miss shrank by about 19 requests a day. This measures forecast error. It says nothing about cost savings or how many requests the city resolved.

**How reliable was it?** The four-week average was closer than the baseline on 61 of 92 dates. It was within 50 requests of the actual count on 63 dates. Those are different questions. An estimate can beat another forecast and still be far off.

**When did it fail?** On October 5 the estimate was 783.25 and the city received 942 requests, about 159 more than expected. On September 7 it predicted 918.5 and only 547 arrived. Large misses go both ways. The data cannot tell us why.

**Why keep the regression?** It demonstrates how to test whether learned adjustments add value. The regression had higher average error in all three months. A useful next experiment would compare holiday-aware forecasts on a fresh period.

## 5. Walk through an AI question

Ask “Which forecast worked best?” The router recognizes “best” and selects the accuracy summary. Python computes the three errors and the number of daily wins. The assistant prints the evidence and the calculation used. With a local model enabled, it sends only the selected evidence to the local generation endpoint and labels the response as a draft. If the model is unavailable, the evidence remains available.

Ask “Why was there a surge?” The assistant declines because counts alone cannot establish causes. Keyword matching is limited. Reworded or multi-part questions can return irrelevant answers. Use one topic at a time.

## 6. Evaluation and limits

| Check | Observed result | What remains uncertain |
|---|---|---|
| [Forecast checks](check.py) | 92 dates matched independently calculated weekly and four-week values. Saved rows matched the pipeline. | Regression coefficients were not independently replicated. |
| [Assistant examples](test_assistant.py) | 18 of 18 hand-written prompts matched the expected route and a text fragment, including six declines. | This small developer-written set cannot measure general user accuracy. |
| Date lookup | 92 of 92 dates returned the stored count and forecast. | This checks lookup fidelity, not future prediction quality. |
| AI number guard | One simulated response with an invented number was rejected. | Reversed comparisons, missing caveats and unsupported causes may still pass. No real model was evaluated. |

**Before operational use** — Freeze the winning method and repeat the test on unseen months. Compare the cost of overestimating and underestimating. For generated answers, collect unseen planner questions, record the model and version, and have reviewers check each claim against the selected evidence. Report correct retrievals, unsupported claims and appropriate refusals separately. Keep human review for any staffing decision.
