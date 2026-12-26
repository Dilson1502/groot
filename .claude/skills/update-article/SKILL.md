---
name: update-article
description: Bring the research article, docs/RESEARCH.md and its Spanish version docs/RESEARCH.es.md, up to date with the code, the decisions and the results. Use when the checks say that the code changed under a section or that a translation is behind, after changing a source, a rule, a model, a test or the application, and whenever asked to review, correct or translate the article.
---

# Update the article

The article has two versions with the same sections and the same figures. Never
edit the files in `docs/`: the pipeline writes them from these ones, all in
`data/src/services/publishing/report`:

| What | English | Spanish |
|---|---|---|
| Text | `research.md` | `research.es.md` |
| Sentences and tables with results | the code, inside `language.say` and `language.name` | `spanish.py` |

## 1. Find what fell behind

```sh
docker compose run --rm --entrypoint python checks scripts/check_article.py pending
docker compose run --rm --entrypoint python checks scripts/check_article.py
```

The first command lists the sections whose folders changed since their last
review. The second one fails when an English section changed after its
translation. `scripts/article_sections.json` tells which folders belong to each
section. If a new folder matters for the article, add it there.

## 2. Decide what each section must say

1. Find the last review, and what changed in the folders since then:

   ```sh
   git log -1 --format=%H -- scripts/article_sections.json
   git diff <commit> -- <folders of the section>
   ```

2. Read the section next to the change. It is out of date when a source, a rule,
   a limit, a variable, a model, a test, a decision or something that the
   application does is no longer as it says. A refactor, a new name or a comment
   usually changes nothing: do not touch the text then.
3. Look for the numbers written in the text, such as the learning rate or the
   "at least 30%" of a rule, and compare them with the constants of the code. A
   result of the analysis is never written by hand: it needs a `{value}` that
   `research.py` or `training.py` fills in from the tables.
4. When `docs/RESULTS.md` changed, read the sentences around the results. The
   figures change on their own, but a sentence such as "this does not mean that
   climate does not affect the crop" only fits some results.
5. "Abstract", "Main findings", "Limits" and "Terms" repeat what the others say.
   Read them whenever another section changed.

## 3. Write

- Change the English text first, and then the same section in Spanish.
- The Spanish is for people of organizations in Colombia. Write what a Colombian
  would say, not a literal translation: short sentences, no jargon, "cabecera
  municipal", "lote" and "finca". Use a decimal comma and a point for thousands
  in the numbers of the text; the filled ones already have them.
- Keep the same `{values}` and the same headings, in the same order. If a title
  changes, change it in `scripts/article_sections.json` too.
- Keep every limit and warning in both versions with the same strength: "not
  proven" is not "no effect", and nothing promises a harvest or recommends
  investing. The organizations that are named did not take part and do not
  endorse the conclusions.
- A new sentence of the code goes through `language.say`, with its version in
  `TEXTS` of `spanish.py`. A new crop, model, test, source or table header goes
  in `NAMES`.

## 4. Write the documents and check

1. Write `docs/` again. It does not repeat the analysis when only the text
   changed:

   ```sh
   docker compose run --rm --build data
   ```

2. Read the changed sections in both files of `docs/`, with their figures in
   place.
3. Record the review, only after reading every pending section:

   ```sh
   docker compose run --rm --entrypoint python checks scripts/check_article.py accept
   ```

4. Follow the `check` skill. The tests fail when a text has no Spanish version,
   when both versions do not give the same values or when `docs/` is out of
   date.
5. Commit the text, `docs/RESEARCH.md`, `docs/RESEARCH.es.md` and
   `scripts/article_sections.json` together. Report which sections changed, and
   which ones were reviewed and stayed the same.
