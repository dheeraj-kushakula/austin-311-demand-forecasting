"""Read-only decision support. Run python3 assistant311.py --help."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
from statistics import mean
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def evidence(rows):
    def error(group, i):
        return mean(abs(r[1]-r[i]) for r in group)
    baseline, avg, model = [error(rows,i) for i in (2,3,4)]
    wins = sum(abs(r[1]-r[3]) < abs(r[1]-r[2]) for r in rows)
    months = sorted({r[0][:7] for r in rows})
    monthly = []
    for m in months:
        group = [r for r in rows if r[0].startswith(m)]
        monthly.append(f'{date.fromisoformat(m+"-01"):%B} {error(group,3):.2f} vs {error(group,2):.2f}')
    byday = {i:mean(r[1] for r in rows if date.fromisoformat(r[0]).weekday()==i) for i in range(7)}
    hi, lo = max(byday,key=byday.get), min(byday,key=byday.get)
    days = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
    d,a,_,p,_ = max(rows,key=lambda r:r[1]-r[3])
    under = sum(r[1]-r[3]>100 for r in rows)
    return {
        'accuracy': ['Which forecast worked best?', 'best accurate accuracy performance error mae model regression better improved improvement method won wins',
            f'The four-week average was closer than last week on {wins} of {len(rows)} days. Average error was {avg:.2f} requests versus {baseline:.2f} for last week and {model:.2f} for regression. That reduced error by {100*(1-avg/baseline):.1f}% compared with last week.',
            'All days · average absolute differences'],
        'months': ['Did it work every month?', 'month monthly months august september october consistent consistency stable',
            'Average daily errors for four weeks versus last week, in requests. '+ ' · '.join(monthly)+'. Lower is better. This short test cannot establish year-round performance.',
            'Daily errors grouped by month'],
        'demand': ['Which days were busiest?', 'busy busiest demand weekday weekdays weekends weekend quietest volume pattern monday tuesday wednesday thursday friday saturday sunday',
            f'{days[hi]} was busiest at {byday[hi]:.0f} requests on average. {days[lo]} was quietest at {byday[lo]:.0f}. Compare like weekdays when planning.',
            'Recorded requests grouped by weekday'],
        'surge': ['When did we underestimate demand most?', 'surge spike unexpected shortfall underestimate underestimated underestimates extra shortage',
            f'On {d}, {a} requests arrived versus {p:.0f} expected. That was about {a-p:.0f} extra. Demand exceeded the estimate by more than 100 on {under} days. These counts cannot explain the cause.',
            'Largest positive gap between recorded and predicted counts'],
        'capacity': ['Can we use this to set staffing?', 'staffing staff employees workers people hire schedule capacity hiring shifts agents',
            'Use the forecast to flag busy days. A staffing estimate also needs arrival times, handling times and service targets. Daily totals alone cannot tell us how many people to schedule.',
            'Data limits · daily counts only']
    }


def route(question, cards):
    """A single-step policy chooses one evidence tool or abstains."""
    q = question.lower()
    for key,card in cards.items():
        if q.strip()==card[0].lower():
            return key
    if re.search(r'\b(weather|rain|cause|caused|why|cost|savings|tomorrow|next|future|address|crime|population|revenue)\b', q):
        return None
    match = re.search(r'\b\d{4}-\d\d-\d\d\b', q)
    if match:
        return match.group()
    tokens = set(re.findall('[a-z]+',q))
    scores = {k:len(tokens.intersection(v[1].split())) for k,v in cards.items()}
    high = max(scores.values())
    choices = [k for k in scores if scores[k]==high]
    return choices[0] if high and len(choices)==1 else None


def retrieve(question, rows):
    cards = evidence(rows)
    key = route(question,cards)
    if key in cards:
        _,_,answer,source = cards[key]
        return key,answer,source
    for d,a,_,p,_ in rows:
        if key==d:
            return d,f'{d} had {a} requests. The four-week forecast was {p:.2f}.',f'results.json row for {d}'
    return None,'No clear match. Ask about accuracy, monthly results, busy weekdays, staffing, surges or a date in YYYY-MM-DD format.','No evidence'


def generate(model, fact):
    # Only the selected public evidence goes to the local model.
    payload = {'model':model,'stream':False,'options':{'temperature':0},
               'prompt':'Explain this evidence in one short plain-English sentence. Use only the facts given. Preserve numbers and limitations. Do not infer causes. Evidence: '+fact}
    req = Request('http://127.0.0.1:11434/api/generate',data=json.dumps(payload).encode(),
                  headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=90) as response:
        draft = json.load(response)['response'].strip()
    numbers = lambda s:set(re.findall(r'\d+(?:\.\d+)?',s))
    if not draft or not numbers(draft)<=numbers(fact):
        raise ValueError('Missing draft or unsupported number')
    return draft


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('question')
    parser.add_argument('--model',help='Optional installed local Ollama model')
    args = parser.parse_args()
    key,fact,source = retrieve(args.question,json.loads((ROOT/'results.json').read_text()))
    print(f'{fact}\nEvidence: {source} [{key}]')
    if key and args.model:
        try:
            print('AI draft · verify against evidence:', generate(args.model,fact))
        except (OSError,ValueError,KeyError,TypeError) as exc:
            print('Using verified evidence only.',exc)
