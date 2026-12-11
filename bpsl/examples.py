def linear(name, states, events):
    lines = [f'PROCESS {name} {{']
    lines += [f'    STATE {s};' for s in states]
    lines += ['']+[f'    EVENT {e};' for e in events]
    lines += ['',f'    START {states[0]};',f'    ACCEPT {states[-1]};','']
    lines += [f'    TRANSITION {s} ON {e} TO {t};' for s,e,t in zip(states,events,states[1:])]
    return '\n'.join(lines+['}'])

EXAMPLES = [
    ('Procurement','Requested Approved Purchased Paid Completed','approve purchase pay complete'),
    ('ExpenseReimbursement','Submitted Reviewed Approved Paid Completed','review approve pay complete'),
    ('InventoryRelease','Requested Checked Authorized Released Completed','check authorize release complete'),
    ('EmployeeRequest','Created Submitted Approved Fulfilled Closed','submit approve fulfill close'),
]

def examples():
    return [dict(name=name, source=linear(name,states.split(),events.split()),
                 log=f'C001: {events}\nC002: {" ".join(events.split()[::2])}\nC003: {" ".join(events.split()[:2])}') for name,states,events in EXAMPLES]
