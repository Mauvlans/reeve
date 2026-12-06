"""Window-relative overlay geometry, independent of Tk and Win32.

Offsets are signed percentages of the window (positive is right/down).
The default top anchors retain the historical 16%-height start and scaled
16px edge margin. Other anchors align the whole group to the named edge
or center. Bottom alert anchors put the first card at the bottom.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

ANCHORS = tuple(f'{y}-{x}' for y in ('top', 'middle', 'bottom') for x in ('left', 'center', 'right'))
Rect = tuple[int, int, int, int]


def defaults(group: str) -> dict:
    return {'anchor': 'top-left' if group == 'alerts' else 'top-right', 'x': 0, 'y': 0}


def normalize(value: dict | None, group: str = 'alerts') -> dict:
    value = value if isinstance(value, dict) else {}
    out = defaults(group)
    if value.get('anchor') in ANCHORS:
        out['anchor'] = value['anchor']
    for key in ('x', 'y'):
        try:
            n = float(value.get(key, 0))
            out[key] = max(-100, min(100, n)) if isfinite(n) else 0
        except (TypeError, ValueError):
            pass
    return out


def settings(config: dict, group: str) -> dict:
    return normalize(((config.get('overlay') or {}).get('placement') or {}).get(group), group)


def overlaps(a: Rect, b: Rect, gap: int = 0) -> bool:
    x, y, w, h = a
    X, Y, W, H = b
    return x < X + W + gap and X < x + w + gap and y < Y + H + gap and Y < y + h + gap


@dataclass(frozen=True)
class Placement:
    rect: Rect | None
    adjusted: bool


@dataclass(frozen=True)
class StackPlacement:
    rects: list[Rect]
    adjusted: bool


def desired(window: tuple[int, int], size: tuple[int, int], value: dict, k: float) -> Rect:
    W, H = window
    w, h = size
    vertical, horizontal = value['anchor'].split('-')
    margin = round(16 * k)
    x = {'left': margin, 'center': round((W-w)/2), 'right': W-margin-w}[horizontal]
    y = {'top': round(H * .16), 'middle': round((H-h)/2), 'bottom': H-margin-h}[vertical]
    return x + round(W*value['x']/100), y + round(H*value['y']/100), w, h


def place(window: tuple[int, int], size: tuple[int, int], value: dict, k: float,
          obstacles: list[Rect] | tuple = ()) -> Placement:
    """Nearest safe rectangle, or None when no rectangle of this size fits.

    Candidate coordinates are the requested/clamped coordinates and every
    obstacle edge. Their Cartesian product covers all free rectangular cells;
    squared distance chooses the smallest shift deterministically.
    """
    value = normalize(value)
    W, H = window
    w, h = size
    want = desired(window, size, value, k)
    if w > W or h > H or w <= 0 or h <= 0:
        return Placement(None, True)
    gap = max(1, round(6*k))
    clamp_x = lambda x: max(0, min(W-w, x))
    clamp_y = lambda y: max(0, min(H-h, y))
    xs, ys = {clamp_x(want[0]), 0, W-w}, {clamp_y(want[1]), 0, H-h}
    for x, y, ow, oh in obstacles:
        xs.update((clamp_x(x-w-gap), clamp_x(x+ow+gap)))
        ys.update((clamp_y(y-h-gap), clamp_y(y+oh+gap)))
    safe = [(x, y, w, h) for x in xs for y in ys
            if not any(overlaps((x, y, w, h), r, gap) for r in obstacles)]
    if not safe:
        return Placement(None, True)
    result = min(safe, key=lambda r: ((r[0]-want[0])**2 + (r[1]-want[1])**2, r[1], r[0]))
    return Placement(result, result != want)


def stack(window: tuple[int, int], sizes: list[tuple[int, int]], value: dict, k: float,
          obstacles: list[Rect] | tuple = (), capture_rects=None) -> StackPlacement:
    """Place a contiguous alert stack; drop trailing cards if it cannot fit.

    Default placement preserves the old cutoff above the bottom-left capture
    rather than moving a long default stack into the middle of the game.
    """
    value = normalize(value)
    count, gap = len(sizes), round(6*k)
    if value == defaults('alerts'):
        x, y, _, _ = desired(window, (1, 1), value, k)
        captures = obstacles if capture_rects is None else capture_rects
        limit = min((ry for rx, ry, rw, rh in captures if rx < x+1), default=window[1]+gap)
        # Count from actual heights, not an assumed uniform alert height.
        n, end = 0, y
        for w, h in sizes:
            if end+h > limit-gap:
                break
            n, end = n+1, end+h+gap
        sizes = sizes[:n]
    original = count
    while sizes:
        width = max(w for w, h in sizes)
        height = sum(h for w, h in sizes) + gap*(len(sizes)-1)
        result = place(window, (width, height), value, k, obstacles)
        if result.rect:
            x, y, _, _ = result.rect
            rects = []
            up = value['anchor'].startswith('bottom')
            cursor = y+height if up else y
            for w, h in sizes:
                cy = cursor-h if up else cursor
                horizontal = value['anchor'].split('-')[1]
                cx = x + (width-w if horizontal == 'right' else round((width-w)/2) if horizontal == 'center' else 0)
                rects.append((cx, cy, w, h))
                cursor += -(h+gap) if up else h+gap
            return StackPlacement(rects, result.adjusted or len(sizes) != original)
        sizes = sizes[:-1]
    return StackPlacement([], bool(original))
