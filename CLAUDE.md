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

## Opening artwork and captions
Keep art/title.png at 256×80 and check all three logo copies in resource 16.
The 224×12 caption area uses 28 pointers to 8×12 strips per cue, at most 682 unique strips in bank $78.
Preserve the 16px sprite height and check the longest line in test_intro.py.
Use sprite colors 0/1/3 for transparency, 1px outline and ink. Reserve $7F:$CB00–$CB1D for outline scratch.
Reserve $7C:$D600–$D7FF for the shifted SATB. Keep capture Y=23 across 136/160/224-line scenes.
Caption header bytes 6–7 hold the active 32px cell count and SAT X. Test the actual RGB565 output
with sprite limits enabled, including the previous SATB on cue changes and the 16-unit scanline budget.
