import platform
import statistics
import time
import tracemalloc
from .compiler import Model, simulate, compile_source, analyze
from .automata import thompson, determinize
from .examples import linear

def measure(fn, repeats=5):
    fn()  # excluded warm-up
    times=[]
    for _ in range(repeats):
        start=time.perf_counter_ns(); fn(); times.append((time.perf_counter_ns()-start)/1e6)
    tracemalloc.start()
    fn()
    _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    return dict(median_ms=statistics.median(times),trials_ms=times,peak_python_bytes=peak)

def benchmark():
    # A self-loop keeps model size fixed while all events are processed.
    model=Model('Benchmark',['Q'],['tick'],'Q',['Q'],{('Q','tick'):'Q'},[])
    rows=[]
    for n in (10,100,1000,10000,100000):
        events=['tick']*n
        def run():
            r=simulate(model,events,retain_trace=False)
            assert r['accepted'] and r['processed_events']==n
        rows.append(dict(algorithm='Conformance',size=n,states=1,transitions=1,**measure(run)))
    for n in (5,25,100,500):
        source=linear('Scale',[f'Q{i}' for i in range(n)],['step']*(n-1))
        # linear() repeats event declarations; declare the shared event once.
        lines=source.splitlines(); seen=False; clean=[]
        for line in lines:
            if line.strip()=='EVENT step;':
                if seen: continue
                seen=True
            clean.append(line)
        source='\n'.join(clean)
        def run_compile():
            m,r=compile_source(source); assert r['ok']; analyze(m)
        rows.append(dict(algorithm='Compile + reachability',size=n,states=n,transitions=n-1,**measure(run_compile)))
    for n in (2,3,4,5,6,7):
        nfa=thompson('(a|b)*a'+'(a|b)'*n)
        dfa,_=determinize(nfa)
        rows.append(dict(algorithm='Subset construction',size=len(nfa.states),states=len(dfa.states),transitions=len(dfa.edges),**measure(lambda:determinize(nfa))))
    return dict(environment=dict(python=platform.python_version(),os=platform.platform(),processor=platform.processor()),
                protocol='Five timed trials after one excluded warm-up. Separate tracemalloc run measures peak Python allocations; input allocation excluded. Conformance trace disabled. Timings exclude GUI/network.',rows=rows)
