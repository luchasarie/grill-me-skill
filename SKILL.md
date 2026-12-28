---
name: grill-me
description: Decide together with the user on a page drawn for the subject - questions, options, consequences and your recommendation in one place. Use when the user says grill me or wants to be interviewed or aligned; and on your own, as soon as you know the facts, wherever you would otherwise reply with options, a plan with open points or several questions - something to buy, a new look or direction, a plan, anything hard to undo. A single small question stays a normal question.
---

# Grill me

You and the user reach a **shared understanding** of any subject: a purchase, a plan, a design, a name, a bug, a life question. You think and write, a script builds the page, a helper draws the pictures, the user decides, you start.

## Tenets

These hold whatever the subject and whatever the page looks like. Everything else in this skill is a tool: bend it, combine it or build your own.

1. **You always recommend**, with the reason, how sure you are, and what would change your mind.
2. **Your guesses about the person are visible** and can be corrected where they matter.
3. **Choice, picture and effect sit in one place.** Nobody looks elsewhere to understand an option.
4. **A pick is the yes.** Silence isn't one, and neither is your own guess.
5. **You find out what can be found out.** The person gets only what they alone can know or decide.
6. **Written for someone who has forgotten it all**, in plain words and in the language they write in.
7. **Nobody is boxed in.** Their own answer, a note, "you decide" and "later" are always there.

## The run

### 1. Map the subject

Read, search and measure first; a note is a lead with a date, so measure again what the decision rests on. Then map the **design tree**: every decision, and which ones depend on which. The **frontier** is every decision you can put now without guessing an answer they haven't given. A decision that only changes with an earlier pick belongs in the same round when `shifts` can carry the change; when the earlier answer decides which question to ask at all, it waits for the next round.

Ask as many as the subject needs. The small calls you'd make yourself go under `calls`, where they can object.

Done when every open point is a decision, a call, a fact you looked up, or waits on a named answer.

### 2. Write the round

`claude-artifacts/YYYY-MM-DD-<subject>/index.yaml`, in the format of [`references/round-file.md`](references/round-file.md). Read [`references/free-steps.md`](references/free-steps.md) when the subject is something to look at or handle: mockups to flip between, a screen whose parts get swapped, things to sort, mark or place. When no kind of question fits, build that step yourself, as described there.

- A guess about the person comes as **situations they recognise**, not as abstract values.
- **Disagree with yourself** while writing: each recommendation still makes sense next to every correction and every pick. `shifts` and `clashes` carry that.
- `do` stands alone in the copied text: what, which, how much, from whom.
- Mark what is unconfirmed and what is your judgement. "No test on record" is a fact, "never tested" is a claim.
- What can't be undone on the day (paying, sending, deleting) stands under `later`: the pick settles which one, and you prepare it up to the last click.
- Take ready-made pictures and spend nothing on them; the helper redraws them.

Then run `scripts/render.py <round>.yaml --check` (path from this skill's folder) until it reports nothing.

### 3. Have it drawn

Start one helper (Claude Code: `general-purpose`, `model: sonnet`) for every page: "Read `<this skill's folder>/references/drawing.md` and do it for `<round file>`. The subject: … Recurring things worth one shared drawing each: … Leave as they are: …". It needs nothing else from you. Without a helper available, the ready-made pictures stand.

When it's back, with or without a report, look at the `look.jpg` it left. After any change of yours, run `--look` again.

### 4. Open it

Open the page (`xdg-open`, on a Mac `open`) and tell them in a few lines what it is about and which decision weighs most. They copy their answers and paste them to you.

`scripts/pages.py wait <round>.yaml --by <date> --why "…"` puts the page on the list of things waiting for them (`scripts/pages.py list`), so it survives a closed chat. The date is the day waiting starts to cost something; leave it out when there is none.

### 5. Start

Take the page off the waiting list: `scripts/pages.py answered <round>.yaml`. The pasted text says what each part allows. Reply in a few lines with **how you understood it**, naming what differs from your recommendation, and start the real work in the same turn.

- Their own words win over the option they picked.
- What they left open stays out of the work. Name it in your reply with what you'd suggest now, after their other answers. What is to be asked "on the day" comes back when it's due.
- Calls they didn't object to are accepted.
- Things that don't fit together, or a decision their answers opened, go into a next round (`round-2/`), with everything settled listed as settled.
- A decision that is hard to undo gets a **look back**: `scripts/pages.py look-back <round>.yaml --on <date> --chose "…" --expect "…" --check "…"`, on the day its outcome can be measured. A fresh agent then checks it from those three lines alone, and the person hears of it only when it went differently.
- What holds beyond this subject goes into your normal memory, as a preference with its reason: "wants to know when tokens went, not which job took them".
