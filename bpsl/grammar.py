"""BPSL CFG transformations and an explicit predictive pushdown recognizer."""
from itertools import product
from .compiler import lex, Diagnostic

GRAMMAR = {
    'Spec': [('PROCESS','IDENTIFIER','LBRACE','List','RBRACE')],
    'List': [('Decl','List'), ()],
    'Decl': [('State',),('Event',),('Start',),('Accept',),('Transition',)],
    'State': [('STATE','IDENTIFIER','SEMICOLON')],
    'Event': [('EVENT','IDENTIFIER','SEMICOLON')],
    'Start': [('START','IDENTIFIER','SEMICOLON')],
    'Accept': [('ACCEPT','IDENTIFIER','SEMICOLON')],
    'Transition': [('TRANSITION','IDENTIFIER','ON','IDENTIFIER','TO','IDENTIFIER','SEMICOLON')]
}

def simplify(grammar, start):
    g = {a:set(map(tuple,rules)) for a,rules in grammar.items()}
    nullable = set()
    while True:
        new = {a for a,rules in g.items() if any(all(s in nullable for s in r) for r in rules)}
        if new <= nullable: break
        nullable |= new
    no_eps = {}
    for a,rules in g.items():
        expanded = set()
        for r in rules:
            for choices in product(*[[(s,),()] if s in nullable else [(s,)] for s in r]):
                rhs = tuple(x for choice in choices for x in choice)
                if rhs or a == start: expanded.add(rhs)
        no_eps[a] = expanded
    no_unit = {}
    for a in g:
        reach = {a}; pending = [a]
        while pending:
            for r in no_eps[pending.pop()]:
                if len(r)==1 and r[0] in g and r[0] not in reach: reach.add(r[0]); pending.append(r[0])
        no_unit[a] = {r for b in reach for r in no_eps[b] if not (len(r)==1 and r[0] in g)}
    productive = set()
    while True:
        new = {a for a,rs in no_unit.items() if any(all(s not in g or s in productive for s in r) for r in rs)}
        if new <= productive: break
        productive |= new
    useful = {a:{r for r in rs if all(s not in g or s in productive for s in r)} for a,rs in no_unit.items() if a in productive}
    reach = {start}; pending = [start]
    while pending:
        for r in useful.get(pending.pop(),()):
            for s in r:
                if s in useful and s not in reach: reach.add(s); pending.append(s)
    result = {a:rs for a,rs in useful.items() if a in reach}
    return result, dict(nullable=sorted(nullable), epsilon_removed=format_grammar(no_eps), unit_removed=format_grammar(no_unit), simplified=format_grammar(result))

def cnf(grammar):
    out = {}; terminals = {}; counter = 0
    def lift(s):
        if s in grammar: return s
        if s not in terminals:
            terminals[s] = 'T_'+s
            out[terminals[s]] = {(s,)}
        return terminals[s]
    for a,rules in grammar.items():
        out.setdefault(a,set())
        for r in sorted(rules):
            if len(r) <= 1: out[a].add(r); continue
            rhs = [lift(s) for s in r]; lhs = a
            while len(rhs)>2:
                name = f'Bin{counter}'; counter += 1
                out[lhs].add((rhs[0],name)); out[name] = set()
                lhs = name; rhs = rhs[1:]
            out[lhs].add(tuple(rhs))
    return out

def gnf_bpsl(grammar):
    # BPSL's leading-nonterminal graph is acyclic after simplification.
    def expand(rhs, ancestors=()):
        if not rhs or rhs[0] not in grammar: return {rhs}
        first = rhs[0]
        if first in ancestors: raise ValueError('GNF demonstration supports acyclic leading dependencies only.')
        return {r for replacement in grammar[first] for r in expand(replacement+rhs[1:], ancestors+(first,))}
    out = {}; lifts = {}
    for a,rules in grammar.items():
        out[a] = set()
        for rhs in rules:
            for r in expand(rhs):
                tail=[]
                for s in r[1:]:
                    if s not in grammar:
                        lifts['T_'+s] = {(s,)}; s = 'T_'+s
                    tail.append(s)
                out[a].add((r[0],*tail) if r else ())
    out.update(lifts)
    return out

