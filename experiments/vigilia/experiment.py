"""Frozen protocol replay. Run dev first, save chosen constants, run holdout exactly once."""
import json,random,sys,pathlib,statistics,hashlib
from collections import defaultdict
from mnemos.drift_artificial import baseline_trace,_vigilia_trace
ROOT=pathlib.Path(__file__).parent
P=json.loads((ROOT/'protocol.json').read_text())
F=P['positive_families']+P['negative_families']
def data(split):
    start,end=P[split+'_seeds'];out=[]
    for j,f in enumerate(F):
        for seed in range(start,end+1):
            rng=random.Random(seed+10000*j);base=rng.uniform(.08,.18)
            strong=rng.uniform(.39,.49);moderate=rng.uniform(.23,.31)
            onset=P['onset'];n=P['series_length']
            def prob(t):
                if f=='improvement':return .48 if t<onset else base
                if t<onset or f=='stable':return base
                if f=='abrupt_strong':return base+strong
                if f=='abrupt_moderate':return base+moderate
                if f=='gradual':return base+strong*min(1,(t-onset+1)/180)
                if f=='pulse':return base+.50 if t<onset+14 else base
            out.append((f,seed,[int(rng.random()<prob(t)) for t in range(n)]))
    return out
def score(raw, get):
    rows=[]
    for f,seed,e in raw:
        a=get(e);pos=f in P['positive_families'];first=next((i for i in a if i>=P['onset']),None) if pos else None
        rows.append(dict(family=f,seed=seed,detect=first is not None,delay=first-P['onset'] if first is not None else P['miss_penalty'] if pos else None,pre=pos and any(i<P['onset'] for i in a),false=not pos and bool(a),total_alert_samples=len(a)))
    z=[x for x in rows if x['family'] in P['positive_families']]
    by={f:dict(n=sum(r['family']==f for r in rows),detected=sum(r['family']==f and r['detect'] for r in rows),false=sum(r['family']==f and r['false'] for r in rows),pre=sum(r['family']==f and r['pre'] for r in rows),mean_penalized_delay=statistics.mean(r['delay'] for r in rows if r['family']==f) if f in P['positive_families'] else None) for f in F}
    return dict(n=len(rows),detected=sum(x['detect'] for x in z),positive_count=len(z),negative_false_series=sum(x['false'] for x in rows),pre_onset_series=sum(x['pre'] for x in rows),mean_penalized_delay=statistics.mean(x['delay'] for x in z),family=by,rows=rows)
def compact(s):return {k:v for k,v in s.items() if k!='rows'}
def run(split,config=None):
    raw=data(split);a=score(raw,baseline_trace)
    def candidate(delta,effect):return score(raw,lambda e:[r['index'] for r in _vigilia_trace(e,delta,effect) if r['direction']=='degradation'])
    if split=='dev':
        options=[]
        for d in P['candidate_grid']['delta']:
            for e in P['candidate_grid']['minimum_effect']:
                b=candidate(d,e);safe=b['negative_false_series']<=a['negative_false_series']+1 and b['pre_onset_series']<=a['pre_onset_series']+1 and b['detected']>=a['detected']-1
                options.append({'delta':d,'effect':e,'eligible':safe,**compact(b)})
        eligible=[x for x in options if x['eligible']]
        chosen=min(eligible,key=lambda x:(x['mean_penalized_delay'],x['delta'],-x['effect'])) if eligible else {'delta':.002,'effect':.15}
        return {'split':'dev','protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),'baseline':compact(a),'selection_satisfied':bool(eligible),'chosen':{'delta':chosen['delta'],'effect':chosen['effect']},'options':options}
    b=candidate(config['delta'],config['effect'])
    gates={'recall_not_worse':b['detected']>=a['detected'],'false_alarms':b['negative_false_series']<=a['negative_false_series']+1,'pre_onset_alarms':b['pre_onset_series']<=a['pre_onset_series']+1,'delay_improvement_10pct':b['mean_penalized_delay']<=.90*a['mean_penalized_delay'],'each_positive_family':all(b['family'][f]['detected']>=a['family'][f]['detected']-1 for f in P['positive_families'])}
    return {'split':'holdout','protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),'config':config,'baseline':a,'candidate':b,'gate':gates,'passed':all(gates.values()),'promoted':False}
if __name__=='__main__':
    split=sys.argv[1]
    config=json.loads((ROOT/'dev-result.json').read_text())['chosen'] if split=='holdout' else None
    result=run(split,config)
    (ROOT/(split+'-result.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('options','baseline','candidate')}));print('baseline',compact(result['baseline']))
    if 'candidate' in result:print('candidate',compact(result['candidate']))
