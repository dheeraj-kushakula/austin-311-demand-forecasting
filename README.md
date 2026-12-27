# Austin 311 Demand Forecasting

**[Open the live dashboard](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html)** · [Read the definitions and evaluation guide](DEFINITIONS.md) · [Inspect the daily results](results.json)

If I had to estimate how many service requests Austin would receive next Monday, I’d start with the average of the last four Mondays. Then I’d look at those four numbers before trusting the answer.

That’s my main takeaway from replaying **92 days of Austin 311 requests, August 1 through October 31, 2026**. The four-week average missed by about **46 requests a day**, down from **65** when I used the previous week alone. That’s a **29.2% reduction in average forecast error**. A regression model trained separately for each weekday came in third.

The part I’d want an operations team to see is what happened on two Mondays, exactly four weeks apart.

## How one quiet Monday affected a busy one

On **September 7**, Austin recorded **547** requests. The four-week forecast was **918.5**. All three methods had their biggest miss of the entire test that day.

Now imagine it’s Sunday, October 4. You need a number for tomorrow. Here’s what the previous four Mondays looked like.

| Monday | Requests received |
|---|---:|
| September 7 | 547 |
| September 14 | 880 |
| September 21 | 837 |
| September 28 | 869 |
| **Four-Monday average** | **783.25** |

On **October 5**, Austin received **942 requests**. That was about **159 more than expected**, the largest underestimate from the four-week average. Using September 28 alone would have missed by just 73. The regression was even closer at about 899 requests.

September 7 mattered twice. First it surprised every model. Then it pulled the October 5 estimate down. The other three Mondays averaged 862 requests. I’d flag a week like that for review before making a plan. I wouldn’t quietly drop it from the test after seeing the outcome.

[See the five largest underestimates on the dashboard](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html)

## What I was trying to decide

Austin 311 records requests for city services. The question here is how many new requests the city might receive tomorrow. A team could use that estimate to decide when to check backup capacity or review the work already in its queue.

Day of the week makes a big difference. During the test, **Tuesdays averaged 876 requests and Sundays averaged 406**. Using Sunday’s count to plan Monday would ignore a weekly pattern that’s easy to account for. That’s why I started by comparing each day with earlier occurrences of the same weekday.

I chose four weeks as a practical starting point. It gives any one unusual day a quarter of the weight while keeping the history recent. I haven’t established that four weeks is the best possible window.

## Which method held up?

I used **mean absolute error (MAE)** because it answers a question a planner can use directly. How many requests were we off by on an average day? If Monday is 20 too high and Tuesday is 10 too low, the average miss is 15. The two mistakes don’t cancel each other out.

Each number below is an average daily miss, measured in requests. Smaller is better.

| Test period | Same weekday last week | Previous four matching weekdays | Weekday regression |
|---|---:|---:|---:|
| August 2026 | 46.68 | **34.80** | 58.65 |
| September 2026 | 84.57 | **55.11** | 84.99 |
| October 2026 | 64.97 | **48.90** | 76.70 |
| **All 92 days** | **65.20** | **46.17** | **73.32** |

The four-week average had the lowest error in **each of the three months**. The full-period figure gives every day equal weight. I used unrounded predictions for scoring and rounded the results for display.

Three other numbers help put that result in perspective.

- **61 of 92 days** — The four-week average beat the previous week’s count. That leaves 31 days when the simpler estimate was closer.
- **63 of 92 days** — The four-week forecast came within 50 requests of the actual count. I picked 50 to make the size of a miss easier to picture. The 50-request threshold is illustrative.
- **5 days** — Demand exceeded the four-week estimate by more than 100 requests. Those are the dates I’d review first if being caught short costs more than having spare capacity.

I’d keep the four-week average as the starting point for the next test. The regression used the same recent history and learned an adjustment for each weekday. That adjustment made the average error worse in all three months. I’d want to see an improvement on fresh dates before taking on the extra work of maintaining seven models.

## Where the data came from and when it was available

