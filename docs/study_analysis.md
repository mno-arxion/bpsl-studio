## 1.1 Research questions and evaluation boundaries

The primary research question is whether one executable representation can connect a human-written process specification to a defensible judgment about an observed sequence. Three subordinate questions concern the fidelity of the automata transformations, the distinction between grammar recognition and model validation, and the operational usefulness of the first-violation report. A separate question concerns whether the same operations can be exercised in a browser rather than requiring the reader to inspect the implementation or run individual scripts.

The unit of evaluation for conformance is a case, represented by a finite ordered list of event names. A specification describes allowed next events, while the log describes observed events. The analysis assumes that the input already uses the vocabulary of the specification. The checker does not discover the process from the log. It also does not infer missing activities or propose a minimum-cost repair. These boundaries make each returned classification traceable to an explicit state and transition.

## 1.2 Constructive relationship between theory and application

The academic context spans three levels of representation. Regular expressions describe sets of character strings, a context-free grammar describes token sequences that are valid source texts, and a process automaton describes event sequences associated with a particular compiled model. The alphabets differ across the levels. For instance, the letters in the identifier Purchased contribute to one lexical token. The event purchase is a single symbol in the process automaton, even though its spelling contains eight characters.

The earlier midterm work studies derivations, grammatical ambiguity, right-invariant equivalence, closure properties, and the pumping lemma. The final-term contribution instantiates selected formal constructions in a common interface and evaluates the behavior of the implemented decision procedures. The two stages are complementary. The theoretical development explains why the operations preserve meaning, while the evaluation measures their behavior for specified data and resource limits.

## 2.1 Compiler contracts and process construction

The specification language separates declaration order from reference resolution. The parser assembles state, event, start, acceptance, and transition declarations. Semantic validation can therefore account for a name appearing in a transition before its declaration. The semantic stage checks whether all references belong to the appropriate namespace and whether each pair of source state and event has a single destination. A duplicate pair violates the deterministic model contract even when two declarations name the same destination.

The validated model retains its transition relation separately from diagnostics and source tokens. A structural warning about reachability conveys a property of the validated graph. A state can be reachable and still be unable to reach any accepting state. Forward reachability answers whether the start can reach a state. Reverse reachability from all accepting states answers whether that state permits a completion. The two traversals report distinct conditions for the author of a process model.

Minimization completes undefined DFA transitions with a rejecting sink when necessary for language comparison. The conformance checker retains the partial transition relation, because an undefined edge has diagnostic meaning. Completing a DFA for minimization preserves accepted words, but replacing the replay model with its completed automaton would conceal the exact transition that was missing unless the diagnostic semantics were preserved separately.

## 2.2 Syntax evidence and transformation oracles

For the fixed grammar, predictive recognition records a production choice whenever it expands a nonterminal. Each expansion becomes a parent-child relation in the parse tree. Terminal matches associate leaves with source lexemes, while the empty expansion is explicitly represented. Traversing nonterminal children in the two derivation orders yields two production sequences for the same tree. The validation reconstructs each sentential form and checks that every production expands the correct leftmost or rightmost variable. It then compares the resulting terminals with the source token categories.

CYK provides a second syntax oracle with a different execution strategy. Its input is the transformed CNF grammar and the token categories. Its chart records which variables can derive each substring. Agreement between CYK and predictive parsing on the selected cases verifies both the recognition result and part of the conversion pipeline. Production-shape checks establish whether the emitted rules obey the required normal forms. Shape checks alone do not establish language equivalence for all possible inputs.

The regular-language evaluation compares four recognizers: the Thompson epsilon-NFA, the epsilon-free NFA, the determinized automaton, and the minimized automaton. It evaluates each machine over the same bounded set of words, including the empty word. The exact reachable-product check used for workflow DFAs complements bounded enumeration. Product traversal explores reachable pairs and can provide a witness word if the two acceptance predicates disagree.

## 2.3 Conformance test design and interface checks

For each example workflow, the complete trace lists a known path from the start to an accepting endpoint. The unfinished trace is a valid prefix ending before the accepting state. The skipped-event input uses an event that is part of the broader workflow but unavailable from the current state. Using a declared event in the invalid case distinguishes transition enforcement from basic vocabulary validation. Additional machine tests use unknown events and the empty sequence. Separate negative cases exercise error reporting for malformed specifications and duplicate or invalid sequence fields.

Each form of structured log preserves case boundaries. Sequence numbers are interpreted within a case. They are used for event ordering rather than treated as activity labels or global timestamps. An out-of-order CSV in the browser audit checks that execution uses sequence values instead of simply replaying row order. A JSON case with a short event array checks that the browser surfaces an incomplete classification rather than only an acceptance flag.

The GUI audit begins at the served HTML entry point and follows controls to the dispatcher. It inspects displayed classifications, a compiler diagnostic, export contents, and output from the formal tools. It also checks keyboard skip navigation, the opaque material setting, and a narrow dark viewport. In the materials design, translucency belongs to the navigation surface. The editors and result panels keep their own solid backgrounds so code, diagnostics, and tabulated data remain legible.

## 3.1 Reading the procurement result

