"""Rebuild the Austin 311 historical evaluation with Python 3.10+."""
from pathlib import Path
from datetime import date, timedelta
from statistics import linear_regression, mean
import json
import sqlite3
from assistant311 import evidence

ROOT = Path(__file__).resolve().parent
START = date(2026, 8, 1)
END = date(2026, 10, 31)
LABEL_CUTOFF = START - timedelta(days=3)


def features():
    data = json.loads((ROOT / 'daily.json').read_text())
    rows = [(r['request_date'][:10], int(r['request_count'])) for r in data]
    calendar = date(2023, 1, 1)
    for day, count in rows:
        if day != calendar.isoformat() or count < 0:
            raise ValueError(f'Check missing, duplicate or invalid record near {calendar}')
        calendar += timedelta(days=1)
    if calendar != END + timedelta(days=1):
        raise ValueError('Unexpected snapshot end')
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE daily(day TEXT PRIMARY KEY, requests INTEGER)')
    db.executemany('INSERT INTO daily VALUES (?,?)', rows)
    result = db.execute((ROOT / 'features.sql').read_text()).fetchall()
    db.close()
    return result


def evaluate(rows):
    # Learn a separate intercept and slope per weekday. Freeze before testing.
    train = [r for r in rows if r[0] <= LABEL_CUTOFF.isoformat()]
    models = {}
    for weekday in '0123456':
        sample = [r for r in train if r[2] == weekday]
        models[weekday] = linear_regression([r[4] for r in sample], [r[1] for r in sample])
    predictions = []
    for day, actual, weekday, last, avg in rows:
        if day >= START.isoformat():
            slope, intercept = models[weekday]
            predictions.append([day, actual, last, avg, max(0, intercept + slope * avg)])
    return predictions


