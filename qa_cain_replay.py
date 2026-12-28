
import json,random,hashlib,sys,threading,urllib.request,time
from pathlib import Path
from mnemos import Engine
from mnemos.webstudio import server
from mnemos.cain_replay import Memory
q=Path(sys.argv[1]);q.mkdir();e=Engine(q/'host.sqlite');ck=[]
def check(n,v):
    assert v,n;ck.append(n)
def seed(name,ordered=True):
    rng=random.Random(12 if name=='fall' else 73)
    with e.db() as db:
     db.execute('BEGIN IMMEDIATE')
     for split,count in [('train',80),('retention',40),('recent',40)]:
        labels=[0]*(count//2)+[1]*(count//2)
        if not ordered or split!='train':rng.shuffle(labels)
        for i,y in enumerate(labels):
            v=(1 if y else -1)*(.16+rng.random()*.08)
            e._insert(db,(name,'task','schema'),dict(id=f'{name}-{split}-{i}',x={'x':v},y=y,split=split),'local')
seed('fall');seed('normal',False)
s=server(e);t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
base=f'http://127.0.0.1:{s.server_port}';token=json.load(urllib.request.urlopen(base+'/api/session'))['token']
def action(project,a,**kw):
    req=urllib.request.Request(base+'/api/action',data=json.dumps({'action':a,'project':project,'task':'task','schema':'schema',**kw}).encode(),headers={'X-Mnemos-Session':token,'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req))['result']
def wait_guard():
    from mnemos.cain24_service import guard
    end=time.monotonic()+60
    while True:
        try:guard();return
        except ValueError:
            if time.monotonic()>end:raise
            time.sleep(2)
try:
    wait_guard()
    old=hashlib.sha256((q/'host.sqlite').read_bytes()).hexdigest()
    r=action('fall','replay',backend='sgd-reference',size=10)
    print(json.dumps(r,ensure_ascii=False),flush=True)
    check('ordinary-strategies-exhausted',max(min(r[k]['retention'],r[k]['recent']) for k in ('recent_only','all_history','sampled_replay'))<.7)
    check('real-cain-new-recipe',r['cain']['status']=='recipe_validated' and r['cain']['route']=='generated')
    check('real-holdout-gain',r['cain']['retention_balanced']>=.7 and r['cain']['recent_balanced']>=.7 and r['cain']['recent_balanced']>=r['cain']['baseline_recent_balanced']+.02)
    check('budget-no-increase',r['cain']['update_budget']==80 and r['cain']['updates']<=80)
    check('no-auto-promotion',not r['promoted'] and not r['cain']['promoted'])
    check('real-cain-mlp-cold-start',r['cain']['neural']['status']=='cold_start' and r['cain']['neural']['samples']==1)
    check('host-byte-preserved',old==hashlib.sha256((q/'host.sqlite').read_bytes()).hexdigest())
    again=action('fall','replay',backend='sgd-reference',size=10)
    check('receipt-reuse',again['cain']['reused_receipt'])
    m=Memory(e.path,('fall','task','schema'))
    with m.connect() as c:
        check('recipe-saved',c.execute('select count(*) from recipes').fetchone()[0]==1)
        check('graph-persisted',len(json.loads(c.execute('select state from graph').fetchone()[0])['eventos'])==1)
        neural=json.loads(c.execute('select state from neural').fetchone()[0]);check('mlp-independent-no-training',neural['state']['functionalGuard'] is None and len(neural['features'])==8 and len(neural['receipts'])==1)
        check('sqlite-ok',c.execute('pragma integrity_check').fetchone()[0]=='ok')
    normal=action('normal','replay',backend='sgd-reference',size=10)
    check('ordinary-sufficient-no-cain',normal['cain']['status']=='native_sufficient')
    check('no-normal-memory',not (q/'CAIN_MNEMOS_R24'/__import__('mnemos.core',fromlist=['digest']).digest([str(e.path.resolve()),'normal','task','schema'])).exists())
    # No cross-scope data can enter the creative fallback; source-private rule tested with independent mock transfer metadata.
    from mnemos.cain_replay import fallback
    check('protected-scope-refused',fallback(e,('NERAEL_TEST','task','schema'),'sgd-reference',r)['status']=='protected_scope')
    check('source-scope-isolation',len(m.known())==1 and Memory(e.path,('other','task','schema')).known()==[])
    # A third entirely new fixture has opposite holdout labels.
    rng=random.Random(31)
    with e.db() as db:
      db.execute('BEGIN IMMEDIATE')
      for split,count in [('train',80),('retention',40),('recent',40)]:
       labels=[0]*(count//2)+[1]*(count//2)
       for i,y in enumerate(labels):
        v=(1 if y else -1)*(.16+rng.random()*.08);label=y if split=='train' else 1-y
        e._insert(db,('negative','task','schema'),dict(id=f'negative-{split}-{i}',x={'x':v},y=label,split=split),'local')
    wait_guard()
    neg=action('negative','replay',backend='sgd-reference',size=10)
    check('holdout-rejects-opposite-labels',neg['cain']['status']=='recipe_rejected' and not neg['cain']['promoted'])
    check('negative-verified-neural-label',neg['cain']['neural']['status']=='cold_start' and neg['cain']['neural']['samples']==1)
    check('rejected-recipe-not-promoted-library',Memory(e.path,('negative','task','schema')).known()==[])
    with e.db() as db:
      db.execute('BEGIN IMMEDIATE')
      e._insert(db,('fall','task','schema'),dict(id='test-local-transfer-origin',x={'x':.1234},y=1,split='train'),'other-project:fixture')
    ext=action('fall','replay',backend='sgd-reference',size=10)
    check('external-replay-memories-refused',ext['cain']['status']=='external_rows_excluded')
    proof={'checks':ck,'negative':neg['cain'],'external':ext['cain'],'ordinary':{k:r[k] for k in ('recent_only','all_history','sampled_replay')},'cain':r['cain'],'normal_case':normal['cain']}
    (q/'proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(proof,ensure_ascii=False))
finally:s.shutdown();s.server_close();t.join()

