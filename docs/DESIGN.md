# Design

A practice app for Brazilian Portuguese verb conjugation. Each problem is a sentence with one blank; the learner types the conjugated verb. A few words in each sentence can be tapped for a definition.

`scripts/validate.py` enforces the rules marked **(validated)**.

## Data model

Each verb has a file in `src/Model/verbs/<verb>.json`, listed in `src/Model/verbs/index.json`. Each problem has:

| Field      | Meaning                                                                      |
| ---------- | ---------------------------------------------------------------------------- |
| `sentence` | Text with exactly one `{blank}` and vocabulary markup (see below)            |
| `verb`     | Infinitive; matches the file name                                            |
| `tense`    | `presente`, `pretérito perfeito` or `futuro`                                 |
| `answers`  | Every accepted answer, lowercase                                             |
| `person`   | Which conjugation the answer uses: `eu`, `ele`, `nós` or `eles`              |

`person` is the grammatical person of the conjugation, not the literal subject. *Você*, names and singular nouns are `ele`; *vocês*, plural nouns and pairs without *eu* ("Ana e Carlos") are `eles`; any group including *eu* ("Maria e eu") is `nós`; *a gente* is `ele`. In the UI these show as `eu`, `ele/ela/você`, `nós`, `eles/elas/vocês`.

The verb ending (`-ar`, `-er`, `-ir`) is not stored; it is derived from the infinitive. The exception is *pôr*, which is grouped with `-er` (it comes from Old Portuguese *poer* and is traditionally second conjugation), rather than getting its own `-or` button.

### Balance

Every verb has exactly 3 sentences for each person in each tense: 12 per tense, 36 per verb **(validated)**. This keeps any filter combination useful, and gives `eu` as much practice as the others even though its forms are often the most irregular (*faço*, *tenho*, *sei*, *fiz*). `haver` is exempt because it is impersonal: all of its sentences are `ele`.

### Subjects

For `ele`, `eles` and `nós`, the three sentences per tense have this shape **(validated)**:

1. **One named subject**: a name for `ele` (*Rafael*, *a Júlia*), names for `eles` (*Bruno e Camila*), and *Nome e eu* or *Eu e Nome* for `nós`. Mapping a named subject to the right person is the useful complexity, especially *Camila e eu* → `nós`.
2. **One pronoun subject**: *Ele/Ela/Você* (or *a gente*), *Eles/Elas/Vocês*, *Nós*.
3. **One free choice**: a noun phrase (*Os vizinhos*, *Minha avó*), another name, *Você e eu*, and so on. Don't default to plural professions (*Os professores*, *Os pedreiros*); vary it.

The subject is the text before the blank, after any leading clause ("Se vocês quiserem, {blank}…"). Names in a subject must come from `NAMES` in `scripts/validate.py`: common Brazilian first names, half women and half men. The validator warns when one name is more than 10% of named subjects, so spread them out rather than reaching for Maria and João.

Definitions live in `src/Model/Definitions.json`: `verbsDictionary` (one entry per practiced verb) and `keywords` (vocabulary). Both use `{ description, en: { translation, description } }`.

## Filters

- Three filters, combined with AND: tense, person, and verb. A problem must match all three.
- Within a filter, selected values are OR'd. Selecting nothing in a filter means "all".
- The `-ar` / `-er` / `-ir` buttons are not a separate filter; they select or deselect every verb chip with that ending. Each shows on, off, or mixed (some of its verbs selected). This lets a learner turn off `-er` and then opt back in to a single `-er` verb.
- Shareable links: `?tenses=…&persons=…&verbs=…`, each omitted when everything is selected. Unknown values (e.g. a removed verb) are ignored.

## Answers

- Standard Brazilian Portuguese. Use *você*, never *tu*/*vós* **(validated: answers must match the expected conjugation for the person)**.
- `presente` and `pretérito perfeito` have one answer. `futuro` accepts both the simple and periphrastic forms: *falarei* and *vou falar* **(validated)**.
- `ir` in the future accepts *irei* and *vou*. Colloquial *vou ir* is also accepted, but only when *ir* means motion to a place ("Eu {blank} ao cinema"), never as an auxiliary before another verb ("Nós {blank} visitar os avós").
- `haver` is impersonal only: *há*, *houve*, *haverá* with no personal subject ("{blank} muitas pessoas na festa"), tagged `ele`.
- Reflexive verbs are out of scope for now; they deserve a dedicated focus later. No answer should include a clitic pronoun (*me*, *se*, *nos*).
- An answer that only differs in accents is shown as "almost" rather than wrong.

## Sentences

- Must sound natural to a Brazilian speaker and be grammatical (crase, agreement, accents).
- Time expressions must fit the tense. The present for scheduled future events is fine and natural ("A professora anuncia os temas amanhã"); a past marker with the present tense is not.
- No English words where Portuguese has a normal word (*prazo*, not *deadline*; *inscrição*, not *aplicação*). Loanwords Brazilians actually use (*laptop*, *brunch*, *feedback*, *online*) are fine.

## Vocabulary highlights

Highlights are explicit: only bracketed text is tappable.

- `[matrícula]` shows the text and looks it up under the same key (lowercased).
- `[alunos|aluno]` shows *alunos* and looks it up under `aluno`. Use this for plurals, feminine forms and conjugated verbs.
- Brackets also group phrases into one entry: `[pôr do sol]`, `[quinta-feira]`.
- Lookup checks `keywords`, then falls back to `verbsDictionary`, so a second verb can be highlighted by its infinitive: `[dizendo|dizer]`.

Rules:

- Every sentence highlights at least one word **(validated)** and at most three **(validated)**. Aim for one or two; use three only when all three are uncommon, good candidates.
- Prefer less common, useful words over everyday ones that appear everywhere (*projeto*, *reunião*, *semana*). Use a common word only when nothing better exists.
- One entry per word, keyed by its dictionary form: singular nouns, masculine adjectives, infinitives. No plural duplicates.
- A verb that is in `verbsDictionary` must not also be in `keywords`. The exception is a word whose noun meaning is different (`dever`, "duty").
- Every `keywords` entry is used by at least one sentence **(validated)**; delete entries that become unused.
- The tooltip header shows the key, so tapping *alunos* shows **aluno:**.
