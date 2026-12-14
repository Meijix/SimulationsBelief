"""Actions: editor + "apply to the active model".

Actions are workspace-level; each result opens as a read-only document. An
action is written in one of two forms, chosen when it is created:

* as a COMPLEX of events, mirroring the complex editor: an event is a facet
  of action nodes (one per agent), pre/post conditions are vertex atoms on
  those nodes, and each event lists the agents whose ``S_{a,A}`` contains it,
  as a facet lists its ``S_a``;
* as a KRIPKE action model (thesis Def. 4.4), mirroring the relational
  editor: events are worlds with one precondition formula and a postcondition
  each, and every agent groups the events it cannot tell apart into classes.

Both go through the same products: the "update kind" select chooses one
(``adapters.UPDATE_KINDS``; thesis ch. 4, docs/05 and docs/13), a Kripke
action is translated to its complex first, and what the product reports
shows on the result's read-only banner.
"""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING

from nicegui import ui

from adapters import (
    ACTION_EXAMPLES,
    ACTION_MODES,
    DEFAULT_MODE,
    RESERVED_NAMES,
    UPDATE_HELP,
    UPDATE_KINDS,
    action_node_names,
    action_problems,
    agent_color_map,
    apply_action,
    blank_kripke_action,
    describe_action,
    describe_action_kripke,
    event_belief,
    is_kripke,
    keypad_groups,
    preview_action,
)
from theme import add_field, card, figure_img, formula_keypad, panel_head, pre, take
from views.live_figure import LiveFigure

if TYPE_CHECKING:
    from views.page import Page