def report(rows):
    names = ['Last week', 'Four-week average', 'Weekday regression']
    errors = [mean(abs(r[i]-r[1]) for r in rows) for i in (2,3,4)]
    for name, error in zip(names, errors):
        print(name, round(error, 2))
    print('days',len(rows),'reduction vs last week', round(100*(1-errors[1]/errors[0]),1))
    (ROOT/'results.json').write_text(json.dumps(rows,indent=1))
    ceiling = (int(max(max(r[1:]) for r in rows))//250+1)*250
    def y(v):
        return 300-265*v/ceiling
    def x(i):
        return 64+i*900/(len(rows)-1)
    chart = ''
    for level in range(0,ceiling+1,250):
        chart += f'<path stroke="#dce4eb" d="M64 {y(level)}H964"/><text x="4" y="{y(level)+5}">{level}</text>'
    for i, r in enumerate(rows):
        if r[0].endswith('-01'):
            chart += f'<text x="{x(i)}" y="330">{date.fromisoformat(r[0]):%b %Y}</text>'
    for col,color in [(1,'#172e49'),(3,'#078376')]:
        points = ' '.join(f'{x(i):.2f},{y(row[col]):.2f}' for i,row in enumerate(rows))
        chart += f'<polyline points="{points}" stroke="{color}" stroke-width="2.5" fill="none"/>'
    worst = sorted(rows,key=lambda r:r[1]-r[3],reverse=True)[:5]
    days = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
    volumes = [mean(r[1] for r in rows if date.fromisoformat(r[0]).weekday()==i) for i in range(7)]
    within = sum(abs(r[1]-r[3])<=50 for r in rows)
    surges = sum(r[1]-r[3]>100 for r in rows)
    def bars(labels, values, best):
        return ''.join(f'<div class="bar {"highlight" if i==best else ""}"><span>{label}</span><div><i style="width:{v/max(values)*100:.2f}%"></i></div><b>{v:.0f}</b></div>'
                       for i,(label,v) in enumerate(zip(labels,values)))
    day_bars = bars(days,volumes,volumes.index(max(volumes)))
    comparison = bars(['Four-week average','Last week alone','Statistical model'],[errors[1],errors[0],errors[2]],0)
    body = ''.join(f'<tr><td>{date.fromisoformat(d):%a, %b %d}</td><td>{p:,.0f}</td><td>{a:,}</td><td>+{a-p:.0f}</td></tr>' for d,a,_,p,_ in worst)
    day, actual, _, expected, _ = worst[0]
    print('largest underestimate',worst[0])
    questions = ''.join(f'<details><summary>{q}</summary><p>{answer}</p><small>{source}</small></details>' for q,_,answer,source in evidence(rows).values())
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Austin 311 Demand Forecasting | Daily Service Requests</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;padding:26px 4% 44px;max-width:1180px;font:16px/1.55 system-ui;color:#152f46;background:#f3f6f7}}
header,.bar,footer{{display:flex;align-items:center;justify-content:space-between;gap:12px}}header,footer{{flex-wrap:wrap;font-size:14px}}
header strong,small{{font-size:12px;font-weight:750;letter-spacing:1.5px;text-transform:uppercase;color:#06685c}}
main{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:20px 0}}
section,details{{background:white;border:1px solid #dbe4e6;padding:clamp(18px,2.6vw,32px);border-radius:18px;min-width:0}}
.wide,details{{grid-column:1/-1}}.hero{{background:#112f44;color:white;border:none;padding:clamp(22px,4vw,46px)}}
.hero small,.hero em{{color:#83ebcf;font-style:normal}}h1,h2{{line-height:1.15;letter-spacing:-.035em;margin:10px 0 14px}}
h1{{font-size:clamp(31px,4.1vw,51px);max-width:870px}}h2{{font-size:clamp(23px,2.4vw,29px)}}
p{{margin:10px 0 18px}}p:last-child{{margin-bottom:0}}.hero p{{font-size:18px;max-width:790px;color:#e0edf1}}
.bar{{margin:13px 0;line-height:1.35;font-size:15px;font-variant-numeric:tabular-nums}}.bar span{{width:83px}}.methods span{{width:142px}}
.bar div{{flex:1;background:#eef2f4;border-radius:4px}}i{{display:block;background:#64839a;height:13px;border-radius:4px}}
.highlight i{{background:#008473}}.highlight,a,td:last-child{{color:#006b5c;font-weight:700}}.bar b{{min-width:31px;text-align:right}}
.note{{background:#e8f6f1;color:#125548;border-radius:10px;padding:15px;margin-top:22px}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}td,th{{text-align:right;padding:10px 2px;border-bottom:1px solid #e1e9ed}}
td:first-child,th:first-child{{text-align:left}}summary{{cursor:pointer;font-weight:700}}svg{{width:100%}}footer{{color:#475f71}}
@media(max-width:750px){{main{{grid-template-columns:1fr}}td,th{{font-size:13px}}.bar{{font-size:14px}}.methods span{{width:122px}}.plot{{overflow:auto}}svg{{min-width:680px}}}}
.qa details{{border:0;border-top:1px solid #dbe4e6;border-radius:0;padding:12px 0;color:#125548}}.qa details p{{color:#152f46;margin-bottom:5px}}.qa small{{letter-spacing:.06em}}
</style>
<header><strong>Austin 311 &nbsp; / &nbsp; City service requests</strong><span>August – October 2026 · {len(rows)} days</span></header>
<main>
<section class="hero wide"><small>What worked best?</small>
<h1>Looking back four weeks cut forecast errors by <em>{100*(1-errors[1]/errors[0]):.0f}%.</em></h1>
<p>To predict a Friday, we averaged the previous four Fridays. Across all days, this approach was off by about <strong>{errors[1]:.0f} requests a day</strong>, compared with <strong>{errors[0]:.0f}</strong> when we used just the week before.</p>
</section>
<section class="wide qa"><small>Decision support &nbsp; / &nbsp; Explore the evidence</small>
<h2>What would you like to know?</h2>
<p>Choose a question to see an answer calculated from the 92-day test. <a href="https://github.com/dheeraj-kushakula/austin-311-demand-forecasting/blob/main/DEFINITIONS.md">Explore the data science and optional AI assistant ↗</a></p>
{questions}</section>
<section><small>01 &nbsp; / &nbsp; Demand</small><h2>When was Austin 311 busiest?</h2>
<p>Average requests received each day of the week</p>{day_bars}
<p class="note"><b>Tuesdays averaged more than twice as many requests as Sundays.</b> Compare each day with the same day of the week when planning for demand.</p></section>
<section class="methods"><small>02 &nbsp; / &nbsp; Forecast quality</small><h2>How far off were the forecasts?</h2>
<p>Average gap in requests per day. Shorter bars mean closer estimates. Being 10 too high counts the same as being 10 too low.</p>{comparison}
<p class="note"><b>On {within} of {len(rows)} days</b>, the four-week estimate came within 50 requests of the actual count. That’s about 7 days out of 10.</p>
<p>The statistical model used older records to adjust the four-week estimate for each weekday. It had the largest average error in this test.</p></section>
<section class="wide"><small>03 &nbsp; / &nbsp; Planning for busy days</small><h2>On {surges} days, more than 100 extra requests came in</h2>
<p>The biggest surprise was {date.fromisoformat(day):%A, %B %d}. The four-week average predicted <b>{expected:.0f}</b> requests. Austin received <b>{actual}</b>, or <b>{actual-expected:.0f} more than expected</b>.</p>
<table aria-label="Five days when demand exceeded the four-week forecast by the most"><thead><tr><th>Date</th><th>Expected</th><th>Received</th><th>Extra</th></tr></thead><tbody>{body}</tbody></table>
<p class="note"><b>What could a team do?</b> Start with the four-week estimate and make a backup plan for busy days. To decide how many people to schedule, check how long requests take to handle and when they arrive.</p></section>
<details><summary>Explore all 92 days and how we tested the forecasts</summary>
<p>The navy line shows requests received. The green line shows the four-week forecast. Where navy rises above green, demand was higher than expected.</p>
<div class="plot"><svg viewBox="0 0 1000 350" role="img" aria-label="Daily request counts and four-week forecasts from August through October 2026">{chart}</svg></div>
<p>We used only earlier dates to estimate each day. The average gap fell from {errors[0]:.2f} to {errors[1]:.2f} requests, a {100*(1-errors[1]/errors[0]):.1f}% reduction. The percentage describes the change in forecast error. It does not measure a drop in service requests.</p>
<p>These results cover three months of historical data, which may include revisions. Test more months before relying on this pattern year-round.</p></details>
</main><footer><span>Historical analysis · Counts rounded to whole requests</span><a href="https://data.austintexas.gov/d/xwdj-i9he">City of Austin data ↗</a><a href="https://github.com/dheeraj-kushakula/austin-311-demand-forecasting">Project on GitHub ↗</a></footer></html>"""
    (ROOT/'dashboard.html').write_text(page)


if __name__ == '__main__':
    report(evaluate(features()))
