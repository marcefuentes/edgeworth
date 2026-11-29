"""Shared typography: Roboto Mono."""

from __future__ import annotations

from pathlib import Path

import manimpango
from manim import DOWN, Dot, LEFT, Text, UL

_FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"
FONT = "Roboto Mono"

for _ttf in (_FONTS_DIR / "RobotoMono-Regular.ttf", _FONTS_DIR / "RobotoMono-Medium.ttf"):
    if _ttf.exists():
        manimpango.register_font(str(_ttf))

AXIS_TITLE_SIZE = 26
AXIS_NUMBER_SIZE = 24
NAME_SIZE = 32
NAME_STACK_BUFF = 0.12
DOT_COLOR = "#76FF03"
# Layering: ICs (0) < budget/PPF < allocation dot.
BUDGET_Z_INDEX = 5
DOT_Z_INDEX = 10


def allocation_dot(point, *, radius: float = 0.1) -> Dot:
    """Green allocation marker; always drawn above ICs and contract curves."""
    return Dot(point, color=DOT_COLOR, radius=radius).set_z_index(DOT_Z_INDEX)
# Multiples of u_opt; stop at the optimum (never above).
IC_LEVEL_FACTORS = (0.35, 0.55, 0.75, 0.90, 1.0)
# Resting IC-family greys stay in a darker band so a lit curve can pop to full light.
IC_FAMILY_GREY_MAX = 0.55
# Blend of agent axis color into IC greys — readable teal vs gold, still mostly grey.
IC_AXIS_TINT = 0.38


def _hex_rgb(color: str) -> tuple[int, int, int]:
    h = color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def grey_for_level(t: float) -> str:
    """t in [0, 1]: 0 = dark grey, 1 = light grey (IC family)."""
    t = max(0.0, min(1.0, t))
    c = int(70 + t * (210 - 70))
    return f"#{c:02x}{c:02x}{c:02x}"


def grey_for_ic_family(t: float) -> str:
    """Resting indifference-curve family (darker than a green-dot highlight)."""
    return grey_for_level(max(0.0, min(1.0, t)) * IC_FAMILY_GREY_MAX)


def ic_color(t: float, tint: str, *, amount: float = IC_AXIS_TINT) -> str:
    """IC stroke: grey ladder with a very slight tint of the agent axis color."""
    gr, gg, gb = _hex_rgb(grey_for_level(t))
    tr, tg, tb = _hex_rgb(tint)
    a = max(0.0, min(1.0, amount))
    r = int(round(gr * (1.0 - a) + tr * a))
    g = int(round(gg * (1.0 - a) + tg * a))
    b = int(round(gb * (1.0 - a) + tb * a))
    return f"#{r:02x}{g:02x}{b:02x}"


def ic_color_family(t: float, tint: str, *, amount: float = IC_AXIS_TINT) -> str:
    """Resting IC-family stroke with a slight agent tint."""
    return ic_color(
        max(0.0, min(1.0, t)) * IC_FAMILY_GREY_MAX, tint, amount=amount
    )


def mono(
    text: str,
    *,
    font_size: int = 24,
    color=None,
    **kwargs,
) -> Text:
    kw = {"font": FONT, "font_size": font_size, **kwargs}
    if color is not None:
        kw["color"] = color
    return Text(text, **kw)


def person_name(name: str, color=None) -> Text:
    label = mono(name, font_size=NAME_SIZE, color=color)
    label.to_corner(UL, buff=0.35)
    return label


def person_name_stacked(name: str, color=None, *, under=None) -> Text:
    """Second UL name (box-stage agent B): stacked under the primary name slot."""
    label = mono(name, font_size=NAME_SIZE, color=color)
    anchor = under if under is not None else person_name("Ag", color=color)
    label.next_to(anchor, DOWN, aligned_edge=LEFT, buff=NAME_STACK_BUFF)
    return label
