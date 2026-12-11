"""Thompson construction, epsilon elimination, subset construction and Moore refinement.

No automata library is used. None labels an epsilon edge; symbols are characters.
"""
from collections import defaultdict, deque
from dataclasses import dataclass

@dataclass
class NFA:
    states: set
    alphabet: set
    edges: dict
    start: int
    accepts: set

@dataclass
class DFA:
    states: set
    alphabet: set
    edges: dict
    start: str
    accepts: set

def thompson(pattern):
    if len(pattern) > 400: raise ValueError('Regex limit: 400 characters.')
    i, counter = 0, 0
    edges = defaultdict(set)
    alphabet = set()
    def state():
        nonlocal counter
        n = counter; counter += 1
        return n
    def fragment(chars):
        a,b = state(),state()
        for c in chars:
            edges[a,c].add(b)
            if c is not None: alphabet.add(c)
        return a,b
    def atom():
        nonlocal i
        if i >= len(pattern): raise ValueError('Expected a regex atom.')
        c = pattern[i]; i += 1
        if c == '(':
            f = union()
            if i >= len(pattern) or pattern[i] != ')': raise ValueError('Missing closing parenthesis.')
            i += 1
            return f
        if c == '[':
            chars = set()
            while i < len(pattern) and pattern[i] != ']':
                a = pattern[i]; i += 1
                if a == '\\':
                    if i >= len(pattern): raise ValueError('Incomplete escape.')
                    a = pattern[i]; i += 1
                if i+1 < len(pattern) and pattern[i] == '-' and pattern[i+1] != ']':
                    b = pattern[i+1]; i += 2
                    if ord(a) > ord(b): raise ValueError('Reversed character range.')
                    if ord(b)-ord(a) > 128: raise ValueError('Character range limit: 129 symbols.')
                    chars.update(chr(x) for x in range(ord(a),ord(b)+1))
                else: chars.add(a)
            if i >= len(pattern) or not chars: raise ValueError('Empty or unclosed character class.')
            i += 1
            return fragment(chars)
        if c == '\\':
            if i >= len(pattern): raise ValueError('Incomplete escape.')
            c = pattern[i]; i += 1
            return fragment([c])
        if c in ')|*+?]': raise ValueError(f'Unexpected operator {c}.')
        if c in '.^${}': raise ValueError(f'Unsupported metacharacter {c}; escape it for a literal.')
        return fragment([None if c == 'ε' else c])
    def repeat():
        nonlocal i
        a,b = atom()
        while i < len(pattern) and pattern[i] in '*+?':
            op = pattern[i]; i += 1
            s,t = state(),state()
            edges[s,None].add(a); edges[b,None].add(t)
            if op in '*?': edges[s,None].add(t)
            if op in '*+': edges[b,None].add(a)
            a,b = s,t
        return a,b
    def concat():
        f = None
        while i < len(pattern) and pattern[i] not in ')|':
            a,b = repeat()
            if f is None: f = a,b
            else: edges[f[1],None].add(a); f = f[0],b
        if f is None: raise ValueError('Empty expression: use ε for the empty string.')
        return f
    def union():
        nonlocal i
        a,b = concat()
        while i < len(pattern) and pattern[i] == '|':
            i += 1
            c,d = concat(); s,t = state(),state()
            edges[s,None].update((a,c)); edges[b,None].add(t); edges[d,None].add(t)
            a,b = s,t
        return a,b
    start,end = union()
    if i != len(pattern): raise ValueError('Unexpected closing parenthesis.')
    return NFA(set(range(counter)), alphabet, dict(edges), start, {end})

def closure(nfa, states):
    seen = set(states); stack = list(states)
    while stack:
        for t in nfa.edges.get((stack.pop(),None), ()):
            if t not in seen: seen.add(t); stack.append(t)
    return frozenset(seen)

def nfa_accepts(nfa, word):
    current = closure(nfa, [nfa.start])
    for c in word:
        current = closure(nfa, {t for q in current for t in nfa.edges.get((q,c),())})
    return bool(current & nfa.accepts)

def eliminate_epsilon(nfa):
    edges = {}; accepting = set()
    for q in sorted(nfa.states):
        c = closure(nfa, [q])
        if c & nfa.accepts: accepting.add(q)
        for a in sorted(nfa.alphabet):
            dest = closure(nfa, {t for s in c for t in nfa.edges.get((s,a),())})
            if dest: edges[q,a] = set(dest)
    return NFA(set(nfa.states), set(nfa.alphabet), edges, nfa.start, accepting)

