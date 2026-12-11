"""Executable course reductions, separate from the business conformance classifier."""
from itertools import combinations
from .compiler import compile_source, simulate

def dfa_to_bpsl(dfa, word):
    names={q:f'Q{i}' for i,q in enumerate(sorted(dfa.states))}
    symbols={a:f'e{i}' for i,a in enumerate(sorted(dfa.alphabet))}
    lines=['PROCESS Reduced {']+[f'STATE {v};' for v in names.values()]
    lines += [f'EVENT {e};' for e in symbols.values()] or ['EVENT unused;']
    lines += [f'START {names[dfa.start]};']
    if dfa.accepts: lines += [f'ACCEPT {names[q]};' for q in sorted(dfa.accepts)]
    else: lines += ['STATE UnreachableAccept;','ACCEPT UnreachableAccept;']
    lines += [f'TRANSITION {names[s]} ON {symbols[a]} TO {names[t]};' for (s,a),t in dfa.edges.items()]
    source='\n'.join(lines+['}'])
    if any(a not in symbols for a in word): raise ValueError('Reduction word must be over the DFA alphabet.')
    events=[symbols[a] for a in word]
    model,result=compile_source(source)
    if not result['ok']: raise ValueError('Reduction generated an invalid model.')
    return dict(source=source,events=events,result=simulate(model,events))

def sat_to_clique(clauses):
    if not isinstance(clauses,list) or not clauses or len(clauses)>8: raise ValueError('Provide 1–8 clauses, each with exactly three nonzero signed integers.')
    if any(not isinstance(c,list) or len(c)!=3 or any(type(v) is not int or v==0 for v in c) for c in clauses): raise ValueError('Each clause must contain exactly three nonzero integer literals.')
    nodes=[dict(id=i*3+j,clause=i,literal=v) for i,c in enumerate(clauses) for j,v in enumerate(c)]
    edges=[(a['id'],b['id']) for a,b in combinations(nodes,2) if a['clause']!=b['clause'] and a['literal']!=-b['literal']]
    edge_set=set(edges); witness=None
    # Exponential witness search is explicitly separate from polynomial graph construction.
    def search(chosen,clause):
        if clause==len(clauses): return chosen
        for node in range(clause*3,clause*3+3):
            if all((p,node) in edge_set for p in chosen):
                found=search(chosen+[node],clause+1)
                if found is not None: return found
        return None
    witness=search([],0)
    return dict(nodes=nodes,edges=edges,k=len(clauses),satisfiable=witness is not None,clique=witness,
                note='Graph construction is polynomial O(m²); this bounded witness search is exponential. BPSL conformance remains in P.')
