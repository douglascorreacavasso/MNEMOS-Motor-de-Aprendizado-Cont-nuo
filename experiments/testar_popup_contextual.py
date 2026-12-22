"""Domain test. Real ORIGAMI virtual audit of original and perturbed anchors;
no physical fixture or neural certification. Fourth split never imported into Engine."""
import argparse,collections,hashlib,importlib.util,json,random,tempfile,sys
from pathlib import Path
from mnemos import Engine
from mnemos.core import learner,digest
from mnemos.grafo_contextual import importar_contexto
from mnemos.mlp_reference import MLPReference
def run(data,graphlib):
 d=json.loads(Path(data).read_text());rows=d['rows']
 names=sorted({r['group']for r in rows},key=lambda s:hashlib.sha256(('portfolio-v1:'+s).encode()).hexdigest())
 groups={g:s for gs,s in [(names[:11],'train'),(names[11:15],'retention'),(names[15:19],'recent'),(names[19:],'blind')]for g in gs}
 parts={s:[]for s in ['train','retention','recent','blind']};seen={};drop=0
 # Predefined order; deduplicate x across groups without consulting labels.
 for s in parts:
  for r in rows:
   if groups[r['group']]!=s:continue
   key=digest(r['x'])
   if key in seen and seen[key]!=s:drop+=1;continue
   seen[key]=s;parts[s].append(r)
 assert all(len(a)>=20 and len({r['y']for r in a})==2 for a in parts.values())
 spec=importlib.util.spec_from_file_location('grafo_original',graphlib)
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 scope=('ORIGAMI','triagem-colagem','popup-colagem-contextual-v1')
 fields={k:{'unit':'adimensional','min':-4,'max':4}for k in rows[0]['x']}
 contract={'fields':fields,'label_meaning':{'0':'aba insuficiente segundo validador P.soltas','1':'sem aviso de aba insuficiente no validador'},'license':'Dados sintéticos de perturbação de modelos do autor; sem garantia de fabricação.'}
 with tempfile.TemporaryDirectory() as t:
  t=Path(t);g=mod.GrafoAprendizado(t/'grafo.sqlite',projeto=scope[0],tarefa=scope[1])
  for s in ('train','retention','recent'):
   for r in parts[s]:
    g.registrar('mecanismo-V','posicionar-cola','colagem-adequada' if not r['y']else 'revisar-cola',sucesso=not r['y'],contexto={'grupo':r['group'],**r['x']},evento_id=digest([d['rev'],r['id']])[:48])
  ev=g.exportar_mnemos();g.fechar()
  engine=Engine(t/'mnemos.sqlite')
  gr={k:v for k,v in groups.items() if v!='blind'}
  imp=importar_contexto(engine,ev,project=scope[0],task=scope[1],schema_id=scope[2],contract=contract,groups=gr)
  replay=importar_contexto(engine,ev,project=scope[0],task=scope[1],schema_id=scope[2],contract=contract,groups=gr)
  assert imp['inseridos']==len(ev) and replay['inseridos']==0
  train=engine.train(*scope,backend='mlp-reference')
  dynamic=engine.train(*scope,backend='mlp-dynamic-reference')
  # evaluate exact same fitted candidate via replay, even if internal gate declined
  with engine.db() as c:
   version=c.execute('SELECT * FROM versions WHERE id=?',(train['version'],)).fetchone()
   m=engine._model(c,version)
   dyn=engine._model(c,c.execute('SELECT * FROM versions WHERE id=?',(dynamic['version'],)).fetchone())
  # external blind evaluation; compare to majority and prior domain rule, never select based on blind.
  def metrics(fn):
   out=[]
   for r in parts['blind']:out.append((bool(not r['y']),float(fn(r['x']))))
   tp=sum(y and p>=.5 for y,p in out);tn=sum(not y and p<.5 for y,p in out);pos=sum(y for y,p in out);neg=len(out)-pos
   return {'n':len(out),'balanced':(tp/pos+tn/neg)/2,'accuracy':(tp+tn)/len(out),'brier':sum((p-y)**2 for y,p in out)/len(out)}
  base=float(sum(not r['y']for r in parts['train']))/len(parts['train'])
  majority=metrics(lambda _:base)
  rule=metrics(lambda x:float(x['posicao']>=-.15))
  neural=metrics(m.probability); neural_dynamic=metrics(dyn.probability)
  # production acceptance intentionally separate from MNEMOS prototype acceptance; no changes outside temporary DB.
  result={'origami_rev':d['rev'],'n':len(rows),'groups':groups,'particoes':{s:len(a)for s,a in parts.items()},'deduplicadas_sem_rotulo':drop,'graph_events':len(ev),'import':imp,'reimport':replay,'mnemos_gate':train,'dynamic_gate':dynamic,'crescimento_dinamico':{'inicial':8,'final':dyn.n,'maximo':dyn.max_hidden,'eventos':dyn.growth},'blind':{'majority':majority,'mrc_rule':rule,'neural':neural,'neural_dynamic':neural_dynamic},'promocao_producao':False,'scope':'triagem de aviso de ancoragem no modelo virtual; perturbações sintéticas de geometria oficial. Não valida cola física.'}
  # re-open and verify prediction candidate replay if accepted
  if train['accepted']:
   before=engine.predict(*scope,parts['blind'][0]['x']);after=Engine(t/'mnemos.sqlite').predict(*scope,parts['blind'][0]['x']);assert before==after
   result['reopen_prediction_identical']=True
  return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('data');p.add_argument('--grafo',required=True);p.add_argument('--out',required=True)
 a=p.parse_args();r=run(a.data,a.grafo);Path(a.out).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps({'particoes':r['particoes'],'gate':r['mnemos_gate'],'dynamic_gate':r['dynamic_gate'],'growth':r['crescimento_dinamico'],'blind':r['blind']},ensure_ascii=False))
