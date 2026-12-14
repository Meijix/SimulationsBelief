"""Visual system of the GUI: the two palettes, the CSS, and the small
presentation helpers the views share (cards, panel heads, status marks,
chips, figures, escaped ``<pre>`` blocks). No application state.

The look: a research instrument, not a dashboard. Navy page and flat navy
panels with hairlines and square corners (a light twin for daylight), one
violet accent spent on the primary button, the active tab or document and
the rule of the live preview; status said in words with one small mark in
aurora hues (green valid / done, amber to complete, rose rejected). Icons
sit next to words, never alone. Figures are drawn transparent in the ink of
the page (``visualization.ink_theme``). Agents keep their Okabe-Ito colours:
that is data, not chrome.
"""

from __future__ import annotations

import html
import re

from nicegui import ui


# ``accent`` is the violet as a fill (with ``on_accent`` text on it);
# ``accent_ink`` is the violet as text on the page. Every value is also a CSS
# variable ``--p-<key>`` (see HEAD_HTML), switched by Quasar's body class
# (``body--dark`` / ``body--light``), so the theme changes in place and the
# views paint ``var(--p-...)``, never a hex.
PALETTES = {
    "dark": {
        "page": "#05081A",      # page background
        "surface": "#0B1128",   # panels
        "inset": "#070C20",     # sunken areas inside a panel (code, log rows)
        "ink": "#E7EAF6",       # text
        "line": "rgba(170,180,230,.14)",    # hairlines (borders, rules)
        "chip": "rgba(170,180,230,.12)",    # neutral tags (worlds)
        "scroll": "rgba(170,180,230,.25)",  # scrollbar thumb
        "accent": "#9B5CFF",    # THE accent, as a fill: Run button, active document
        "accent_ink": "#B794FF",        # the accent as text on the page
        "on_accent": "#05081A", # text on a violet fill
        "muted": "#9BA4CB",     # secondary text: panel titles, captions, notes
        "green": "#5BE3A8",     # status: valid / done
        "yellow": "#F5C04E",    # status: to be completed / stale
        "pink": "#FF7E9A",      # status: rejected / error
    },
    "light": {
        "page": "#F3F4FA",
        "surface": "#FFFFFF",
        "inset": "#EEF0F8",
        "ink": "#1B2140",
        "line": "rgba(27,33,64,.14)",
        "chip": "rgba(27,33,64,.08)",
        "scroll": "rgba(27,33,64,.25)",
        "accent": "#7C3AED",
        "accent_ink": "#6D28D9",
        "on_accent": "#FFFFFF",
        "muted": "#5B6485",
        "green": "#15803D",
        "yellow": "#B45309",
        "pink": "#BE123C",
    },
}


def _css_vars(palette: dict) -> str:
    """``--p-key: value;`` for every colour of a palette (``accent_ink`` -> ``--p-accent-ink``)."""
    out = []
    for key, value in palette.items():
        out.append(f"--p-{key.replace('_', '-')}: {value};")
    # Role aliases the CSS reads by meaning.
    out += [f"--p-ok: {palette['green']};", f"--p-warn: {palette['yellow']};",
            f"--p-bad: {palette['pink']};"]
    return " ".join(out)


# Base class of ALL panels: flat, hairline border, square-ish corners
# (an instrument panel, not an app card). ``poster-card`` is in HEAD_HTML.
CARD = "w-full poster-card"
FLAT = "flat"


