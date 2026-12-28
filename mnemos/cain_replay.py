
"""CAIN R24 creative replay; private local numeric scopes only, no promotion."""
from pathlib import Path
import hashlib,json,sqlite3,subprocess,random,math,time,logging
from . import cain24_service as cain
from .core import identifier,digest,learner
ROOT=Path(__file__).resolve().parent/'cain24'
def source_allowed(r):
    return r['source'] in ('local','observation','quarantine-review')
def score(model,rows):
    vals=[]
    for y in (0,1):
        batch=[x for x in rows if x['y']==y]
        if len(batch)<5:raise ValueError('Too few samples per class.')
        vals.append(sum(int(model.probability(json.loads(x['x']))>=.5)==y for x in batch)/len(batch))
    return sum(vals)/2
def contract(rows):
    n=len(rows);frac=min(sum(r['y']==0 for r in rows),sum(r['y']==1 for r in rows))/n
    actions=[]
    def add(id,role,req,assign):actions.append({'id':id,'role':role,'requires':req,'delta':[],'assign':assign})
    add('all','sample-full',[[0,0,0]],[[0,1]])
    if frac>=.15:add('balanced-half','sample-balanced',[[0,0,0]],[[0,2]])
    add('chronological','order-time',[[0,1,2],[1,0,0]],[[1,1]])
    add('interleave-classes','order-class',[[0,1,2],[1,0,0]],[[1,2]])
    add('interleave-recent','order-recent',[[0,1,2],[1,0,0]],[[1,3]])
    add('one-pass','epochs-one',[[1,1,3],[2,0,0]],[[2,1]])
    add('two-passes','epochs-two',[[0,2,2],[1,1,3],[2,0,0]],[[2,2]]) # total updates bounded by all-history
    add('evaluate','verify',[[2,1,2],[3,0,0]],[[3,1]])
    return {'version':3,'goal':'plan','id':'mnemos-'+digest([n,round(frac,3)])[:20],'context':{'domain':'bookkeeping','initial':[0,0,0,0],'limits':[2,3,2,1],'target':[[3,1,1]],'actions':actions,'horizon':4},'constraints':{'budget':450,'alternatives':8}}
