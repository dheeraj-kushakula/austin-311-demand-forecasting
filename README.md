# Austin 311 Demand Forecasting | Time Series & Decision Support

**[Open the live Austin 311 dashboard →](https://dheeraj-kushakula.github.io/austin-311-demand-forecasting/dashboard.html)** · [Definitions, process and evaluation](DEFINITIONS.md)

How many city service requests should Austin expect tomorrow? This project uses SQL and Python to compare three time-series forecasting methods and identify days when demand exceeded expectations.

**The four-week average reduced mean absolute error by 29.2% versus last week's count** on 92 historical targets from August 1 through October 31, 2026.

| Method | Mean absolute error (requests/day) |
|---|---:|
| Same weekday last week | 65.20 |
| Mean of previous four matching weekdays | 46.17 |
| Linear regression by weekday | 73.32 |

The average won this comparison. On October 5 it still forecast 783.25 against 942 recorded arrivals. Test a buffer on a fresh period before relying on this for capacity planning. Request counts alone cannot determine staffing or savings.

## What makes this useful?

The four-week average beat the weekly baseline on **61 of 92 days** and had lower average error in August, September and October. Tuesdays averaged 876 requests and Sundays 406. Planners can use those differences to anticipate demand and review unusually busy days. The five largest underestimates all exceeded 100 requests.

## Evidence-based Q&A and optional local AI

The dashboard includes five expandable answers calculated from the test data. The Python assistant uses a rule-based agent to retrieve the relevant summary or daily record. An optional retrieval-augmented generation (RAG) step asks a local language model to explain that evidence. The model never forecasts demand. No live AI service runs on GitHub Pages.

    python3 assistant311.py "Which forecast worked best?"
    python3 assistant311.py "2026-10-05"
    python3 test_assistant.py

For optional generation, start [Ollama](https://ollama.com/) with a local text model you already have installed. Replace MODEL_NAME with its name.

    python3 assistant311.py "Which forecast worked best?" --model MODEL_NAME

Read the evidence before relying on an AI draft. The retrieval tests cover 18 example prompts and 92 dates. The number check uses a simulated response. Generated explanations have not been evaluated with a real model.

## Reproduce for free

Download the repository ZIP, extract it and open dashboard.html in a browser. To rebuild, run the following in the extracted folder with Python 3.10 or newer and SQLite 3.25 or newer. No package installation or API key is needed on a standard current Python installation.

    python3 forecast.py
    python3 check.py

On Windows use py instead of python3. In [Colab](https://colab.research.google.com/), upload daily.json, features.sql, check.py, assistant311.py and forecast.py together in Files. Run `!python forecast.py` then `!python check.py`. Download dashboard.html from Files to view it locally.

## Method and data

[City of Austin 311 Public Data](https://data.austintexas.gov/Utilities-and-City-Services/Austin-311-Public-Data/xwdj-i9he), daily aggregates from a November 25, 2026 snapshot, trimmed to Jan 2023 through Oct 2026. Source aggregation counts distinct sr_number per date_trunc_ymd(sr_created_date), preserving published dates. No individual addresses. Repeated reports can refer to the same problem.

1. Validate one row per calendar date. SQLite LAG constructs the previous four matching weekdays.
2. Assume forecasts are issued the day before each target D with counts available through D-3. All predictors use D-7 or earlier. Fit seven separate simple regressions predicting volume from the four-week average, using eligible labels through July 29, 2026. Freeze the coefficients.
3. Replay each target sequentially. Earlier test actuals enter later lag features only when available. Score all methods on identical dates. Each results.json row contains date, actual, last week, four-week average and regression.
4. Compare average absolute errors before rounding. This is a retrospective snapshot comparison. Revisions may have occurred after historical issue dates. Selecting the winner here requires confirmation on new dates. A single quarter does not establish year-round performance.

## Learn the tools

[SQL window functions](https://www.sqlite.org/windowfunctions.html) · [Python statistics](https://docs.python.org/3/library/statistics.html#statistics.linear_regression) · [Forecast evaluation](https://otexts.com/fpp3/toolbox.html) · [GitHub file uploads](https://docs.github.com/en/repositories/working-with-files/managing-files/adding-a-file-to-a-repository)

Prepared with AI assistance. The included checks reproduce the baseline calculations independently of SQL.
