# GUI redesign: implementation spec

Status: design agreed, not yet implemented (December 2026).

This document records the redesign of the Vehicle specification editor, worked out in a design session. It covers what each screen does, the decisions behind it, what it needs from `vehicle_lang`, and a suggested order of work.

**Mock-ups:** https://claude.ai/artifact/VKm48iF8NFpvU4TM81jaBz (Design canvas, private to its owner; share it from the canvas if others need it). The "Application" page is the current design; the "First draft" page is superseded. Each section below names the artboards it refers to.

Most numbers in the mock-ups are real: acasXu (`acasXu_1_7.onnx`) and windController were run through Marabou with a 120 s time limit. Screens marked *illustrative* use made-up data because no example covers that case (hundreds of queries, 500 sub-properties, Search).

---

## 1. Principles

- **Fits a medium laptop.** Every screen is designed at 1366×768.
- **Buildable in Qt.** Light theme only. Flat colours, 1px borders, rounded corners; no shadows, blur or gradients, so everything is reproducible with Qt style sheets (QSS). The dotted background of the query tree is a custom paint in `QGraphicsView.drawBackground`.
- **Plain language by default, detail on request.** The standard view never mentions queries. Queries, query files and raw solver answers live behind the Details tab.
- **Nothing blocks the GUI thread.** Verification already runs on a background thread (see section 8); the redesign keeps every long operation there.

### Code principles

These apply to all implementation work on the redesign.

- **Small classes with clear responsibilities.** Prefer several small, well-named Python classes, each owning one concern, over large classes or modules that mix UI, state and I/O. The code should be easy to read and maintain.
- **Fix the abstraction, not the symptom.** When a change runs into a poor abstraction (a global, a hard-coded value, state in the wrong owner, dead code), restructure it instead of adding a short-term workaround.
- **Delete dead code** rather than port it, once its replacement exists.

## 2. Window structure

| Area | Contents |
|---|---|
| Left sidebar (64px) | App mark; **Spec** and **Verify** views; Settings at the bottom. |
| Toolbar (48px) | File name with ▾ (switches spec); "Saved" / "1 error" labels. The **Verify ▾** and **Search ▾** split buttons are on the Verify page, at the top of the property list, between its title and the progress bar (`verification/RunButtons.py`). |
| Content | The current view. |
| Status bar (24px) | Cursor position or run status on the left; Vehicle and editor versions on the right. |

- **No menu bar.** There would be nothing under Edit, View or Help.
- **One spec per window / project.** Users work on a single spec at a time.
- **Switching specs** (*SpecSwitch*): clicking the file name opens a menu: recent specs (current one ticked, folder shown under each name), then New specification (Ctrl+N), Open… (Ctrl+O), Save as… (Ctrl+Shift+S). Save stays on Ctrl+S.
- **Start screen** (*Start*), shown when no spec is open: New specification, Open…, and recent specs with a summary of their last results (e.g. "3 hold · 5 fail · 2 undecided").
- **Split buttons.** Each has a main action ("Search all", "Verify all") and a ▾ for its settings. The label is one line; a summary of the settings (e.g. "Marabou · 120 s limit"), or why it is disabled, is its tooltip.

## 3. Specification view

Artboards: *Spec*, *SpecErrors*, *Settings*.

**Editor** (left): syntax-highlighted source. The gutter shows each property's last result (a dot by its declaration) and type errors.

**Right panel, when the spec type-checks**, in this order:
1. **Ready to verify** checklist: Saved; Type-checks; Networks loaded (e.g. "1 of 1 loaded"); Datasets and Parameters (only if the spec has any); **Properties: which can be verified** (e.g. "All 10 can be verified", or "8 of 10 can be verified · 10 can be searched", expandable to show reasons). Each check has a green tick or a red cross, and the badge is a green tick when everything is done.

   In the cards below it, each declaration's name is at the left and its type at the right (no colon), at the editor's font size; a type that doesn't fit goes on the line below, at the left.
