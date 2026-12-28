<div align="center">

# 🔥 /grill-me

**Decide things with your coding agent on one page, instead of answering questions in chat.**<br>
The agent does the research, draws a page with every open decision, and recommends an answer to each. You pick, copy, paste, and it starts working.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-d97757)](https://code.claude.com/docs/en/skills)

<a href="https://cdn.jsdelivr.net/gh/luchasarie/grill-me-skill@main/docs/demo.mp4"><img src="docs/demo.webp" alt="Animation: a cleanup removes Google login and looks like sabotage. Three hidden guesses appear. One is corrected on the /grill-me page, the suggestion changes from remove to keep, and the button comes back." width="420"></a>

[Watch it with sound](https://cdn.jsdelivr.net/gh/luchasarie/grill-me-skill@main/docs/demo.mp4)

</div>

## What is on the page

<img src="docs/options.png" alt="A decision page: four options for a coffee box, compared by surprise, cost and taste, with one marked as the suggestion" width="900">

- **A recommendation for each decision**, with the reason, how sure the agent is, and what would change its mind.
- **The agent's guesses about you**, shown as situations you recognise. Correct one and the recommendations that depend on it change.
- **Options side by side**, with a picture, pros and cons, and what each one does to your other decisions.
- **A way out of every question**: your own answer, a note, "leave this one to the agent" or "decide later".
- **One text to copy back** that says what you agreed to and what is still open. A pick is the yes, so the agent starts without asking again.

It works for any subject: a plan, a purchase, a design, a name. For screens, the options can be live HTML mockups.

| It asks about its guess first | You copy your answers back |
|---|---|
| <img src="docs/guess.png" alt="Two drawn situations to choose between, with the agent's guess marked"> | <img src="docs/answers.png" alt="The list of picks next to the text to copy"> |

## Install

```bash
git clone https://github.com/luchasarie/grill-me-skill.git ~/.claude/skills/grill-me
pip install pyyaml pillow
npm install -g agent-browser && agent-browser install
```

Start a new Claude Code session afterwards. If you already have a `grill-me` skill in that folder, move it away first.

| Needed for | What |
|---|---|
| Building the page | Python 3 and PyYAML |
| Checking it in a real browser (`--look`) | [agent-browser](https://github.com/vercel-labs/agent-browser) and Pillow. Without agent-browser the page is still built, and the script says nobody looked at it |

Built and used with Claude Code on Linux. Other systems and agents are untested.

## Use

```
/grill-me the pricing page
```

Claude also starts it by itself when it would otherwise reply with several open questions or a decision that is hard to undo. To only run it when you type it, add `disable-model-invocation: true` to the top of `SKILL.md`.

Pages are saved in `claude-artifacts/` in the folder you work in. You may want that in your global gitignore.

## How it works

1. The agent looks up what it can and maps which decisions depend on which.
2. It writes the round as a [YAML file](references/round-file.md).
3. `scripts/render.py` turns that into one HTML page and reports problems, such as a recommendation that clashes with one of your possible answers.
4. A cheaper helper agent [draws the pictures](references/drawing.md).
5. You answer and paste. Decisions your answers opened go into a next round.

Try the page without an agent:

```bash
cd ~/.claude/skills/grill-me
python3 scripts/render.py examples/coffee.yaml -o examples/coffee.html
```

`examples/` also has every kind of question (`kinds.yaml`), live mockups (`mockups.yaml`) and custom steps (`free.yaml`). The page's own words come in English and Brazilian Portuguese; `render.py --words` lists them for translating.

## Waiting pages and look-backs

`scripts/pages.py list` shows the pages still waiting for your answer.

For a decision that is hard to undo, the agent can note what it expects to happen and when to check. On that day, `pages.py due` runs a fresh `claude -p` (this uses your Claude plan) to see how it turned out, and tells you only if it went differently. Nothing runs it for you: to use look-backs, add it to your crontab:

```
20 9 * * * PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin python3 $HOME/.claude/skills/grill-me/scripts/pages.py due
```

## Credits

It began as an adaptation of the `grill-me` and `grilling` skills by [Matt Pocock](https://github.com/mattpocock/skills). Icons by [Lucide](https://lucide.dev). Their licenses are in [LICENSE-THIRD-PARTY](LICENSE-THIRD-PARTY).

## License

[MIT](LICENSE)