# Fonts + the CSS that Tailwind/Quasar do not cover.
HEAD_HTML = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;0,700;1,400&family=IBM+Plex+Mono:wght@400;500;600&family=Source+Serif+4:ital,opsz,wght@0,8..60,500;0,8..60,600;1,8..60,400&display=swap" rel="stylesheet">
<style>
  :root {{ {_css_vars(PALETTES["dark"])} }}
  body.body--light {{ {_css_vars(PALETTES["light"])} }}
  html {{ font-size: 14px; }}
  body, body.body--dark {{ font-family: 'IBM Plex Sans', 'Helvetica Neue', Arial, sans-serif;
          background: var(--p-page) !important; color: var(--p-ink);
          -webkit-font-smoothing: antialiased; }}
  .font-mono, pre, code {{ font-family: 'IBM Plex Mono', 'Menlo', monospace; }}
  .serif {{ font-family: 'Source Serif 4', Georgia, serif; }}
  pre {{ font-size: .82rem; line-height: 1.45; background: var(--p-inset); padding: .6rem .75rem;
         border: 1px solid var(--p-line); border-radius: 2px; margin: .25rem 0; overflow-x: auto; }}
  code {{ font-size: .9em; }}

  /* Text roles: ink for content, muted for secondary text, bad for errors. */
  .ink {{ color: var(--p-ink) !important; }}
  .muted {{ color: var(--p-muted) !important; }}
  .bad-text {{ color: var(--p-bad) !important; }}
  .text-xs {{ font-size: .8rem; line-height: 1.4; }}
  .text-sm {{ font-size: .9rem; line-height: 1.45; }}

  /* Panels: a lighter navy with a hairline; square corners; no shadow. */
  .poster-card {{ background: var(--p-surface) !important; border: 1px solid var(--p-line);
                  border-radius: 3px !important; box-shadow: none !important; color: var(--p-ink);
                  padding: .9rem 1rem; }}
  /* The live preview: the one panel with a rule in the accent. */
  .poster-live {{ border-top: 2px solid var(--p-accent); }}
  /* Core error / bug: rose tint. */
  .poster-bad {{ background: color-mix(in srgb, var(--p-bad) 9%, transparent) !important;
                 border-color: color-mix(in srgb, var(--p-bad) 45%, transparent); }}
  /* "The figures are older than the model": an amber strip above the results. */
  .stale-strip {{ background: color-mix(in srgb, var(--p-warn) 10%, transparent);
                  border: 1px solid color-mix(in srgb, var(--p-warn) 45%, transparent);
                  color: var(--p-warn); }}
  /* Panel title: a short sentence-case label in muted ink, like a section head in
     an instrument panel; a hairline under the row that holds it. */
  .eyebrow {{ color: var(--p-muted); font-size: .82rem; font-weight: 600;
              letter-spacing: 0; text-transform: none; }}
  .panel-head {{ width: 100%; display: flex; align-items: center; gap: .5rem;
                 padding-bottom: .5rem; margin-bottom: .6rem; border-bottom: 1px solid var(--p-line); }}
  /* A section inside a panel (one agent of the relation editor): a hairline
     above, the title row with the agent's colour swatch. */
  .section {{ width: 100%; padding: .75rem 0 .25rem; border-top: 1px solid var(--p-line); }}
  .panel-head + .section {{ border-top: none; padding-top: 0; }}
  .swatch {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; flex: none; }}

  /* Figures are drawn transparent and in the DARK ink theme (see
     adapters.base.show and visualization.INK_THEMES): light text and
     outlines, so they sit straight on the panel, no plate. */
  .fig-frame {{ width: fit-content; max-width: 100%; margin: 0 auto; padding: .25rem; }}
  /* Embedded pages (the Plotly 3-D view) paint the page's navy themselves
     and take the whole panel width. */
  .fig-frame.fig-fill {{ width: 100%; background: var(--p-page); padding: 0;
                         border: 1px solid var(--p-line); }}
  .fig-frame.fig-fill iframe {{ width: 100%; min-height: 560px; display: block; }}
  /* Figures of the results: one column, as in an article, each figure with
     its caption below and a hairline before the next. */
  .fig-grid {{ display: flex; flex-direction: column; gap: 0; }}
  .fig-block {{ padding: 1.1rem 0; border-bottom: 1px solid var(--p-line); }}
  .fig-block:last-child {{ border-bottom: none; padding-bottom: .25rem; }}
  .fig-caption {{ font-family: 'Source Serif 4', Georgia, serif; font-size: .95rem;
                  color: var(--p-ink); margin: .7rem auto 0; max-width: 60rem; line-height: 1.45; }}
  .fig-caption b {{ font-weight: 600; }}
  /* The run's numbers: a compact table, value in mono. */
  .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(118px, max-content));
              gap: .35rem 1.75rem; font-size: .88rem; }}
  .metrics b {{ font-family: 'IBM Plex Mono', 'Menlo', monospace; font-weight: 600;
                color: var(--p-ink); margin-right: .35rem; }}
  .metrics span {{ color: var(--p-muted); }}
  /* Buttons and tabs in sentence case (Quasar uppercases by default). */
  .q-btn, .q-tab {{ text-transform: none; letter-spacing: 0; border-radius: 3px; }}
  .q-btn {{ font-weight: 500; }}
  .q-btn--outline:before {{ border-color: var(--p-line); }}
  /* Quiet text buttons (document bar actions): muted until hovered. */
  /* These buttons are created WITHOUT a Quasar colour (``remove="color"``):
     Quasar's ``.text-primary`` is an ``!important`` rule inside a cascade
     layer, which no unlayered rule can beat, so the only way to colour a
     text button from here is to leave Quasar's class off it. */
  .quiet-btn {{ color: var(--p-muted); }}
  .quiet-btn:hover {{ color: var(--p-ink); }}
  /* In-panel text buttons ("add class", "New action"): ink at rest, violet
     on hover, so the accent is not sprinkled over every panel. */
  .link-btn {{ color: var(--p-ink); opacity: .85; }}
  .link-btn:hover {{ color: var(--p-accent-ink); opacity: 1; }}
  /* The "add" buttons next to the add fields: a small outlined square. */
  .add-btn {{ border: 1px solid var(--p-line); color: var(--p-accent-ink) !important;
              border-radius: 3px; width: 36px; height: 36px; min-height: 36px; }}
  /* Tags (Quasar chips): square-ish, smaller. */
  .q-chip {{ border-radius: 3px; font-size: .84rem; height: 1.7rem; }}
  .q-chip--dense {{ height: 1.5rem; }}
  /* Quasar's field borders and labels, in the workbench's own hairline and ink. */
  .q-field--outlined .q-field__control:before {{ border-color: var(--p-line); border-radius: 3px; }}
  .q-field--outlined .q-field__control {{ border-radius: 3px; }}
  .q-field__label, .q-field__native, .q-field__input {{ color: var(--p-ink); }}
  .q-field__label {{ color: var(--p-muted); }}
  .q-expansion-item {{ color: var(--p-ink); }}
  .q-tabs {{ border-bottom: 1px solid var(--p-line); }}
  .q-tab {{ min-height: 38px; padding: 0 .9rem; }}
  .q-tab__label {{ font-weight: 500; font-size: .9rem; }}
  .q-tab--inactive {{ color: var(--p-muted); }}
  .q-menu, .q-dialog .q-card {{ border-radius: 3px; }}
  /* Header: a compact toolbar, a hairline below, no accent rule. */
  .poster-header {{ background: var(--p-surface) !important; border-bottom: 1px solid var(--p-line);
                    display: flex; flex-wrap: wrap; align-items: center; color: var(--p-ink);
                    column-gap: 1.5rem; row-gap: .5rem; min-height: 50px; }}
  .header-title {{ min-width: 0; flex: 1 1 320px; display: flex; align-items: baseline; gap: .9rem; }}
  .header-title .q-item__label {{ overflow: hidden; text-overflow: ellipsis; }}
  .header-controls {{ margin-left: auto; display: flex; align-items: center; gap: .75rem;
                      flex-wrap: wrap; flex: 0 1 auto; min-width: 0; }}
  .header-example {{ width: 340px; max-width: calc(100vw - 3rem); }}
  @media (max-width: 1100px) {{
    .header-example {{ width: 260px; }}
  }}
  @media (max-width: 720px) {{
    .header-controls {{ margin-left: 0; width: 100%; }}
    .header-example {{ flex: 1 1 200px; width: auto; }}
  }}
  /* Document bar: the open models as tabs with an underline, the actions
     to the right as quiet text, a hairline under the whole bar. */
  .docs-bar {{ border-bottom: 1px solid var(--p-line); }}
  .doc-tab {{ padding: .35rem .7rem; border-bottom: 2px solid transparent; cursor: pointer;
              color: var(--p-muted); font-size: .9rem; display: inline-flex; align-items: center;
              gap: .4rem; margin-bottom: -1px; }}
  .doc-tab:hover {{ color: var(--p-ink); }}
  .doc-tab.active {{ color: var(--p-ink); border-bottom-color: var(--p-accent); font-weight: 500; }}
  .doc-tab .q-icon {{ font-size: 1rem; opacity: .55; }}
  .doc-tab .q-icon:hover {{ opacity: 1; }}
  .doc-tab .q-icon.kind {{ opacity: .8; }}
  .doc-tab.active .q-icon.kind {{ color: var(--p-accent-ink); opacity: 1; }}
  /* Icons beside words: a notch smaller than Quasar's default. */
  .q-btn .q-icon.on-left {{ font-size: 1.3em; margin-right: .35em; }}
  .q-tab__icon {{ font-size: 1.15rem; }}
  .q-tab--inactive .q-tab__icon {{ opacity: .7; }}
  .q-chip__icon--left {{ font-size: 1.1em; margin-right: .3em; opacity: .85; }}
  .q-expansion-item .q-item__section--avatar {{ min-width: 2rem; padding-right: .5rem; }}
  .q-expansion-item .q-item__section--avatar .q-icon {{ font-size: 1.25rem; color: var(--p-muted); }}
  .vsep {{ width: 1px; height: 1.2rem; background: var(--p-line); margin: 0 .35rem; }}
  /* Body: editor (fixed 440px, sticky) beside the results; on narrow windows
     the row wraps into one column. */
  .editor-row {{ flex-wrap: nowrap; }}
  @media (max-width: 1000px) {{
    .editor-row {{ flex-wrap: wrap; }}
    .editor-col {{ width: 100% !important; position: static !important;
                   max-height: none !important; overflow: visible !important; }}
  }}
  /* Footer: one line of provenance in mono, like the status bar of a tool. */
  .poster-footer {{ border-top: 1px solid var(--p-line); color: var(--p-muted);
                    font-family: 'IBM Plex Mono', 'Menlo', monospace; font-size: .74rem;
                    display: flex; flex-wrap: wrap; gap: .4rem 1.5rem; }}
  .poster-footer a {{ color: var(--p-muted); text-decoration: none;
                      border-bottom: 1px solid var(--p-line); }}
  .poster-footer a:hover {{ color: var(--p-accent-ink); }}

  /* The formula keypad: small mono keys under a formula field, in groups
     (connectives, then K_a ..., then B_a ...). A group wraps as a unit, so
     the operators of one kind stay side by side. Quiet until hovered, like
     the other in-panel controls. */
  .formula-keypad {{ display: flex; flex-wrap: wrap; align-items: center; gap: .3rem .9rem; }}
  .fk-group {{ display: inline-flex; flex-wrap: wrap; gap: .3rem; max-width: 100%; }}
  .fk-key {{ font-family: 'IBM Plex Mono', 'Menlo', monospace; font-size: .92rem; line-height: 1;
             min-width: 1.9rem; height: 1.9rem; padding: 0 .45rem; cursor: pointer;
             color: var(--p-ink); background: transparent;
             border: 1px solid var(--p-line); border-radius: 3px; }}
  .fk-key:hover {{ color: var(--p-accent-ink);
                   border-color: color-mix(in srgb, var(--p-accent) 55%, transparent); }}
  .fk-key:active {{ background: color-mix(in srgb, var(--p-accent) 16%, transparent); }}
  .fk-key:focus-visible {{ outline: 2px solid var(--p-accent); outline-offset: 1px; }}

  .thin-scroll::-webkit-scrollbar {{ width: 6px; }}
  .thin-scroll::-webkit-scrollbar-thumb {{ background: var(--p-scroll); border-radius: 3px; }}
  .thin-scroll::-webkit-scrollbar-track {{ background: transparent; }}
