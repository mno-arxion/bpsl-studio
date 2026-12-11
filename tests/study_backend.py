import json, os, itertools
from pathlib import Path
from collections import Counter
from app import dispatch
from bpsl.examples import EXAMPLES
from bpsl.compiler import compile_source,lex
from bpsl.grammar import cyk
from bpsl.benchmark import benchmark
from bpsl.automata import thompson,determinize,dfa_trace,nfa_accepts,eliminate_epsilon,minimize
counts=Counter()
def check(group, condition):
 assert condition, group
 counts[group]+=1
examples=dispatch('/api/examples',{})['examples']
for x,(_,states,ev) in zip(examples,EXAMPLES):
 s=x['source']; e=ev.split()
 rows=dispatch('/api/check',dict(source=s,log=x['log']))['cases']
 for row,status in zip(rows,['CONFORMING','NON_CONFORMING','INCOMPLETE']):
  check('Case classifications',row['classification']==status)
 check('Violation details',rows[1]['violation']==dict(position=2,observed_event=e[2],last_valid_state=states.split()[1],permitted_events=[e[1]],unknown_event=False))
 for events,expected in [(e,'ACCEPT'),(e[:2],'REJECT'),(e[::2],'REJECT'),(['unknown'],'REJECT'),([],'REJECT')]:
  t=dispatch('/api/tm',dict(source=s,events=' '.join(events)))
  check('TM decisions', t['halted'] and t['result']==expected)
 check('TM cutoff', dispatch('/api/tm',dict(source=s,events=ev,max_steps=1))['result']=='STEP_LIMIT')
 check('Process minimization',dispatch('/api/minimize',dict(source=s))['equivalence']['equivalent'])
s=examples[0]['source']
for bad,stage in [(s.replace('Requested','@',1),'lexical'),(s.replace(';','',1),'syntax'),(s.replace('TO Completed','TO Missing'),'structural'),(s.replace('ACCEPT Completed;', 'ACCEPT Completed;\nTRANSITION Requested ON approve TO Paid;'),'structural')]:
 r=dispatch('/api/compile',dict(source=bad))
 check('Compiler diagnostics',not r['ok'] and r['diagnostics'][0]['stage']==stage)
for fmt,log in [('text','X: approve purchase pay complete'),('csv','case_id,event,sequence\nX,purchase,2\nX,approve,1\nX,pay,3\nX,complete,4'),('json','[{"case_id":"X","events":["approve","purchase","pay","complete"]}]')]:
 check('Log formats',dispatch('/api/check',dict(source=s,format=fmt,log=log))['cases'][0]['classification']=='CONFORMING')
for fmt,log in [('csv','case_id,event,sequence\nX,a,1\nX,b,1'),('json','[{"case_id":"X","events":"a"}]')]:
 try: dispatch('/api/check',dict(source=s,format=fmt,log=log))
 except ValueError: check('Log validation',True)
 else: raise AssertionError('invalid log accepted')
g=dispatch('/api/grammar',{})
cnf_variables=set(g['cnf'])
gnf_variables=set(g['gnf'])
check('Normal-form structure', all(
 (len(rhs)==1 and rhs[0] not in cnf_variables) or
 (len(rhs)==2 and all(symbol in cnf_variables for symbol in rhs))
 for rules in g['cnf'].values() for rhs in rules))
check('Normal-form structure', all(
 rhs and rhs[0] not in gnf_variables and all(symbol in gnf_variables for symbol in rhs[1:])
 for rules in g['gnf'].values() for rhs in rules))
for sample,expected in [(s,True),('PROCESS Empty {}',True),(s.replace(';','',1),False)]:
 check('PDA and CYK agreement',dispatch('/api/pda',dict(source=sample))['accepted']==expected==cyk({a:list(map(tuple,rs)) for a,rs in g['cnf'].items()},[t.kind for t in lex(sample)[:-1]]))
 if expected:
  parsed=dispatch('/api/pda',dict(source=sample))
  for order,index in [('leftmost',0),('rightmost',-1)]:
   form=['Spec']
   for production in parsed[order+'_derivation']:
    lhs,rhs=production.split(' → ')
    cursor=[i for i,symbol in enumerate(form) if symbol in g['original']][index]
    assert form[cursor]==lhs
    form[cursor:cursor+1]=[] if rhs=='ε' else rhs.split()
   check('Derivation reconstruction',form==[t.kind for t in lex(sample)[:-1]])
for pattern in ['(a|b)*abb','a*','ab']:
 nfa=thompson(pattern)
 epsilon_free=eliminate_epsilon(nfa)
 dfa,_=determinize(nfa)
 minimized,_=minimize(dfa)
 for length in range(5):
  for symbols in itertools.product(sorted(dfa.alphabet),repeat=length):
   word=''.join(symbols)
   reduced=dispatch('/api/reduction',dict(pattern=pattern,word=word))
   check('DFA reduction words',reduced['result']['accepted']==dfa_trace(dfa,word)['accepted'])
   check('Automata pipeline words',nfa_accepts(nfa,word)==nfa_accepts(epsilon_free,word)
         ==dfa_trace(dfa,word)['accepted']==dfa_trace(minimized,word)['accepted'])
for clauses,expected in [([[1,2,3],[-1,2,3]],True),([[1,1,1],[-1,-1,-1]],False)]:
 r=dispatch('/api/reduction',dict(kind='sat',clauses=clauses))
 check('3-SAT reductions',r['satisfiable']==expected and (not expected or len(r['clique'])==r['k'] and all((a,b) in map(tuple,r['edges']) for a,b in itertools.combinations(r['clique'],2))))
result=dict(counts=counts,benchmark=benchmark(),grammar={k:[len(g[k]),sum(map(len,g[k].values()))] for k in ('original','simplified','cnf','gnf')},pda_steps=dispatch('/api/pda',dict(source=s))['steps'])
(Path(os.environ['TEMP'])/'automata-evidence.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
