"""Strict static event-log ingestion. Sequence wins; otherwise preserve record order."""
import csv
import io
import json
import re

def event_sequence(text):
    return [s for s in re.split(r'[\s,→]+',text.strip()) if s]

def load_log(text, format='text'):
    if format == 'text':
        cases=[]
        for i,line in enumerate(text.splitlines(),1):
            if not line.strip(): continue
            if ':' in line: case,events=line.split(':',1)
            else: case,events=f'Case {i}',line
            if not case.strip(): raise ValueError(f'Line {i}: missing case identifier.')
            cases.append(dict(case_id=case.strip(),events=event_sequence(events)))
    elif format == 'json':
        data=json.loads(text)
        if not isinstance(data,list): raise ValueError('JSON must be an array of cases or event records.')
        if data and all(isinstance(r,dict) and 'events' in r for r in data):
            cases=[]
            for r in data:
                if not isinstance(r.get('case_id'),str) or not r['case_id'].strip(): raise ValueError('Each case needs a nonempty string case_id.')
                if not isinstance(r['events'],list) or any(not isinstance(e,str) or not e.strip() for e in r['events']): raise ValueError('events must be an array of nonempty strings.')
                cases.append(dict(case_id=r['case_id'],events=r['events']))
        else: cases=records_to_cases(data)
    elif format == 'csv':
        reader=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
        if not reader.fieldnames or not {'case_id','event'}<=set(reader.fieldnames): raise ValueError('CSV requires case_id and event columns.')
        if len(reader.fieldnames)!=len(set(reader.fieldnames)): raise ValueError('Duplicate CSV column names.')
        cases=records_to_cases(list(reader))
    else: raise ValueError('Choose text, CSV, or JSON.')
    if not cases: raise ValueError('The log contains no cases. Use C001: to represent an empty sequence.')
    ids=[c['case_id'] for c in cases]
    if len(set(ids)) != len(ids): raise ValueError('Duplicate case identifier in case-form input.')
    if sum(len(c['events']) for c in cases)>100000: raise ValueError('Interactive limit: 100,000 total events.')
    return cases

def records_to_cases(records):
    groups={}
    for i,r in enumerate(records,1):
        if not isinstance(r,dict): raise ValueError(f'Record {i}: expected an object.')
        for key in ('case_id','event'):
            if not isinstance(r.get(key),str) or not r[key].strip(): raise ValueError(f'Record {i}: {key} must be a nonempty string.')
        seq=r.get('sequence')
        if seq not in (None,''):
            if isinstance(seq,bool) or not re.fullmatch(r'[1-9][0-9]*',str(seq)): raise ValueError(f'Record {i}: sequence must be a positive integer.')
            seq=int(seq)
        else: seq=None
        groups.setdefault(r['case_id'],[]).append((seq,r['event']))
    cases=[]
    for case,rows in groups.items():
        present=[s is not None for s,e in rows]
        if any(present):
            if not all(present): raise ValueError(f'{case}: sequence values must be present for every record or none.')
            if len({s for s,e in rows}) != len(rows): raise ValueError(f'{case}: duplicate sequence values.')
            rows.sort(key=lambda x:x[0])
        cases.append(dict(case_id=case,events=[e for s,e in rows]))
    return cases
