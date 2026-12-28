# Round file

You write what to decide, `render.py` draws the page. One YAML file per round. Every value is text. Inside `[ ]` a comma ends an item, so quote an item that contains one. Leave out any key you don't need. `scripts/render.py ROUND.yaml --look` writes `index.html` next to it, prints every problem with its line, then goes through every step in a browser, names what is cut, overlapping, empty or too tall, and puts all steps on one picture, `look.jpg`. Every run also plays the person who disagrees: each correction, each pick and each pair of picks. It names where your suggestion then clashes, where a correction changes nothing, and where `why` or `unless` still says what they just corrected; the cure is nearly always a shift. `--check` does this without drawing. Two paths and nothing else means all is well: glance at `look.jpg`, no other browser check is needed.

```yaml
title: The monthly coffee box          # what we are deciding about
ask: You asked me to start a box people subscribe to, on sale on 2 March.
context:                               # 1 to 4 short blocks for somebody who comes back cold
  - Sales jump at Christmas and sink in between.
  - {head: Where my numbers come from, text: A test email in November., pic: {bars: {at R$79: 9%, at R$99: 6%}}}
settled: [One box a month.]            # shown as settled, "change this" is offered
lang: en                               # the language of the page and the copied text: en, pt-BR. Any other: `render.py --words` lists the words to translate under `words:`
later: [Sending the email.]            # still needs a yes on the day, whatever is picked here

decisions:
  - id: ship
    tab: How it travels                # 1 to 3 words
    group: The box                     # optional, a heading over neighbouring steps in a long round
    q: How does the box get to people?
    undo: {level: 2, text: Going nationwide later is easy.}   # 1 easy, 2 costly, 3 can't be undone
    guess:                             # what I assume about the person. The page asks it first, as pictures
      say: reaching everybody matters more than arriving the next day    # must read on after "because"
      because: 59% of your customers live outside the city.
      ask: Which would bother you more?
      keep: true                       # useful beyond this decision
      answers:                         # 2 to 4. The first one is my guess
        - {id: reach, label: Bia in Recife can't have the box., pic: {icons: [frown, smartphone, ban]}}
        - {id: fresh, label: Caio's box takes six days., say: freshness comes first, pic: {icons: [package-open, "calendar:6 days"]}}
    options:
      - id: post
        name: By post, to the whole country
        what: Arrives in 2 to 6 days.
        pic: {icons: [mail, "map:everywhere"]}
        good: [All 4,000 customers can buy it]          # strongest first; the rest sits under "more"
        bad: [R$19 a box, Some get lost]
        more: Coffee is at its best 5 to 20 days after roasting.
        marks: {reach: 4000, cost: 19, care: 3}         # one value per criterion; `6 = 2 to 6 days` draws 6 and shows the words; `?` = I don't know
        do: Post it to the whole country.               # the instruction a pick gives me
      - {id: local, name: By bike, only in the city, ...}
    criteria:                          # 0 to 3, drawn as columns. The most telling one first
      - {id: reach, name: Who can buy it, draw: people, of: 4000}   # people, bar, dots, squares (few days or weeks, `of: 14`), coins
      - {id: cost, name: Cost, draw: bar, unit: R$, less: true}              # less: true = less is better
      - {id: care, name: Arrives whole, draw: dots, words: [no, hardly, partly, mostly, always]}   # dots 1 to 5 = my judgement
    pick: {id: post, why: Coffee is still at its best after six days., sure: 2, unless: you'd be ashamed of a crushed box}   # sure 1 to 3. No pick for a plain fact only they know: then the page just asks
    shifts:                            # when my recommendation changes. First match wins
      - {when: ship.guess = fresh, id: local, why: You give up 2360 customers for now., sure: 2, first: care}
    note: Any place it must reach?     # a pointed question for the note field; on `open` it stands over the answer

clashes:
  - {when: ship = local & launch = all, text: 2360 people read about a box they can't buy., short: most can't buy it}   # short: up to 4 words, for the row
calls:                                 # small things I decide myself; the person can object
  - {say: Bills round down to the cent., why: It avoids arguments.}
```

