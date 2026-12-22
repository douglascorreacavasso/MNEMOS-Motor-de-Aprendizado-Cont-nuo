import json, subprocess, sys
import pytest
from mnemos import Engine
from mnemos.grafo import SCHEMA, importar, nome

def evento(i,acao,y,projeto='Fábrica de Fórmulas'):
    return {'project':projeto,'task':'uso','schema_id':SCHEMA,'x':{'origem':'dados','acao':acao,'destino':'ok' if y else 'erro','peso':1.0},'y':y,'event_id':f'e:{i}','source':'grafo-aprendizado'}

def test_importa_sem_duplicar_e_lembra(tmp_path):
    e=Engine(tmp_path/'db'); ev=[evento(0,'busca',True),evento(1,'busca',True),evento(2,'esparsa',False)]
    assert importar(e,ev)['inseridos']==3
    assert importar(e,{'formato':'grafo-aprendizado','eventos':ev})=={'processados':3,'inseridos':0,'duplicados':3,'escopos':[nome('Fábrica de Fórmulas')+'/uso/'+SCHEMA]}
    x={nome('origem.dados'):1,nome('acao.busca'):1,nome('par.dados>busca'):1}
    assert [r['y'] for r in e.recall(nome('Fábrica de Fórmulas'),'uso',SCHEMA,x)]==[1,1,0]

def test_nomes_diferentes_nao_se_misturam():
    assert nome('ação')!=nome('acao') and nome('a b')!=nome('a_b')
    assert len(nome('x'*500))<=80 and nome('simples-1.0')=='simples-1.0'

def test_recusa_o_que_nao_e_do_grafo(tmp_path):
    e=Engine(tmp_path/'db')
    for ruim in ([],{},[dict(evento(0,'a',True),schema_id='outro')],[dict(evento(0,'a',True),y=3)]):
        with pytest.raises(ValueError): importar(e,ruim)

def test_linha_de_comando(tmp_path):
    f=tmp_path/'g.json'; f.write_text(json.dumps([evento(0,'busca',False)]),encoding='utf-8')
    r=subprocess.run([sys.executable,'-m','mnemos','--db',str(tmp_path/'db'),'importar-grafo',str(f)],capture_output=True,text=True,encoding='utf-8')
    assert r.returncode==0 and '"inseridos": 1' in r.stdout, r.stderr
