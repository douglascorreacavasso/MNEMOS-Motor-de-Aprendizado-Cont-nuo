import random,pytest
from mnemos import Engine
from mnemos.core import learner
from mnemos.mlp_reference import MLPReference,DynamicMLPReference
from mnemos.grafo_contextual import importar_contexto

def test_supervised_nonlinear_learning():
    m=learner('mlp-reference')
    data=[({'a':float(a),'b':float(b)},a^b)for a in (0,1)for b in (0,1)]
    rng=random.Random(5)
    for _ in range(500):
        rng.shuffle(data)
        for x,y in data:m.learn(x,y)
    assert all((m.probability(x)>.5)==bool(y)for x,y in data)

def test_dynamic_growth_preserves_function_and_is_bounded():
    m=DynamicMLPReference()
    for i in range(40):m.learn({'a':1.},i%2)
    p=m.probability({'a':1.,'b':.4})
    assert m.expand() and m.n==12
    assert m.probability({'a':1.,'b':.4})==p
    for _ in range(30):m.expand()
    assert m.n==32
    assert all(len(w)==32 for w in m.W.values())

def test_dynamic_growth_deterministic_replay():
    a,b=learner('mlp-dynamic-reference'),learner('mlp-dynamic-reference')
    for i in range(512):
        x={'a':1.}
        a.learn(x,i%2);b.learn(x,i%2)
    assert a.n>8 and a.n<=32 and a.growth==b.growth
    assert a.probability({'a':1.})==b.probability({'a':1.})

def contrato(): return {'fields':{'ratio':{'unit':'1','min':-4,'max':4}},'label_meaning':{'0':'falha','1':'acerto'},'license':'fixture'}

def ev(i,group,ratio,y):
    return {'project':'ORIGAMI','task':'cola','schema_id':'grafo-transicao-v1','event_id':str(i),'x':{'origem':'v','acao':'cola','destino':'resultado fora das features','contexto':{'grupo':group,'ratio':ratio,'sucesso':999}},'y':y}

def test_context_group_split_and_duplicates(tmp_path):
    e=Engine(tmp_path/'db')
    rows=[ev(1,'A',.1,True),ev(2,'B',.2,False),ev(3,'C',.3,True)]
    groups={'A':'train','B':'retention','C':'recent'}
    a=importar_contexto(e,rows,project='ORIGAMI',task='cola',schema_id='contexto-v1',contract=contrato(),groups=groups)
    b=importar_contexto(e,rows,project='ORIGAMI',task='cola',schema_id='contexto-v1',contract=contrato(),groups=groups)
    assert a['inseridos']==3 and b['inseridos']==0
    assert e.recall('ORIGAMI','cola','contexto-v1',{'ratio':.1})[0]['x']=={'ratio':.1}
    with pytest.raises(ValueError,match='idênticas'):importar_contexto(e,[ev(1,'A',.2,True),ev(2,'B',.2,False),ev(3,'C',.3,True)],project='ORIGAMI',task='cola',schema_id='contexto-v1',contract=contrato(),groups=groups)
