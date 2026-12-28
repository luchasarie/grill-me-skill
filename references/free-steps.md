# Live mockups, a stage, free steps

For when a drawn picture isn't enough: the person should see the real screen, try it, or answer by doing something. HTML goes in a file beside the round (`mockups/a.html`) or straight into the YAML. Everything runs in a frame of its own, so its styles and scripts can't collide with the page: scripts and clicks work, links open in a new tab, a form stays where it is when sent. It has no storage or cookies; `saved` below does that job. Local images, stylesheets and scripts are packed into the page. Files from the web load only while the person is online, so prefer local ones.

A file without `<html>` gets the page's font, `box-sizing`, no body margin, and the colours `--ink --mute --line --edge --bg --me --you --teal --bad`. A file with `<html>` is left as it is.

## Two mockups, pick one

```yaml
  - id: invite
    tab: Invite
    q: How do you invite someone?
    options:
      - {id: form, name: Fill in a form, good: [you decide what each person may do], pic: {html: mockups/form.html}}
      - {id: link, name: Share a link, good: [one link for the whole team], pic: {html: mockups/link.html}}
    pick: {id: form, why: Billing sits on the same account., sure: 3}
```

Two stand side by side, three or more are shown one at a time in the same place; `compare: side` or `compare: flip` on the decision changes that, and the person can switch too. They are drawn 1280 wide and scaled to fit; `size: 390x844` beside `html` makes it a phone.

## A stage: one screen, parts are swapped

```yaml
stage: mockups/screen.html             # has <div data-part="header"></div> and <div data-part="list"></div>
decisions:
  - id: header
    ...
    options:
      - {id: quiet, name: A quiet line, part: {header: mockups/header-quiet.html}}
      - {id: search, name: A search field, part: {header: mockups/header-search.html}}
```

The part's HTML replaces what is inside the element with that `data-part`. The stage shows the option pointed at or picked; keys 1 to 9 and the arrows flip. Picks of other decisions stay in it, and where nothing is picked yet your suggestion stands, so the screen builds up. An option can swap several parts, and a part can bring new `data-part` places. An option without `part` leaves what the stage has there. `stage:` on a decision gives it a screen of its own. Give the parts' styles their own class names, they share one page.

A part can also be a **setting** instead of HTML, for a unit, a period, a look or anything a script draws: `part: {unit: tokens}`, with `<span hidden data-part="unit">dollars</span>` in the stage. The stage hears every change:

```js
addEventListener("parts", e => draw(e.detail))     // {unit: "tokens", period: "week"}: what is on show now
```

`look.jpg` shows every option of a live mockup. Look at each: a chart without bars is no error to a script.

## `kind: free`: any answer you can build

```yaml
  - id: photos
    tab: Photos
    kind: free
    q: Which photos go into the album?
    html: free/photos.html
    pick: {say: "Keep beach and dog. Drop blurry.", data: {keep: [beach, dog], drop: [blurry]}, why: One shows nothing., sure: 3}   # optional
```

In the HTML, after every change the person makes:

```js
decide({say: "Keep beach and dog. Drop blurry.", data: {keep, drop}})   // `say` is what I read in the copied text; decide(null) = no answer yet
```

At the start, read `saved` (the `data` of an earlier answer, or null), then `suggested` (the `data` of your pick, or null): `let state = saved || suggested || {...}`. Without the first the person sees their work gone when they come back. `picks` has the earlier answers by id: `picks.ship === "post"`, `picks["ship.guess"]`. `lang` is the page's language.

Call `decide` when the person changes something, not while drawing the start: their yes is something they did. `--look` tells you when it came too early. Dragging needs a way with the keyboard or a click as well. Shifts and clashes can't look into a free answer. The frame grows with what is in it. Recommendation, own answer, note and leaving it to you are around it already: don't build them again.

`--look` also reports a part without a place, a frame that is empty or too wide, errors inside it, and a free step that never calls `decide`. It doesn't play the free step: click through it once yourself. Examples: `examples/mockups.yaml`, `examples/free.yaml`.
