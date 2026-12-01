# Third-Party Content & Licensing Rule

You MUST NOT commit a work that the project cannot redistribute.

1. **Full-text copies**: Never commit a full-text copy of a third-party web page, article, vendor manual, or forum post. Write an own-words note in `docs/research/discovery/`. List the page by site, title, and clip date. Keep the original in a private vault outside the repository.
2. **Paraphrase**: Do not rewrite a source sentence by sentence. State facts and ideas in your own structure. A formula, a definition, or an odds figure is a fact. A sentence is expression.
3. **Overlap check**: An 8-word sequence is eight consecutive words. Compare a new document with its sources. Investigate any document that shares more than 15% of its 8-word sequences with a source.
4. **License check**: Before you add a skill, a dataset, or a vendored file, read its `LICENSE` file or its `license:` field. Do not add material that forbids redistribution. Do not add a file whose license is "All rights reserved". If the license is unknown, ask the maintainer first.
5. **Provenance**: When you add a data file, record its source and its terms of use in `THIRD_PARTY_NOTICES.md`.
6. **Notices**: Keep `LICENSE` and `THIRD_PARTY_NOTICES.md` in each release archive.
7. **Do not hide a problem**: If you find a copy in the repository, report it to the maintainer. Do not rename or reword it to hide the source.
