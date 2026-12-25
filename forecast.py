"""Rebuild the Austin 311 historical evaluation with Python 3.10+."""
from pathlib import Path
from datetime import date, timedelta
from statistics import linear_regression, mean
import json
import sqlite3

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
    cards = ''.join(f'<article>{n}<strong>{e:.1f}</strong>requests per day</article>'
                    for n,e in zip(names,errors))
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
    body = ''.join(f'<tr><td>{d}</td><td>{a}</td><td>{p:.0f}</td><td>{a-p:.0f}</td></tr>' for d,a,_,p,_ in worst)
    print('largest miss',worst[0])
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Austin 311 forecast</title>
<style>body{{font:17px/1.5 system-ui;color:#172e49;background:#f4f7fa;margin:4% auto;padding:0 5%;max-width:1040px}}
h1{{font-size:clamp(27px,4vw,44px);line-height:1.1;margin:12px 0}}section{{display:flex;gap:12px;flex-wrap:wrap}}
article,figure,table{{background:white;border:1px solid #dce4eb;border-radius:12px}}
article{{flex:1 1 165px;padding:18px}}strong{{display:block;font-size:34px;color:#076e63}}
figure{{margin:20px 0;padding:14px}}svg,table{{width:100%}}td,th{{padding:8px;text-align:right}}
td:first-child,th:first-child{{text-align:left}}tr:nth-child(even){{background:#edf2f6}}small,b,a{{color:#076e63}}
@media(max-width:550px){{table{{font-size:13px}}td,th{{padding:3px}}}}</style>
<small>AUSTIN 311 / HISTORICAL BACKTEST / AUG–OCT 2026</small>
<h1>Can we beat last week's count?</h1>
<p>Average absolute error over {len(rows)} daily forecasts. Lower is better.</p><section>{cards}</section>
<figure><figcaption>Daily requests &nbsp; • &nbsp; Navy shows actuals &nbsp; • &nbsp; <b>Teal shows the four-week average</b></figcaption>
<svg viewBox="0 0 1000 350" role="img" aria-label="Daily recorded arrivals and four-week forecasts">{chart}</svg></figure>
<h2>Five largest underestimates</h2><table><tr><th>Date</th><th>Actual</th><th>Four-week average</th><th>Shortfall</th></tr>{body}</table>
<p>A planning exercise can replay these dates to see how a fixed buffer would perform. Request counts alone cannot determine staffing.</p>
<p>Historical snapshot with possible revisions. Each estimate uses only earlier matching weekdays. <a href="https://data.austintexas.gov/d/xwdj-i9he">City of Austin data</a></p></html>"""
    (ROOT/'dashboard.html').write_text(page)


if __name__ == '__main__':
    report(evaluate(features()))
