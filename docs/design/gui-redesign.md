# GUI redesign: implementation spec

Status: implemented, apart from Search and per-property verifiability (December 2026). Section 9 lists what remains.

This document records the redesign of the Vehicle specification editor, worked out in a design session. It covers what each screen does, the decisions behind it, what it needs from `vehicle_lang`, and a suggested order of work.

**Mock-ups:** https://claude.ai/artifact/VKm48iF8NFpvU4TM81jaBz (Design canvas, private to its owner; share it from the canvas if others need it). The "Application" page is the current design; the "First draft" page is superseded. Each section below names the artboards it refers to.

Most numbers in the mock-ups are real: acasXu (`acasXu_1_7.onnx`) and windController were run through Marabou with a 120 s time limit. Screens marked *illustrative* use made-up data because no example covers that case (hundreds of queries, 500 sub-properties, Search).

---

## 1. Principles

- **Fits a medium laptop.** Every screen is designed at 1366×768.
- **Buildable in Qt.** Light theme only. Flat colours, 1px borders, rounded corners; no shadows, blur or gradients, so everything is reproducible with Qt style sheets (QSS). The dotted background of the query tree is a custom paint in `QGraphicsView.drawBackground`.
- **Plain language by default, detail on request.** The standard view never mentions queries. Queries, query files and raw solver answers live behind the Verify details tab.
- **Nothing blocks the GUI thread.** Verification already runs on a background thread (see section 8); the redesign keeps every long operation there.

### Code principles

These apply to all implementation work on the redesign.

- **Small classes with clear responsibilities.** Prefer several small, well-named Python classes, each owning one concern, over large classes or modules that mix UI, state and I/O. The code should be easy to read and maintain.
- **Fix the abstraction, not the symptom.** When a change runs into a poor abstraction (a global, a hard-coded value, state in the wrong owner, dead code), restructure it instead of adding a short-term workaround.
- **Delete dead code** rather than port it, once its replacement exists.

## 2. Window structure

| Area | Contents |
|---|---|
| Left sidebar (64px) | App mark; **Spec**, **Training** and **Verify** views; Settings at the bottom. |
| Toolbar (48px) | File name with ▾ (switches spec); "Saved" / "1 error" labels. The **Verify ▾** and **Search ▾** split buttons are on the Verify page, at the top of the property list, between its title and the progress bar (`verification/RunButtons.py`). |
| Content | The current view. |
| Status bar (24px) | Cursor position or run status on the left; Vehicle and editor versions on the right. |

- **No menu bar.** There would be nothing under Edit, View or Help.
- **One spec per window / project.** Users work on a single spec at a time.
- **Switching specs** (*SpecSwitch*): clicking the file name opens a menu: recent specs (current one ticked, folder shown under each name), then New specification (Ctrl+N), Open… (Ctrl+O), Save as… (Ctrl+Shift+S). Save stays on Ctrl+S.
- **Start screen** (*Start*), shown when no spec is open: New specification, Open…, and recent specs with a summary of their last results (e.g. "3 hold · 5 fail · 2 undecided").
- **Training view.** Shows the Python loss function that `vehicle_lang.loss` generates from the saved specification, read-only and coloured, with a **Logic** card at the right (`LogicSelector`): any logic the specification can use, built in or declared in it, and a field for each of the logic's parameters, as on the Spec page. A parameter given a value is fixed in the loss function; one left empty becomes an argument of it. It is under a warning that the code is shown only so it can be checked, and that training is done in Python with `vehicle_lang.loss.pytorch.load_specification`. The GUI doesn't train networks. Search will use the same `LogicSelector` in its settings tab, with every parameter required.
- **Split buttons.** Each has a main action ("Search all", "Verify all") and a ▾ for its settings. The label is one line; a summary of the settings (e.g. "Marabou · 120 s limit"), or why it is disabled, is its tooltip.

## 3. Specification view

Artboards: *Spec*, *SpecErrors*, *Settings*.

**Editor** (left): source coloured by Vehicle's language server. The gutter shows each property's last result (a circle for holds, a square for fails, by its declaration) and errors. A draggable divider separates it from the right panel, which starts at about 38% of the width.

**Right panel, when the spec type-checks**, in this order:
1. **Ready to verify** checklist: Saved; Type-checks; Networks loaded (e.g. "1 of 1 loaded"); Datasets and Parameters (only if the spec has any); **Properties: which can be verified** (e.g. "All 10 can be verified", or "8 of 10 can be verified · 10 can be searched", expandable to show reasons). Each check has a green tick or a red cross, and the badge is a green tick when everything is done.

   In the cards below it, each declaration's name is at the left and its type at the right (no colon), at the editor's font size; a type that doesn't fit goes on the line below, at the left. Each card's title has a "?" whose explanation appears at once on hover: what the card is for and, for networks and datasets, the formats Vehicle reads (ONNX and IDX) (`specification/resource_help.py`).