**Conditions** use `id = option`, `id != option`, `id.guess = answer`, `id has item`, `id lacks item`, `id < 90` on a scale, joined by `&`. On a `rank`, `id = option` means it comes first. Before the person picks, `id` stands for my recommendation. A shift caused by another decision shows up by itself on the option that causes it; add `moves: [{on: launch, text: one week less}]` to an option for effects a shift can't express. The page doesn't calculate: that text stays the same whatever else is picked. Every answer except the first needs a shift or clash that uses it, or the question changes nothing.

**Texts that follow earlier picks.** `what`, `good`, `bad`, `more`, `do`, `why`, `unless` and a mark can have variants. The first match wins, the plain text at the end is the default: `what: [{when: model = classic, text: R$450 asked}, R$455 asked]`.

**Kinds** (`kind:` on a decision, default `one`):

| kind | for | extra keys |
|---|---|---|
| `one` | pick one of 2 to 6 options | |
| `many` | pick any; with `limit: {of: 6, unit: weeks}` each option has `takes: 2`, and too much is reported by itself | `pick: {ids: [a, b]}` |
| `rank` | put options in order | `pick: {ids: [b, a, c]}` |
| `scale` | a number, or with only `left` and `right` a place between two ends | `scale: {min, max, step, unit, left, right, points: {99: "240 people"}}`, `pick: {at: 99}`, `do: "Charge {}"` |
| `open` | no sensible options: a name, a story, a fact only they know | `starters: [..]`, `pic`, `pick: {text: ..}` optional |
| `yes` | a statement to agree with or not, a final sign-off | `statement: ..`, `pic`, `pick: {why: ..}` (yes unless `id: no`; no pick, no suggestion) |
| `free` | anything else you can build in HTML: sorting, marking a text, drawing | `html: file.html`, see [free-steps.md](free-steps.md) |

A scale with `criteria` becomes a bar chart: give every point its values, `points: {99: {earn: 7462, subs: 240, parts: {Coffee: 37, "Yours*": 62}}}`. `parts` (optional) shows what that number splits into; `cut: {below: 89, text: Too many for Ana}` greys out one side. See `examples/coffee.yaml`; `examples/kinds.yaml` has every kind and picture.

**Pictures** (`pic:`), drawn by the page. Use the one that shows the mechanism; most take one line:

| pic | example |
|---|---|
| `people` | `["sad Bia (in Recife): I can't have the box", "happy Ana [package]"]` one or two; mood (happy, ok, sad, angry), name, `(a note)`, what they say, `[icons]`. A name always looks the same. The best one for a question about the person |
| `icons` | `[user, "send:every day", "x!"]` Lucide icon names; `:` adds a caption, `!` makes it a problem, `*` makes it the main one. Both signs work at the end of any label below; 1 to 5 |
| `flow` | `"[user] You > [file-text] Page > [bot] Agent"`; `<>` for back and forth |
| `bars` | `{Today: 42, After: 12}` one unit for all |
| `parts` | `{Coffee: 37, Post: 19, Yours: 31}` one bar in pieces |
| `share` | `42 of 340` |
| `time` | `{2 Mar: 200 regulars, 30 Mar: everybody else}` |
| `layers` | `[Skill, Script, Page]` things that sit on or in each other; the first is outermost |
| `screen` | `["# Heading", "text", "( ) option", "(x) picked", "[Button]", "---", "~picture~"]` a quick mockup |
| `chat` | `["you: Grill me", "me: Six questions, page is open"]` |
| `code` | `"/grill-me pricing"` text in a terminal or file |
| `files` | `["SKILL.md", "scripts/", "  render.py"]` |
| `img` | `shots/before.png` a photo or screenshot, path from this file; linked, not copied |
| `html` | `mockups/a.html` a live, working mockup, large enough to try. For whole screens, or one screen whose parts are swapped, read [free-steps.md](free-steps.md) |
| `svg` | raw SVG, viewBox 0 0 240 112, when none of these says it |

Two pictures side by side, a person and the thing: `pic: [{people: [sad Ana]}, {bars: {Today: 150, After: 300}}]`.

Write for somebody who has forgotten the subject: plain words, no internal codes, numbers from evidence, a judgement marked as one.