The complete procurement trace starts in Requested and consumes approve, purchase, pay, and complete. Its visited states are Approved, Purchased, Paid, and Completed. The final state is accepting, so the report includes a complete classification and all four successful transitions. For the skipped-event trace, approve advances to Approved and pay attempts an undefined edge at position two. The report identifies Approved as the last valid state and purchase as the permitted next event. The remaining log is unnecessary to explain that first divergence.

For approve followed by purchase, the engine consumes two events without a missing edge. Purchased is a valid intermediate state outside the accepting set. The result is incomplete. This case shows why simply labeling every rejection as a violation would discard observable information. An incomplete log may represent a process still underway, an interrupted collection, or a case that ended early. Distinguishing among those explanations requires evidence outside the event prefix.

## 3.2 Interpreting the verification counts

The workflow classification group comprises four workflows multiplied by three distinct case outcomes. The violation group separately checks the details associated with the skipped-event case for each workflow. The automata pipeline and DFA reduction each compare 67 outcomes, obtained from 31 words for each of two binary alphabets and five for a unary alphabet. Those two groups use related inputs and test different properties. Their sum measures the number of executed assertions and should not be read as a count of independent workflows.

The syntax results likewise evaluate several properties of a small set of source texts. The three PDA/CYK comparisons exercise accepted and rejected syntax. Four derivation checks reconstruct both derivation orders on each of two accepted texts. The tests include the empty declaration body because it exercises the nullable list production and exposes the boundary between lexical and grammatical recognition, on one hand, and process model validation, on the other.

The browser audit is recorded separately from backend assertions. It establishes that the entry point, editable inputs, API calls, rendering, and result download work together in the tested browser. Successful checks in both layers matter because a correct dispatcher alone does not guarantee that the interface sends the selected format or displays the resulting diagnosis correctly.

## 3.3 Interpreting the benchmark families

Each timing row measures one operation under one fixed input configuration. The self-loop benchmark controls for model structure so increased event count increases successful lookup steps. Compile measurements include scanner and parser output, validation, and graph analysis, with an additional analysis call from the harness. In the determinization rows, input size records NFA states while the reachable DFA grows according to the subsets generated. These numbers cannot be compared as if the input size represented the same object for all three operations.

Peak Python bytes are reported from a separate run using traced allocations. They do not measure whole-process resident memory. The long log is built before measurement, and no per-event trace is stored during the isolated scan. Consequently the replay allocation values should not be presented as the memory required to import a large external log and render its trace. Likewise the collection of five trials describes observed timing under the stated setup and does not establish a confidence interval for a production deployment.

## 4.1 Correctness, rejection, and the meaning of a decision

The process evaluator maintains a simple invariant: before inspecting event i, its state is exactly the state reached by the prefix of i−1 valid events. The invariant follows from initialization at the declared start state and advancing only through the transition table. At the first missing entry, there exists no valid process run for the observed prefix under the deterministic specification. If every entry exists, acceptance is decided by the final state. These two checks justify the returned classes and identify what the first-violation evidence can prove.

The right-moving machine and the DFA membership reduction concern Boolean complete conformance. A valid unfinished prefix yields rejection under that decision problem because its terminal state lies outside the accepting set. The more informative GUI still records an incomplete classification. A bounded simulation that returns STEP_LIMIT is different again. It reports that the configured budget was exhausted before a decision rather than assigning a language membership result.

## 4.2 What the evidence supports

The positive workflow results establish that the prototype produced the designed classifications for the tested models and that the interface showed the associated evidence. The formal comparisons support the specified transformations on the tested words, with a separate exact product check for the minimized workflow DFAs. The benchmark results describe the cost of those implementations on controlled workload families. Together these outcomes support the feasibility of the approach for a deterministic teaching and research prototype.

There are several limits to generalization. Sample workflows are short, synthetic, and assigned unambiguous event labels. An operational trace may contain duplicates, missing records, or conflicting order information. Processes with parallel branches or data-dependent transitions need additional modeling choices. The study does not estimate classification accuracy against human-annotated operational logs. It also does not compare running time with a process mining platform or claim a speedup against another implementation.

## 4.3 Reproducibility and cost boundaries

The backend script reconstructs examples, expected outcomes, the bounded word set, and benchmark workloads. Its evidence file can be inspected at trial level. The browser audit uses an ephemeral loopback port and the same application handler as the launcher. To repeat the procurement demonstration, load the built-in example, run conformance, inspect the second case’s permitted event, and export the result. This makes the demonstration repeatable without needing real business records.

Worst-case determinization can require exponentially many subsets of the NFA state set. The observed growth for the selected expression family illustrates why a small increase in the expression can yield a much larger explicit DFA. This cost belongs to the representation conversion. Subsequent replay on an already compiled deterministic process follows one current state and one lookup per successful event. The two workload families measure different phases of the application.

## 5.1 Findings by objective

The specification objective is supported by compile outputs and staged diagnostics. The conformance objective is supported by all three outcomes and by the observed first-violation details. The formal-methods objective is supported by the conversion, equivalence, derivation, and machine evidence. The interface objective is supported by real browser execution of the operations and by the exported artifact. The performance objective is supported by repeatable measurements and the associated complexity analysis.
