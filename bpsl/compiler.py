"""BPSL 1.0 lexer, predictive parser, semantic validation, and process model."""
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import re

KEYWORDS = set('PROCESS STATE EVENT START ACCEPT TRANSITION ON TO'.split())
IDENTIFIER = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')

class Diagnostic(ValueError):
    def __init__(self, stage, message, token=None):
        super().__init__(message)
        self.data = dict(stage=stage, message=message)
        if token:
            self.data.update(line=token.line, column=token.column)

@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    column: int

def lex(source):
    tokens = []
    i, line, col = 0, 1, 1
    source = source.replace('\r\n', '\n').replace('\r', '\n')
    while i < len(source):
        c = source[i]
        if c in ' \t\n':
            line, col = (line+1, 1) if c == '\n' else (line, col+1)
            i += 1
            continue
        match = IDENTIFIER.match(source, i)
        if match:
            value = match.group()
            kind = value if value in KEYWORDS else 'IDENTIFIER'
        elif c in '{};':
            value, kind = c, {'{':'LBRACE', '}':'RBRACE', ';':'SEMICOLON'}[c]
        else:
            raise Diagnostic('lexical', f'Unrecognized character {c!r}. Identifiers start with an ASCII letter or underscore.', Token('', c, line, col))
        tokens.append(Token(kind, value, line, col))
        i += len(value)
        col += len(value)
    tokens.append(Token('EOF', '', line, col))
    return tokens

def parse(tokens):
    i = 0
    def take(kind):
        nonlocal i
        t = tokens[i]
        if t.kind != kind:
            raise Diagnostic('syntax', f'Expected {kind}; found {t.value or "end of input"}.', t)
        i += 1
        return t
    take('PROCESS')
    name = take('IDENTIFIER').value
    take('LBRACE')
    declarations = []
    while tokens[i].kind not in ('RBRACE', 'EOF'):
        t = tokens[i]
        if t.kind not in ('STATE', 'EVENT', 'START', 'ACCEPT', 'TRANSITION'):
            raise Diagnostic('syntax', 'Expected STATE, EVENT, START, ACCEPT, or TRANSITION.', t)
        i += 1
        names = [take('IDENTIFIER').value]
        if t.kind == 'TRANSITION':
            take('ON'); names.append(take('IDENTIFIER').value)
            take('TO'); names.append(take('IDENTIFIER').value)
        take('SEMICOLON')
        declarations.append(dict(kind=t.kind, names=names, line=t.line, column=t.column))
    take('RBRACE'); take('EOF')
    return dict(name=name, declarations=declarations)

@dataclass
class Model:
    name: str
    states: list
    events: list
    start: str
    accepts: list
    transitions: dict
    source_map: list

    def as_dict(self):
        return dict(name=self.name, states=self.states, events=self.events, start=self.start,
                    accepts=self.accepts, transitions=[dict(source=s,event=e,target=t) for (s,e),t in self.transitions.items()], source_map=self.source_map)

def validate(ast):
    groups = defaultdict(list)
    for d in ast['declarations']:
        groups[d['kind']].append(d)
    errors = []
    def error(message, d=None):
        errors.append(dict(stage='structural', message=message, **({k:d[k] for k in ('line','column')} if d else {})))
    for kind in ('STATE', 'EVENT', 'ACCEPT'):
        seen = set()
        for d in groups[kind]:
            name = d['names'][0]
            if name in seen: error(f'Duplicate {kind} declaration: {name}.', d)
            seen.add(name)
    states = [d['names'][0] for d in groups['STATE']]
    events = [d['names'][0] for d in groups['EVENT']]
    accepts = [d['names'][0] for d in groups['ACCEPT']]
    state_set, event_set = set(states), set(events)
    if not states: error('Declare at least one STATE.')
    if not events: error('Declare at least one EVENT.')
    if len(groups['START']) != 1: error('Exactly one START declaration is required.')
    if not accepts: error('At least one ACCEPT declaration is required.')
    for kind in ('START','ACCEPT'):
        for d in groups[kind]:
            if d['names'][0] not in state_set: error(f'{kind} references undeclared state {d["names"][0]}.', d)
    transitions = {}
    for d in groups['TRANSITION']:
        s,e,t = d['names']
        for q in (s,t):
            if q not in state_set: error(f'Undeclared state {q}.', d)
        if e not in event_set: error(f'Undeclared event {e}.', d)
        if (s,e) in transitions:
            error(f'Duplicate or conflicting transition for {s} on {e}.', d)
        transitions[s,e] = t
    if errors: return None, errors
    return Model(ast['name'], states, events, groups['START'][0]['names'][0], accepts, transitions, groups['TRANSITION']), []

def compile_source(source):
    result = dict(ok=False, tokens=[], ast=None, diagnostics=[], model=None)
    try:
        tokens = lex(source)
        result['tokens'] = [asdict(t) for t in tokens]
        result['ast'] = parse(tokens)
        model, errors = validate(result['ast'])
        result['diagnostics'] = errors
        if model:
            result.update(ok=True, model=model.as_dict(), analysis=analyze(model))
        return model, result
    except Diagnostic as exc:
        result['diagnostics'] = [exc.data]
        return None, result

def analyze(model):
    adj, reverse = defaultdict(list), defaultdict(list)
    for (s,e),t in model.transitions.items():
        adj[s].append(t); reverse[t].append(s)
    def walk(starts, edges):
        seen = set(starts); queue = deque(starts)
        while queue:
            for t in edges[queue.popleft()]:
                if t not in seen: seen.add(t); queue.append(t)
        return seen
    reached = walk([model.start], adj)
    productive = walk(model.accepts, reverse)
    return dict(reachable=sorted(reached), unreachable=sorted(set(model.states)-reached),
                unreachable_accepting=sorted(set(model.accepts)-reached),
                dead_ends=[s for s in model.states if not adj[s] and s not in model.accepts],
                cannot_complete=sorted(set(model.states)-productive))

def simulate(model, events, case_id='Case 1', retain_trace=True):
    state = model.start
    trace = []
    processed = 0
    violation = None
    for i,event in enumerate(events, 1):
        target = model.transitions.get((state,event))
        if target is None:
            violation = dict(position=i, observed_event=event, last_valid_state=state,
                             permitted_events=sorted(e for s,e in model.transitions if s == state),
                             unknown_event=event not in model.events)
            break
        if retain_trace: trace.append(dict(position=i, source=state, event=event, target=target))
        state = target
        processed += 1
    status = 'NON_CONFORMING' if violation else ('CONFORMING' if state in model.accepts else 'INCOMPLETE')
    reason = (f'Event {violation["position"]}: {violation["observed_event"]} is not permitted from {state}.' if violation else
              f'All events followed defined transitions and reached accepting state {state}.' if status == 'CONFORMING' else
              f'All observed transitions are valid; {state} is not an accepting state.')
    return dict(case_id=case_id, classification=status, accepted=status=='CONFORMING', final_state=state,
                processed_events=processed, examined_events=processed+bool(violation), trace=trace,
                violation=violation, reason=reason)
