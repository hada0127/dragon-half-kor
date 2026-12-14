# Dragon Half Korean localization

Follow AGENTS.md and docs/DESIGN.md. This is a binary disc patch, not a modern game source tree.
Use `.work/venv/bin/python` for build and QA tools. Use the user's owned original; never fetch or commit a disc or BIOS.

The target includes dialogue, single-byte HUD text, voiced opening captions, title/ending art and comic sound effects.
text/hud.tsv and text/intro.tsv are separate from the fixed-width Shift-JIS dialogue dictionaries.
The 544-syllable limit, RAM bank layout, absolute I/O operands and CD loader budgets are hard implementation contracts.

Use the current disc for full boot and menu QA. test_endings.py permits explicit emulator cheats for the four branches;
keep those changes in QA RAM, outside build.py and release discs. Check font preservation after every mode transition.

Read docs/QA.md for reproducible commands and the exact tested output hash. Do not treat the documented emulator
coverage as real-hardware verification or an exhaustive run of every random quest and item combination.
