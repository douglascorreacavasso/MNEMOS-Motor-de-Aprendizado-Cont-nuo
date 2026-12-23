"""No DB access: actual API and CLI with numeric synthetic fixtures only."""
import hashlib,json,os,pathlib,statistics,subprocess,sys,threading,tempfile,unittest
from contextlib import contextmanager
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from unittest.mock import patch
from mnemos.continuous import ContinuousEngine
from mnemos.drift_artificial import analyze,two_window,CANDIDATE_DELTA,CANDIDATE_EFFECT
from mnemos.webstudio import server

def req(e):
    return {'schema':'mnemos.artificial-drift/1','origin':'synthetic','errors':e}

class NoEngine:
    def __getattr__(self,name):raise AssertionError('Nenhum Engine/DB permitido: '+name)

class DriftRows:
    """Read adapter stub over artificial list, no SQL/database execution."""
    def __init__(self,e):self.e=e;self.calls=0
    @contextmanager
    def db(self):yield self
    def _active(self,c,scope):return {'id':'artificial'} if self.e is not None else None
    def execute(self,sql,args):
        self.calls+=1;assert sql.startswith('SELECT error FROM observations') and args[-2]=='artificial'
        return [(x,) for x in reversed(self.e[-args[-1]:])]

class Tests(unittest.TestCase):
    def test_native_formula_preserved(self):
        for w in (10,50,75):
            for e in ([0]*9,[0]*100+[1]*100,[1]*150+[0]*150,[0,1]*100,[0]*100+[1]*30+[0]*20):
                for threshold in (.1,.25,.9):
                    fake=DriftRows(e)
                    actual=ContinuousEngine.drift(fake,'artificial','binary','v1',w,threshold)
                    selected=e[-2*w:]
                    if len(selected)<2*w:old={'status':'insufficient','n':len(selected),'method':'two-window-heuristic'}
                    else:
                        a=statistics.mean(selected[:w]);b=statistics.mean(selected[w:])
                        old={'status':'alert' if b-a>=threshold else 'stable','n':len(selected),'old_error':a,'recent_error':b,'method':'two-window-heuristic'}
                    self.assertEqual(actual,old);self.assertEqual(fake.calls,1)
        self.assertEqual(ContinuousEngine.drift(DriftRows(None),'artificial','binary','v1')['status'],'insufficient')
        with self.assertRaises(ValueError):ContinuousEngine.drift(DriftRows([]),'artificial','binary','v1',9,.25)
    def test_default_off_and_optin(self):
        e=[0]*140+[1]*160;self.assertIsNone(analyze(req(e))['candidate'])
        r=analyze(req(e),experimental=True);self.assertFalse(r['active']);self.assertFalse(r['automatic_update'])
        self.assertTrue(r['candidate']['alert_indices']);self.assertEqual(r['candidate']['status'],'alert_observed')
        self.assertEqual(r,analyze(req(e),experimental=True))
    def test_abstention_and_direction(self):
        short=analyze(req([0]*99),experimental=True)
        self.assertEqual(short['candidate']['status'],'insufficient');self.assertTrue(short['candidate']['abstained'])
        for e in ([0]*240,[0,1]*120,[1]*160+[0]*160):
            r=analyze(req(e),experimental=True)
            self.assertTrue(r['candidate']['abstained']);self.assertEqual(r['candidate']['alert_indices'],[])
        r=analyze(req([1]*160+[0]*160),experimental=True)
        self.assertTrue(any(x['direction']=='improvement' for x in r['candidate']['events']))
    def test_bounds_and_origin(self):
        for x in (None,{},dict(req([0]),origin='memory'),dict(req([0]),path='private'),req([True]),req([1.0]),req([2]),req([0]*2001),req('0')):
            with self.assertRaises(ValueError):analyze(x,experimental=True)
        with self.assertRaises(ValueError):analyze(req([0]),experimental='yes')
        self.assertEqual(analyze(req([]),experimental=True)['candidate']['status'],'insufficient')
    def test_no_retrocausal_alarm(self):
        e=[0]*140+[1]*160
        prefix=analyze(req(e[:240]),experimental=True)['candidate']['events']
        full=analyze(req(e),experimental=True)['candidate']['events']
        self.assertEqual(prefix,[x for x in full if x['index']<240])
    def test_protocol_frozen(self):
        d=pathlib.Path(__file__).resolve().parents[1]/'experiments'/'vigilia'
        dev=json.loads((d/'dev-result.json').read_text());hold=json.loads((d/'holdout-result.json').read_text())
        pin=hashlib.sha256((d/'protocol.json').read_bytes()).hexdigest()
        self.assertEqual(dev['protocol_sha256'],pin);self.assertEqual(hold['protocol_sha256'],pin)
        self.assertEqual(dev['chosen'],hold['config']);self.assertEqual(hold['config'],{'delta':CANDIDATE_DELTA,'effect':CANDIDATE_EFFECT})
        self.assertEqual(hold['baseline']['n'],180);self.assertFalse(hold['promoted'])
    def test_real_http_studio_route(self):
        h=server(NoEngine());t=threading.Thread(target=h.serve_forever,daemon=True);t.start()
        url=f'http://127.0.0.1:{h.server_port}'
        try:
            with urlopen(url+'/api/session',timeout=5) as r:token=json.load(r)['token']
            def call(obj,auth=token,origin=url):
                request=Request(url+'/api/action',json.dumps(obj).encode(),{'Content-Type':'application/json','X-Mnemos-Session':auth,'Origin':origin})
                try:
                    with urlopen(request,timeout=5) as r:return r.status,json.load(r)
                except HTTPError as e:return e.code,json.load(e)
            payload={'action':'drift-artificial','request':req([0]*140+[1]*160),'experimental':False}
            status,data=call(payload);self.assertEqual(status,200);self.assertIsNone(data['result']['candidate'])
            payload['experimental']=True;status,data=call(payload);self.assertEqual(status,200)
            self.assertEqual(data['result'],analyze(payload['request'],experimental=True))
            self.assertEqual(call(payload,auth='bad')[0],403);self.assertEqual(call(payload,origin='https://example.invalid')[0],403)
            self.assertEqual(call(dict(payload,project='private'))[0],400)
            self.assertEqual(call(dict(payload,request=dict(req([0]),origin='real')))[0],400)
        finally:h.shutdown();h.server_close();t.join(5)
    def test_real_cli_no_db(self):
        with tempfile.TemporaryDirectory(prefix='mnemos-drift-artificial-') as tmp:
            p=pathlib.Path(tmp)/'must-not-be-created.sqlite'
            base=[sys.executable,'-B','-m','mnemos','--db',str(p),'drift-artificial']
            e=req([0]*140+[1]*160);s=json.dumps(e)
            a=subprocess.run(base,input=s,text=True,capture_output=True,check=True)
            self.assertIsNone(json.loads(a.stdout)['candidate'])
            b=subprocess.run(base+['--experimental-vigilia'],input=s,text=True,capture_output=True,check=True)
            self.assertEqual(json.loads(b.stdout),analyze(e,experimental=True))
            bad=subprocess.run(base+['--experimental-vigilia'],input=json.dumps(dict(e,origin='real')),text=True,capture_output=True)
            self.assertNotEqual(bad.returncode,0);self.assertFalse(p.exists());self.assertFalse(list(pathlib.Path(tmp).iterdir()))
    def test_sqlite_never_touched(self):
        with patch('sqlite3.connect',side_effect=AssertionError('DB access forbidden')):
            self.test_native_formula_preserved()
            self.test_real_http_studio_route()
            self.test_default_off_and_optin()
if __name__=='__main__':unittest.main(verbosity=2)