</style>
<script>
/* Formula keypad (theme.formula_keypad). A key types its text at the caret of
   a formula field, entirely in the browser: no round trip per symbol.

   Which field: the focused one if it is a formula field of the key's own
   panel (.formula-scope); otherwise the last one that had the focus there;
   otherwise the panel's first. The press itself must not move the focus --
   the caret would be lost, and a field that saves on blur would repaint the
   panel under the click -- hence the preventDefault on mousedown.

   The synthetic "input" event is what Quasar's field listens to, so the value
   reaches the server exactly as if it had been typed. */
(function () {{
  if (window.__formulaKeypad) return;
  window.__formulaKeypad = true;
  let last = null;
  const field = el => (el && el.matches && el.matches('.formula-input input')) ? el : null;
  document.addEventListener('focusin', e => {{ const f = field(e.target); if (f) last = f; }});
  document.addEventListener('mousedown', e => {{
    if (e.target.closest && e.target.closest('.fk-key')) e.preventDefault();
  }});
  document.addEventListener('click', e => {{
    const key = e.target.closest && e.target.closest('.fk-key');
    if (!key) return;
    const scope = key.closest('.formula-scope') || document;
    let el = field(document.activeElement);
    if (!el || !scope.contains(el)) {{
      el = (last && last.isConnected && scope.contains(last))
        ? last : scope.querySelector('.formula-input input');
    }}
    if (!el || el.disabled || el.readOnly) return;
    const start = el.selectionStart ?? el.value.length;
    const end = el.selectionEnd ?? start;
    // data-pad says where the key wants a blank (" ∧ ", "K_a "): the blanks
    // cannot travel inside data-insert, the HTML sanitizer trims attribute
    // values. Do not double a blank that is already there, and do not open
    // the formula with one.
    const pad = key.dataset.pad || '';
    let text = key.dataset.insert || '';
    if (pad.includes('b') && start > 0 && el.value[start - 1] !== ' ') text = ' ' + text;
    if (pad.includes('a') && el.value[end] !== ' ') text += ' ';
    el.focus();
    el.setRangeText(text, start, end, 'end');
    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
  }});
}})();
</script>
"""


# Help texts that depend on the model kind: in a direct complex the atoms live
# on the VERTICES (what each perspective observes) and formulas are evaluated
# facet by facet, with no closures in between.
_ATOMS_WORLDS = (
    "Declare each atom and the worlds where it is **true**. With atoms, the "
    "figures label the worlds with their literals and you can evaluate formulas."
)
ATOMS_HELP = {
    "kb": _ATOMS_WORLDS, "knowledge": _ATOMS_WORLDS, "belief": _ATOMS_WORLDS,
    "simplicial": (
        "Atoms are assigned to **vertices**: which perspectives observe it "
        "true and which false; the rest do not know it. A facet satisfies "
        "the atom if one of its vertices observes it true."
    ),
}
_FORMULA_WORLDS = (
    "Syntax: declared atoms, `K_a`, `B_a` (they nest: `K_a B_b ~K_a p`), "
    "`~`/`¬`, `&`/`∧`, `|`/`∨`, `->`/`→`, `top`/`⊤`, `bot`/`⊥`, parentheses. "
    "Evaluated **world by world** on the model already completed by the closures."
)
FORMULA_HELP = {
    "kb": _FORMULA_WORLDS, "knowledge": _FORMULA_WORLDS, "belief": _FORMULA_WORLDS,
    "simplicial": (
        "Syntax: declared atoms, `K_a`, `B_a` (they nest: `K_a B_b ~K_a p`), "
        "`~`/`¬`, `&`/`∧`, `|`/`∨`, `->`/`→`, `top`/`⊤`, `bot`/`⊥`, parentheses. "
        "Evaluated **facet by facet** with the vertex-based semantics; the "
        "complex must be valid."
    ),
}


def url(path) -> str:
    """Static URL of a figure; the mtime is a cache buster, since a run
    overwrites its own file names."""
    return f"/outputs/{path.name}?v={int(path.stat().st_mtime)}"


def card(extra: str = ""):
    """A panel: flat, hairline border, square corners (``extra``: more classes)."""
    return ui.card().classes(CARD + (" " + extra if extra else "")).props(FLAT)


def pre(text: str, classes: str = "text-xs", margin: bool = True):
    """A ``<pre>`` block with ``text`` escaped (a formula error may contain ``<end>``)."""
    style = "white-space:pre-wrap" + ("" if margin else ";margin:0")
    return ui.html(f"<pre style='{style}' class='{classes}'>{html.escape(text)}</pre>")


def formula_keypad(groups):
    """The on-screen keys of a formula field: connectives, then modal operators.

    ``groups`` is a list of key groups, each key a ``(label, inserted text,
    tooltip)`` triple (``adapters.keypad_groups``). A key types into the
    formula field of the panel it sits in: mark the panel with the class
    ``formula-scope`` and each field with ``formula-input``; the script in
    ``HEAD_HTML`` does the rest in the browser.

    Plain ``<button>`` elements in one ``ui.html`` rather than a ``ui.button``
    per key: a row of twenty Quasar buttons is twenty components to mount and
    twenty server handlers for something that never needs the server. Labels
    come from agent names, so everything is escaped. Returns the element, so
    the caller can replace its content when the agents change
    (:func:`formula_keypad_html`).
    """
    return ui.html(formula_keypad_html(groups)).classes("w-full")


def formula_keypad_html(groups) -> str:
    """The markup of :func:`formula_keypad`."""
    def key(label: str, text: str, tip: str) -> str:
        # The blanks around the text go in ``data-pad`` ("b" before, "a"
        # after): the client-side sanitizer trims attribute values, so
        # " ∧ " would arrive as "∧". The script puts them back.
        pad = ("b" if text.startswith(" ") else "") + ("a" if text.endswith(" ") else "")
        return (f'<button type="button" class="fk-key" data-insert="{html.escape(text.strip())}" '
                f'data-pad="{pad}" title="{html.escape(tip)}">{html.escape(label)}</button>')

    body = "".join(
        '<span class="fk-group">' + "".join(key(*k) for k in group) + "</span>"
        for group in groups if group
    )
    return f'<div class="formula-keypad" role="group" aria-label="formula symbols">{body}</div>'


def add_field(label: str, on_add, color: str | None = None):
    """An input with an "add" button; Enter or the button calls ``on_add(input)``.
    With ``color``, the agent's swatch is drawn before the field."""
    with ui.row().classes("w-full no-wrap items-center gap-2"):
        if color:
            swatch(color)
        box = ui.input(label).props("dense outlined").classes("grow")
        ui.button(icon="add", on_click=lambda: on_add(box)).props("flat dense").classes("add-btn")
    box.on("keydown.enter", lambda: on_add(box))
    return box


