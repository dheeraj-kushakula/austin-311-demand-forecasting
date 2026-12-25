"""Smoke tests, not a representative benchmark."""
from assistant311 import ROOT, retrieve, generate
from unittest.mock import patch
import io, json
rows=json.loads((ROOT/'results.json').read_text())
cases=[
 ('Which method won?', 'accuracy','61 of 92'),
 ('What is the MAE?', 'accuracy','46.17'),
 ('Was it consistent?', 'months','55.11'),
 ('Show monthly errors','months','34.80'),
 ('Busiest weekday?', 'demand','876'),
 ('Quietest day?', 'demand','406'),
 ('Largest shortfall?', 'surge','159'),
 ('Any unexpected spikes?', 'surge','942'),
 ('How many staff?', 'capacity','handling times'),
 ('Can we decide shifts?', 'capacity','service targets'),
 ('2026-10-05','2026-10-05','783.25'),
 ('2026-08-01','2026-08-01','566'),
 ('2027-01-01',None,'No clear match'),
 ('Weather on Tuesday?',None,'No clear match'),
 ('How much revenue?',None,'No clear match'),
 ('Why was there a surge?',None,'No clear match'),
 ('Demand tomorrow?',None,'No clear match'),
 ('Tell me about parks',None,'No clear match')]
for q,k,s in cases:
    key,text,_=retrieve(q,rows)
    assert key==k and s in text,(q,key,text)
for d,a,_,p,_ in rows:
    key,text,_=retrieve(d,rows)
    assert key==d and f'had {a} requests' in text and f'was {p:.2f}.' in text
with patch('assistant311.urlopen',return_value=io.BytesIO(b'{"response":"999 requests"}')):
    try:
        generate('mock','46 requests')
    except ValueError:
        pass
    else:
        raise AssertionError('unsupported number accepted')
print('Passed 18 prompt checks, 92 date lookups and 1 simulated number guard test.')