2. **Networks**: one card per network, with its type and chosen file. An empty file field's dialog opens in the specification's folder.
3. **Datasets**, **Parameters**: only shown if the spec declares any.
4. **Renderers**, last: one row per type synonym (e.g. `UnnormalisedInputVector : Tensor Real [5]`) with a field that opens the renderer menu, also used over a counter-example. The menu lists the renderers that can draw the type, the chosen one ticked; the others sit in a "Not applicable (N)" sub-menu, greyed out, with the reason from `supports_variable_type` under each name. The user's own renderers sit in a "Custom renderers" sub-menu, with "Create a renderer…" and "Manage custom renderers…" at its end. "Manage custom renderers…" opens a window listing the user's renderers a row per file, each with "Show in folder" and "Delete…", which asks first and moves the file to the trash, and the files that couldn't be loaded, with why. "Create a renderer…" opens a dialog for writing one with an LLM: the user describes what to draw, copies a prompt (the description, the type, the example value if there is one, the `VariableRenderer` interface, an example renderer and rules), pastes the LLM's code back in and tests it. Testing loads the code and draws the example and some edge cases (all zeros, random values) with it; a failure names the check that failed with the traceback, which can be copied back to the LLM. A renderer that passes can be saved, which adds it at once and chooses it for the type. Built in: Text, Grayscale Image, RGB Image (colours first or last), Logits (bars from zero, with softmax percentages), Probability Distribution (bars from 0 to 1, noting values that don't sum to 1) and ACAS Xu Encounter (the encounter seen from above, for the five unnormalised inputs). Changing a renderer only redraws results; no explanatory note is needed.

**When the spec has type errors** (*SpecErrors*): the errors replace the whole right panel. Showing networks or renderers makes no sense then.
- One card per error: kind, location as a link ("Line 136, column 52"), the message, and Expected/Actual types where present. Clicking jumps to the location.
- The editor marks the error with a wavy red underline and a gutter marker.
- Verify all and Search all are disabled, with the tooltip "Fix the errors in the specification first."
- Example used (real): `Error at Line 136:52-56: 'True' does not have the expected type. Expected: Real, Actual: Bool`. `VehicleUserError.provenance` gives line/column ranges.

**Settings panel** (*Settings*): opened from Verify ▾ or Search ▾; a popover with **Verify** and **Search** tabs, labelled "Saved with acasXu.vcl".
- **Settings are saved per spec**, not globally.
- Verify: Solver (dropdown; "Found on your PATH · Choose another…"), Time limit (seconds; "For each solver call. A property the solver can't finish in time is marked undecided."), Extra arguments (passed to the solver as written). Reset to defaults / Cancel / Save.
- Search: its own settings and arguments, to be defined when Search exists.
- Treat Marabou like any other solver: no deprecation warning in the UI.

## 4. Verify view

### 4.1 Property list (left, 280px)

- **Heading**: "Properties" with a count badge; under it Verify all and Search all side by side, of equal width.
- **Progress**: "Progress" and "*n* of *m* checked" over a thin stacked bar (holds / fails / undecided / running) (`ProgressSummary`).
- **Filter**: four tiles in a row, All · Fails · Holds · Other, each with its count above its name; Fails' count red and Holds' green, grey when zero (`FilterTiles`).
- **Rows**: lined up with the heading. Status icon (tinted disc, tick and cross drawn as lines), name (monospace), time (tabular figures, red for a failure). The chosen row has a soft blue fill and its name in blue, semibold. No per-row Verify/Search buttons; actions live on the property screen and above the list.
- **Capability tag**: properties that can only be searched carry a "Search only" tag.
- **Sub-properties** (properties declared over tensors, e.g. `robust : Vector Bool n` with `foreach`): an expandable **group row** (chevron, overall status, "37 of 500 fail"), with sub-properties (`robust[0]`, `robust[1]`, …) indented beneath. Counts in the summary and filters count sub-properties, not groups.
- **No Overview screen.** Its useful parts moved: counts to the list summary; the out-of-date banner above the open property; Export report is still to do (section 9). The Verify view opens on the first failing property, or the first property if none fail.

### 4.2 Property header

- Name, status pill (Holds / Fails / Undecided / Not proved / Verifying / Searching / Not checked), one-line subtitle (e.g. "Marabou found a counter-example in 0.5 s").
- **Actions top right** as bordered buttons: Search, Verify / Re-verify, Stop (while running). A disabled Verify for a search-only property.
- Source line: the property's text in monospace and a "Line 172 ↗" link to the editor.
- **Result | Verify details tabs** (and Search details, once Search exists), left-aligned along the bottom edge of the header. Tabs (navigation) are deliberately different in style and position from the action buttons. Verify details is disabled before a property has a query tree, and absent for a group.

### 4.3 Result tab

Never mentions queries. The card fills the area under the header.

| State | Artboard | Content |
|---|---|---|
| Fails (has counter-examples) | *Property* | Left column: counter-example list (#1 · From Verify · Marabou; #n · From Search), then a dashed "Search for more" card. Right: the selected counter-example, one card per quantified variable (`x : UnnormalisedInputVector`, with "Renderer:" and the renderer menu to change it), drawn with the renderer chosen on the Specification view; Copy values / Save as…. |
| Verifying | *Running* | Title, elapsed time, a progress bar (fraction of queries done, but not described as such), "If Marabou finds a counter-example it appears here straight away, and verification stops." Stop in the header. |
| Holds | *Holds* | ✓ card: "Marabou proved that no counter-example exists for this network." For an `exists` property the witness is shown in the same layout as a counter-example. If it took several quantifiers together, e.g. `(exists x . …) and (forall y . …)`, "Marabou needed all of these together to show that p holds." and a section per quantifier, headed by it (`exists x` · Values that make it true; `forall y` · Proved: nothing makes it false). A Fails counter-example with several parts is shown the same way. |
| Undecided | *Undecided* | "Marabou didn't finish within the 120 s time limit…"; actions: Re-verify with a longer limit… (opens settings), Search. |
| Not checked yet | *NotRun* | Explains Verify (proves or disproves) vs Search (can show it fails, not that it holds); Verify (primary) and Search. |
| Not proved (search only) | *SearchOnly* | "Search didn't find a counter-example. That makes one less likely, but doesn't prove that it holds." plus a "This property can't be verified" box with the reason and "Show in editor ↗". |
| Group of sub-properties | *GroupView* | One square per sub-property in index order, coloured by status, clickable; legend with counts; failing sub-properties as links ("and 25 more"); undecided count with a shortcut to re-verify them with a longer limit. Header actions apply to all ("Search all 500", "Re-verify all 500"). |

An **out-of-date banner** appears above the header when the spec's text (saved or not), its networks, datasets or parameters differ from what results were found with ("The specification and the parameters have changed since these results were found. They may be out of date." · Clear results; Verify all is above the property list). Undoing the change hides it again. `vehicle_lang` also detects changed files (`AlteredResourcesError`, `ResourceIntegrityError`); surface those as the banner too, not as an error dialog at the next run.

**What Search can prove**, used for wording throughout:

| | Search finds | Search alone can show |
|---|---|---|
| `forall` property | a counter-example | that it **fails**, never that it holds |
| `exists` property | a witness | that it **holds**, never that it fails |

A `forall` property where Search finds nothing is **Not proved**, never "Holds".

### 4.4 Verify details tab

The tab is labelled "Verify details", so that Search can have a "Search details" tab of its own. Selecting it **replaces** the result card (it doesn't squeeze it to the side). Layout: query tree on the left, a panel for the selected node on the right (400px at first; the divider between them can be dragged). A block of many queries fits its contents; its first line is just the number of queries, as the legend under it counts each kind.

- **Tree** (*PropertyDetails*, *RunningDetails*): property → NOT → OR → queries, following the plan (see 6.3). Leaves show query number, status (Unsatisfiable / Satisfiable / Solving / Queued / Timed out / Not run / Not needed) and time. Updates live during a run. Operators are dark pills with a "?" whose tooltip says what they mean ("Holds only if every query below is unsatisfiable…" for NOT). Drawn on a dotted canvas: drag to move, scroll to zoom, with −, + and Fit buttons; it starts fitted and centred.
- **Node panel tabs:**
  - **Query**: the generated query file in monospace with line numbers; Copy; "Open in external editor". For Search leaves this tab is **Search** and shows the search file (one per leaf).
  - **Solver answer**: the assignment for that query, keyed by the query's own variables, grouped into network inputs and network outputs, decimals with the exact fraction on hover, with a filter box (MNIST queries have 784 inputs). A link "Shown as counter-example #1 in your variables →" switches to the Result tab with that counter-example selected. Real example (property3): `x0 = -0.298553 … y4 = -0.017838`, in the network's normalised units, unlike the counter-example in the spec's variables.
- Selecting a query that is still solving shows its text, with "Solving…" in place of the answer.
- Naming: the Result tab says **Counter-example** (spec variables); Verify details says **Solver answer** (query variables). Never call both "counter-example".

### 4.5 Hundreds of queries

Artboard: *LargeTree* (illustrative: fails at query 187 of 312). Only the tree view; no list view for now.

- AND/OR/NOT nodes are few and drawn in full; only leaves change.
- The leaves under an OR/AND node become one **group block**: a summary line ("312 queries · 186 unsat · 1 sat · 125 not needed"), a **Pinned** row with the queries that matter (satisfiable, timed out, solving), and a **grid** with one small square per query coloured by status (Unsatisfiable, Satisfiable, Solving, Queued, Not needed), with a legend.
- Above a threshold of siblings (tens), use the grid; below it, use the cards. Optionally switch by zoom level (`QStyleOptionGraphicsItem.levelOfDetailFromTransform`).
- Show **Not needed**: a negated plan stops at the first satisfiable query (property5 failed on query 1 of 4), and a timeout ends the property as undecided (property6 timed out on query 1 of 8; queries 2–8 never ran).
- Clicking a square selects that query in the node panel.

### 4.6 Search (planned)

Artboards: *SearchFound*, *SearchDetails*, *SearchOnly*. "Attack" is renamed **Search** everywhere, since for `exists` properties it finds a witness.

- Some properties can be searched but not verified (e.g. non-linear constraints). Every verifiable property is searchable.
- Result tab: same layout as Verify results; counter-examples from Search are listed with their source; images drawn by the Grayscale Image renderer, optionally next to the input from the dataset (e.g. `trainingImages ! 1`, label 2).
- Search details tab: a search tree with the same shape as the query tree, one search per leaf (MNIST: one per other class, "OR · 9 classes"). Each leaf shows its **live score as a plain number**: score scales differ between searches and their range and direction are unknown, so no bars or colour scales yet. The node panel shows the current score, the **Search** file and **Solver answer** (values in the same form as for queries).
- During a search the header shows "Searching · 2 counter-examples so far" and Stop.

## 5. Visual system

| Token | Value |
|---|---|
| Window background | `#F5F6F8` |
| Surface | `#FFFFFF`, border `#E2E5EA`, inner divider `#EEF0F3`, radius 10px (cards), 8px (controls) |
| Text | `#15171C`; secondary `#5A6170`; tertiary `#4B5262` |
| Accent / primary button | `#2F6FEB` (text white); selected row `#EAF1FE`, its name in `#1F5BD0` |
| Holds | text `#116329` / `#1A7F37`, background `#E6F4EA` |
| Fails | text `#A51D24` / `#CE2C31`, background `#FDECEC`, accent `#E5484D` |
| Undecided / Not proved | text `#3A404C`, background `#EEF0F3`, accent `#8A919E` |
| Errors | text `#A8231A`, background `#FEF3F2` / `#FEECEB`, marker `#D92D20` |
| Warning banner | background `#FFF7EC`, border `#F3D3A8` |
| Fonts | Inter (UI, 13px base), JetBrains Mono (code, names, values) |

Holds and fails use the familiar green and red. The green is darker, so they differ in lightness, and they also differ in shape (✓ and ✕ in lists, circles and squares in the editor's margin), so they stay distinguishable for colour-blind users.

## 6. What the GUI needs from `vehicle_lang`

### 6.1 Already available

- `vehicle_lang.verify.verify_async`: async generator of `ProgressEvent`s (`VerificationStart/Finish`, `MultiPropertyStart/Finish`, `PropertyStart/Finish`, `QueryStart/Finish`, `QuerySkipped`, `QueryError`). Cancelling the task kills the solver. Every event has a `timestamp` taken when the work was done, and `PropertyStart.totalQueries` says how many queries the property has; each is then either started or skipped.
- `QueryFinish.assignment`: the solver answer, keyed by query variable names.
- `QueryError.failure`: why a query wasn't decided (`SolverTimedOut`, `SolverFailed` with output and command, …); `errorMessage` for display.
- `PropertyFinish.result`: `Verified | Falsified`, with `evidence`, one part per top-level quantifier that decided it, all needed together: values found (`WitnessFound`, `CounterexampleFound`) or a proof there are none (`NoCounterexampleExists`, `NoWitnessExists`). Found values give each quantified variable's `QuantifiedVariableAssignment`: its value (`DenseTensor | RecordValue`) and `type_name`, the type synonym it is declared with, or else its inferred type, e.g. `Tensor Real [2]` for an unannotated `forall x`.
- `vehicle_lang.list.list_entities(spec, networks, datasets, parameters)`: the declarations with sizes worked out from the resources given, each network, dataset and parameter with a `status` (`NotProvided`, `Provided`, `Inferred`, or `Invalid` with Vehicle's own errors, e.g. for a parameter value it can't parse). Networks, datasets and parameters also have structured types (`networkType`, `datasetType`, `parameterType`).
- `PropertySummary.addresses()` / `dimensions`: sub-property addresses for groups.
- `VehicleUserError.provenance`: source ranges for type errors and for non-linearity errors.

### 6.2 Needed

| Need | Why | Status |
|---|---|---|
| Witness values as numpy arrays | Renderers take `np.ndarray`; `DenseTensor` holds exact `Fraction`s | Done in the GUI (`renderers/values.py`) |
| **Per-property verifiability** and reason | "Search only" tag, disabled Verify with reason, readiness line | Discovered at compile time; compile each property separately so one non-linear property doesn't fail the whole spec. Compilation is assumed quick. |
| Plan structure for the tree | Query tree before and during a run | Read from the cache with `vehicle_lang.verify._plan.read_property_plan_file` (private; see 6.4) |
| Search API: events, per-leaf search file, solver answer, live **score** events | Search screens | Not yet designed |

### 6.3 Plan structure

Observed in the acasXu plans: `propertyPlan` → `NonTrivial` → `Query` with `negated` and `partitions.unDisjunctAll` (one query per partition). This gives the tree property → NOT (if negated) → OR → queries. property10 has 4 partitions; property8 has 16. Deeper AND/OR structure should render the same way.

### 6.4 Vehicle API wishlist

Changes to Vehicle that would let the GUI do more, and stop it re-implementing or guessing at what Vehicle already knows. Each item says what the GUI does now in its place; tick it off when Vehicle has it, and remove the GUI's workaround. Written so that each can be posted as a GitHub issue.

#### Verification results and progress

- [ ] **Say whether each property is `forall` or `exists`.** How a result reads depends on the property's top-level quantifier. A `forall` property that fails has a counter-example; an `exists` property that holds has a witness. A search that finds nothing can never show that a `forall` property holds. The GUI currently infers the quantifier from the kind of evidence `PropertyFinish` carries, which only works after the run. Please add the top-level quantifier to `PropertySummary`.

- [ ] **Verify selected sub-properties, not only whole properties.** `verify_async` takes property names, so re-checking one sub-property, such as `robust[3]`, re-verifies the whole property. The same applies to re-checking only a group's undecided sub-properties with a longer time limit. Please accept `PropertyAddress`es, or names with indices, so that a chosen subset of a property can be verified.

- [ ] **Let a cancelled run stop during compilation.** Cancelling the task running `verify_async` only takes effect once compilation finishes, and the partly built verification may not be cleaned up. For large specifications this makes Stop feel unresponsive. Please check for cancellation during compilation and clean up when it happens.

- [ ] **A public API for property plans and query files.** Tools that show the query tree for a property, made of NOT and OR nodes over numbered queries, read the plan from the cache using the private `vehicle_lang.verify._plan.read_property_plan_file` and `_address`. Please add a public, documented function such as `read_property_plan(cache, address)`, and a way to find a query's file, such as `query_path(cache, address, query)`.

- [ ] **Label query variables as network inputs or outputs.** `QueryFinish.assignment` maps the query's variable names to values but doesn't say which are inputs and which are outputs of which network. Tools currently guess from the names (`x…` for inputs, `y…` for outputs). Please include, for each variable, whether it is an input or an output, which network it belongs to, and its index.

- [ ] **Make last results readable from the cache.** A property's `.vcl-result` file records only `True` or `False`. Reopening a specification therefore loses its counter-examples, failures, times and query answers, unless the tool saves its own copy, which the GUI does (`ResultsStore`). Please store the full result in the cache, or provide an API that reads it back without re-running.

- [ ] **A Search API.** To find counter-examples for properties that can't be verified, tools need a counterpart to `verify_async` with progress events. Each search leaf needs its own search file and solver answer, and the events should carry live scores. Please also document each score's range and direction, so tools know whether higher is better and how near a score is to success. Needed for step 10.

#### Listing a specification's declarations

- [ ] **Give `PropertySummary.dimensions` for every property with sub-properties.** For some properties, such as MNIST's `robust`, `dimensions` is `None`, so a tool can't show how many sub-properties there are until verification reaches them. With resources passed to `list_entities`, Vehicle knows the dimensions. Please fill in `dimensions` whenever they can be worked out.

- [ ] **Report which properties can be verified, and why not, without compiling the whole specification.** One property with non-linear constraints makes compiling the whole specification fail, even though the other properties could be verified and that one could still be searched. Please provide a way to find out, for each property, whether it can be verified and, if not, the reason with its source location. That would let tools tag a property "search only" and disable Verify for it with an explanation. It could be a per-property compile check or a field in `PropertySummary`. Needed for step 9.

- [ ] **Structured types for type synonyms.** Networks, datasets and parameters now have structured types, but `TypeSummary` still gives a type only as `typeText`. Renderers decide whether they can draw a type, such as `Image`, by matching that text with regular expressions (`renderers/type_shapes.py`). Please also give `TypeSummary`'s type in structured form: the base type, the element type and the dimensions.

- [ ] **List the declarations each property depends on, with a digest of each.** Any edit to the specification's text, even a comment or another property, marks every result as possibly out of date, because the GUI can only compare the whole text. Please give, for each property, the declarations it depends on (directly or not) and a digest of each one's normalised definition, so that a tool can tell whether an edit could change a property's result.

#### Loss functions

- [ ] **A public function that returns a specification's generated Python loss function as text.** The Training page shows the Python that `vehicle_lang.loss` generates, so users can check it before training with it. No public function returns that text. `PythonTranslation.compile_program` builds it, writes it to `generated_python/<stem>.py` in Vehicle's temporary folder, and then runs it. The GUI therefore repeats those steps itself (`training/loss_source.py`). It calls `load_ast`, then the private `vehicle_lang.loss._python.PythonTranslation` (passing `builtins=None`, because translating doesn't need a backend), then `ast.unparse` and `black`. Please add a public function such as `vehicle_lang.loss.python_source(path, *, logic, declarations) -> str` that doesn't need PyTorch or TensorFlow installed, and make `compile_program` use it. Writing the file could then be optional. At the moment two specifications with the same file name, in different folders, overwrite each other's file.

- [ ] **Describe each differentiable logic, and use the same default logic everywhere.** `list_entities` now lists the logics and their parameters (`LogicSummary`), which the logic selector uses, but not what each logic is. The GUI keeps a sentence for each built-in logic itself (`logics/logic_help.py`), which will drift as logics are added. The defaults also differ: `load_ast` defaults to `VehicleDifferentiableLogic`, while `pytorch.load_specification` and `tensorflow.load_specification` default to `DL2DifferentiableLogic`. Please add a short description to `LogicSummary` (and to `LogicParameterSummary`, e.g. from the parameter's doc comment), and use one default throughout.

- [ ] **Accept parameter values for loss functions as written.** `load_ast` takes parameter values only as Python booleans or numbers, and formats them with `str`. The Spec page passes values to `list_entities` as the user wrote them; for loss functions the GUI must first read them itself (`parameter_value` in `training/loss_source.py`, as exact fractions), so Vehicle and the GUI may read a value differently. Please also accept a value as text, read as `list_entities` reads it.

#### Errors

- [ ] **Structured user errors.** `VehicleUserError` gives a printed message and a source location, but not the kind of error (parse error, type error, …), nor, for type errors, the expected and actual types as separate fields. Tools that show errors as cards currently split the printed text; the GUI shows "Error" with the message's first line as the summary. Please add an error kind and structured fields for the common cases.

- [ ] **Give syntax errors a source location.** A syntax error's `VehicleUserError` has no `provenance`; the position appears only in the text ("syntax error at line 75, column 8"). An editor therefore can't underline it or jump to it. Please set `provenance` for parse errors, as for type errors.

- [ ] **A type error, not a crash, for a property declared `Tensor Bool`.** Opening a specification with `property10 : Tensor Bool` makes `list_entities` raise `VehicleInternalError` ("Malformed type class operation: TypeClassOp TensorTypeTC", `Normalise/Force.hs:309`). The GUI shows it in the unexpected-error popup and opens the file with no declarations. Please report this as a type error explaining which property types are supported.

#### Language server

- [ ] **Report crashes in the language server as diagnostics.** When the language server hits an internal error on a file, it publishes no diagnostics, so the editor shows the file as having no errors. Please publish the crash as an error diagnostic, for example at the start of the file, saying that Vehicle crashed.

- [ ] **Keep the language server running after an exception.** If checking a file throws, for example because the folder for its `.vclo` cache can't be written, the server's checking thread dies. The server then never publishes diagnostics again, without saying so. The GUI avoids the case it knows of by checking untitled specifications in a temporary folder. Please catch exceptions per check, report them, and carry on.

- [ ] **All of a file's errors in diagnostics, with the problem and the fix as separate fields.** The language server publishes only a file's first error, as one printed message, and tools split the problem from the "Fix:" text themselves (`language_server/errors.py`). Please publish every error, and put the problem and the suggested fix in separate fields, for example in `Diagnostic.data`.

- [ ] **Ignore `.vclo` caches written by a different build of Vehicle.** With a `.vclo` left by another build of Vehicle, the language server returns fewer semantic tokens (for example none for `Image` in `validImage : Image -> Bool`) and keeps using that cache. Deleting the `.vclo` fixes it. Please record the Vehicle version in the cache and rebuild it when the version differs.

- [ ] **Declarations as document symbols in the language server.** An editor's resource panel (networks, datasets, parameters, types, properties) currently comes from `list_entities` when the file is saved, so it lags behind the text being edited. Please publish declarations as LSP document symbols, with the information `list_entities` gives, so tools can follow the text as it changes.

- [ ] **Hover, go-to-definition and completion in the language server.** Editors using `vehicle lsp` get errors and colouring but none of the usual navigation features. Please add hover (showing a declaration's type), go-to-definition and completion of declared names.

#### Python binding

- [ ] **Build the Python binding's Haskell runtime with `-threaded`.** `vehicle lsp` run from the Python package can deadlock if it checks the same file twice at once, for example a semantic-tokens request arriving while a change is being checked. One check holds the lock on the file's `.vclo` (`withLockedFile`) and the other blocks on it in `flock`. The single-threaded runtime can't then run the first check to release the lock. The native executable is built with `-threaded`; please build the binding's runtime the same way. Until then, `ServerDocument` sends the server one thing at a time.

- [ ] **Apply the binding's Haskell runtime options.** The `-with-rtsopts` in `vehicle-python-binding.cabal` (`-V0`, `--install-signal-handlers=no`) have no effect, as its own comment says, because `hs_init` is called with only `["vehicle"]`. Haskell's timer and signal handlers therefore run inside the host Python process. Please pass these options when the binding starts the runtime.

- [ ] **Release Python's global interpreter lock (GIL) while Vehicle runs.** Calls into the binding, such as `load_ast` and the compilation `verify_async` runs, hold the GIL for as long as Vehicle runs. Other Python threads, including the GUI's, can't run in the meantime. Running such a call in a thread, as `verify_async` does with `asyncio.to_thread`, therefore doesn't keep the window responsive. The Training page works around this by generating loss functions in a separate process (`training/generate_loss.py`, started by `LossGenerator`). Please release the GIL for the duration of each call into Haskell, for example with `Py_BEGIN_ALLOW_THREADS` in the binding's wrapper.

## 7. Implementation notes

- **Per-spec cache and settings** (done). `SpecProject` (`vehicle_gui/project/`) owns one folder per spec, `~/.vehicle/GUI/specs/<name>-<hash of path>/`, holding `cache/`, `settings.json` and `results.json`. `SpecificationModel.get_project()` gives the current spec's project; "Save as…" copies the folder to the new spec's. `ResultsStore` saves the results a second after they change (written to a temporary file and moved into place) and puts them back when the spec is opened again.
- **Time limit** (done). `VerifySettings` (solver, time limit, extra arguments) is saved per spec and passed to `verify_async`. `SettingsPopover` edits it, under Verify ▾; it also opens before a run when no solver is chosen yet.
- **Large trees.** Each grid is a single painted `QGraphicsItem`, not hundreds of items or widgets. Batch progress events into about 10 redraws per second.
- **Renderers** are presentation only: changing one redraws existing results with no re-verification.
- **Cancelling during compilation** can't interrupt the compile step; Stop takes effect once compilation finishes, and the half-built `Verification` may not be cleaned up. Fixing it needs a change in `verify_async`.

## 8. Current state of the code

Verification (`vehicle_gui/verification/`):

- `VerificationRunner` runs `verify_async` on its own asyncio loop in a `VerificationThread` (`QThread`); events reach the GUI thread through queued signals. It refuses a second concurrent run; `stop` cancels; `wait_for_stop` runs on quitting and on opening another spec.
- `VerificationResults` is the one model of what is known: a `PropertyResult` per property address (status, solver, limit, timing, evidence, failure), sub-properties found as they start, and a `Status` per group combined from them. It keeps results between runs, and announces changes at most ten times a second. Each result keeps the `RunInputs` it was found with (a digest of the spec's text, and the chosen networks, datasets and parameters); `CurrentInputs` follows the editor and the choices. A result is out of date if the text has changed since, or one of the resources its property depends on (`PropertySummary.dependencies`) has; `changes(name)` says which, as `InputChange`s ("the parameter epsilon"). The out-of-date banner names what changed for the open property, and which other properties are out of date; `ResultMarkers` draws an out-of-date result's mark faded, with what changed in its tooltip, and the property list draws its status icon the same way (`STALE_ROLE`, `paint_status_icon(stale=True)`).
- `VerifyLauncher` checks a run can start (saved, type-checks, resources chosen, a solver) and starts it for some or all properties. `SettingsPopover` edits the verify settings; `project/solvers.py` finds solvers on the PATH.
- `ResultsStore` keeps results in the spec's project (`result_codec` writes them as JSON, evidence and query answers as exact fractions; a single `witness` saved by an earlier version is read as evidence from the last satisfiable query) and restores them on reopening; `last_counts` gives the start screen and switcher their summaries (`LastResults`). `ResultMarkers` marks each property's result in the editor's margin (`specification/LineMarker`), and clicking a mark opens the property on the Verify page. The status bar says how many properties are checked.
- `VerifyPage` = `PropertyList` (`RunButtons`, `ProgressSummary`, `FilterTiles`, tree over `PropertyListModel` and `PropertyFilter`, painted by `PropertyRowDelegate`) + `PropertyPanel` (`OutOfDateBanner`, `PropertyHeader`, and `PropertyBody`: the Result and Verify details tabs over `result/ResultView`, with a card per status and `GroupCard` with its `SubPropertyGrid`, or `details/DetailsView`).
- The old `VerificationModel`, `VerificationView`, `ActivePropertiesWidget`, `QueryDisplayWidget`, `VerificationWorkflow`, `blocks`, `utils/graph` and their components are gone.
- `details/` is the Verify details tab (see step 8).

Specification (`vehicle_gui/specification/`):

- `SpecResources` holds the choices for networks, datasets, parameters and renderers, and saves them per spec. `ResolvedSummary` lists the declarations again with those choices (`list_entities` with the resources), so a property's sub-properties are known before it is verified when their number depends on a dataset, and what Vehicle finds wrong with a choice (a parameter value it can't read, a dataset file it can't load) is shown on its field, counts against readiness, and stops Verify.
- `ResourcesPanel` shows `ReadinessCard` and the cards in `ResourceCards` (`FileField`, `ParameterField`, `RendererField`), or `ErrorsPanel` when the spec doesn't type-check.

Training (`vehicle_gui/training/`):

- `TrainingPage` = `ReadOnlyBanner` + a card with `PythonView` (read-only, coloured by `PythonHighlighter`), `LoadingMessage` (the Verify page's running card: badge, elapsed time, moving progress bar) or why Vehicle couldn't generate the loss function, beside a Logic card holding a `LogicSelector` (`vehicle_gui/logics/`). It shows "No loss function to show" until the spec is saved and type-checks. The logic chosen, and its parameters' values (`project/LogicChoice`, kept by parameter name so a shared parameter keeps its value across logics), are saved per spec (`SpecProject.load_training_logic`); with none chosen it uses DL2Loss, as `load_specification` does.
- `loss_source` generates the source the way `PythonTranslation.compile_program` does, without running it, so neither PyTorch nor TensorFlow is needed (see 6.4 for the private API it uses). `LossGenerator` runs it in another process (`python -m vehicle_gui.training.generate_loss`), because Vehicle holds the GIL while it compiles; only while the page is showing, one at a time, stopped on quitting.
- `LossCache` keeps the last 32 results (sources or errors) for the session, by `LossKey`: the spec's path, a digest of its saved text, the logic and the values given to its parameters. Switching back to a logic or a spec, or saving text seen before, shows the loss function at once.

Vehicle is a submodule, `vehicle/`, following its `dev` branch; the GUI is developed against its `vehicle-python` installed in editable mode. Its `verify/_worker.py` keeps a solver written in Python (such as a pyenv-installed Marabou) from loading the GUI Python's standard library.

## 9. Suggested order of work

1. ~~Commit the threading work and the `vehicle2` worker fix.~~ Done.
2. ~~Per-spec cache and settings; pass the time limit.~~ Done (see section 7 for what remains).
3. ~~Window shell: sidebar, toolbar with split buttons, file-name switcher, start screen; remove the menu bar and the tab-per-run behaviour.~~ Done: `vehicle_gui/shell/` (`MainWindow` wires `Sidebar`, `Toolbar`, `SpecSwitcher`, `SplitButton`, `StartScreen`, `StatusBar`), `theme/` (colours, style sheet, icons), `SpecFiles` (new/open/save/save as), `VerifyLauncher` and a single `VerifyPage`. Last results on the start screen and in the switcher, and the Settings popover, are done too. Still to do: Search ▾ is disabled until Search exists.
4. ~~Specification view: readiness checklist, conditional sections, renderers last, errors replacing the panel.~~ Done: `SpecificationView` (`EditorPane`, `ResourcesPanel` with `ReadinessCard` and `ResourceCards`, `ErrorsPanel`); `SpecResources` holds the choices for networks, datasets, parameters and renderers and saves them per spec, so they come back on reopening. Result markers in the editor's margin, with a key in its header, are done too. Still to do: "Properties: N of M can be verified" (step 9).
5. ~~Use Vehicle's language server for the editor.~~ Done: `vehicle_gui/language_server/` runs `python -m vehicle_lang lsp` as a child process. `LanguageClient` wraps pygls's client (typed messages from `lsprotocol`); `ServerProcess` carries its messages over a `QProcess`, so nothing waits on the server and no thread or asyncio loop is needed. `ServerDocument` sends the editor's text after a pause in typing; the server's diagnostics become `SpecificationModel.errors` (shown as you type, saved or not) and its semantic tokens colour the text (`SemanticHighlighter`, replacing the Pygments lexer). `SpecificationModel.summary` still comes from `list_entities` on save, for the declarations the Spec page needs. Notes:
   - `ServerDocument` asks the server one thing at a time (text, then wait for its errors, then ask for its colours, then any newer text), because the server deadlocks if it checks the same file twice at once (see 6.4).
   - An untitled specification is checked as `Untitled.vcl` in a temporary folder, because checking writes a `.vclo` cache beside the file.
   - Still to do, once the server supports them: hover, go-to-definition, completion, and declarations from the server instead of `list_entities` (see 6.4).
6. ~~Verify view: property list with summary, filters and groups; property header with Result | Verify details tabs; Result states.~~ Done (see section 8). Notes:
   - Results stay until the property is verified again or they are cleared; changes to the spec or its resources bring up the out-of-date banner rather than clearing them.
   - Sub-properties can't be verified on their own yet, so every action verifies the whole property (see 6.4).
   - The Verifying card's progress bar shows how many of the property's queries are done or skipped, from `PropertyStart.totalQueries`; times come from the events' timestamps.
   - Search all and the Search settings tab are there but disabled until step 10.
   - Results are restored on reopening, and the status bar says how many properties are checked.
7. ~~Counter-examples in the Result tab via witness types and renderers.~~ Done. Notes:
   - `vehicle_gui/renderers/`: the `VariableRenderer` interface (unchanged, still `from vehicle_gui import VariableRenderer`), the six built-in renderers (section 3), and `RendererRegistry`, which loads the user's renderers from `~/.vehicle/GUI/renderers/`. A file that fails to load is skipped and reported in the status bar, rather than stopping the application. The registry can be added to while the application runs (`install`, which saves the file there, and the `changed` signal); a renderer field builds its menu from the registry each time it opens. Each renderer is kept with the file it came from (none for a built-in one), which tells the user's own apart and lets `remove_file` remove every renderer a file defines. Loading from source (`renderers/loading.py`) is shared by the registry and by the checks on a pasted renderer (`renderers/candidate.py`); the prompt is in `renderers/renderer_prompt.py` and the dialog in `components/CreateRendererDialog.py`. The prompt's rules are each written once, in `renderers/rules.py`, as text for the prompt and, where it can be told from the code, as a check: breaking one is listed in the dialog, and copied for the LLM, but doesn't stop the renderer being saved. The example renderer is a module of its own (`renderers/example_renderer.py`), which a test checks follows every rule; the sizes the rules give come from the built-in renderers and are checked against the Verify page.
   - `WitnessRendering` decides how each variable is drawn: its type from the evidence (`QuantifiedVariableAssignment.type_name`), and the renderer chosen for that type on the Spec page. A variable without a type annotation has its inferred type, such as `Tensor Real [2]`, which isn't on the Spec page; a renderer chosen for it in the Result tab is saved under that type. Each variable's box names its type and has the renderer menu (`components/RendererMenu`, shared with the Spec page); choosing another renderer there changes it for the type everywhere, and redraws without verifying again.
   - Copy values and Save as… (JSON) for counter-examples, and for the witness of an `exists` property that holds; for each part separately when the evidence has several (`result/EvidenceView`, `verification/evidence.py`).
   - Still to do: records are shown as text; the "Search for more" card waits for Search (step 10).
8. ~~Verify details tab: tree from the plan, live updates, Query and Solver answer tabs; group blocks for many queries.~~ Done: `verification/details/`. Notes:
   - `QueryPlans` reads a property's plan from the spec's cache (again when the file changes), and `plan_tree` turns it into operators over numbered queries: a negated query set is NOT over an OR of the queries of all its partitions.
   - `VerificationResults` now records each query's run (`QueryRun`: time, answer, assignment, failure), and `query_status` says where each query has got to, including Not needed (Vehicle skipped it, as the property was decided without it) and Not run (a timeout or Stop ended the run first).
   - `QueryTreeView` draws the tree with `tree_layout` and `tree_items`, which paint themselves from the results, so live updates only repaint. More than 12 queries under one operator become one block: a summary, the queries that matter (satisfiable, solving, timed out), and a square per query.
   - `QueryPanel`: the query file with line numbers (Copy, Open in external editor), and the Solver answer grouped into network inputs and outputs, with a filter, exact fractions on hover, and a link to the counter-example in the Result tab.
   - The old node-editor graph code (`VerificationWorkflow`, `blocks`, `utils/graph`) is removed.
   - Still to do: "Search" leaves (step 10); per-property verifiability (step 9).
9. Per-property verifiability ("Search only"): compile each property separately to find which can be verified and why not, for the "Search only" tag, a disabled Verify with its reason, and the readiness line "8 of 10 can be verified".
10. Search, once its API exists (section 4.6): Search all and its settings, counter-examples from Search, the Search details tab with live scores, and the "Search for more" card.
11. ~~Install the application icon on Linux.~~ Done. On Wayland, GNOME and KDE take a window's icon from its `.desktop` file, not from `QApplication.setWindowIcon`. pip can't run code when it installs a wheel, so `vehicle_gui/desktop_entry.py` registers the application each time it starts on Linux (`register_at_startup`, called from `__main__.py`): `DesktopEntry` writes `vehicle-gui.desktop` (matching `setDesktopFileName("vehicle-gui")`) to `$XDG_DATA_HOME/applications/`, and the icon from `theme/app_icon.py`, as PNGs, to `$XDG_DATA_HOME/icons/hicolor/<size>/apps/`. It writes only files that are missing or differ, so a second start costs about 15 ms, and a moved environment gets a new `Exec` line. `Exec` names the `vehicle-gui` script beside the running Python, so it works from a venv. `vehicle-gui-desktop-entry --uninstall` removes the files, after `pip uninstall`; `VEHICLE_GUI_NO_DESKTOP_ENTRY=1` stops the application adding them.
12. ~~Notice when a chosen network or dataset file changes on disk, e.g. a retrained network.~~ Done: `RunInputs` includes each chosen file's size and modification time, and `CurrentInputs` watches the files (`QFileSystemWatcher`), so replacing one brings up the out-of-date banner.
13. ~~Training view: show the generated Python loss function, read-only, under a warning that training is done in Python, with a logic selector and its parameters.~~ Done (see section 8). Still to do: the source comes from a private API, and the descriptions of logics and the reading of parameter values are the GUI's own (see 6.4); the cache isn't kept between sessions.

14. Smaller things still to do:
   - Records in counter-examples are shown as text: renderers draw tensors only.
   - Export report (from the old Overview screen).
   - Remove the stop-gaps listed in 6.4 as Vehicle provides what they stand in for.

## 10. Open questions

- Score semantics for Search (range, direction). Shown as plain numbers until known.
- Search settings fields.
- Sub-properties over more than one dimension (e.g. `robust[3,2]`): lay the group grid out in the tensor's shape?
- Thousands of sub-properties: show only failing ones in the list until asked for the rest?
