# Modifications

## Lesson generation as a chat

The teacher describes the lesson one phase at a time in a chat. The LLM asks questions when something is
missing or unclear. When a phase is complete, the LLM writes it as rows of the four Excel files; the code checks
the rows at once. Errors go back to the LLM, which either fixes them (its own mistake) or asks the teacher (unclear
instructions). The button "Termina e salva" saves the phases done so far as an activity.

The old version (`generation.py`, `prompts/generation.py`, `generate_lesson.html`, `generate_lesson` and
`GenerateLessonForm` in `views.py`/`forms.py`) is left untouched and is no longer used. To substitute it, delete the
old files/functions and rename the `_new` files.

### New files

| File | Content |
|---|---|
| `activity/generation_new.py` | `new_lesson`, `answer` (LLM call + check + retry), `check`, `visible`, `save_lesson` |
| `activity/prompts/generation_new.py` | `chat_prompt` (instructions for the LLM), `first_message`, `fix_message` |
| `activity/views_new.py` | view `generate_lesson` (chat page; buttons Invia, Termina e salva, Ricomincia) |
| `activity/templates/activity/generate_lesson_new.html` | chat page |

### Modified files

`activity/urls.py`
- line 5, added: `from . import views_new`
- line 25 (was 24), modified: `views.generate_lesson` → `views_new.generate_lesson`

The URL name `generate_lesson` does not change, so the tile in `activity.html` needs no change.

## Lesson generation chat, round 2: the LLM writes the phase in teaching terms, code fills the Excel files

Problem: the LLM had to write Excel rows (columns L1-titolo, logic rows, exact text) and failed the checks; it also
asked the teacher technical questions. Now the LLM writes each phase in a small format with names the teacher uses
(levels, tutor replies, "first reply", "after X"), shown with a full example; `to_rows` (code, no LLM) turns it into
the rows of the four files. The material is written once in its own box; the LLM chooses the sentences by number,
so the text is copied by code.

`activity/prompts/generation_new.py` (new file, rewritten)
- `chat_prompt`: new phase format, a complete example, rule "never ask technical questions"
- added `material_message` (the numbered material sent to the LLM)
- `first_message`: asks for the material in its box

`activity/generation_new.py` (new file, changed)
- added `split_sentences`, `to_rows` (phase in teaching terms → rows of phases, criteria, interaction, logic), `log`
- `to_rows` first checks that every level and tutor reply used in "inizio"/"dopo" is written like in the lists
- `new_lesson`: added the key `"material"`
- `answer`: sends the numbered material; uses `to_rows`; logs every LLM reply with its errors
- `check`: removed the "text copied exactly" check (the text is copied by code); the level check compares the
  number of levels; errors list the level names (L1 = ..., L2 = ...)
- `save_lesson`: the activity text is the material

`activity/views_new.py` (new file, changed)
- `generate_lesson`: saves the material sent with each message (kept also after a model error); passes it to the page
- session key renamed `lesson_<id>` → `generated_lesson_<id>`, so chats saved in the old format are not reused

`activity/templates/activity/generate_lesson_new.html` (new file, changed)
- added the "Materiale" box to the message form

No existing file is modified in this round.

## Lesson generation chat, round 3: errors named with the right phase, rules that count answers

Problems seen in a real chat: errors said "fase 1" for every phase (each phase is checked alone, as phase 1), so
the LLM talked about phase 1 while working on phase 3; a rule like "at the third answer" could not be written; the
LLM copied the error text to the teacher.

`activity/generation_new.py` (new file, changed)
- `check`: in the errors, "fase 1" → the name of the phase being checked; the line with the level codes is marked as
  internal ("non parlarne all'insegnante")

`activity/prompts/generation_new.py` (new file, changed)
- `chat_prompt`, "Regole della scheda": added how to write rules that depend on the number of answers (copies of a
  tutor reply with different names, e.g. "... (2)"), with an example
- `chat_prompt`, errors: never copy error text to the teacher, ask only about the tutor's behaviour
- `fix_message`: says which phase the errors are about

No existing file is modified in this round.

## Off-topic answers ("non inerente") turned back on

Behaviour set in the system, not in the Excel files. When the evaluation says "non inerente":
the tutor gets `not_inherent_prompt` (asks the student, kindly, to answer the question) instead of an interaction;
the answer does not count towards the maximum; the phase cannot end on it; the next interaction stays the same.
After 3 off-topic answers in a row, the next one is accepted and evaluated as L1.

`activity/agent_from_csv_new.py` (new file: copy of `agent_from_csv.py`, then these changes)
- `apply_criteria`: `suitability = True #TODO: change to False` → `suitability = False` (undoes commit 63cc175)
- `apply_criteria`: `if criteria == "non inerente":` → `if criteria == "non inerente" and suitability:` (map to L1
  only when the answer is accepted after 3 off-topic answers; partly undoes 712d1ef)
- `apply_interaction`: removed the `"""` that commented out the "non inerente" branch and its TODO (undoes 63cc175)
- `apply_logic`: added at the start `if evaluation == "non inerente": return old_interaction_name`
  (fix: with an off-topic first answer, the old code returned the first row of the phase, so the tutor later
  behaved as if it had already used that interaction)

`activity/views.py`
- line 12, modified: `from .agent_from_csv import AgentFromCsv` → `from .agent_from_csv_new import AgentFromCsv`

## Earlier in this session

`activity/generation.py` (old version, still unused after the change above)
- line 13, added: `MODEL = "gpt-5-mini"  # only for creating lessons; the chat keeps its own models`
- line 19, modified: `openaimodel.query(messages)` → `openaimodel.query(messages, model_name=MODEL)`
