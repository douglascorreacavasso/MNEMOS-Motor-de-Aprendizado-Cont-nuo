import argparse,json,os,sys
from pathlib import Path
from . import Engine
from .demo import seed

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default=str(Path(os.environ.get('LOCALAPPDATA',Path.home()/'.local/share'))/'MNEMOS'/'memory.sqlite')); p.add_argument('action',choices=['demo','stats','studio','importar-grafo','drift-artificial']); p.add_argument('arquivo',nargs='?',help='JSON exportado pelo grafo de aprendizado de um programa'); p.add_argument('--experimental-vigilia',action='store_true'); a=p.parse_args()
    if a.action=='drift-artificial':
        if a.arquivo: p.error('Use somente JSON artificial por stdin')
        from .drift_artificial import analyze
        try:
            payload=sys.stdin.read(20001)
            if len(payload)>20000: raise ValueError('JSON acima do limite')
            print(json.dumps(analyze(json.loads(payload),experimental=a.experimental_vigilia),ensure_ascii=False))
        except (ValueError,TypeError) as ex: p.error(str(ex))
        return
    if a.experimental_vigilia: p.error('Opt-in restrito a drift-artificial')
    e=Engine(a.db)
    if a.action=='studio':
        from .webstudio import launch
        launch(e)
    elif a.action=='importar-grafo':
        if not a.arquivo: p.error('informe o arquivo JSON exportado')
        from .grafo import importar
        print(json.dumps(importar(e,json.loads(Path(a.arquivo).read_text(encoding='utf-8'))),indent=2,ensure_ascii=False))
    else: print(json.dumps(seed(e) if a.action=='demo' else e.stats(),indent=2,ensure_ascii=False))
if __name__=='__main__': main()
