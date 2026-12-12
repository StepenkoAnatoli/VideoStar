"""Summarize scored, anonymous Pip/Final first exposures. No inference from absent data."""
import csv,json,sys
from itertools import product
fields='code version audio review limit_total before_work inferred_charge obscured'.split()
def summarize(f):
 rows=csv.DictReader(f)
 if rows.fieldnames!=fields:raise ValueError('Unexpected columns')
 seen=set()
 groups={v+'-'+a:dict(viewers=0,complete=0,missed_total=0,missed_stop=0,missed_review=0,charge=0,obscured=0) for v,a in product(('Pip','Final'),('on','mute'))}
 for i,r in enumerate(rows,2):
  if None in r or not r['code'] or r['code'].strip()!=r['code'] or r['code'] in seen or r['version'] not in ('Pip','Final') or r['audio'] not in ('on','mute') or any(r[k] not in ('0','1') for k in fields[3:]):raise ValueError('Invalid or repeated exposure at row '+str(i))
  seen.add(r['code'])
  g=groups[r['version']+'-'+r['audio']]
  g['viewers']+=1
  g['complete']+=int(all(r[k]=='1' for k in fields[3:6]) and r['inferred_charge']=='0')
  g['missed_review']+=int(r['review']=='0')
  g['missed_total']+=int(r['limit_total']=='0')
  g['missed_stop']+=int(r['before_work']=='0')
  g['charge']+=int(r['inferred_charge'])
  g['obscured']+=int(r['obscured'])
 for g in groups.values():
  g['action']='inspect player' if g['obscured'] else 'revisit explanation' if max(g['missed_review'],g['missed_total'],g['missed_stop'],g['charge'])>=2 else 'collect' if g['viewers']<5 else 'compare raw counts'
 return dict(status='pending' if not seen else 'exploratory',groups=groups)
if __name__=='__main__':
 with open(sys.argv[1],newline='') as f:print(json.dumps(summarize(f),indent=2))
