import csv
import io
import re
from datetime import datetime
from datetime import date, timedelta
from db import STAGES

FIELDS = ('name','email','role','stage','applied_date','last_contact','next_followup','owner')
ACTIVE = set(STAGES[:5])
EMAIL = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')

def normalize_stage(value):
    key=' '.join(str(value or '').split()).casefold()
    return next((x for x in STAGES if x.casefold()==key),None)

def parse_date(value, required=False):
    value = str(value or '').strip()
    if not value:
        if required:
            raise ValueError('date is required')
        return ''
    for fmt in ('%Y-%m-%d','%d-%m-%Y','%d/%m/%Y','%Y/%m/%d'):
        try: return datetime.strptime(value,fmt).date().isoformat()
        except ValueError: pass
    raise ValueError('invalid date; use YYYY-MM-DD or DD-MM-YYYY')

def validate(row):
    r = {k: str(row.get(k,'') or '').strip() for k in FIELDS}
    for k in ('name','email','role'):
        if not r[k]:
            raise ValueError(f'{k} is required')
    for k in ('name','role','owner'):
        r[k]=' '.join(r[k].split())
    r['email'] = r['email'].lower()
    if not EMAIL.fullmatch(r['email']):
        raise ValueError('invalid email')
    r['stage'] = normalize_stage(r['stage'] or 'Applied')
    if r['stage'] is None:
        raise ValueError('invalid stage')
    r['applied_date'] = parse_date(r['applied_date'], True)
    for k in ('last_contact','next_followup'):
        r[k] = parse_date(r[k])
    return r

def import_csv(text):
    reader = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
        raise ValueError('CSV requires headers: '+', '.join(FIELDS))
    valid, issues, seen, corrections = [], [], set() , []
    for number, row in enumerate(reader, start=2):
        if number > 5001:
            raise ValueError('Maximum 5,000 candidate rows per import')
        try:
            r = validate(row)
            changed=[k for k in FIELDS if str(row.get(k,'') or '').strip()!=r[k]]
            if changed: corrections.append({'csv_row':number,'normalized_fields':', '.join(changed)})
            key = (r['email'],r['role'].casefold())
            if key in seen:
                raise ValueError('duplicate email + role within uploaded file')
            seen.add(key)
            valid.append(r)
        except ValueError as exc:
            issues.append({'csv_row':number,'reason':str(exc)})
    return valid, issues, corrections

def overdue(records, as_of=None, threshold_days=0):
    as_of = as_of or date.today()
    cutoff = as_of - timedelta(days=threshold_days)
    return [r for r in records if r['stage'] in ACTIVE and r.get('next_followup')
            and date.fromisoformat(r['next_followup']) < cutoff]

def metrics(records, as_of=None, threshold_days=0):
    late = overdue(records,as_of,threshold_days)
    return {'total':len(records),'active':sum(r['stage'] in ACTIVE for r in records),
            'overdue':len(late),'unassigned':sum(r['stage'] in ACTIVE and not r.get('owner') for r in records),
            'joined':sum(r['stage']=='Joined' for r in records)}

def summary(records, as_of=None, threshold_days=0):
    m = metrics(records,as_of,threshold_days)
    return (f"Recruitment operations update: {m['total']} applications, {m['active']} active, "
            f"{m['joined']} joined. {m['overdue']} overdue follow-ups and {m['unassigned']} "
            "active candidates without an owner. Next action: review overdue cases, "
            "assign owners, and confirm outstanding handoffs.")


# PHASE3_MARKER
from datetime import datetime as _dt

def stage_age_rows(records, activity, as_of=None):
    """Current-stage ages. Exact when a stage-entry audit exists; otherwise estimated from applied_date."""
    from datetime import date
    as_of=as_of or date.today()
    latest={}
    for event in activity:
        cid=event['candidate_id']
        if cid not in latest or event['changed_at']>latest[cid]['changed_at']:
            latest[cid]=event
    rows=[]
    for r in records:
        if r['stage'] not in ACTIVE: continue
        event=latest.get(r['id'])
        if event and event['new_stage']==r['stage']:
            started=_dt.fromisoformat(event['changed_at']).date()
            confidence='Measured from stage-change audit'
        else:
            try: started=date.fromisoformat(r['applied_date'])
            except (ValueError,TypeError): continue
            confidence='Estimated upper bound from application date'
        rows.append({'candidate_id':r['id'],'name':r['name'],'stage':r['stage'],
                     'owner':r.get('owner') or 'Unassigned',
                     'days_in_current_stage':max(0,(as_of-started).days),
                     'basis':confidence})
    return rows

def workload_rows(records, as_of=None, threshold_days=0):
    from collections import defaultdict
    late_ids={r['id'] for r in overdue(records,as_of,threshold_days)}
    grouped=defaultdict(lambda:{'active':0,'overdue':0})
    for r in records:
        if r['stage'] not in ACTIVE: continue
        key=r.get('owner') or 'Unassigned'
        grouped[key]['active']+=1
        grouped[key]['overdue']+=int(r['id'] in late_ids)
    return [{'recruiter':k,**v} for k,v in sorted(grouped.items())]
