# Rewrite M1 part A lessons

- Launched: 2026-11-24 15:38 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite part of one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly.

Module M1 "Python for Java testers", part A (module folder m1). Another helper is rewriting lessons 1.7-1.11 and Lab 1A at the same time; do not touch those. Do not edit the m1 quiz. Files:
- content/lessons/m1/m1-l01.md (1.1 Set up your machine): uv, venv and pip, Python versions, VS Code setup and debugger, project layout, Windows/macOS differences, corporate proxy and certificate problems, troubleshooting table.
- content/lessons/m1/m1-l02.md (1.2 Variables, types and strings): dynamic vs static typing, names vs objects, mutability, None, truthiness, int/float pitfalls (float rounding, comparing floats in tests), strings, f-strings, string methods, Unicode and bytes, common Java-habit bugs.
- content/lessons/m1/m1-l03.md (1.3 Collections and comprehensions): list, dict, set, tuple with Java equivalents, shallow vs deep copy, aliasing bugs, comprehensions, generators and laziness, sorting with keys, collections.Counter and defaultdict, choosing the right structure for test data.
- content/lessons/m1/m1-l04.md (1.4 Control flow and functions): if/for/while idioms, enumerate/zip, match statement, positional/keyword/default args, the mutable default argument trap, *args/**kwargs, lambdas, closures, a gentle decorator intro (relevant to pytest), early returns and guard clauses.
- content/lessons/m1/m1-l05.md (1.5 Modules, packages and imports): modules, packages, __init__.py, absolute vs relative imports, src layout, how sys.path works and why tests fail to import, circular imports, entry points, pyproject.toml basics.
- content/lessons/m1/m1-l06.md (1.6 Classes, dataclasses and type hints): Python OOP vs Java (no access modifiers, properties, dunder methods), inheritance vs composition, dataclasses, type hints and running a type checker, Protocols, pydantic models for validating JSON and LLM output with errors explained.
````
