# Dragon Half Korean localization

- Target: hada0127/dragon-half-kor, Japanese PCE Super CD-ROM² Dragon Half.
- Read docs/DESIGN.md before changing code, text encodings or graphics. Offsets exclude raw CD sector headers.
- Keep original discs, BIOS, cores, save states, models and analysis dumps in ignored `.work/`.
  Commit patch sources, translations, selected QA evidence and xdelta releases; never commit a playable disc image.
- Preserve every audio byte and original track start. Track 22 is a shortened mirror; preserve its 46 original differences.
- The main Korean font is limited to 544 syllables. Banks 7A–7F also contain code, caption backup/buffer and runtime state.
  Do not increase the limit or reuse memory without updating the documented layout and executing the CPU tests.
- The single-byte 8px HUD is separate from Shift-JIS dialogue. Update both field and battle HUD fonts and text/hud.tsv.
- Runtime hooks must preserve the original caller contract for registers, flags, MPRs, scratch ZP and return values. On HuC6280, low I/O addresses
  need forced absolute operands (`!$0002`); `$02` addresses RAM at $2002.
- Compare compressed packages against actual CD loader sector budgets, not the next known resource.
- Caption allocation must respect live actors, palette 15, the $98 busy flag and sprite uploads.
- Use current-build cold boots for QA. Old emulator states bypass font loading. Clearly label CPU/RAM cheats;
  a forced ending is not evidence of a complete playthrough.
- Run the relevant test_disc, test_render, test_intro, test_gameplay and test_endings tools after binary changes.
  Bind QA reports to the tested output SHA-256 and state the core, BIOS, host, commands and exit codes.
- Do not infer coverage from string counts or a fullwidth Shift-JIS scan alone. Inspect 8px text, embedded SFX,
  animation copies and alternate party endings. Record any newly found untranslated asset before declaring completion.
- Keep AGENTS.md, CLAUDE.md and DESIGN.md consistent when a memory or format contract changes.

## Opening artwork and captions
Keep art/title.png at 256×80 and check all three logo copies in resource 16.
For resource 18 retain the original RUN sprite with palette index 13 and check all 8 rows of the right N stem.
The 224×12 caption area uses 28 pointers to 8×12 strips per cue, packed into 8192 bytes in bank $78 by overlapping matching edge rows.
Preserve the 16px sprite height and check the longest line in test_intro.py.
Use sprite colors 0/1/3 for transparency, 1px outline and ink. Reserve $7F:$CB00–$CB1D for outline scratch.
Reserve $7C:$D600–$D7FF for the shifted SATB. Keep capture Y=219 across 136/160/224-line scenes except Y=147 above the volcano actors.
Preserve the 136-line crop with masks in the SATB copy. Check both scrolling princess banners at $EA00 and $F200.
Header byte 6 holds cell count in bits 0–2, a 16px final cell flag in bit 6 and the volcano flag in bit 7. Byte 7 is SAT X. Test the actual RGB565 output
with sprite limits enabled, including the previous SATB on cue changes and the 16-unit scanline budget.