def determinize(nfa, limit=1024):
    start = closure(nfa, [nfa.start]); names = {start:'D0'}; queue = deque([start])
    edges, accepts = {}, set()
    while queue:
        subset = queue.popleft(); name = names[subset]
        if subset & nfa.accepts: accepts.add(name)
        for c in sorted(nfa.alphabet):
            dest = closure(nfa, {t for s in subset for t in nfa.edges.get((s,c),())})
            if dest not in names:
                if len(names) >= limit: raise ValueError(f'Subset construction stopped at {limit} states; no result claimed.')
                names[dest] = f'D{len(names)}'; queue.append(dest)
            edges[name,c] = names[dest]
    return DFA(set(names.values()), set(nfa.alphabet), edges, 'D0', accepts), {name:sorted(s) for s,name in names.items()}

def dfa_trace(dfa, word):
    state = dfa.start; trace = [state]
    for c in word:
        state = dfa.edges.get((state,c))
        if state is None: return dict(accepted=False, trace=trace, missing_symbol=c)
        trace.append(state)
    return dict(accepted=state in dfa.accepts, trace=trace)

def minimize(dfa):
    # Complete partial machines with a fresh rejecting sink before refinement.
    sink = '__sink__'
    while sink in dfa.states: sink += '_'
    edges = dict(dfa.edges)
    reached = {dfa.start}; queue = deque([dfa.start])
    while queue:
        q = queue.popleft()
        for c in sorted(dfa.alphabet):
            t = edges.setdefault((q,c), sink)
            if t not in reached: reached.add(t); queue.append(t)
    groups = [g for g in (reached & dfa.accepts, reached-dfa.accepts) if g]
    history = []
    while True:
        history.append([sorted(g) for g in groups])
        groupof = {q:i for i,g in enumerate(groups) for q in g}
        refined = []
        for g in groups:
            buckets = defaultdict(set)
            for q in sorted(g): buckets[tuple(groupof[edges[q,c]] for c in sorted(dfa.alphabet))].add(q)
            refined.extend(buckets.values())
        if len(refined) == len(groups): break
        groups = refined
    groupof = {q:f'M{i}' for i,g in enumerate(groups) for q in g}
    result = DFA(set(groupof.values()), set(dfa.alphabet),
                 {(f'M{i}',c):groupof[edges[next(iter(g)),c]] for i,g in enumerate(groups) for c in sorted(dfa.alphabet)},
                 groupof[dfa.start], {groupof[q] for q in reached & dfa.accepts})
    return result, history

def equivalent(a,b):
    # Exact reachable-product test; None is an implicit rejecting sink.
    queue = deque([(a.start,b.start,[])])
    seen = {(a.start,b.start)}
    while queue:
        p,q,w = queue.popleft()
        if (p in a.accepts) != (q in b.accepts): return dict(equivalent=False, counterexample=w)
        for c in sorted(a.alphabet | b.alphabet):
            pair = a.edges.get((p,c)), b.edges.get((q,c))
            if pair not in seen: seen.add(pair); queue.append((*pair,w+[c]))
    return dict(equivalent=True, product_states=len(seen), counterexample=None)

def serialize(machine):
    rows = []
    for (q,c),target in sorted(machine.edges.items(), key=lambda x:(str(x[0][0]),str(x[0][1]))):
        for t in sorted(target) if isinstance(target,(set,frozenset)) else [target]:
            rows.append(dict(source=q,event='ε' if c is None else c,target=t))
    return dict(states=sorted(machine.states), events=sorted(machine.alphabet), start=machine.start,
                accepts=sorted(machine.accepts), transitions=rows)

def regex_report(pattern, word):
    nfa = thompson(pattern); dfa, subsets = determinize(nfa); mini, history = minimize(dfa)
    return dict(nfa=serialize(nfa), epsilon_free=serialize(eliminate_epsilon(nfa)), dfa=serialize(dfa),
                minimized=serialize(mini), subsets=subsets, partitions=history,
                closures={str(q):sorted(closure(nfa,[q])) for q in sorted(nfa.states)},
                equivalence=equivalent(dfa,mini), simulation=dfa_trace(mini,word),
                nfa_accepts=nfa_accepts(nfa,word))
