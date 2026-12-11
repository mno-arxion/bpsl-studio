# BPSL Studio

On Windows, open **Start BPSL Studio.cmd**, or run `python app.py` from the project folder. The app serves the workspace at **http://127.0.0.1:8765**. Python 3.12 and a modern browser are sufficient to use it.

Choose an example in **Process checker**. Compile to inspect the lexical tokens, declarations, transition table, and reachability. Check the log to see one result per case. Use **Trace PDA** to inspect the stack, parse tree, and production choices in leftmost and rightmost order. **Automata lab** provides regular-expression transformations, grammar forms, the Turing-machine simulation, reductions, and performance measurements. **Export JSON** saves the current result.

## Reproduce the study

Run these from the project folder in PowerShell.

```powershell
$env:PYTHONPATH = (Get-Location).Path
python tests/study_backend.py
python tests/study_browser.py
```

The browser audit uses Python Playwright and installed Microsoft Edge. The backend audit writes detailed timing results to `automata-evidence.json` in the system temporary directory.

| Study objective | Evidence |
| --- | --- |
| Compile deterministic BPSL specifications | Lexical, syntax, and structural diagnostics. Transition table and forward/reverse reachability. |
| Explain event-log outcomes | Four workflows with conforming, incomplete, and non-conforming cases. First-violation details, three log formats, and browser export. |
| Show finite automata, CFGs, and pushdown recognition | Thompson construction, epsilon elimination, subset construction, minimization with exact equivalence, grammar simplification and normal forms, PDA traces and derivation orders. |
| Explain decidability and computational cost | Right-moving Turing machine, DFA membership reduction, bounded 3-SAT-to-CLIQUE demonstration, and three benchmark families. |
| Provide an accessible GUI | A translucent navigation layer over opaque content, explicit labels and classifications, browser focus indicators, dark and narrow layouts, and an opaque material option. |

The grammar lab operates on the fixed BPSL grammar. GNF conversion supports acyclic leading dependencies. The conformance report treats exact, serialized event labels as the input. The study uses synthetic data.
