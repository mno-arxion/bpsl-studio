"""A right-moving single-tape TM constructed from a process automaton."""
def run_tm(model, events, max_steps=10000):
    # Each event is one atomic tape symbol. None is a fresh blank, not a string.
    transitions = {(('q',s),e):(('q',t),e,1) for (s,e),t in model.transitions.items()}
    for s in model.states:
        transitions[('q',s),None] = (('halt','ACCEPT' if s in model.accepts else 'REJECT'),None,0)
    tape=list(events)+[None]; head=0; state=('q',model.start); trace=[]
    for step in range(1,max_steps+1):
        read=tape[head]
        target,write,move=transitions.get((state,read),(('halt','REJECT'),read,0))
        trace.append(dict(step=step,state=state[1],head=head,read=read,write=write,move=move,next_state=target[1]))
        tape[head]=write; head+=move; state=target
        if state[0]=='halt': return dict(result=state[1],halted=True,steps=step,trace=trace,tape=tape,head=head)
    return dict(result='STEP_LIMIT',halted=False,steps=max_steps,trace=trace,tape=tape,head=head)
