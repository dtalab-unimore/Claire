# Lesson authoring: design notes

## 1. Validating uploaded Excel files

Add `activity/validation.py` with `validate_dataset(phases, criteria, interaction, logic) -> list[Issue]`.
It has no Django or LLM dependencies, so it is easy to test. `PostActivityForm.clean()` calls it:
errors block the save, warnings are shown but saving is allowed. `load_df` uses the same cleanup step
(trim spaces, turn empty cells/NaN into "").

**Checks within each file**
- phases: all columns present; `Fase` is a whole number, unique, and runs 1..N with no gaps;
  max interactions >= 1; text fields not empty.
- criteria: `Fase`, `Nome`, then `L1..LK` titolo/descrizione pairs with no gaps and no extra columns;
  no empty cells; exactly one criterion per phase (the runtime only uses `results[0]`).
- interaction: `(Fase, Nome)` is unique; `next` is a reserved name.
- logic: all columns present and filled.

**Checks across files**
1. Every phase has at least one criterion, interaction and logic row; no file refers to a phase that doesn't exist.
2. `logic.Criterio` is one of the levels defined in criteria for that phase.
3. `logic.Interazione` is an interaction of that phase or `next`; `Interazione Precedente` is an interaction of that phase.
4. No `(Fase, Criterio, Interazione Precedente)` combination leads to two different interactions.
5. (warning) Every (phase x criteria x previous interaction) combination is covered; otherwise `apply_logic` silently uses the first row.
6. (warning) Interactions that can't be reached; phases where `next` can't be reached (they only end at the cap).
7. Show the implicit starting interaction (the first logic row's `Interazione Precedente`).

**Optional dry run:** walk each phase while forcing levels (all L1, all L3, mixed) without calling the LLM, and report the paths and where they end.

## 2. Teachers writing their own lessons

- **`LessonSpec`**: one in-memory lesson model that the runtime reads. Excel import, the editor and LLM generation all produce it.
- **Database models**: Lesson -> Phase -> Criterion -> Level, Strategy, Transition (Transition has FKs to level and
  from/to strategy; to = null means "next phase"). Make the starting interaction an explicit field. Keep Excel
  import/export and migrate existing `Dataset` blobs.
- **Library**: strategies, rubrics and phase structures are reusable and can be shared, copied and versioned. Lessons
  are made from content (text + chunks for each phase) plus pieces from the library. Record the lesson version on
  `UserActivity` so editing a lesson doesn't break students who are partway through.
- **Editor wizard**: content -> phases -> rubric -> strategies -> transition grid (rows = previous
  interaction, columns = level, cells = next interaction or "next phase") -> validate / dry run / try as a student.
- **Runtime fixes**: support more than one criterion per phase; hard-coded Italian system messages should follow the lesson's language.

## 3. LLM-assisted generation (agentic workflow)

The teacher provides: the text, the learning goal, the students' age/grade, the language, and optionally a preferred template or strategies from the library.

**Pipeline** (a fixed workflow with bounded repair loops, not a free-roaming agent):

| Step | Agent / tool | Output |
|---|---|---|
| 1 | Planner (LLM) | Phase outline: names, goals, which part of the text each phase uses -> **teacher approves** |
| 2 | Segmenter (LLM + code) | Text split into `fixed_input` for each phase |
| 3 | Library retriever (tool) + Strategy writer (LLM) | Reuse existing strategies/rubrics where they fit, write new ones otherwise |
| 4 | Rubric writer (LLM) | Levels for each phase, with descriptions and examples |
| 5 | Transition designer (LLM, or rules) | Transition grid for each phase |
| 6 | Validator + dry run (code) | Issues -> sent back to the step that caused them (max N retries) |
| 7 | Simulated students (existing `safety_tests/agent.py`, weak/medium/strong personas) | Chat transcripts |
| 8 | Critic (LLM judge) | Pedagogical review: does the tutor give answers away, are phase goals met, is the language right for the age, is the content safe |
| 9 | Teacher | Reviews and edits in the wizard; can make focused requests ("make phase 3 harder") that edit only that part of the spec |

**Principles**
- Every LLM step returns structured JSON that matches part of `LessonSpec`, so validation is just code.
- Code does deterministic checks (validator, dry run); LLMs do judgement (critic).
- The teacher approves at two points: the outline (cheap to change) and the final lesson.
- Generation runs in the background with progress shown (Django views are currently synchronous).
- Log every step (prompts, outputs, retries) for debugging and for the paper's evaluation.

**Why a fixed pipeline and not a single autonomous agent:** cost is predictable, it is easier to debug, the
teacher stays in control, and it is easier to evaluate for the paper. The agent only gets freedom inside the
repair loops, which have a retry limit.

**Why the library matters here:** generated lessons reuse strategies and rubrics teachers already use, so they stay
consistent with established methods. The model only writes new ones when nothing in the library fits.

**Framework:** none needed. Plain Python calling the existing `OpenAIModel` (`activity/methods.py`) is enough.
Consider a graph framework (e.g. LangGraph) only if the flow becomes truly branching.

**First prototype:** steps 1-5 plus the validator loop (step 6), without simulated students or the critic. That is
enough to check whether generated lessons are usable before adding the more expensive steps (7-8).

**Evaluation ideas:** how much teachers edit the generated lessons, expert ratings of generated vs. hand-written
lessons, validator pass rate on the first try, critic agreement with human raters.