2. **Networks**: one card per network, with its type and chosen file.
3. **Datasets**, **Parameters**: only shown if the spec declares any.
4. **Renderers**, last: one row per type synonym (e.g. `UnnormalisedInputVector : Tensor Real [5]`) with a field that opens the renderer menu, also used over a counter-example. The menu lists the renderers that can draw the type, the chosen one ticked; the others sit in a "Not applicable (N)" sub-menu, greyed out, with the reason from `supports_variable_type` under each name. Built in: Text, Grayscale Image, RGB Image (colours first or last), Logits (bars from zero, with softmax percentages), Probability Distribution (bars from 0 to 1, noting values that don't sum to 1) and ACAS Xu Encounter (the encounter seen from above, for the five unnormalised inputs). Changing a renderer only redraws results; no explanatory note is needed.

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
- **No Overview screen.** Its useful parts moved: counts to the list summary; the out-of-date banner above the open property; Export report to a menu item. The Verify view opens on the first failing property, or the first property if none fail.

### 4.2 Property header

- Name, status pill (Holds / Fails / Undecided / Not proved / Verifying / Searching / Not checked), one-line subtitle (e.g. "Marabou found a counter-example in 0.5 s").
- **Actions top right** as bordered buttons: Search, Verify / Re-verify, Stop (while running). A disabled Verify for a search-only property.
- Source line: the property's text in monospace and a "Line 172 ↗" link to the editor.
- **Result | Verify details tabs** (and Search details, once Search exists), left-aligned along the bottom edge of the header. Tabs (navigation) are deliberately different in style and position from the action buttons. Details is disabled before a property has a query tree, and absent for a group.

### 4.3 Result tab

Never mentions queries. The card fills the area under the header.

| State | Artboard | Content |
|---|---|---|
| Fails (has counter-examples) | *Property* | Left column: counter-example list (#1 · From Verify · Marabou; #n · From Search), then a dashed "Search for more" card. Right: the selected counter-example, one card per quantified variable (`x : UnnormalisedInputVector`, with the renderer named and a link to change it), drawn with the renderer chosen on the Specification view; Copy values / Save as…. |
| Verifying | *Running* | Title, elapsed time, a progress bar (fraction of queries done, but not described as such), "If Marabou finds a counter-example it appears here straight away, and verification stops." Stop in the header. |
| Holds | *Holds* | ✓ card: "Marabou proved that no counter-example exists for this network." For an `exists` property the witness is shown in the same layout as a counter-example. |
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
- Naming: the Result tab says **Counter-example** (spec variables); Details says **Solver answer** (query variables). Never call both "counter-example".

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
| Accent / primary button | `#2F6FEB` (text white); selected row `#EAF1FE` with border `#9DBBF7` |
| Holds | text `#116329` / `#1A7F37`, background `#E6F4EA` |
| Fails | text `#A51D24` / `#CE2C31`, background `#FDECEC`, accent `#E5484D` |
| Undecided / Not proved | text `#3A404C`, background `#EEF0F3`, accent `#8A919E` |
| Errors | text `#A8231A`, background `#FEF3F2` / `#FEECEB`, marker `#D92D20` |
| Warning banner | background `#FFF7EC`, border `#F3D3A8` |
| Fonts | Inter (UI, 13px base), JetBrains Mono (code, names, values) |

Holds and fails use the familiar green and red. The green is darker, so they differ in lightness, and they also differ in shape (✓ and ✕ in lists, circles and squares in the editor's margin), so they stay distinguishable for colour-blind users.

## 6. What the GUI needs from `vehicle_lang`

### 6.1 Already available

- `vehicle_lang.verify.verify_async`: async generator of `ProgressEvent`s (`VerificationStart/Finish`, `MultiPropertyStart/Finish`, `PropertyStart/Finish`, `QueryStart/Finish`, `QueryError`). Cancelling the task kills the solver.
- `QueryFinish.assignment`: the solver answer, keyed by query variable names.
- `QueryError.failure`: why a query wasn't decided (`SolverTimedOut`, `SolverFailed` with output and command, …); `errorMessage` for display.
- `PropertyFinish.witness`: values of the quantified variables (`Dict[name, DenseTensor | RecordValue]`).
- `PropertySummary.addresses()` / `dimensions`: sub-property addresses for groups.
- `VehicleUserError.provenance`: source ranges for type errors and for non-linearity errors.

### 6.2 Needed

| Need | Why | Status |
|---|---|---|
| Witness variables carry their **type name** | To pick the renderer chosen for that type | Being added in `vehicle_lang`; until then `verification/witness_types.py` guesses it from the specification's text |
| Witness values as numpy arrays | Renderers take `np.ndarray`; `DenseTensor` holds exact `Fraction`s | Convert in the GUI (`renderers/values.py`) |
| **Per-property verifiability** and reason | "Search only" tag, disabled Verify with reason, readiness line | Discovered at compile time; compile each property separately so one non-linear property doesn't fail the whole spec. Compilation is assumed quick. |
| Plan structure for the tree | Query tree before and during a run | Read from the cache with `vehicle_lang.verify._plan.read_property_plan_file` (private; see 6.4) |
| Search API: events, per-leaf search file, solver answer, live **score** events | Search screens | Not yet designed |

### 6.3 Plan structure

Observed in the acasXu plans: `propertyPlan` → `NonTrivial` → `Query` with `negated` and `partitions.unDisjunctAll` (one query per partition). This gives the tree property → NOT (if negated) → OR → queries. property10 has 4 partitions; property8 has 16. Deeper AND/OR structure should render the same way.

### 6.4 Vehicle API wishlist

Things that would let the GUI do better, or stop it re-implementing Vehicle's knowledge. Added to as they come up.

| Wish | Why | Workaround in the GUI now |
|---|---|---|
| Structured `VehicleUserError`: an error kind (type error, parse error, …) and, for type errors, expected and actual types as fields | The error cards in the mock-ups show the kind and Expected/Actual rows | Shows "Error" and the `problem` text, with its first line as the summary and the rest in monospace |
| Structured types in `TypeSummary` / `ParameterSummary` (e.g. base type and dimensions), not just `typeText` | Renderers decide what they can draw, and parameter fields validate input, from the type | Regular expressions over `typeText` (`GSImageRenderer.supports_variable_type`, `parse_parameter`) |
| A way to check a parameter value, or parse one, for a parameter's type | So every type Vehicle accepts can be entered, with Vehicle's own error messages | `parse_parameter` handles Real, Rat, Nat, Int, Bool and `Index n` only |
| Which properties can be verified, and why not, without compiling each separately | "Search only" tags and the readiness line | Not done yet (step 9) |
| Reading a specification's last results from its cache without re-running: counter-examples, failures, times and query answers, not just whether it holds (`<property>.vcl-result` holds only `True` or `False`) | Restoring results on reopening, and summaries on the start screen and switcher | The GUI saves its own `results.json` in the spec's project folder (`ResultsStore`) |
| Interrupting compilation when verification is cancelled | Stop takes effect only after compilation | None |
| Locations for syntax errors | A syntax error's `VehicleUserError` has no `provenance`, only "syntax error at line 75, column 8" in its text, so the editor can't mark it and its card can't link to it | The card shows the message without a link |
| Apply the Haskell runtime options when the binding starts the runtime | The `-with-rtsopts` in `vehicle-python-binding.cabal` (`-V0`, `--install-signal-handlers=no`) have no effect, as its comment says, and `hs_init` is called with only `["vehicle"]`, so Haskell's timer and signal handlers run inside the GUI's process | None |
| Hover, go-to-definition and completion in the language server | Editor features beyond errors and colours | None |
| The language server's declarations as document symbols, with what `list_entities` gives (networks, datasets, parameters, types, properties) | So the Spec page's inputs follow the text as it is edited, rather than the file as last saved | `list_entities` on save |
| Build the Python binding's Haskell runtime with `-threaded` | Without it, `vehicle lsp` run from the Python package deadlocks if it checks the same file twice at once (e.g. a semantic-tokens request while a `didChange` is being checked): one check holds the lock on the file's `.vclo` (`withLockedFile`), the other blocks on it in `flock`, and the single-threaded runtime can't run the first to release it. The native executable is built with `-threaded` | `ServerDocument` sends the server one thing at a time |
| Keep the language server's checking going after an exception | If checking a file throws (e.g. it can't write the `.vclo` because the folder doesn't exist), the server's job thread dies and it never publishes diagnostics again, without saying so | Untitled specifications are checked in a temporary folder that exists |
| All of a file's errors in the language server's diagnostics, with the problem and the fix as separate fields (e.g. in `Diagnostic.data`) | The server publishes only the first error, as one printed message | `language_server/errors.py` splits the printed message at `Fix:` |
| Verify chosen sub-properties (e.g. `robust[3]`), not only whole properties | Re-verify on a sub-property, and re-verifying only a group's undecided sub-properties with a longer limit | `verify_async` takes property names, so these re-verify the whole property, and the button says so ("Re-verify robust") |
| The number of queries in a property (or a sub-property) when it starts | A progress bar showing the fraction of queries done | The Verifying card's progress bar is indeterminate |
| Timestamps on progress events | Times in the list and the header that are the solver's, not when the GUI heard about it | The GUI times properties itself, from `PropertyStart` to `PropertyFinish` |
| `PropertySummary.dimensions` for every multi-property | The sub-property grid and counts before the run reaches them | For properties like mnist's `robust` (`dimensions` is `None`) sub-properties appear as they start |
| Whether a property is `forall` or `exists` at the top, in `PropertySummary` | The Holds card shows "no counter-example exists" for one and the witness for the other; the Fails card likewise | Decided from whether `PropertyFinish` carries a witness |
| A public API for a property's plan and its query files (e.g. `vehicle_lang.verify.read_property_plan(cache, address)` and `query_path`) | The Details tab's tree and Query tab | Uses the private `vehicle_lang.verify._plan` and `_address` |
| Query variables labelled as network inputs or outputs (and which network) in `QueryFinish.assignment` | Grouping the Solver answer | Grouped by the variables' names: `x…` inputs, `y…` outputs |
| `QueryStart` events carrying the total number of queries, and which have been skipped | "Not needed" and progress without reading the plan | Worked out from the plan and the property's result |
| Ignore a `.vclo` cache written by a different build of Vehicle | With a `.vclo` from another build (here, one in the Vehicle checkout's `examples/`), the server returns fewer semantic tokens, e.g. none for `Image` in `validImage : Image -> Bool`, and keeps using that cache | None; deleting the `.vclo` fixes it |
| `list_entities` taking networks, datasets and parameters, as the `list` command does | A property's sub-properties before it is verified, when its size depends on a resource (e.g. `robust : Vector Bool n`, with `n` the dataset's length) | `specification/listing.py` runs the `list` command itself through `vehicle_lang.session` and the private `_ast._decode`; `ResolvedProperties` asks again when the choices change |
| A type error, not a crash, for a property declared `Tensor Bool` | Opening a specification with `property10 : Tensor Bool` (acasXu): `list_entities` raises `VehicleInternalError` ("Malformed type class operation: TypeClassOp TensorTypeTC", `Normalise/Force.hs:309`) | `SpecificationModel` announces the crash (`reading_crashed`) and the file opens with no declarations; `MainWindow` shows it in the unexpected-error popup |
| The language server reporting a crash as a diagnostic | The editor's errors for a file Vehicle crashes on | The server publishes no diagnostics for it, so the crash comes from `list_entities` when the file is opened or saved |

## 7. Implementation notes

- **Per-spec cache and settings** (done). `SpecProject` (`vehicle_gui/project/`) owns one folder per spec, `~/.vehicle/GUI/specs/<name>-<hash of path>/`, holding `cache/`, `settings.json` and `results.json`. `SpecificationModel.get_project()` gives the current spec's project; "Save as…" copies the folder to the new spec's. `ResultsStore` saves the results a second after they change (written to a temporary file and moved into place) and puts them back when the spec is opened again.
- **Time limit** (done). `VerifySettings` (solver, time limit, extra arguments) is saved per spec and passed to `verify_async`. `SettingsPopover` edits it, under Verify ▾; it also opens before a run when no solver is chosen yet.
- **Large trees.** Each grid is a single painted `QGraphicsItem`, not hundreds of items or widgets. Batch progress events into about 10 redraws per second.
- **Renderers** are presentation only: changing one redraws existing results with no re-verification.
- **Cancelling during compilation** can't interrupt the compile step; Stop takes effect once compilation finishes, and the half-built `Verification` may not be cleaned up. Fixing it needs a change in `verify_async`.

## 8. Current state of the code

Verification (`vehicle_gui/verification/`):

- `VerificationRunner` runs `verify_async` on its own asyncio loop in a `VerificationThread` (`QThread`); events reach the GUI thread through queued signals. It refuses a second concurrent run; `stop` cancels; `wait_for_stop` runs on quitting and on opening another spec.
- `VerificationResults` is the one model of what is known: a `PropertyResult` per property address (status, solver, limit, timing, witness, failure), sub-properties found as they start, and a `Status` per group combined from them. It keeps results between runs, and announces changes at most ten times a second. Each result keeps the `RunInputs` it was found with (a digest of the spec's text, and the chosen networks, datasets and parameters); `CurrentInputs` follows the editor and the choices, and results found with other inputs bring up the out-of-date banner.
- `VerifyLauncher` checks a run can start (saved, type-checks, resources chosen, a solver) and starts it for some or all properties. `SettingsPopover` edits the verify settings; `project/solvers.py` finds solvers on the PATH.
- `ResultsStore` keeps results in the spec's project (`result_codec` writes them as JSON, witnesses and query answers as exact fractions) and restores them on reopening; `last_counts` gives the start screen and switcher their summaries (`LastResults`). `ResultMarkers` marks each property's result in the editor's margin (`specification/LineMarker`), and clicking a mark opens the property on the Verify page. The status bar says how many properties are checked.
- `VerifyPage` = `PropertyList` (`RunButtons`, `ProgressSummary`, `FilterTiles`, tree over `PropertyListModel` and `PropertyFilter`, painted by `PropertyRowDelegate`) + `PropertyPanel` (`OutOfDateBanner`, `PropertyHeader`, and `PropertyBody`: the Result and Details tabs over `result/ResultView`, with a card per status and `GroupCard` with its `SubPropertyGrid`, or `details/DetailsView`).
- The old `VerificationModel`, `VerificationView`, `ActivePropertiesWidget`, `QueryDisplayWidget`, `VerificationWorkflow`, `blocks`, `utils/graph` and their components are gone.
- `details/` is the Details tab (see step 8).

In `../vehicle2` (committed, branch `python-verification`): `verify/_worker.py` restores the caller's `PYTHONPATH` before starting the solver. Without it, a solver written in Python (such as a pyenv-installed Marabou) loaded the GUI Python's standard library and crashed immediately, so every property showed `?`.

## 9. Suggested order of work

1. ~~Commit the threading work and the `vehicle2` worker fix.~~ Done.
2. ~~Per-spec cache and settings; pass the time limit.~~ Done (see section 7 for what remains).
3. ~~Window shell: sidebar, toolbar with split buttons, file-name switcher, start screen; remove the menu bar and the tab-per-run behaviour.~~ Done: `vehicle_gui/shell/` (`MainWindow` wires `Sidebar`, `Toolbar`, `SpecSwitcher`, `SplitButton`, `StartScreen`, `StatusBar`), `theme/` (colours, style sheet, icons), `SpecFiles` (new/open/save/save as), `VerifyLauncher` and a single `VerifyPage`. Last results on the start screen and in the switcher, and the Settings popover, are done too. Still to do: Search ▾ is disabled until Search exists.
4. ~~Specification view: readiness checklist, conditional sections, renderers last, errors replacing the panel.~~ Done: `SpecificationView` (`EditorPane`, `ResourcesPanel` with `ReadinessCard` and `ResourceCards`, `ErrorsPanel`); `SpecResources` holds the choices for networks, datasets, parameters and renderers and saves them per spec, so they come back on reopening. Result markers in the editor's margin, with a key in its header, and a Properties card with a link to each property's line, are done too. Still to do: "Properties: N of M can be verified" (step 9).
5. ~~Use Vehicle's language server for the editor.~~ Done: `vehicle_gui/language_server/` runs `python -m vehicle_lang lsp` as a child process. `LanguageClient` wraps pygls's client (typed messages from `lsprotocol`); `ServerProcess` carries its messages over a `QProcess`, so nothing waits on the server and no thread or asyncio loop is needed. `ServerDocument` sends the editor's text after a pause in typing; the server's diagnostics become `SpecificationModel.errors` (shown as you type, saved or not) and its semantic tokens colour the text (`SemanticHighlighter`, replacing the Pygments lexer). `SpecificationModel.summary` still comes from `list_entities` on save, for the declarations the Spec page needs. Notes:
   - `ServerDocument` asks the server one thing at a time (text, then wait for its errors, then ask for its colours, then any newer text), because the server deadlocks if it checks the same file twice at once (see 6.4).
   - An untitled specification is checked as `Untitled.vcl` in a temporary folder, because checking writes a `.vclo` cache beside the file.
   - Still to do, once the server supports them: hover, go-to-definition, completion, and declarations from the server instead of `list_entities` (see 6.4).
6. ~~Verify view: property list with summary, filters and groups; property header with Result | Details tabs; Result states.~~ Done (see section 8). Notes:
   - Results stay until the property is verified again or they are cleared; changes to the spec or its resources bring up the out-of-date banner rather than clearing them.
   - Sub-properties can't be verified on their own yet, so every action verifies the whole property (see 6.4).
   - The Verifying card's progress bar is indeterminate, because the number of queries isn't known in advance (see 6.4).
   - Search buttons are left out until step 10.
   - Results are restored on reopening, and the status bar says how many properties are checked.
7. ~~Counter-examples in the Result tab via witness types and renderers.~~ Done, with a stop-gap for the types. Notes:
   - `vehicle_gui/renderers/`: the `VariableRenderer` interface (unchanged, still `from vehicle_gui import VariableRenderer`), the Text and Grayscale Image renderers, and `RendererRegistry`, which loads the user's renderers from `~/.vehicle/GUI/renderers/`. A file that fails to load is skipped and reported in the status bar, rather than stopping the application.
   - `WitnessRendering` decides how each variable is drawn: its type from `WitnessTypes`, and the renderer chosen for that type on the Spec page. Each variable's box names its type and renderer; choosing another renderer there changes it for the type everywhere, and redraws without verifying again.
   - Stop-gap: `WitnessTypes` guesses a variable's type synonym from the specification's text: a type written where it is quantified, else the first argument of a function it is passed to, else the only type of the value's shape. A variable whose type can't be told is shown as text. Remove it once witnesses carry their types (see 6.4).
   - Copy values and Save as… (JSON) for counter-examples, and for the witness of an `exists` property that holds.
   - Still to do: records are shown as text; the "Search for more" card waits for Search (step 10).
8. ~~Details tab: tree from the plan, live updates, Query and Solver answer tabs; group blocks for many queries.~~ Done: `verification/details/`. Notes:
   - `QueryPlans` reads a property's plan from the spec's cache (again when the file changes), and `plan_tree` turns it into operators over numbered queries: a negated query set is NOT over an OR of the queries of all its partitions.
   - `VerificationResults` now records each query's run (`QueryRun`: time, answer, assignment, failure), and `query_status` says where each query has got to, including Not needed (the property was decided without it) and Not run (a timeout or Stop ended the run first).
   - `QueryTreeView` draws the tree with `tree_layout` and `tree_items`, which paint themselves from the results, so live updates only repaint. More than 12 queries under one operator become one block: a summary, the queries that matter (satisfiable, solving, timed out), and a square per query.
   - `QueryPanel`: the query file with line numbers (Copy, Open in external editor), and the Solver answer grouped into network inputs and outputs, with a filter, exact fractions on hover, and a link to the counter-example in the Result tab.
   - The old node-editor graph code (`VerificationWorkflow`, `blocks`, `utils/graph`) is removed.
   - Still to do: "Search" leaves (step 10); per-property verifiability (step 9).
9. Per-property verifiability ("Search only").
10. Search, once its API exists.
11. ~~Install the application icon on Linux.~~ Done. On Wayland, GNOME and KDE take a window's icon from its `.desktop` file, not from `QApplication.setWindowIcon`. pip can't run code when it installs a wheel, so `vehicle_gui/desktop_entry.py` registers the application each time it starts on Linux (`register_at_startup`, called from `__main__.py`): `DesktopEntry` writes `vehicle-gui.desktop` (matching `setDesktopFileName("vehicle-gui")`) to `$XDG_DATA_HOME/applications/`, and the icon from `theme/app_icon.py`, as PNGs, to `$XDG_DATA_HOME/icons/hicolor/<size>/apps/`. It writes only files that are missing or differ, so a second start costs about 15 ms, and a moved environment gets a new `Exec` line. `Exec` names the `vehicle-gui` script beside the running Python, so it works from a venv. `vehicle-gui-desktop-entry --uninstall` removes the files, after `pip uninstall`; `VEHICLE_GUI_NO_DESKTOP_ENTRY=1` stops the application adding them.
12. ~~Notice when a chosen network or dataset file changes on disk, e.g. a retrained network.~~ Done: `RunInputs` includes each chosen file's size and modification time, and `CurrentInputs` watches the files (`QFileSystemWatcher`), so replacing one brings up the out-of-date banner.

## 10. Open questions

- Score semantics for Search (range, direction). Shown as plain numbers until known.
- Search settings fields.
- Sub-properties over more than one dimension (e.g. `robust[3,2]`): lay the group grid out in the tensor's shape?
- Thousands of sub-properties: show only failing ones in the list until asked for the rest?
