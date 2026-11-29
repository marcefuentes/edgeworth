"""Autarky map beats used by the full narrative."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from manim import (
    FadeIn,
    FadeOut,
    ReplacementTransform,
    Scene,
    ValueTracker,
    VGroup,
    Write,
    always_redraw,
    linear,
)

from geometry import EPS, ppf_point, utility
from layout import chart_size, pin_sw
from mobjects import LabeledAxes
from style import (
    BUDGET_Z_INDEX,
    DOT_Z_INDEX,
    IC_LEVEL_FACTORS,
    allocation_dot,
    ic_color,
    ic_color_family,
    person_name,
    person_name_stacked,
)


PPF_COLOR = "#43A047"
AUTARKY_AXIS_X_MAX = 8.0
AUTARKY_AXIS_Y_MAX = 6.0


def _make_autarky_axes(eco, color) -> LabeledAxes:
    width, height = chart_size(AUTARKY_AXIS_X_MAX, AUTARKY_AXIS_Y_MAX)
    axes = LabeledAxes(
        AUTARKY_AXIS_X_MAX,
        AUTARKY_AXIS_Y_MAX,
        eco.good_x,
        eco.good_y,
        width=width,
        height=height,
        color=color,
    )
    return pin_sw(axes, axes.c2p(0, 0))


class _PersonStageMap(Scene):
    """Shared map helpers for ``FullNarrative`` (no standalone map scenes)."""

    def _agent_name(self, agent, *, stacked: bool = False):
        """Primary UL name, or stacked agent-B slot (matches box stages)."""
        if stacked:
            return person_name_stacked(agent.name, color=agent.color)
        return person_name(agent.name, color=agent.color)

    def _recolor_map_frame(
        self,
        axes,
        name,
        agent,
        *,
        stacked: bool = False,
        ic_family=None,
        ic_levels=None,
    ):
        """Swap person name + axis chrome; retint any IC family to the new agent."""
        new_name = self._agent_name(agent, stacked=stacked)
        axes.color = agent.color
        # Crossfade names (no letter-morph) in the same play as chrome + IC retint.
        new_name.set_opacity(0)
        self.add(new_name)
        anims = [
            name.animate.set_opacity(0),
            new_name.animate.set_opacity(1),
            axes.animate.set_color(agent.color),
        ]
        if ic_family is not None and ic_levels is not None:
            u_lo, u_hi = ic_levels[0], ic_levels[-1]
            for i, curve in enumerate(ic_family):
                t = 0.0 if u_hi <= u_lo else (ic_levels[i] - u_lo) / (u_hi - u_lo)
                anims.append(
                    curve.animate.set_stroke(color=ic_color_family(t, agent.color))
                )
        self.play(*anims, run_time=0.7)
        self.remove(name)
        return new_name

    def _play_ppf_optimum(
        self,
        axes,
        agent,
        optimum,
        eco,
        *,
        existing_budget=None,
        existing_dot=None,
        existing_ic=None,
        existing_cursors=None,
        ic_family=None,
        ic_levels=None,
    ):
        """PPF + green dot, then ICs, then settle.

        ``existing_budget``: if set, keep that line (already morphed to this
        agent's PPF) and only introduce the cursors.
        ``existing_dot``: reuse the same green dot (move it; never fade it out).
        ``existing_ic``: IC already through the start bundle (e.g. after a
        handoff); faded when the live IC pass begins.
        ``existing_cursors``: axis ticks already on the start bundle; swapped for
        live cursors that follow the green dot (never a gap without ticks).
        ``ic_family`` / ``ic_levels``: first complete B&F keeps the family and
        lightens the highest curve the dot reaches; then a second B&F runs with
        a single live IC (family fades as that pass starts), then settle.
        """
        u_opt = utility(*optimum, eco.alpha)
        t_lo, t_hi = 0.08, 0.92
        t_opt = max(t_lo, min(t_hi, optimum[0] / agent.a_x if agent.a_x else t_lo))
        tracker = ValueTracker(t_lo)
        use_family = ic_family is not None and ic_levels is not None

        def _bundle():
            return ppf_point(agent.a_x, agent.a_y, tracker.get_value())

        def _u():
            return utility(*_bundle(), eco.alpha)

        def _ic_color():
            u_corner = utility(*ppf_point(agent.a_x, agent.a_y, t_lo), eco.alpha)
            u = _u()
            t = 0.0 if u_opt <= u_corner else (u - u_corner) / (u_opt - u_corner + 1e-9)
            return ic_color(max(0.0, min(1.0, t)), agent.color)

        def _highlight_family(_mob=None):
            u = _u()
            active = 0
            for i, ui in enumerate(ic_levels):
                if ui <= u + 1e-9:
                    active = i
            u_lo_f, u_hi_f = ic_levels[0], ic_levels[-1]
            for i, curve in enumerate(ic_family):
                t = 0.0 if u_hi_f <= u_lo_f else (ic_levels[i] - u_lo_f) / (u_hi_f - u_lo_f)
                if i == active:
                    # Full light — family resting colors stay darker so this pops.
                    curve.set_stroke(color=ic_color(1.0, agent.color), width=3.5)
                else:
                    curve.set_stroke(color=ic_color_family(t, agent.color), width=3)

        budget = (
            existing_budget
            if existing_budget is not None
            else axes.ppf_line(agent.a_x, agent.a_y, color=PPF_COLOR)
        )
        start = axes.c2p(*_bundle())
        if existing_dot is None:
            dot = allocation_dot(start)
            new_dot = True
        else:
            dot = existing_dot
            dot.set_z_index(DOT_Z_INDEX)
            new_dot = False
        # Cursor ticks match axis chrome (agent color) and always follow the dot.
        axes.color = agent.color
        cursors = always_redraw(
            lambda: axes.cursor_ticks(*_bundle(), agent.color)
        )
        intro = []
        if existing_budget is None:
            intro.append(Write(budget))
        if new_dot:
            intro.append(FadeIn(dot))
        else:
            intro.append(dot.animate.move_to(start))
        if existing_cursors is not None:
            self.remove(existing_cursors)
            self.add(cursors)
        else:
            intro.append(FadeIn(cursors))
        if intro:
            self.play(*intro)
        self.bring_to_front(budget, cursors, dot)

        dot.add_updater(lambda m: m.move_to(axes.c2p(*_bundle())))

        if use_family:
            # First complete B&F: family stays up; dot lights the highest curve reached.
            _highlight_family()
            ic_family.add_updater(_highlight_family)
            self.bring_to_front(ic_family, budget, cursors, dot)
            self.play(tracker.animate.set_value(t_hi), run_time=2.0, rate_func=linear)
            self.play(tracker.animate.set_value(t_lo), run_time=2.0, rate_func=linear)
            ic_family.clear_updaters()

        # Second complete B&F with a single live IC, then settle.
        live_ic = always_redraw(
            lambda: axes.plot_ic(_u(), eco.alpha, _ic_color(), stroke_width=3)
        )
        self.add(live_ic)
        self.bring_to_front(live_ic, budget, cursors, dot)
        first = [tracker.animate.set_value(t_hi)]
        if use_family:
            first.append(FadeOut(ic_family))
        if existing_ic is not None:
            first.append(FadeOut(existing_ic))
        self.play(*first, run_time=2.0, rate_func=linear)
        self.play(tracker.animate.set_value(t_lo), run_time=2.0, rate_func=linear)

        self.play(tracker.animate.set_value(t_opt), run_time=1.4, rate_func=linear)

        dot.clear_updaters()
        final_ic = axes.plot_ic(
            u_opt, eco.alpha, ic_color(1.0, agent.color), stroke_width=3.5
        )
        final_cursors = axes.cursor_ticks(*optimum, agent.color)
        self.play(
            FadeOut(live_ic),
            FadeOut(cursors),
            FadeIn(final_ic),
            FadeIn(final_cursors),
            dot.animate.move_to(axes.c2p(*optimum)),
            run_time=0.5,
        )
        self.bring_to_front(final_ic, budget, final_cursors, dot)
        self.wait(2.2)
        return budget, final_ic, dot, final_cursors

    def _construct_paired_autarky_maps(self, eco):
        """Shared prefs: Gonzalo ICs → Iván recolor → Gonzalo PPF (family lit) → Iván.

        Returns map leftovers used to morph into the autarky Edgeworth box.
        """
        agent_a = eco.agent("a")
        agent_b = eco.agent("b")
        stage = eco.stage("autarky")
        opt_a, opt_b = stage.produce_a, stage.produce_b

        name = person_name(agent_a.name, color=agent_a.color)
        axes = _make_autarky_axes(eco, agent_a.color)
        self.play(FadeIn(name), FadeIn(axes))

        # --- 1) Gonzalo IC family ---
        u_opt_a = utility(*opt_a, eco.alpha)
        u_levels = [u_opt_a * f for f in IC_LEVEL_FACTORS]
        u_lo, u_hi = u_levels[0], u_levels[-1]
        drawn = VGroup()
        for u in u_levels:
            t = (u - u_lo) / (u_hi - u_lo)
            curve = axes.plot_ic(
                u, eco.alpha, ic_color_family(t, agent_a.color), stroke_width=3
            )
            self.play(Write(curve), run_time=0.4)
            drawn.add(curve)
        self.wait(2.5)

        # --- 2) Same ICs under Iván's name/colors (retint family with him) ---
        name = self._recolor_map_frame(
            axes, name, agent_b, stacked=True, ic_family=drawn, ic_levels=u_levels
        )
        self.wait(2.5)

        # --- 3) Back to Gonzalo; PPF with IC family lit by the green dot ---
        name = self._recolor_map_frame(
            axes, name, agent_a, ic_family=drawn, ic_levels=u_levels
        )
        budget_a, final_ic_a, dot, final_cursors_a = self._play_ppf_optimum(
            axes,
            agent_a,
            opt_a,
            eco,
            ic_family=drawn,
            ic_levels=u_levels,
        )

        # --- 4) Morph Gonzalo's PPF → Iván's; move the green dot with a live IC ---
        budget_b = axes.ppf_line(agent_b.a_x, agent_b.a_y, color=PPF_COLOR)
        new_name = self._agent_name(agent_b, stacked=True)
        axes.color = agent_b.color
        start_bundle = opt_a
        end_bundle = ppf_point(agent_b.a_x, agent_b.a_y, 0.08)
        u_lo = utility(*start_bundle, eco.alpha)
        u_hi = utility(*end_bundle, eco.alpha)
        u_min, u_max = min(u_lo, u_hi), max(u_lo, u_hi)
        handoff = ValueTracker(0.0)

        def _handoff_bundle():
            t = handoff.get_value()
            return (
                start_bundle[0] + t * (end_bundle[0] - start_bundle[0]),
                start_bundle[1] + t * (end_bundle[1] - start_bundle[1]),
            )

        def _handoff_ic():
            u = max(utility(*_handoff_bundle(), eco.alpha), EPS)
            # Keep the stroke readable even when utility falls toward Iván's start.
            if u_max <= u_min + 1e-9:
                level = 1.0
            else:
                level = 0.35 + 0.65 * (u - u_min) / (u_max - u_min)
            return axes.plot_ic(
                u, eco.alpha, ic_color(level, agent_b.color), stroke_width=3.5
            )

        live_handoff = always_redraw(_handoff_ic)
        # Cursor ticks track the green dot for the whole handoff (never drop them).
        self.remove(final_cursors_a)
        handoff_cursors = always_redraw(
            lambda: axes.cursor_ticks(*_handoff_bundle(), agent_b.color)
        )
        dot.clear_updaters()
        dot.set_z_index(DOT_Z_INDEX)
        dot.add_updater(lambda m: m.move_to(axes.c2p(*_handoff_bundle())))
        self.add(live_handoff, handoff_cursors)
        self.bring_to_front(live_handoff, budget_a, handoff_cursors, dot)
        new_name.set_opacity(0)
        self.add(new_name)
        self.play(
            FadeOut(final_ic_a),
            name.animate.set_opacity(0),
            new_name.animate.set_opacity(1),
            axes.animate.set_color(agent_b.color),
            ReplacementTransform(budget_a, budget_b),
            handoff.animate.set_value(1.0),
            run_time=1.2,
        )
        self.remove(name)
        dot.clear_updaters()
        dot.move_to(axes.c2p(*end_bundle))
        handoff_ic = axes.plot_ic(
            max(u_hi, EPS),
            eco.alpha,
            ic_color(1.0, agent_b.color),
            stroke_width=3.5,
        )
        # Freeze cursors at the handoff end; Iván's PPF beat reuses them via existing.
        end_cursors = axes.cursor_ticks(*end_bundle, agent_b.color)
        self.add(handoff_ic, end_cursors)
        budget_b.set_z_index(BUDGET_Z_INDEX)
        self.bring_to_front(handoff_ic, budget_b, end_cursors, dot)
        self.remove(live_handoff, handoff_cursors)
        name = new_name
        budget_b, final_ic, final_dot, final_cursors = self._play_ppf_optimum(
            axes,
            agent_b,
            opt_b,
            eco,
            existing_budget=budget_b,
            existing_dot=dot,
            existing_ic=handoff_ic,
            existing_cursors=end_cursors,
        )
        self.wait(0.5)
        return {
            "axes": axes,
            "name": name,
            "budget": budget_b,
            "ic": final_ic,
            "dot": final_dot,
            "cursors": final_cursors,
        }