The source is the [City of Austin 311 Public Data](https://data.austintexas.gov/Utilities-and-City-Services/Austin-311-Public-Data/xwdj-i9he). The repository includes [1,400 daily totals](daily.json) from January 1, 2023 through October 31, 2026. The 92 test days account for **67,240 requests**.

The source aggregation counts distinct `sr_number` values grouped by `date_trunc_ymd(sr_created_date)`, keeping the dates as published. The files contain daily counts without individual addresses. Multiple requests can describe the same problem, and a creation date tells us when a request came in, not how long it took to resolve.

| Date | What happened |
|---|---|
| January 1, 2023 | The stored history begins. The first 28 days supply the initial four weeks of history. |
| July 29, 2026 | Last outcome used to fit the seven regressions. Their coefficients stay fixed for the test. |
| August 1 – October 31, 2026 | The backtest replays one next-day forecast at a time for 92 consecutive days. |
| November 25, 2026 | Date of the data snapshot used for this retrospective analysis. |

That last date matters. I’m reconstructing what the forecasts might have looked like. The snapshot could include corrections made after the original dates. This project doesn’t establish what a live system would have seen each morning.

## How the forecast works

1. **Check the calendar.** [Python](forecast.py) checks for one row per day in order and rejects negative counts. A missing date would make “seven rows ago” point to the wrong weekday.
2. **Build the history in SQL.** [SQLite window functions](features.sql) use `LAG` to fetch the counts 7, 14, 21 and 28 days earlier. The first count is the baseline. The mean of all four is the second forecast.
3. **Fit the regression.** Python’s `statistics.linear_regression` fits a separate straight line for each weekday. Each line learns an intercept and slope from historical pairs of four-week averages and actual counts. Its prediction is the intercept plus the slope times the latest average, with a floor of zero.
4. **Respect the order of time.** For target day D, assume the forecast is issued the day before, with complete counts available through D minus three days. The newest input is seven days old. An August result can inform a later August forecast once it’s old enough. The regression coefficients remain frozen. A random train/test split would break that chronology.
5. **Score the same dates.** Each row of [results.json](results.json) stores the date, actual count, last week’s count, four-week average and regression prediction, in that order. The script writes the results and rebuilds [dashboard.html](dashboard.html) from those rows.

For example, the October 5 row looks like this.

```json
["2026-10-05", 942, 869, 783.25, 899.1721919997021]
```

A fractional prediction is fine for comparing models. The dashboard rounds it to a whole request for planning.

## Where the AI assistant fits

I wanted someone looking at the dashboard to be able to ask “Did it work every month?” and check the answer without reading Python. The [public dashboard](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html) has five expandable answers covering accuracy, monthly results, weekday demand, unexpected surges and staffing. Python calculates those answers when it builds the page. Opening the page makes no model calls.

For a specific date or a short question, [assistant311.py](assistant311.py) provides a local command-line assistant.

1. A small rule-based agent checks for a date or matches keywords to one of five summaries. It can decline an ambiguous or unsupported question.
2. The assistant retrieves the matching daily row or calculates the summary, then prints the evidence and where it came from.
3. If you enable a local language model, **retrieval-augmented generation (RAG)** sends the selected evidence to Ollama for a short explanation. The original figures stay visible alongside the draft. The model has no role in predicting request counts.

A good question is “How many requests arrived on 2026-10-05?” A harder question is “Why did demand spike?” Daily totals alone can’t establish a cause. The assistant’s keyword rules can miss unusual wording, so I’d check the returned evidence before quoting the answer.

## Run it yourself

**Just want to explore?** [Open the dashboard](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html) or [download the repository ZIP](https://github.com/dheeraj-kushakula/austin-311-demand-forecasting/archive/refs/heads/main.zip), extract it and open `dashboard.html` in a browser.

**To reproduce the analysis**, use Python 3.10 or newer with SQLite 3.25 or newer. The core analysis uses the Python standard library. No API key or paid service is required. Run these commands from the extracted project folder.

```bash
python3 forecast.py
python3 check.py
python3 test_assistant.py
```

The first command rebuilds `results.json` and `dashboard.html` using the included snapshot. It won’t fetch new records. The next two commands check the calculations and assistant.

**To ask a question locally**, run any of these commands.

```bash
python3 assistant311.py "Which forecast worked best?"
python3 assistant311.py "Did it work every month?"
python3 assistant311.py "2026-10-05"
```

**Optional AI explanation.** Start [Ollama](https://ollama.com/) with a local text model installed. Replace `MODEL_NAME` with its installed name.

```bash
python3 assistant311.py "Which forecast worked best?" --model MODEL_NAME
```

On Windows, use `py` in place of `python3`. In [Google Colab](https://colab.research.google.com/), upload `daily.json`, `features.sql`, `forecast.py`, `assistant311.py`, `check.py` and `test_assistant.py` together under Files. Run the following in a notebook cell, then download `dashboard.html` to view it locally.

```python
!python forecast.py
!python check.py
!python test_assistant.py
```

## What I checked and what I’d test next

| Check | Result | Limit |
|---|---|---|
| [Forecast calculations](check.py) | All 92 dates matched the actual counts and both simple forecasts calculated independently of SQL. Saved results matched the pipeline. | The check doesn’t independently refit the regressions. |
| [Assistant routing](test_assistant.py) | All 18 hand-written prompts returned the expected route and text fragment, including six declines. | The questions cover a small set of phrasings. |
| Date retrieval | All 92 lookups returned the stored count and four-week prediction. | This checks retrieval accuracy only. |
| Generated text | One simulated response containing an invented number was rejected. | A real language model hasn’t been evaluated. A draft can still reverse a comparison or invent a cause using valid numbers. |

My next experiment would be to flag unusual calendar dates **before** running a new test. I’d compare a calendar-aware forecast with the same four-week average on unseen months, keeping the rules fixed. I’d also score large underestimates separately. MAE treats a miss of 100 requests in either direction equally, while an operations team might care much more about one of them.

Before recommending a staffing level or claiming savings, I’d need arrival times, handling times, available capacity and service targets. Three months of daily counts can tell us which estimate worked best in this window. They can’t tell us how many people to put on a shift.

## Further reading

[Project definitions and worked examples](DEFINITIONS.md) · [SQLite window functions](https://www.sqlite.org/windowfunctions.html) · [Python linear regression](https://docs.python.org/3/library/statistics.html#statistics.linear_regression) · [Forecast evaluation](https://otexts.com/fpp3/toolbox.html) · [Uploading files to GitHub](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)