def replay(path,rows):
    allowed={'all','balanced-half','chronological','interleave-classes','interleave-recent','one-pass','two-passes','evaluate'}
    if len(path)!=4 or any(x not in allowed for x in path):raise ValueError('Invalid recipe.')
    chosen=list(rows)
    if path[0]=='balanced-half':
        groups=[[r for r in rows if r['y']==y] for y in (0,1)]
        k=min(len(rows)//4,*map(len,groups))
        chosen=[q for r in zip(*[g[:k] for g in groups]) for q in r]
    elif path[0]!='all':raise ValueError('Bad sampling.')
    if path[1]=='interleave-classes':
        groups=[[r for r in chosen if r['y']==y] for y in (0,1)]
        # Retain every selected row exactly, including class imbalance.
        chosen=[]
        for i in range(max(map(len,groups))):
            for g in groups:
                if i<len(g):chosen.append(g[i])
    elif path[1]=='interleave-recent':
        mid=len(chosen)//2;parts=[chosen[:mid],chosen[mid:]]
        chosen=[r for i in range(max(map(len,parts))) for g in parts for r in g[i:i+1]]
    elif path[1]!='chronological':raise ValueError('Bad order.')
    if path[2]=='two-passes' and path[0]=='balanced-half':chosen=chosen*2
    elif path[2]!='one-pass':raise ValueError('Bad epoch count.')
    if path[3]!='evaluate' or len(chosen)>len(rows):raise ValueError('Budget exceeded.')
    return chosen
def fit(backend,seq):
    m=learner(backend)
    for r in seq:m.learn(json.loads(r['x']),r['y'])
    return m
class Memory:
    def __init__(self,path,scope):
        self.project=digest([str(path.resolve()),*scope])
        self.root=path.parent/'CAIN_MNEMOS_R24'/self.project;self.root.mkdir(parents=True,exist_ok=True)
        self.db=self.root/'memory.sqlite'
        with self.connect() as c:c.executescript('CREATE TABLE IF NOT EXISTS recipes(id TEXT PRIMARY KEY,payload TEXT NOT NULL,sha TEXT NOT NULL); CREATE TABLE IF NOT EXISTS outcomes(id TEXT PRIMARY KEY,payload TEXT NOT NULL,sha TEXT NOT NULL); CREATE TABLE IF NOT EXISTS graph(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,sha TEXT NOT NULL); CREATE TABLE IF NOT EXISTS neural_evidence(seq INTEGER PRIMARY KEY AUTOINCREMENT,receipt TEXT UNIQUE,payload TEXT NOT NULL,sha TEXT NOT NULL); CREATE TABLE IF NOT EXISTS neural(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,sha TEXT NOT NULL);')
    def connect(self):return sqlite3.connect(self.db,timeout=5)
    def graph(self,c,event=None,alternatives=()):
        row=c.execute('SELECT state,sha FROM graph WHERE id=1').fetchone();state=json.loads(row[0]) if row else None
        if row and cain.digest(state)!=row[1]:raise ValueError('Grafo CAIN alterado.')
        cain.verified_assets(ROOT/'planning')
        cmd=[cain.node(),'--permission','--allow-fs-read='+str(ROOT),str(ROOT/'graph_bridge.cjs')]
        out=subprocess.run(cmd,input=cain.canonical({'project':self.project,'state':state,'event':event,'alternatives':list(alternatives)}),capture_output=True,text=True,encoding='utf8',timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        r=json.loads(out.stdout)
        if out.returncode or not r.get('ok') or r['state']['projeto']!=self.project:raise ValueError('Grafo CAIN recusado.')
        return r
    def previous(self,fingerprint):
        with self.connect() as c:r=c.execute('SELECT payload,sha FROM outcomes WHERE id=?',(fingerprint,)).fetchone()
        if not r:return None
        p=json.loads(r[0])
        if cain.digest(p)!=r[1]:raise ValueError('Recibo CAIN corrompido.')
        return {**p,'reused_receipt':True}
    def known(self):
        out=[]
        with self.connect() as c:
            for raw,sha in c.execute('SELECT payload,sha FROM recipes ORDER BY id LIMIT 32'):
                p=json.loads(raw)
                if cain.digest(p)!=sha:raise ValueError('Receita CAIN alterada.')
                out.append(p)
            if out:
                g=self.graph(c,alternatives=out);out.sort(key=lambda a:-g['scores'].get('>'.join(a['roles']),.5))
        return out
    def neural_observe(self,c,fingerprint,x,accepted):
        # Actual objective outcome is already independently measured by MNEMOS;
        # no external labels, 3D weights or fixture replay are imported.
        if len(x)!=8 or any(not math.isfinite(v) or not 0<=v<=1 for v in x):raise ValueError('Invalid descriptors.')
        n=c.execute('SELECT coalesce(max(seq),0) FROM neural_evidence').fetchone()[0]+1
        event={'receipt':fingerprint,'cycle':n,'x':x,'y':int(accepted)}
        c.execute('INSERT INTO neural_evidence(seq,receipt,payload,sha) VALUES(?,?,?,?)',(n,fingerprint,cain.canonical(event),cain.digest(event)))
        evidence=[]
        for raw,sha in c.execute('SELECT payload,sha FROM neural_evidence ORDER BY seq'):
            e=json.loads(raw)
            if cain.digest(e)!=sha:raise ValueError('Neural evidence corrupted.')
            evidence.append(e)
        row=c.execute('SELECT state,sha FROM neural WHERE id=1').fetchone();saved=json.loads(row[0]) if row else None
        if row and cain.digest(saved)!=row[1]:raise ValueError('Neural snapshot corrupted.')
        cmd=[cain.node(),'--permission','--allow-fs-read='+str(ROOT),str(ROOT/'neural_bridge.cjs')]
        out=subprocess.run(cmd,input=json.dumps({'project':self.project,'saved':saved,'evidence':evidence},ensure_ascii=False,separators=(',',':')),capture_output=True,text=True,encoding='utf8',timeout=20,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        res=json.loads(out.stdout)
        if out.returncode or not res.get('ok'):raise ValueError('CAIN MLP unavailable.')
        c.execute('INSERT OR REPLACE INTO neural VALUES(1,?,?)',(json.dumps(res['state'],ensure_ascii=False,separators=(',',':')),cain.digest(res['state'])))
        return res['result']
    def remember(self,fingerprint,p,recipe,accepted,descriptors=None):
        from datetime import datetime,timezone
        with self.connect() as c:
            c.execute('BEGIN IMMEDIATE')
            if c.execute('SELECT 1 FROM outcomes WHERE id=?',(fingerprint,)).fetchone():return
            if descriptors is not None:
                c.execute('SAVEPOINT neural_write')
                try:p['neural']=self.neural_observe(c,fingerprint,descriptors,accepted);c.execute('RELEASE neural_write')
                except Exception as exc:
                    c.execute('ROLLBACK TO neural_write');c.execute('RELEASE neural_write');p['neural']={'status':'unavailable','reason':type(exc).__name__}
            c.execute('INSERT INTO outcomes VALUES(?,?,?)',(fingerprint,cain.canonical(p),cain.digest(p)))
            if recipe:
                if accepted:c.execute('INSERT OR IGNORE INTO recipes VALUES(?,?,?)',(cain.digest(recipe),cain.canonical(recipe),cain.digest(recipe)))
                g=self.graph(c,{'id':fingerprint,'roles':recipe['roles'],'ok':bool(accepted),'at':datetime.now(timezone.utc).isoformat()})
                c.execute('INSERT OR REPLACE INTO graph VALUES(1,?,?)',(cain.canonical(g['state']),cain.digest(g['state'])))
def fallback(host,scope,backend,normal):
    if any('nerael' in x.casefold() for x in scope):return {'status':'protected_scope','promoted':False}
    if backend!='sgd-reference':return {'status':'unsupported_backend','promoted':False}
    baseline=max(min(normal[k]['retention'],normal[k]['recent']) for k in ('recent_only','all_history','sampled_replay'))
    if baseline>=.70:return {'status':'native_sufficient','promoted':False}
    with host.db() as c:
        rows,old,new=[list(map(dict,host._rows(c,scope,s))) for s in ('train','retention','recent')]
    if any(not source_allowed(r) for r in rows+old+new):return {'status':'external_rows_excluded','promoted':False}
    if len(rows)>5000 or any(len(x)>5000 or min(sum(r['y']==y for r in x) for y in (0,1))<10 for x in (rows,old,new)):return {'status':'insufficient_or_over_budget','promoted':False}
    # Rows stay inside MNEMOS; the planner gets only a bounded symbolic DSL.
    # Select recipe using a stratified deterministic development subset of train, not either final validation split.
    dev_ids=set()
    for y in (0,1):
        group=sorted((r for r in rows if r['y']==y),key=lambda r:digest(['dev-v1',r['id']]))
        dev_ids.update(r['id'] for r in group[:max(5,len(group)//4)])
    fitrows=[r for r in rows if r['id'] not in dev_ids];dev=[r for r in rows if r['id'] in dev_ids]
    if min(sum(r['y']==y for r in fitrows) for y in (0,1))<5:return {'status':'insufficient_development','promoted':False}
    m=Memory(host.path,scope)
    fingerprint=digest([scope,backend,normal,m.project,[[[r['id'],r['x'],r['y']] for r in z] for z in (rows,old,new)]])
    previous=m.previous(fingerprint)
    if previous:return previous
    q=contract(fitrows)
    def valid_candidate(recipe):
        try:
            ctx=q['context'];state=list(ctx['initial']);roles=[]
            ops={a['id']:a for a in ctx['actions']}
            for key in recipe['path']:
                a=ops[key]
                if not all(lo<=state[i]<=hi for i,lo,hi in a['requires']):return -1
                for i,v in a['assign']:state[i]=v
                roles.append(a['role'])
            if roles!=recipe['roles'] or not all(lo<=state[i]<=hi for i,lo,hi in ctx['target']):return -1
            seq=replay(recipe['path'],fitrows)
            return score(fit(backend,seq),dev)
        except (ValueError,KeyError):return -1
    known=m.known();ranked=sorted(((valid_candidate(a),a) for a in known),key=lambda z:-z[0])
    route='known'
    if not ranked or ranked[0][0]<.70:
        result=cain.request(ROOT,m.root/'planning-history',{'request':q,'mode':'adaptive'})
        cain.check_result(q,result['result'])
        recipes=[{'path':a['path'],'roles':a['roles'],'receipt':result['receipt']['receipt']} for a in result['result']['alternatives']]
        ranked=sorted(((valid_candidate(a),a) for a in recipes),key=lambda z:-z[0]);route='generated'
    if not ranked or ranked[0][0]<.70:
        p={'status':'no_development_solution','promoted':False,'route':route};m.remember(fingerprint,p,None,False);return p
    dev_score,recipe=ranked[0]
    # Evaluate the single chosen recipe exactly once on the two disjoint final sets.
    seq=replay(recipe['path'],rows);model=fit(backend,seq);r,n=score(model,old),score(model,new)
    native_full=fit(backend,rows);b0,b1=score(native_full,old),score(native_full,new)
    ok=r>=max(.70,b0-.02) and n>=max(.70,b1+.02) and min(r,n)>=baseline+.02
    p={'status':'recipe_validated' if ok else 'recipe_rejected','route':route,'recipe':recipe['path'],'development_balanced':dev_score,'retention_balanced':r,'recent_balanced':n,'baseline_retention_balanced':b0,'baseline_recent_balanced':b1,'promoted':False,'update_budget':len(rows),'updates':len(seq),'cain_receipt':recipe['receipt'],'scope':'one project; native model not modified'}
    descriptors=[min(1,len(rows)/5000),min(sum(r['y']==0 for r in rows),sum(r['y']==1 for r in rows))/len(rows)*2,min(1,len(json.loads(rows[0]['x']))/128),len(seq)/len(rows)/(2 if 'two-passes' in recipe['path'] else 1),len(seq)/len(rows),dev_score,float('interleave-classes' in recipe['path'] or 'interleave-recent' in recipe['path']),float('two-passes' in recipe['path'])]
    m.remember(fingerprint,p,recipe,ok,descriptors)
    return p

