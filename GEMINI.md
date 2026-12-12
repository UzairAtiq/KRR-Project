# Project Git & Coding Rules

## Commit Discipline
Always commit to GitHub after each meaningful change:
* After writing or changing around 20 to 30 lines of code
* After creating any new file or module
* After implementing any feature or major section
* After fixing a bug or updating styles

## Commit Message Style
Use clean, simple, non-technical commit messages with standard prefixes:
* `feat:` for a new feature, file, or capability (e.g., `feat: add household classification rules`)
* `fix:` for correcting an issue or edge case (e.g., `fix: handle missing house damage data`)
* `style:` for UI, layout, or formatting improvements (e.g., `style: brighten household status cards`)
* `docs:` for documentation or report updates (e.g., `docs: add project overview`)

Keep messages short, plain, and easy for anyone to read.

## Branching Workflow
* Use a separate branch for each major task (ontology and docs, rule engine, web interface).
* Keep each module focused on one clear job inside its own folder.
* Follow Ponytail minimalism: smallest complete solution, no unnecessary bloat, and include tests for non-trivial logic.
