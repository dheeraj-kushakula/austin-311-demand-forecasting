from forecast import ROOT, features, evaluate
from datetime import date, timedelta
import json

counts = {date.fromisoformat(x['request_date'][:10]):int(x['request_count'])
          for x in json.loads((ROOT/'daily.json').read_text())}
rows = evaluate(features())
assert len(rows) == 92
for day, actual, last, avg, model in rows:
    d = date.fromisoformat(day)
    prior = [counts[d-timedelta(days=k)] for k in (7,14,21,28)]
    assert actual == counts[d] and last == prior[0] and avg == sum(prior)/4
    assert model >= 0
assert json.loads((ROOT/'results.json').read_text()) == rows
print('Verified 92 daily comparisons and saved results.')
