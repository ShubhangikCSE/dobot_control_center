"""
animations.py
=============
Lightweight animation helpers for CustomTkinter widgets. Tkinter has no
real animation engine, so every effect here is implemented with recursive
`widget.after()` scheduling. All functions are cancel-safe: they check
`widget.winfo_exists()` before each step so a destroyed widget (e.g. from
a page switch) never raises.
"""

from __future__ import annotations

from typing import Callable, Optional

from utils.constants import ANIMATION

_HEX_LEN = 7  # "#RRGGBB"


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        max(0, min(255, int(rgb[0]))),
        max(0, min(255, int(rgb[1]))),
        max(0, min(255, int(rgb[2]))),
    )


def _lerp_color(start: str, end: str, t: float) -> str:
    sr, sg, sb = _hex_to_rgb(start)
    er, eg, eb = _hex_to_rgb(end)
    return _rgb_to_hex((
        sr + (er - sr) * t,
        sg + (eg - sg) * t,
        sb + (eb - sb) * t,
    ))


def animate_color_transition(
    widget,
    start_color: str,
    end_color: str,
    duration_ms: int = ANIMATION.normal,
    steps: int = 12,
    setter: str = "fg_color",
    on_complete: Optional[Callable[[], None]] = None,
) -> None:
    """Smoothly interpolate a CTk widget's color option over `duration_ms`."""
    if not _widget_alive(widget):
        return

    step_delay = max(1, duration_ms // steps)

    def _step(i: int) -> None:
        if not _widget_alive(widget):
            return
        t = i / steps
        color = _lerp_color(start_color, end_color, t)
        try:
            widget.configure(**{setter: color})
        except Exception:
            return
        if i < steps:
            widget.after(step_delay, lambda: _step(i + 1))
        elif on_complete:
            on_complete()

    _step(0)


def pulse_widget(
    widget,
    color_a: str,
    color_b: str,
    interval_ms: int = ANIMATION.pulse_interval,
    setter: str = "fg_color",
    _state: Optional[dict] = None,
) -> Callable[[], None]:
    """
    Continuously pulse a widget between two colors (e.g. a live status dot).
    Returns a `stop()` callable — call it to cancel the pulse loop cleanly.
    """
    state = _state if _state is not None else {"running": True, "toggle": False}

    def _tick() -> None:
        if not state["running"] or not _widget_alive(widget):
            return
        target = color_b if state["toggle"] else color_a
        state["toggle"] = not state["toggle"]
        try:
            widget.configure(**{setter: target})
        except Exception:
            return
        widget.after(interval_ms, _tick)

    _tick()

    def stop() -> None:
        state["running"] = False

    return stop


def fade_in(widget, steps: int = 10, duration_ms: int = ANIMATION.page_transition) -> None:
    """
    Emulate a fade-in for widgets that don't support true alpha by animating
    a placeholder color ramp — used on page transitions for a soft entrance.
    Falls back to a no-op if the widget has no fg_color option.
    """
    if not _widget_alive(widget):
        return
    try:
        end_color = widget.cget("fg_color")
    except Exception:
        return
    animate_color_transition(
        widget,
        start_color="#0D1117",
        end_color=end_color if isinstance(end_color, str) else "#1B232C",
        duration_ms=duration_ms,
        steps=steps,
    )


def animate_value(
    widget,
    start: float,
    end: float,
    duration_ms: int,
    on_update: Callable[[float], None],
    steps: int = 20,
    on_complete: Optional[Callable[[], None]] = None,
) -> None:
    """Animate a numeric value (e.g. a gauge needle or counter) over time."""
    if not _widget_alive(widget):
        return
    step_delay = max(1, duration_ms // steps)

    def _step(i: int) -> None:
        if not _widget_alive(widget):
            return
        t = i / steps
        value = start + (end - start) * t
        on_update(value)
        if i < steps:
            widget.after(step_delay, lambda: _step(i + 1))
        elif on_complete:
            on_complete()

    _step(0)


def _widget_alive(widget) -> bool:
    try:
        return bool(widget.winfo_exists())
    except Exception:
        return False