def figure_caption(caption: str) -> None:
    """A paper-style caption: "Figure 2a. Proper model, knowledge R_a (S5)".

    The adapters produce "Fig. 2a · proper model, knowledge R_a (S5)"; the
    number becomes the bold label and the text starts with a capital.
    """
    m = re.match(r"\s*Fig\.?\s*([0-9]+[a-z]?)\s*·\s*(.*)$", caption)
    if m:
        number, text = m.group(1), m.group(2).strip()
        body = f"<b>Figure {number}.</b> {html.escape(text[:1].upper() + text[1:])}"
    else:
        body = html.escape(caption)
    ui.html(f'<div class="fig-caption">{body}</div>').classes("w-full")


def figure_img(path) -> None:
    """An ``<img>`` that shrinks to its content inside the sheet.

    A plain img is used instead of ``ui.image``: q-img is a fixed-ratio box
    that, with ``fit=contain`` and full width, centered the figure in a 420px
    rectangle and left empty bands above/below or on the sides. With
    ``width/height:auto`` and only maximums, the sheet is exactly as big as
    the figure and the caption sits right below it.
    """
    ui.html(
        f'<img src="{url(path)}" style="display:block;margin:0 auto;'
        'max-width:100%;max-height:520px;width:auto;height:auto">'
    ).classes("w-full")


