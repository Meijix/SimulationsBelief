# Saved workspaces (`saved_models/`)

This folder is where the GUI (`python gui/app.py`) saves and reopens its
**workspaces** (the packaged executable uses `~/SimulationsBelief/saved_models`
instead): the models you had open, the actions you had defined, and —
if you ask for them — the figures of their last run. It is tracked by git on
purpose: a saved workspace is project material (an example, an experiment,
the input and output of an action), not a scratch output.

## What a workspace file contains

`saved_models/<name>.json` holds the **definition** of each model, exactly
what you see in the editor — never the figures or the run results, which
are recomputed in seconds and would go stale as the code evolves.

```json
{
  "format": "simulationsbelief-workspace/2",
  "saved":  "2026-10-12T10:31:00",
  "models": [
    {
      "name":     "Tesis · Figuras 1 → 3",
      "state":    { "kind": "kb", "agents": ["a", "b", "c"], "worlds": ["w0", "w1", "w2"],
                    "per_agent": { "a": [ {"cls": ["w0", "w1", "w2"], "bel": ["w1", "w2"]} ], ... },
                    "atoms": { "p": ["w1", "w2"] },
                    "vertices": {}, "facets": [], "vatoms": {}, "complex_kind": "kb",
                    "axiom_d": true, "silent_defunct": false, "explicit": false,
                    "hasse_full": false, "make_3d": true, "font_scale": 1.0 },
      "readonly": false,
      "origin":   null
    }
  ],
  "actions": [
    { "name": "anuncio ¬C",
      "events":   [ {"name": "anuncio", "nodes": {"a": "a_oye", "b": "b_oye"}} ],
      "isolated": { "a": [], "b": [] },
      "pre":      { "C": {"true": [], "false": ["a_oye", "b_oye"]} },
      "post":     {},
      "mode": 2, "update": "knowledge" }
  ]
}
```

| field | meaning |
|---|---|
| `models[].state` | the editor state (`gui/adapters/base.py: blank_state`). Relational kinds use `worlds`, `per_agent` (knowledge classes and believed worlds) and `atoms`; a direct complex uses `vertices`, `facets`, `vatoms` and `complex_kind`. The switches (`axiom_d`, `silent_defunct`, `explicit`, `hasse_full`, `make_3d`) and the label size of the complex figures (`font_scale`, 1.0 if absent) travel with the model. |
| `models[].readonly` / `origin` | a **derived** model (the result of an action) is read-only and says where it came from; it is drawn, evaluated and compared like any other, and "Duplicate as new model" gives an editable copy. A result opened from a run (the proper model, the complex, the Kripke model of a complex) is editable and keeps its origin, a label plus notes. |
| `actions[]` | the action specs of the *Actions* tab: events (one action node per agent), isolated action nodes, pre/post conditions as vertex atoms, the pairing `mode` (0–2, numbered as on p. 51 of the thesis; 2 is Def. 4.5 and the default) and the `update` kind (`knowledge`, `belief`, `revision`, `revision_memory`: the four products of the Actions tab). Each event may carry a `belief` list, the agents whose `S_{a,A}` contains it (no list = every agent). An action written as a Kripke action model has `"form": "kripke"`: its events carry `pre` (a formula, empty = top) and `post` (literals such as `P, ~Q`), and `classes` gives, per agent, the events it cannot tell apart; no `form` key means a complex of events. |

A file written by an older version still opens: every missing key takes its
default from `blank_state` / `blank_action`, and a format-1 file (which numbered
the modes 1–3) has its action modes shifted to 0–2 on load.

## Saving, opening, downloading (the models bar)

| button | what it does |
|---|---|
| **Save** | opens the dialog: name, which models to include (all ticked by default), whether to include the actions, and whether to **include the figures of the last run**. Writes `saved_models/<name>.json`. |
| **Open** | lists the saved workspaces. *add* opens its models next to the ones already open; *replace* closes the open ones first. The actions come along the same way. |
| **Download** | downloads the active model (plus the actions) as a one-model workspace file, the unit to share or to hand to a script. |

A model opened from a file has no results yet: run it ("Run pipeline")
to get the figures back.

## The figures

Every run writes its figures to `outputs/` at the repository root. That
folder is a **scratch space** (git-ignored, overwritten on every run, the
preview files pile up); nothing in it is tied to a saved workspace.

To keep the figures of a run with the workspace, tick **"include the figures
of the last run, rendered for print"** in the save dialog. On screen the
figures are transparent SVG in the ink of the theme, which is of no use
outside the page, so the GUI renders every chosen model that has a finished
run again for print (light ink, white background, PNG) and writes those
figures and the 3-D page into **one folder per model**:

```
saved_models/
  experimento.json
  experimento/
    Tesis · Figuras 1 → 3/
      README.md                 which file is which figure
      gui_fig1_general.png
      gui_fig2_knowledge.png
      gui_fig2_belief.png
      gui_fig3_simplicial.png
      gui_fig3_3d.html
      gui_fig4_hasse.png
    Tesis · Figuras 1 → 3 ⋅ anuncio ¬C/     the result of an action: its own folder
      ...
```

Folder names are the model names (only path separators are replaced); two
models with the same name get the document id appended so they never share
a folder. The file names are stable (the session tag `_d3` of
`outputs/` is dropped), so a folder can be regenerated in place.

The 3-D page is the heavy output (~3 MB of embedded Plotly per run). The
switch **"Generate interactive 3D view"** under *Drawing options* turns
it off for a model: the run then writes the other figures only, and the
figure export has no 3-D page for it.

## From a script

A workspace file can be produced without the GUI, which is how computed
models (the output of `simplicial_actions.update_model`, a revision, any
`SimplicialBeliefModel`) enter it:

```python
import json
from gui.adapters import doc_from_model, workspace_payload

doc = doc_from_model("tell sobre M1", model, assignment,
                     origin="acción tell sobre Modelo 1")   # read-only, with provenance
payload = workspace_payload([doc], actions=[])
open("saved_models/resultado.json", "w", encoding="utf-8").write(
    json.dumps(payload, ensure_ascii=False, indent=1))
```

Open it from the **Open** button like any other workspace.
