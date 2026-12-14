"""Formula evaluator: answers in its own card, world by world (or facet by facet)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from nicegui import ui

from adapters import evaluate_state, keypad_groups
from theme import FORMULA_HELP, card, chip, formula_keypad, formula_keypad_html, panel_head, pre

if TYPE_CHECKING:
    from views.page import Page


class FormulasView:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.input = None
        self.keypad = None
        self.help = None
        self.out = None

    def build(self) -> None:
        # ``formula-scope`` / ``formula-input``: what the keypad's keys type
        # into (see theme.formula_keypad).
        with card("formula-scope"):
            panel_head("Evaluate formula")
            self.input = ui.input(
                "formula", placeholder="B_a p & ~K_a p",
            ).props("dense outlined input-class=font-mono").classes("w-full formula-input")
            self.keypad = formula_keypad(keypad_groups([]))
            self.help = ui.markdown(FORMULA_HELP["kb"]).classes("text-xs muted")
            ui.button("Evaluate", icon="calculate", on_click=lambda: self.evaluate()) \
                .props("outline dense")
            self.input.on("keydown.enter", lambda: self.evaluate())
            self.out = ui.column().classes("w-full gap-2")

    def set_help(self, kind: str) -> None:
        self.help.set_content(FORMULA_HELP[kind])

    def paint(self) -> None:
        """The keypad's modal keys follow the active model: one ``K_a`` / ``B_a``
        per agent, and only the operators its kind has."""
        state = self.page.state
        self.keypad.set_content(
            formula_keypad_html(keypad_groups(list(state["agents"]), state["kind"])))

    def clear(self) -> None:
        self.out.clear()

    def evaluate(self) -> None:
        page = self.page
        self.out.clear()
        simplicial = page.state["kind"] == "simplicial"
        try:
            rows = evaluate_state(page.state, self.input.value or "")
        except ValueError as exc:
            with self.out:
                pre(str(exc), classes="bad-text text-xs")
            return
        holds = sum(1 for _, ok in rows if ok)
        with self.out:
            with ui.row().classes("gap-1"):
                for world, ok in rows:
                    chip(world, "ok" if ok else "bad", icon="check" if ok else "close")
            unit = "facets" if simplicial else "worlds"
            ui.label(
                f"Valid in the model (holds in every facet)." if simplicial and holds == len(rows)
                else "Valid in the model (holds in every world)." if holds == len(rows)
                else f"Holds in {holds} of {len(rows)} {unit}."
            ).classes("text-xs muted")