def panel_head(text: str):
    """The title row of a panel: label at the left, a hairline under the
    row, and the row itself returned so the caller can add things at the
    right (status marks, a spinner)."""
    with ui.element("div").classes("panel-head") as row:
        ui.label(text).classes("eyebrow")
        ui.element("div").classes("grow")
    return row


def swatch(color: str):
    """The small square of an agent's colour, next to its name: the same
    colour its edges have in every figure."""
    return ui.element("span").classes("swatch").style(f"background:{color}")


# ROLE tones, as CSS variables so they follow the page's theme: green for
# "valid / done", amber for "to be completed", rose for "rejected", and
# muted for anything that is a label rather than a verdict.
TONES = {
    "ok": "var(--p-ok)", "warn": "var(--p-warn)",
    "bad": "var(--p-bad)", "done": "var(--p-ok)", "info": "var(--p-muted)",
}


def tint(color: str, alpha: float) -> str:
    """A translucent wash of ``color`` (a hex or a CSS variable), for backgrounds."""
    return f"color-mix(in srgb, {color} {int(alpha * 100)}%, transparent)"


def status(text: str, tone: str):
    """A verdict said in words: one small coloured dot and the text in ink.

    The dot carries the tone (green = valid / done, amber = to be completed,
    rose = rejected); the words carry the meaning.
    """
    with ui.row().classes("items-center gap-1 no-wrap") as row:
        ui.element("span").style(
            f"display:inline-block;width:.55em;height:.55em;border-radius:9999px;"
            f"background:{TONES[tone]}")
        ui.label(text).classes("text-sm font-medium ink")
    return row


