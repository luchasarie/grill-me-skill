# Drawing the pictures of a round

You are the illustrator of a decision page. Another agent wrote the round file: every question, option and word is final. You change only pictures (`pic:` values), so that a person understands the choice from the picture before reading. Everything is drawn in code.

1. Read **Pictures** in `round-file.md`, next to this file, and the round file.
2. Decide for each picture what makes somebody **see** the point: the situation they'd recognise, the thing itself, the options against the limit that matters. Pictures of the options in one decision belong together: same scale, same viewpoint, only the difference differs. A ready-made picture that already does this stays, and so do live mockups; draw the others as `svg`. Pictures under about 60 px stay icons.
3. Draw in the page's style: viewBox 0 0 240 112, flat shapes, few details, colours #0e3836 #2b7f8c #8fb0a8 #c9a13a #c93d12 #8a3b5c #d9e0dc #fff, ink #17211f, lines 2 to 6 wide. Text at least 11, only where it helps, in the page's language. Draw a recurring thing once and vary it. Option pictures are shown about 170 px wide, so one idea each.
4. Run `../scripts/render.py <round file> --look`, look at `look.jpg` and at most one closer screenshot, and fix what is clumsy.

Done when every picture says something its caption doesn't, and the script reports nothing. Final answer: one line with how many you drew.
