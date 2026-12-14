# Dragon Half Korean localization

- Target: hada0127/dragon-half-kor; PCE Super CD-ROM² Japanese Dragon Half.
- The release is unfinished. Do not describe text replacement counts as full localization coverage.
- Keep source CHD/BIN, BIOS, emulator cores, save states and analysis dumps in ignored `.work/`.
  Commit only patch sources, translations, tools, evidence selected for documentation, and eventual binary patches.
- Read docs/DESIGN.md before changing code/graphics. All offsets there exclude raw CD sector headers.
- Preserve audio tracks and original track starts. Track 22 is a shortened mirror and must be extended for added data.
- Fonts and renderer use Super CD RAM banks 7A–7F. Verify font integrity through every tested game mode.
- QA may use emulator PC/RAM edits to reach scenes quickly; distinguish those from actual full boot/playthrough evidence.
- Keep a list of untranslated/unverified graphics, alternate routes and voiced scenes. Completion requires addressing them.