def chip(text: str, tone: str, icon=None):
    """Status chip with a role tone (see ``TONES``).

    The color goes through the ``color`` parameter (NiceGUI accepts CSS and
    applies it as a style) and not through ``.style()``: the ``bg-primary``
    that Quasar adds by default carries ``!important`` and would override
    any inline style.
    """
    c = TONES[tone]
    return ui.chip(text, icon=icon, color=tint(c, .12), text_color=c) \
        .classes("font-medium").props("dense")


# Icon per model kind, for the chips of the models bar.
KIND_ICON = {"kb": "hub", "knowledge": "visibility",
             "belief": "psychology", "simplicial": "change_history"}


def quasar_colors(name: str) -> None:
    """Quasar's palette for theme ``name``: ``primary`` is the accent fill
    (buttons carry ``text-color=dark`` on top of it, so ``dark`` is set to
    what must sit on the fill); ``secondary`` is the accent as text, which
    is what tabs use; ``dark_page`` is the page, so menus, dialogs and the
    body follow the palette on their own."""
    p = PALETTES[name]
    ui.colors(
        primary=p["accent"], secondary=p["accent_ink"], accent=p["pink"],
        dark=p["surface"] if name == "dark" else p["on_accent"], dark_page=p["page"],
        positive=p["green"], negative=p["pink"], warning=p["yellow"], info=p["muted"],
    )


def apply_theme(name: str = "dark"):
    """Dark or light mode, Quasar palette and the CSS, once per page.

    Inside the page function on purpose: NiceGUI 3 forbids UI calls in the
    global scope when ``@ui.page`` is used. Returns the ``ui.dark_mode``
    element, which is what switches the theme later (``Page.set_theme``):
    our CSS variables hang from Quasar's ``body--dark`` / ``body--light``
    classes, so flipping it repaints the whole page without a reload.
    """
    dark = ui.dark_mode(name == "dark")
    quasar_colors(name)
    ui.add_head_html(HEAD_HTML)
    return dark


def take(input_widget) -> str:
    """Read and clear an "add" field, returning the typed name (stripped)."""
    name = (input_widget.value or "").strip()
    input_widget.value = ""
    return name
