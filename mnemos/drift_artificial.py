"""Experimental, purely numeric artificial-series consumer. No memory/database APIs."""
import statistics
WINDOW=50
THRESHOLD=.25
# Candidate constants frozen by predeclared dev-only selection, never selected on holdout.
CANDIDATE_DELTA=.1
CANDIDATE_EFFECT=.1
MAX_SERIES=2000

def two_window(errors,window=50,threshold=.25):
    """Original MNEMOS drift formula, same result keys and directional threshold."""
    if len(errors)<2*window:return {'status':'insufficient','n':len(errors),'method':'two-window-heuristic'}
    a=statistics.mean(errors[-2*window:-window]);b=statistics.mean(errors[-window:])
    return {'status':'alert' if b-a>=threshold else 'stable','n':2*window,'old_error':a,'recent_error':b,'method':'two-window-heuristic'}

def baseline_trace(errors):
    return [i for i in range(2*WINDOW-1,len(errors)) if two_window(errors[:i+1],WINDOW,THRESHOLD)['status']=='alert']

def _vigilia_trace(errors,delta=CANDIDATE_DELTA,effect=CANDIDATE_EFFECT):
    from ._vigilia_adwin import Adwin
    ad=Adwin(delta)
    events=[]
    for i,x in enumerate(errors):
        n0=ad.tam();s0=ad.media()*n0
        changed=ad.por(x)
        n1=ad.tam();s1=ad.media()*n1
        removed=n0+1-n1
        if not changed or removed<=0 or i<2*WINDOW-1:continue
        old=(s0+x-s1)/removed
        new=s1/n1
        sign='degradation' if new-old>=effect else 'improvement' if old-new>=effect else 'abstain_small_effect'
        events.append({'index':i,'direction':sign,'removed_count':removed,'window_count':n1,'mean_removed':round(old,8),'mean_retained':round(new,8)})
    return events

def analyze(request,*,experimental=False):
    if type(experimental) is not bool:raise ValueError('Opt-in booleano exigido')
    if type(request) is not dict or set(request)!={'schema','origin','errors'} or request['schema']!='mnemos.artificial-drift/1' or request['origin']!='synthetic':
        raise ValueError('Somente série artificial explícita; sem arquivo, memória, pessoa ou banco')
    e=request['errors']
    if type(e) is not list or len(e)>MAX_SERIES or any(type(x) is not int or x not in (0,1) for x in e):
        raise ValueError('errors deve conter até 2000 símbolos binários inteiros')
    a=two_window(e)
    out={'scope':'artificial_binary_only','active':False,'automatic_update':False,'baseline':a,'baseline_alert_indices':baseline_trace(e),'candidate':None}
    if not experimental:return out
    if len(e)<2*WINDOW:
        out['candidate']={'status':'insufficient','events':[],'alert_indices':[],'abstained':True}
        return out
    events=_vigilia_trace(e,delta=CANDIDATE_DELTA,effect=CANDIDATE_EFFECT)
    alarms=[x['index'] for x in events if x['direction']=='degradation']
    out['candidate']={'status':'alert_observed' if alarms else 'no_degradation_alert','events':events,'alert_indices':alarms,'abstained':not bool(alarms),'delta':CANDIDATE_DELTA,'minimum_effect':CANDIDATE_EFFECT,'method':'VIGILIA-0.1.0-own-Adwin','not_proof_of_stability':not bool(alarms)}
    return out
