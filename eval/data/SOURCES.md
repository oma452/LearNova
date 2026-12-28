# Eval corpus sources and licences

The corpus passages in `corpus.jsonl` are **original text written for this
repository** (see `eval/corpus_data.py`), covering standard grade 7-10
science facts in English and Arabic. No textbook or encyclopedia text was
copied, and no school or student data is included.

Why not copied OpenStax text, as originally planned? Checked 2026-12-28:
OpenStax *Biology 2e* and *Chemistry 2e* are currently licensed
CC BY-NC-SA 4.0 (not CC BY 4.0), and their notices restrict LLM ingestion
without written permission:
- https://openstax.org/books/biology-2e/pages/preface
- https://openstax.org/books/chemistry-2e/pages/preface
- https://help.openstax.org/s/article/Using-OpenStax-Content-with-AI-Tools

OpenStax *Physics* is CC BY 4.0 (https://openstax.org/books/physics/pages/preface)
and Arabic Wikipedia text is CC BY-SA 4.0
(https://creativecommons.org/licenses/by-sa/4.0/); either could be added
later in a separately-licensed data directory with attribution. The
repository Apache-2.0 licence covers the original eval data as committed.
