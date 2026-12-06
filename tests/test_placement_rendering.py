"""Exercise the geometry consumers with real Tk cards (no game required)."""
from types import SimpleNamespace
import tkinter as tk

import pytest

from reeve.cards import CardStack
from reeve.build_panel import BuildPanel, row_height
from reeve.placement import place, stack, defaults


@pytest.fixture
def root(monkeypatch):
    import sys
    if sys.platform != 'win32':
        # Linux Tk cannot configure a Windows color key. Ignore only that
        # option; window sizes, positions, painters and animation are real.
        original = tk.Wm.wm_attributes
        def attributes(self, *args, **kwargs):
            if args and args[0] == '-transparentcolor':
                return ''
            return original(self, *args, **kwargs)
        monkeypatch.setattr(tk.Wm, 'wm_attributes', attributes)
        monkeypatch.setattr(tk.Wm, 'attributes', attributes)
    try:
        r = tk.Tk()
    except tk.TclError:
        pytest.skip('no display')
    r.withdraw()
    yield r
    r.destroy()


def box(c, x, y, X, Y, radius, fill):
    return c.create_rectangle(x, y, X, Y, fill=fill, outline='')


def test_cards_consume_live_layout_and_jump_without_unsafe_motion(root):
    def paint(c, alert, x, y):
        c.create_rectangle(x, y, x+100, y+30, fill='red')
        return x+100, y+30
    cards = CardStack(root, '#010203', lambda w: 0, paint)
    cards.effects = {'enter': 'none', 'move': 'slide', 'exit': 'slide'}
    value = defaults('alerts')
    cards.layout = lambda sizes: stack((1920,1080), sizes, value, 1).rects
    alerts = [SimpleNamespace(id=i, severity='warn', text=i) for i in ('a','b')]
    cards.update(alerts, (-32000,-32000), 16, 173, 6, None, 'look')
    assert [(c.x,c.y,c.w,c.h) for c in cards.cards.values()] == [(16,173,101,31),(16,210,101,31)]
    value.update(anchor='bottom-center', x=10, y=-5)
    cards.update(alerts, (-32000,-32000), 16, 173, 6, None, 'look')
    expected = stack((1920,1080), [(101,31)]*2, value, 1).rects
    assert [(c.x,c.y,c.w,c.h) for c in cards.cards.values()] == expected
    assert not cards.tweens
    cards.update([], (-32000,-32000), 16, 173, 6, None, 'look')
    assert not cards.cards and not cards.leaving


def test_unadjusted_default_keeps_move_and_exit_effects(root):
    def paint(c, alert, x, y):
        return x+100, y+30
    cards = CardStack(root, '#010203', lambda w: 0, paint)
    cards.effects = {'enter': 'none', 'move': 'slide', 'exit': 'long_fade'}
    cards.layout = lambda sizes: stack((1920,1080), sizes, defaults('alerts'), 1).rects
    cards.safe_motion = True
    alerts = [SimpleNamespace(id=i, severity='warn', text=i) for i in ('a','b')]
    cards.update(alerts, (-32000,-32000), 16, 173, 6, None, 'look')
    cards.update(alerts[1:], (-32000,-32000), 16, 173, 6, None, 'look')
    assert cards.cards['b'].target == 173 and cards.cards['b'].y > 173
    assert cards.leaving and any(prop == 'y' for _,prop in cards.tweens)
    assert any(prop == 'alpha' for _,prop in cards.tweens)
    cards.clear()


def test_build_group_uses_measured_size_and_preserves_row_offsets(root):
    panel = BuildPanel(root, '#010203', lambda w: 0, box)
    panel.set_effects({'enter':'none', 'exit':'none', 'move':'none'})
    step = SimpleNamespace(tips=(), age=1, time=0, targets={}, notes=())
    tracker = SimpleNamespace(finished=False, index=0, build=SimpleNamespace(id='b'),
                              window=lambda: (None,step,None), rally=lambda: 'sheep')
    # Fixed painter dimensions isolate placement from platform font metrics.
    def paint(c, item, x, y):
        is_rally = hasattr(item, 'target')
        w, h = (80,34) if is_rally else (300,100)
        c.create_rectangle(x,y,x+w,y+h,fill='red')
        return x+w,y+h
    panel._paint_card = paint
    panel.stack.paint = panel.rally_stack.paint = paint
    seen = []
    value = {'anchor':'bottom-center','x':0,'y':0}
    def locate(size):
        seen.append(size)
        return place((1920,1080),size,value,1).rect
    panel.placement = locate
    rally_left = panel.update(tracker,(-32000,-32000),1920,16,173,1,{}, controls=True)
    bx,by,bw,bh = panel.bounds
    assert seen == [(301,row_height(1)+5+101)]
    rally = next(iter(panel.rally_stack.cards.values()))
    current = next(iter(panel.stack.cards.values()))
    assert (rally.x,rally.y) == (bx+bw-81,by)
    assert rally_left == rally.x
    assert (current.x,current.y) == (bx,by+row_height(1)+5)
    assert current.y+current.h == by+bh
    panel.placement = lambda size: None
    panel.update(tracker,(-32000,-32000),1920,16,173,1,{}, controls=True)
    assert panel.bounds is None and not panel.stack.cards and not panel.rally_stack.cards