class ActionsView:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.box = None
        self._fig_box = None        # the live drawing of the action
        self._status_box = None     # the verdict on the action (paint_status)
        self.live = LiveFigure(page, "action", size=32)

    def build(self) -> None:
        with card():
            panel_head("Actions")
            self.box = ui.column().classes("w-full gap-2")

    # ---- the list of actions ----------------------------------------------- #
    def add_action(self) -> None:
        self.page.ws.add_action(self.page.state["agents"])
        self.paint()

    def add_kripke_action(self) -> None:
        ws = self.page.ws
        ws.add_action_spec(blank_kripke_action(self.page.state["agents"],
                                               f"action {len(ws.actions) + 1}"))
        self.paint()

    def remove_action(self, index: int) -> None:
        self.page.ws.remove_action(index)
        self.paint()

    def select_action(self, index: int) -> None:
        self.page.ws.select_action(index)
        self.paint()

    def load_example(self, key: str) -> None:
        spec = copy.deepcopy(ACTION_EXAMPLES[key]["spec"])
        # The example names agents a/b; an action over other agents needs
        # its own nodes, so the isolated table is re-keyed to the model's.
        spec["isolated"] = {a: spec["isolated"].get(a, []) for a in self.page.state["agents"]}
        if is_kripke(spec):
            spec["classes"] = {a: spec["classes"].get(a, []) for a in self.page.state["agents"]}
        self.page.ws.add_action_spec(spec)
        self.paint()

    # ---- editing the selected spec ----------------------------------------- #
    def add_event(self, spec: dict) -> None:
        taken = {e["name"] for e in spec["events"]}
        n = len(spec["events"]) + 1
        while f"e{n}" in taken:
            n += 1
        spec["events"].append({"name": f"e{n}",
                               "nodes": {a: "" for a in self.page.state["agents"]},
                               "belief": list(self.page.state["agents"])})
        self.paint()

    def remove_event(self, spec: dict, index: int) -> None:
        spec["events"].pop(index)
        self.paint()

    def add_isolated(self, spec: dict, agent: str, widget) -> None:
        name = take(widget)
        if not name:
            return
        if name in action_node_names(spec):
            ui.notify(f"action node '{name}' already exists", type="warning")
            return
        spec.setdefault("isolated", {}).setdefault(agent, []).append(name)
        self.paint()

    def remove_isolated(self, spec: dict, agent: str, name: str) -> None:
        spec["isolated"][agent].remove(name)
        self.paint()

    def add_atom(self, spec: dict, widget) -> None:
        name = take(widget)
        if not name:
            return
        if name in RESERVED_NAMES:
            ui.notify(f"'{name}' is a formula constant, not an atom name", type="warning")
            return
        for table in ("pre", "post"):
            spec.setdefault(table, {}).setdefault(name, {"true": [], "false": []})
        self.paint()

    def remove_atom(self, spec: dict, name: str) -> None:
        for table in ("pre", "post"):
            spec.get(table, {}).pop(name, None)
        self.paint()

    def set_pre_formula(self, spec: dict, node: str, text: str) -> None:
        table = spec.setdefault("pre_formula", {})
        if text.strip():
            table[node] = text.strip()
        else:
            table.pop(node, None)
        self.refresh_preview(spec)

    # ---- editing a Kripke action model ------------------------------------- #
    def add_kripke_event(self, spec: dict) -> None:
        taken = {e["name"] for e in spec["events"]}
        n = len(spec["events"]) + 1
        while f"e{n}" in taken:
            n += 1
        spec["events"].append({"name": f"e{n}", "pre": "", "post": "",
                               "belief": list(self.page.state["agents"])})
        self.paint()

    def remove_kripke_event(self, spec: dict, index: int) -> None:
        name = spec["events"].pop(index)["name"]
        if not any(e["name"] == name for e in spec["events"]):
            for classes in spec.get("classes", {}).values():
                for cls in classes:
                    if name in cls:
                        cls.remove(name)
        self.paint()

    def rename_kripke_event(self, spec: dict, ev: dict, new: str) -> None:
        """Rename an event and follow it in every class that lists it, so
        retyping a name does not silently empty the classes."""
        old, new = ev["name"], (new or "").strip()
        ev["name"] = new
        if old and new and not any(e is not ev and e["name"] == old for e in spec["events"]):
            for classes in spec.get("classes", {}).values():
                for cls in classes:
                    cls[:] = [new if e == old else e for e in cls]
        self.refresh_preview(spec)

    def set_kripke_field(self, spec: dict, ev: dict, key: str, value) -> None:
        ev[key] = value
        self.refresh_preview(spec)

    def add_class(self, spec: dict, agent: str) -> None:
        spec.setdefault("classes", {}).setdefault(agent, []).append([])
        self.paint()

    def remove_class(self, spec: dict, agent: str, index: int) -> None:
        spec["classes"][agent].pop(index)
        self.paint()

    def set_class(self, spec: dict, agent: str, index: int, events: list) -> None:
        spec["classes"][agent][index] = list(events)
        self.refresh_preview(spec)
        self.paint_status(spec)

    def _paint_kripke_editor(self, spec: dict, agents: list) -> None:
        """The editor of a Kripke action model: the events with their pre- and
        postconditions, then each agent's classes of indistinguishable events
        (the relational editor's vocabulary, on events instead of worlds)."""
        colors = agent_color_map(agents)
        # ---- events: a precondition formula and a postcondition each -------- #
        # One keypad for all the preconditions (``formula-scope``): a key
        # types into the precondition that has, or last had, the focus.
        with ui.column().classes("w-full gap-2 formula-scope"):
            ui.label("Events (precondition and postcondition of each)").classes("eyebrow mt-1")
            ui.label("An event happens at a world only if its precondition holds there "
                     "(evaluator syntax; empty = always). Its postcondition lists the "
                     "atoms it sets, e.g. P, ~Q.").classes("text-xs muted")
            if spec["events"]:
                formula_keypad(keypad_groups(agents))
            for i, ev in enumerate(spec["events"]):
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    # A rename moves the event in every class, and the class
                    # selects list the names: repaint when the field is left.
                    ui.input("event", value=ev["name"],
                             on_change=lambda e, v=ev: self.rename_kripke_event(spec, v, e.value)) \
                        .props("dense outlined").classes("w-28") \
                        .on("blur", lambda: self.paint())
                    ui.input("precondition", value=ev.get("pre", ""),
                             on_change=lambda e, v=ev:
                                 self.set_kripke_field(spec, v, "pre", e.value or "")) \
                        .props("dense outlined input-class=font-mono") \
                        .classes("grow formula-input") \
                        .on("blur", lambda: self.paint_status(spec))
                    ui.button(icon="delete",
                              on_click=lambda _, k=i: self.remove_kripke_event(spec, k)) \
                        .props("flat dense color=grey")
                with ui.row().classes("w-full items-center gap-2 no-wrap pl-2"):
                    ui.input("sets", placeholder="P, ~Q", value=ev.get("post", ""),
                             on_change=lambda e, v=ev:
                                 self.set_kripke_field(spec, v, "post", e.value or "")) \
                        .props("dense outlined input-class=font-mono").classes("w-40") \
                        .on("blur", lambda: self.paint_status(spec))
                    # Which agents consider the event possible: the belief of
                    # the action (S_{a,A}). The knowledge product ignores it.
                    ui.select(agents, multiple=True, value=event_belief(ev, agents),
                              label="considered possible by",
                              on_change=lambda e, v=ev: (
                                  self.set_kripke_field(spec, v, "belief", list(e.value)),
                                  self.paint_status(spec))) \
                        .props("use-chips dense options-dense").classes("grow")
            ui.button("add event", icon="add", on_click=lambda: self.add_kripke_event(spec)) \
                .props("flat dense")
        # ---- classes: the events each agent cannot tell apart --------------- #
        ui.label("Indistinguishable events, per agent").classes("eyebrow mt-1")
        ui.label("Put in one class the events an agent cannot tell apart; an event in "
                 "no class is told apart from every other.").classes("text-xs muted")
        names = [e["name"] for e in spec["events"] if e["name"]]
        for agent in agents:
            classes = spec.setdefault("classes", {}).setdefault(agent, [])
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                ui.element("span").classes("swatch").style(f"background:{colors[agent]}")
                ui.label(agent).classes("font-mono text-sm")
                ui.element("div").classes("grow")
                ui.button("add class", icon="add",
                          on_click=lambda _, a=agent: self.add_class(spec, a)) \
                    .props("flat dense", remove="color").classes("link-btn")
            for k, cls in enumerate(classes):
                with ui.row().classes("w-full items-center gap-2 no-wrap pl-2"):
                    ui.select(names, multiple=True, value=[e for e in cls if e in names],
                              label="cannot tell apart",
                              on_change=lambda e, a=agent, n=k:
                                  self.set_class(spec, a, n, e.value)) \
                        .props("use-chips dense options-dense").classes("grow")
                    ui.button(icon="delete",
                              on_click=lambda _, a=agent, n=k: self.remove_class(spec, a, n)) \
                        .props("flat dense color=grey")

    def _paint_tail(self, spec: dict) -> None:
        """What closes the editor of either form: the verdict on the action,
        its live drawing, and the button that applies it."""
        # The verdict in a box of its own: a finished formula changes it and
        # nothing else, so leaving a formula field repaints only this.
        # Repainting the whole panel there rebuilt the fields under the
        # user -- the list collapsed and the click on the next field was
        # lost, which made a second formula (typed or keyed in) a chore.
        self._status_box = ui.column().classes("w-full gap-2")
        self.paint_status(spec)
        # The action drawn as it stands, updated after every edit.
        self._fig_box = ui.column().classes("w-full gap-1")
        self.refresh_preview(spec)
        with ui.row().classes("w-full items-center gap-2"):
            ui.button("Apply to the active model", icon="play_arrow",
                      on_click=lambda: self.apply()) \
                .props("unelevated dense color=primary text-color=dark")
            ui.label("The result opens as a read-only model; "
                     "compare it with its input.").classes("text-xs muted")

    def model_atoms(self) -> list:
        """The active model's atom names, so action formulas may mention them."""
        state = self.page.state
        return list(state.get("vatoms") or state.get("atoms") or {})

    # ---- apply ------------------------------------------------------------- #
    def apply(self) -> None:
        """Apply the selected action to the ACTIVE model; the result opens as a document."""
        page, ws = self.page, self.page.ws
        spec = ws.selected_action()
        if spec is None:
            ui.notify("Define (or load) an action first.", type="warning")
            return
        problems = action_problems(spec, page.state["agents"], self.model_atoms())
        if problems:
            ui.notify("The action is not complete: " + problems[0], type="warning")
            return
        try:
            doc_spec = apply_action(page.state, spec, model_name=page.current()["name"])
        except ValueError as exc:
            ui.notify(str(exc).splitlines()[0], type="negative", timeout=6000)
            return
        doc = ws.new_doc(doc_spec["name"], doc_spec["state"], readonly=True,
                         origin=doc_spec["origin"])
        notes = doc_spec["origin"].get("notes") or []
        # Notify BEFORE activating: activating repaints this card, and the
        # button whose click we are handling disappears with it (NiceGUI then
        # has no slot to attach the notification to).
        ui.notify(f"Result opened as “{doc['name']}” (read-only). "
                  + (f"{len(notes)} note(s) from the product under its banner. " if notes else "")
                  + "Compare it with its input model from the bar.", type="positive")
        page.activate(doc["id"])

    # ---- live drawing of the action, like the model preview ---------------- #
    def clear_cache(self) -> None:
        self.live.clear_cache()

    def refresh_preview(self, spec: dict) -> None:
        """Redraw the action as it stands (debounced, cached; see LiveFigure).
        The timer lives in the figure box, which outlives the widget that fired it."""
        if self._fig_box is None:
            return
        payload = [copy.deepcopy(spec), list(self.page.state["agents"])]
        self.live.schedule(self._fig_box, payload,
                           lambda p, key: preview_action(p[0], p[1], key), self._paint)

    def _paint(self, result) -> None:
        if self._fig_box is None:
            return
        self._fig_box.clear()
        with self._fig_box:
            ui.label("Action as defined").classes("eyebrow mt-1")
            if isinstance(result, str):
                ui.label(result).classes("text-xs muted")
            else:
                # Small in the editor column: a click opens it full screen.
                with ui.element("div").classes("w-full fig-frame cursor-pointer") \
                        .on("click", lambda r=result: self.page.results.open_lightbox(
                            r, "Action as defined")):
                    figure_img(result)

    # ---- paint ------------------------------------------------------------- #
    def paint_status(self, spec: dict) -> None:
        """What stops ``spec`` from being an action, or the action in words."""
        if self._status_box is None:
            return
        agents = self.page.state["agents"]
        self._status_box.clear()
        with self._status_box:
            problems = action_problems(spec, agents, self.model_atoms())
            if problems:
                ui.label("Missing: " + "; ".join(problems)).classes("text-xs") \
                    .style("color:var(--p-warn)")
                return
            # The action in the form it was written in, and the other form
            # folded below: a complex of events read as a Kripke action model
            # (thesis Def. 4.4, docs/12 §4: events, their preconditions as one
            # formula each, who confuses which events), or a Kripke action
            # model as the complex the product runs on.
            written, other, title = (
                (describe_action_kripke, describe_action,
                 "as a simplicial action (what the product runs on)")
                if is_kripke(spec) else
                (describe_action, describe_action_kripke, "as a Kripke action model"))
            pre(written(spec, agents, self.model_atoms()))
            with ui.expansion(title).classes("w-full text-xs"):
                try:
                    text = other(spec, agents, self.model_atoms())
                except ValueError as exc:
                    text = str(exc)
                pre(text)

    def paint(self) -> None:
        ws = self.page.ws
        agents = self.page.state["agents"]
        self.box.clear()
        self._status_box = None     # gone with the box; rebuilt below if there is an action
        with self.box:
            # The list: one chip per action, the selected one in the accent.
            with ui.row().classes("w-full items-center gap-2"):
                for i, a in enumerate(ws.actions):
                    sel = i == ws.action
                    ui.chip(a.get("name") or f"action {i + 1}", icon="bolt", removable=True,
                            color="var(--p-accent)" if sel else "var(--p-chip)",
                            text_color="var(--p-on-accent)" if sel else "var(--p-ink)",
                            on_click=lambda _, k=i: self.select_action(k),
                            on_value_change=lambda e, k=i: self.remove_action(k))
            with ui.row().classes("w-full no-wrap items-center gap-2"):
                ui.select({k: v["label"] for k, v in ACTION_EXAMPLES.items()}, value=None,
                          label="load example action",
                          on_change=lambda e: e.value and self.load_example(e.value)) \
                    .props("dense outlined options-dense").classes("grow")
            # The two forms an action can be written in (see the module docstring).
            with ui.row().classes("w-full items-center gap-2"):
                ui.label("New action:").classes("text-xs muted")
                ui.button("as a complex", icon="change_history",
                          on_click=lambda: self.add_action()) \
                    .props("flat dense", remove="color").classes("link-btn")
                ui.button("as a Kripke model", icon="hub",
                          on_click=lambda: self.add_kripke_action()) \
                    .props("flat dense", remove="color").classes("link-btn")
            spec = ws.selected_action()
            if spec is None:
                ui.label("An action is a set of EVENTS, applied to the active model; the "
                         "result opens as a new model. Write it as a complex (in each "
                         "event one action node per agent; nodes require and set atoms) "
                         "or as a Kripke action model (each event has a precondition "
                         "formula and a postcondition; each agent groups the events it "
                         "cannot tell apart)."
                         ).classes("text-xs muted")
                return
            if not agents:
                ui.label("Add agents to the active model: events carry one node "
                         "per agent.").classes("text-xs muted")
                return
            # ---- name, update kind, compatibility mode ---------------------- #
            ui.input("action name", value=spec.get("name", ""),
                     on_change=lambda e: spec.__setitem__("name", e.value)) \
                .props("dense outlined").classes("w-full") \
                .on("blur", lambda: self.paint())
            def set_update(value: str) -> None:
                spec["update"] = value
                self.paint()      # the help line below follows the choice

            ui.select({k: v[0] for k, v in UPDATE_KINDS.items()},
                      value=spec.get("update", "knowledge"), label="update kind",
                      on_change=lambda e: set_update(e.value)) \
                .props("dense outlined options-dense").classes("w-full")
            ui.label(UPDATE_HELP.get(spec.get("update", "knowledge"), "")) \
                .classes("text-xs muted")
            if is_kripke(spec):
                # No compatibility mode here: the precondition is a formula on
                # the event, there are no node literals to pair with vertices.
                self._paint_kripke_editor(spec, agents)
                self._paint_tail(spec)
                return
            ui.select(ACTION_MODES, value=int(spec.get("mode", DEFAULT_MODE)),
                      label="vertex / action-node compatibility",
                      on_change=lambda e: spec.__setitem__("mode", int(e.value))) \
                .props("dense outlined options-dense").classes("w-full")
            # ---- events: one action node per agent (UCF, like facets) ------ #
            ui.label("Events (one action node per agent)").classes("eyebrow mt-1")
            colors = agent_color_map(agents)
            for i, ev in enumerate(spec["events"]):
                with ui.row().classes("w-full items-center gap-2 no-wrap"):
                    ui.input("event", value=ev["name"],
                             on_change=lambda e, v=ev: (v.__setitem__("name", e.value),
                                                        self.refresh_preview(spec))) \
                        .props("dense outlined").classes("w-24")
                    for agent in agents:
                        ui.input(agent, value=ev["nodes"].get(agent, ""),
                                 on_change=lambda e, v=ev, a=agent:
                                     v["nodes"].__setitem__(a, (e.value or "").strip())) \
                            .props("dense outlined").classes("grow min-w-[64px]") \
                            .style(f"border-bottom:2px solid {colors[agent]}") \
                            .on("blur", lambda: self.paint())
                    ui.button(icon="delete", on_click=lambda _, k=i: self.remove_event(spec, k)) \
                        .props("flat dense color=grey")
                # Which agents consider the event possible (S_{a,A}), the way
                # a facet of the complex editor lists its S_a. The belief and
                # revision products read it; the knowledge product ignores it.
                with ui.row().classes("w-full items-center gap-2 no-wrap pl-2"):
                    ui.select(agents, multiple=True, value=event_belief(ev, agents),
                              label="considered possible by (S_{a,A})",
                              on_change=lambda e, v=ev: (v.__setitem__("belief", list(e.value)),
                                                         self.refresh_preview(spec))) \
                        .props("use-chips dense options-dense").classes("grow")
            ui.button("add event", icon="add", on_click=lambda: self.add_event(spec)) \
                .props("flat dense")
            # ---- isolated action nodes (in no event) ------------------------ #
            with ui.expansion("isolated action nodes (in no event)") \
                    .classes("w-full text-xs"):
                for agent in agents:
                    add_field(f"new node for {agent}",
                              lambda w, a=agent: self.add_isolated(spec, a, w))
                    with ui.row().classes("w-full gap-2"):
                        for name in spec.get("isolated", {}).get(agent, []):
                            ui.chip(name, removable=True, color=colors[agent],
                                    text_color="white",
                                    on_value_change=lambda e, a=agent, n=name:
                                        self.remove_isolated(spec, a, n))
            # ---- pre / post conditions: vertex atoms on action nodes -------- #
            ui.label("Preconditions and postconditions (atoms on action nodes)") \
                .classes("eyebrow mt-1")
            nodes = action_node_names(spec)
            add_field("atom (e.g. one of the model's)", lambda w: self.add_atom(spec, w))
            atoms = sorted(set(spec.get("pre", {})) | set(spec.get("post", {})))
            for atom in atoms:
                for table, label in (("pre", "requires"), ("post", "sets")):
                    cond = spec.setdefault(table, {}).setdefault(atom, {"true": [], "false": []})
                    with ui.row().classes("w-full no-wrap items-center gap-2"):
                        ui.label(f"{atom} · {label}").classes("font-mono text-xs w-20")
                        ui.select(nodes, multiple=True, value=cond["true"], label="true",
                                  on_change=lambda e, c=cond: (c.__setitem__("true", list(e.value)),
                                                               self.refresh_preview(spec))) \
                            .props("use-chips dense").classes("grow")
                        ui.select(nodes, multiple=True, value=cond["false"], label="false",
                                  on_change=lambda e, c=cond: (c.__setitem__("false", list(e.value)),
                                                               self.refresh_preview(spec))) \
                            .props("use-chips dense").classes("grow")
                        if table == "pre":
                            ui.button(icon="delete",
                                      on_click=lambda _, n=atom: self.remove_atom(spec, n)) \
                                .props("flat dense color=grey")
            # ---- modal preconditions: one formula per action node ----------- #
            # Same syntax as the formula evaluator (K_a, B_a, ~, &, |, ->);
            # required at the input world (see simplicial_actions' docstring).
            with ui.expansion("modal preconditions (optional): a formula per action node") \
                    .classes("w-full text-xs formula-scope"):
                ui.label("Evaluator syntax: K_a P, B_b ~P, P & Q, P -> Q, top, bot. The event "
                         "happens at an input world only if the formula holds there.") \
                    .classes("text-xs muted")
                # One keypad for all the rows: a key types into the field that
                # has (or last had) the focus. Both operators are offered --
                # the action is workspace-level, not tied to one model's kind.
                formula_keypad(keypad_groups(agents))
                for node in nodes:
                    with ui.row().classes("w-full no-wrap items-center gap-2"):
                        ui.label(node).classes("font-mono text-xs w-20")
                        # No floating label: the node name at the left is the
                        # label, and in this small-type list a second one sat
                        # on top of the formula.
                        ui.input(placeholder="precondition, e.g. K_a P",
                                 value=(spec.get("pre_formula") or {}).get(node, ""),
                                 on_change=lambda e, n=node: self.set_pre_formula(spec, n, e.value or "")) \
                            .props("dense outlined input-class=font-mono") \
                            .classes("grow formula-input") \
                            .on("blur", lambda: self.paint_status(spec))
            self._paint_tail(spec)