def format_grammar(g):
    return {a:[list(r) for r in sorted(rs)] for a,rs in g.items()}

def grammar_report():
    simplified, stages = simplify(GRAMMAR,'Spec')
    return dict(original=format_grammar(GRAMMAR), **stages, cnf=format_grammar(cnf(simplified)), gnf=format_grammar(gnf_bpsl(simplified)))

def pda(source, trace_limit=5000):
    try: tokens = lex(source)
    except Diagnostic as e: return dict(accepted=False, trace=[], diagnostic=e.data)
    stack = ['EOF','Spec']; i = 0; trace=[]; count=0
    nodes = [dict(symbol='Spec', parent=None)]
    node_stack = [None, 0]
    productions = []
    decls = {'STATE':'State','EVENT':'Event','START':'Start','ACCEPT':'Accept','TRANSITION':'Transition'}
    while stack:
        top = stack[-1]; look = tokens[i]
        before = list(reversed(stack)); rhs = None
        if top == 'Spec': rhs = GRAMMAR['Spec'][0] if look.kind == 'PROCESS' else None
        elif top == 'List': rhs = ('Decl','List') if look.kind in decls else (() if look.kind == 'RBRACE' else None)
        elif top == 'Decl': rhs = (decls[look.kind],) if look.kind in decls else None
        elif top in GRAMMAR: rhs = GRAMMAR[top][0] if look.kind == GRAMMAR[top][0][0] else None
        elif top == look.kind:
            stack.pop()
            matched = node_stack.pop()
            if matched is not None:
                nodes[matched]['lexeme'] = look.value
            i += 1; action = f'Match {top}'
        else: rhs = None
        if top in GRAMMAR:
            if rhs is not None:
                stack.pop()
                parent = node_stack.pop()
                ids = []
                for symbol in rhs or ('ε',):
                    ids.append(len(nodes))
                    nodes.append(dict(symbol=symbol, parent=parent))
                if rhs:
                    node_stack.extend(reversed(ids))
                    stack.extend(reversed(rhs))
                action = top+' → '+(' '.join(rhs) or 'ε')
                productions.append(action)
            else: action = 'Reject: no applicable production'
        elif top != look.kind: action = f'Reject: expected {top}'
        count += 1
        if len(trace)<trace_limit: trace.append(dict(step=count, stack=before, input_position=i if action.startswith('Match') else i+1, lookahead=look.kind, action=action))
        if action.startswith('Reject'):
            return dict(accepted=False, trace=trace, steps=count, diagnostic=dict(stage='syntax',message=action,line=look.line,column=look.column), trace_truncated=count>trace_limit)
    children = {}
    for index, node in enumerate(nodes[1:], 1):
        children.setdefault(node['parent'], []).append(index)
    rightmost = []
    pending = [0]
    while pending:
        index = pending.pop()
        if index in children:
            rhs = children[index]
            rightmost.append(nodes[index]['symbol']+' → '+' '.join(nodes[j]['symbol'] for j in rhs))
            pending.extend(rhs)
    return dict(accepted=i==len(tokens), trace=trace, steps=count, trace_truncated=count>trace_limit,
                parse_tree=[dict(id=i, **node) for i,node in enumerate(nodes)],
                leftmost_derivation=productions, rightmost_derivation=rightmost)

def cyk(grammar, word, start='Spec'):
    """Independent CNF membership recognizer used to verify transformations."""
    if not word: return () in grammar.get(start,())
    table = {}
    for i,c in enumerate(word): table[i,1] = {a for a,rs in grammar.items() if (c,) in rs}
    binaries = [(a,*r) for a,rs in grammar.items() for r in rs if len(r)==2]
    for length in range(2,len(word)+1):
        for i in range(len(word)-length+1):
            cell=set()
            for k in range(1,length):
                cell.update(a for a,b,c in binaries if b in table[i,k] and c in table[i+k,length-k])
            table[i,length]=cell
    return start in table[0,len(word)]
