# SimulationsBelief

Simulations of relational (Kripke) and simplicial models of knowledge and
belief, the translations between them, and simplicial action models, following
Philip Sink's PhD thesis. Companion code to the thesis and to the article in
`paper/`. Progress against the thesis, and what is still pending, is in
[ROADMAP.md](ROADMAP.md).

## The GUI without installing anything

Download the executable for your system from the
[Releases](https://github.com/Meijix/SimulationsBelief/releases) page. It
starts a local server and opens the GUI in your browser. Figures, saved
workspaces and your settings go to a `SimulationsBelief` folder in your home
directory.

- **Windows** (`SimulationsBelief-windows.exe`): double-click it. Graphviz is
  inside.
- **macOS** (`SimulationsBelief-macos`): install Graphviz once with
  `brew install graphviz`. The file is not signed, so start it from Terminal:

  ```bash
  cd ~/Downloads
  chmod +x SimulationsBelief-macos
  xattr -d com.apple.quarantine SimulationsBelief-macos
  ./SimulationsBelief-macos
  ```

The GUI is a workspace: several model documents open at once (blank, duplicated,
renamed, compared side by side), each of one kind: knowledge and belief,
knowledge only, belief only, or a simplicial complex typed directly. Agents,
worlds, classes, believed worlds and atoms are entered as chips; a live preview
draws the model as entered; an example library loads the models of the thesis,
the poster and the examples. A formula evaluator runs on the result; under
each formula field a keypad inserts the connectives, ⊤ and ⊥, and the `K_a` /
`B_a` operators of the model's agents, which nest freely (`K_a B_b ~K_a p`).
Figures: relational model, proper model, 2-D complex, interactive 3-D complex
and the Hasse lattice, downloadable as PNG. After a run, each computed model
(the proper model and the complex, or the Kripke model of a direct complex)
opens as a new document that can be edited and run again.

The *Actions* tab defines an action either as a complex of events or as a
Kripke action model (events, each agent's partition, a precondition formula
and literal postconditions per event), and applies the four update kinds of
the thesis (knowledge, belief, revision, revision with memory) to the active
model. Workspaces are saved under `saved_models/` (see its README).
Step-by-step tutorial: `docs/15`.

## Videos

Narrated explainers in Spanish, with subtitles: how the repository is built,
Philip Sink's thesis in full, and the NASA memorandum by Sink and Goodloe, at
<https://meijix.github.io/SimulationsBelief/>.

## Install from source

```bash
git clone https://github.com/Meijix/SimulationsBelief.git
cd SimulationsBelief
python3 -m venv .venv
.venv/bin/pip install -e .            # core modules, GUI and the simulationsbelief-gui command
.venv/bin/pip install -e ".[test]"    # ...plus pytest and hypothesis
brew install graphviz                 # macOS; Debian/Ubuntu: sudo apt install graphviz
```

Python 3.11 or newer. Rendering needs the Graphviz `dot` binary (relational
models, Hasse diagrams), matplotlib (2-D complexes) and plotly (3-D complexes).

## Use

```bash
simulationsbelief-gui                              # the GUI at http://localhost:8080 (port: SIMULATIONSBELIEF_PORT)
.venv/bin/python gui/app.py                        # the same, without installing
.venv/bin/python examples/thesis_example.py        # the thesis Figures 1 -> 2 -> 3, end to end
.venv/bin/python examples/example_val.py           # a small model with a valuation, step by step
.venv/bin/python examples/examplesimplicial1.py    # a simplicial model defined directly
.venv/bin/python examples/action_knowledge_example.py   # a knowledge action, step by step
.venv/bin/python poster/poster-code/revision.py    # public announcement + belief revision
.venv/bin/python regenerate_outputs.py             # every example figure in outputs/, in one go
.venv/bin/python -m pytest -q                      # the test suite
```

From Python, the three functions to remember accept any model of the project:

```python
from visualization import visualize, show, preview
visualize(model)                 # text diagram
show(model, "name")              # outputs/name.png
preview(model)                   # render and open
import hasse; hasse.show(sm, "name", facets_and_vertices=True)   # the face lattice
```

## Layout

| Where | What |
|---|---|
| repository root | the core modules: `relational_frame`, `properness`, `knowledge_belief`, `simplicial`, `semantics`, `assignment`, `simplicial_actions`, `hasse`, `visualization`; `bisimulation/` |
| `gui/` | the NiceGUI web GUI; `gui/adapters/` is the only bridge to the core |
| `examples/` | the demo scripts; each puts the repo root on `sys.path`, so they run from anywhere |
| `tests/` | the pytest suite, one file per module plus the GUI bridge |
| `docs/` | the notes: theory, worked examples, map of every function (`docs/README.md`) |
| `paper/`, `poster/`, `Presentation/` | the article, the Coloquio poster and a talk, with their figure scripts |
| `references/` | the source PDFs |
| `packaging/` | how the GUI executable is built (`.github/workflows/build-gui.yml` builds it on each release) |
| `site/` | the video page, published to GitHub Pages by `.github/workflows/pages.yml` |
| `outputs/` | every generated figure (git-ignored) |

## Authors and license

Natalia Edith Mejía Bautista and Philip Sink. MIT license, see `LICENSE`.
