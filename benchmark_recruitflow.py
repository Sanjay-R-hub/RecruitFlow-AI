"""Controlled synthetic-data benchmark for RecruitFlow AI. Run in project folder.
Does not modify recruitflow.db. Produces benchmark_results.json and benchmark_input.csv.
"""
import csv, io, json, statistics, time
from pathlib import Path
from datetime import date, timedelta
from logic import import_csv

FIELDS=['name','email','role','stage','applied_date','last_contact','next_followup','owner']
STAGES=['Applied','Review','Assessment','Interview','Offer']
TODAY=date.today()

def generate(n=500):
    rows=[]
    for i in range(n):
        stage=STAGES[i%len(STAGES)]
        d=(TODAY-timedelta(days=i%28)).isoformat()
        rows.append({'name':f'Synthetic Candidate {i+1:04d}','email':f'synthetic{i+1}@example.test',
          'role':'Operations Associate' if i%2 else 'Data Analyst','stage':stage,
          'applied_date':d,'last_contact':'','next_followup':'','owner':'Recruiter A'})
    # Deterministic changes: 20 invalid email, 20 duplicate email+role, 20 normalized stages, 20 normalized dates.
    for i in range(0,20): rows[i]['email']='invalid-email'
    # Duplicate email+role using adjacent same-parity positions 2 apart, all valid source rows.
    for i in range(40,60): rows[i]['email']=rows[i-2]['email']
    for i in range(60,80): rows[i]['stage']=rows[i]['stage'].lower()
    for i in range(80,100): rows[i]['applied_date']=date.fromisoformat(rows[i]['applied_date']).strftime('%d-%m-%Y')
    # Expected invalid: 20 bad emails and 20 duplicate email+role rows.
    return rows

def as_csv(rows):
    out=io.StringIO(newline='');writer=csv.DictWriter(out,fieldnames=FIELDS)
    writer.writeheader();writer.writerows(rows);return out.getvalue()

def run():
    rows=generate();text=as_csv(rows)
    Path('benchmark_input.csv').write_text(text,encoding='utf-8')
    times=[];valid=issues=corrections=None
    for _ in range(10):
        start=time.perf_counter()
        valid,issues,corrections=import_csv(text)
        times.append((time.perf_counter()-start)*1000)
    result={'dataset':'500 synthetic candidate rows','runs':len(times),
      'median_processing_ms':round(statistics.median(times),3),
      'min_processing_ms':round(min(times),3),'max_processing_ms':round(max(times),3),
      'valid_rows':len(valid),'invalid_or_duplicate_rows':len(issues),
      'normalized_rows':len(corrections),
      'note':'Machine-only CSV validation time. Excludes manual review, UI upload, and database insertion. Synthetic data; not Remoat operational results.'}
    Path('benchmark_results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    print('Saved benchmark_input.csv and benchmark_results.json')
if __name__=='__main__':run()
