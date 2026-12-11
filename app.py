"""Local-only BPSL Studio server. Python standard library, no installation needed."""
import argparse
import json
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import threading
import webbrowser
from urllib.parse import urlparse
from bpsl.compiler import compile_source, simulate
from bpsl.automata import regex_report, DFA, minimize, serialize, equivalent, thompson, determinize
from bpsl.grammar import grammar_report, pda
from bpsl.logs import load_log, event_sequence
from bpsl.machine import run_tm
from bpsl.examples import examples
from bpsl.benchmark import benchmark
from bpsl.reductions import sat_to_clique, dfa_to_bpsl

ROOT=Path(__file__).resolve().parent
BENCH_LOCK=threading.Lock()

def dispatch(path,data):
    if path=='/api/examples': return dict(examples=examples())
    if path=='/api/grammar': return grammar_report()
    if path=='/api/regex': return regex_report(str(data.get('pattern','')),str(data.get('word','')))
    if path=='/api/benchmark':
        with BENCH_LOCK: return benchmark()
    if path=='/api/reduction':
        if data.get('kind')=='sat': return sat_to_clique(data.get('clauses'))
        dfa,_=determinize(thompson(str(data.get('pattern',''))))
        return dfa_to_bpsl(dfa,str(data.get('word','')))
    if path not in ('/api/compile','/api/check','/api/tm','/api/minimize','/api/pda'): raise ValueError('Unknown API operation.')
    source=data.get('source','')
    if not isinstance(source,str) or len(source)>200000: raise ValueError('Source must be text, at most 200,000 characters.')
    if path=='/api/pda': return pda(source)
    model,result=compile_source(source)
    if not model: return result
    if path=='/api/compile': return result
    if path=='/api/check':
        cases=load_log(str(data.get('log','')),data.get('format','text'))
        return dict(compilation=result,cases=[dict(**simulate(model,c['events'],c['case_id']),events=c['events']) for c in cases])
    if path=='/api/tm':
        steps=int(data.get('max_steps',10000))
        if not 1<=steps<=10000: raise ValueError('TM step limit must be between 1 and 10,000.')
        return run_tm(model,event_sequence(str(data.get('events',''))),steps)
    dfa=DFA(set(model.states),set(model.events),model.transitions,model.start,set(model.accepts))
    mini,partitions=minimize(dfa)
    return dict(minimized=serialize(mini),partitions=partitions,equivalence=equivalent(dfa,mini))

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT/'web'),**kwargs)
    def do_POST(self):
        # Same-origin JSON only; never exposes arbitrary filesystem reads/writes.
        origin=self.headers.get('Origin')
        host=self.headers.get('Host','')
        if origin and origin!=f'http://{host}': return self.reply(403,dict(error='Cross-origin requests are not allowed.'))
        if self.headers.get_content_type()!='application/json': return self.reply(415,dict(error='Use application/json.'))
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=5000000: raise ValueError('Request must be between 1 byte and 5 MB.')
            data=json.loads(self.rfile.read(length))
            if not isinstance(data,dict): raise ValueError('Expected a JSON object.')
            result=dispatch(urlparse(self.path).path,data)
            self.reply(200,result)
        except (ValueError,TypeError,KeyError,RecursionError) as exc:
            self.reply(400,dict(error=str(exc) or 'Input exceeds the supported computation limit.'))
    def reply(self,status,data):
        body=json.dumps(data,ensure_ascii=False).encode('utf-8')
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cache-Control','no-store')
        super().end_headers()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Run BPSL Studio locally.')
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{server.server_port}'
    print(f'BPSL Studio: {url}\nPress Ctrl+C to stop.',flush=True)
    if not args.no_browser: threading.Timer(.5,lambda:webbrowser.open(url)).start()
    try: server.serve_forever()
    except KeyboardInterrupt: server.server_close()
