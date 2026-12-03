# Presenting the project

The capstone presentation is a [Slidev](https://sli.dev) deck in [presentation/](presentation/). The slides are plain Markdown in [presentation/slides.md](presentation/slides.md), and the diagrams are [Mermaid](https://mermaid.js.org) code blocks, so everything is easy to edit and review in git. The deck uses the [penguin theme](https://github.com/alvarosabu/slidev-theme-penguin) in light mode.

## Requirements

- Node.js 22.12 or newer (`node --version`)
- pnpm (`npm install --global pnpm`)

## Run the presentation

```bash
cd presentation
pnpm install        # first time only; also downloads a Chromium browser used for export
pnpm dev
```

`pnpm dev` starts Slidev on <http://localhost:3030> and opens it in your browser.

Useful keys while presenting:

| Key | Action |
|-----|--------|
| `→` / `Space` | Next slide or animation |
| `←` | Previous |
| `f` | Fullscreen |
| `o` | Slide overview |
| `g` | Go to a slide number |

The presenter view with notes and a timer is at <http://localhost:3030/presenter>.

On WSL, open the URL in your Windows browser. If it doesn't open on its own, copy the address from the terminal.

## Export

All exports go into `presentation/`, and the generated files are git-ignored.

| Format | Command | Result |
|--------|---------|--------|
| PDF | `pnpm run export` | `sahyadri-bank-demo.pdf` |
| PowerPoint | `pnpm run export:pptx` | `sahyadri-bank-demo.pptx` |
| PNG per slide | `pnpm exec slidev export --format png` | `slides-export/` |
| Static website | `pnpm run build` | `dist/`, which any static host can serve |

Notes:

- **PowerPoint** export puts each slide in as an image, so text isn't editable. For editable text use `pnpm exec slidev export --format pptx-editable`; the Mermaid diagrams still stay as pictures.
- **Exports need Chromium.** `pnpm install` downloads it through `playwright-chromium`. If export fails on Linux or WSL with a missing-library error, run `pnpm exec playwright-chromium install-deps` (this asks for `sudo`).
- **Out of memory** (the process is killed, exit code 137): run the command with `NODE_OPTIONS=--max-old-space-size=2048` in front, and close other applications.

## Theme

- The theme is set at the top of `slides.md` (`theme: penguin`, `colorSchema: light`). Light mode is forced, so there is no dark-mode toggle.
- The penguin theme has no `cover`, `section` or `end` layouts. The deck uses its `intro` layout for the title and closing slides, and `two-cols` for two-column slides.
- Three setup files make the theme work, so keep them:
  - `vite.config.js` loads the theme's SVG graphics.
  - `pnpm-workspace.yaml` allows the install scripts that pnpm 12 would otherwise block.
  - `setup/mermaid.ts` gives the diagrams the theme's teal and slate colours.
- The theme was built for an older Slidev (0.50 beta) than the one installed (53.x). It works here, but if a Slidev upgrade breaks it, pin `@slidev/cli` back.

## Editing the slides

- Slides are separated by a line containing only `---`.
- A slide can start with a block that sets its layout, for example `layout: two-cols`. Content after a `::right::` line goes in the right column.
- A diagram is a code block with the language `mermaid`. Put `{scale: 0.6}` after the language name to shrink it:

````md
```mermaid {scale: 0.6}
flowchart LR
    A[Customer] --> B[Agent]
```
````

- **Keep each slide inside one screen.** A slide's canvas is a fixed size, and anything taller is cut off, not scrolled. After a change, export a few slides to PNG, or page through them in `pnpm dev`, and shrink diagrams or split a slide if anything touches the bottom edge.
- Speaker notes go in an HTML comment at the end of a slide.

The deck's contents follow the order: the business problem, what was built, a call step by step, the dashboard, how it works, language handling, the safety rules, the technology stack, how it is built and tested, how to run it, and limits and next steps.
