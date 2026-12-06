import pytest

from reeve.placement import ANCHORS, defaults, place, stack

SCREENS = [(1920, 1080, 1.5), (2560, 1440, 2.0), (5120, 1440, 1.99)]


def overlaps(a, b):
    x, y, w, h = a
    X, Y, W, H = b
    return x < X + W and X < x + w and y < Y + H and Y < y + h


@pytest.mark.parametrize('width,height,k', SCREENS)
@pytest.mark.parametrize('group', ['alerts', 'build'])
def test_default_equals_old_coordinates(width, height, k, group):
    size = (round(300 * k), round(150 * k))
    from reeve.paths import load_config
    from reeve.placement import settings
    result = place((width, height), size, settings(load_config(), group), k)
    assert result == place((width, height), size, defaults(group), k)
    expected_x = round(16 * k) if group == 'alerts' else width - round(16 * k) - size[0]
    assert result.rect == (expected_x, round(height * .16), *size)
    assert not result.adjusted


@pytest.mark.parametrize('width,height,k', SCREENS)
@pytest.mark.parametrize('anchor', ANCHORS)
def test_all_anchors_clamp_and_avoid_capture_and_other_group(width, height, k, anchor):
    obstacles = [(0, height - round(220*k), round(230*k), round(220*k)),
                 (width//2 - round(90*k), 0, round(180*k), round(130*k))]
    build = place((width, height), (round(300*k), round(300*k)),
                  {'anchor': anchor, 'x': 0, 'y': 0}, k, obstacles)
    assert build.rect is not None
    alerts = stack((width, height), [(round(350*k), round(50*k))]*3,
                   {'anchor': anchor, 'x': 0, 'y': 0}, k, obstacles + [build.rect], capture_rects=obstacles)
    assert len(alerts.rects) == 3
    for rect in [build.rect, *alerts.rects]:
        x, y, w, h = rect
        assert 0 <= x <= width-w and 0 <= y <= height-h
        assert not any(overlaps(rect, o) for o in obstacles)
    assert not any(overlaps(r, build.rect) for r in alerts.rects)
    ys = [r[1] for r in alerts.rects]
    assert ys == sorted(ys, reverse=anchor.startswith('bottom'))


@pytest.mark.parametrize('width,height,k', SCREENS)
@pytest.mark.parametrize('anchor', ANCHORS)
def test_extreme_offsets_are_clamped(width, height, k, anchor):
    result = place((width, height), (400, 200), {'anchor': anchor, 'x': 100, 'y': -100}, k)
    assert result.adjusted
    x, y, w, h = result.rect
    assert 0 <= x <= width-w and 0 <= y <= height-h


def test_default_stack_preserves_old_limit_and_gap():
    result = stack((1920, 1080), [(300, 51)]*20, defaults('alerts'), 1,
                   [(0, 600, 400, 480), (900, 0, 120, 100)])
    assert result.rects == [(16, 173 + i*57, 300, 51) for i in range(7)]
    assert result.adjusted


def test_impossible_placement_hides_instead_of_overlapping():
    assert place((100, 100), (101, 20), defaults('alerts'), 1).rect is None
    assert place((100, 100), (20, 20), defaults('alerts'), 1, [(0, 0, 100, 100)]).rect is None
    assert not stack((100, 100), [(20, 20)], defaults('alerts'), 1, [(0, 0, 100, 100)]).rects


def test_invalid_values_fall_back_and_reject_nonfinite():
    assert place((1920, 1080), (300, 100), {'anchor': 'bogus', 'x': float('nan'), 'y': 'bad'}, 1).rect == (16, 173, 300, 100)


def test_preview_uses_exact_last_calibration_without_guessing_scale(monkeypatch, tmp_path):
    import json
    monkeypatch.setenv('REEVE_HOME', str(tmp_path))
    from reeve.hub import HubApi
    context = {'window': [5120, 1440], 'scale': 1.987654, 'capture': [[0, 1000, 500, 440], [2500, 0, 120, 200]],
               'build_size': [600, 700], 'alert_sizes': [[650, 100], [400, 100]], 'adjusted': True}
    (tmp_path / 'overlay-placement.json').write_text(json.dumps(context))
    result = HubApi().placement_preview()
    assert result['calibrated']
    assert result['capture'] == context['capture']
    assert result['live_adjusted']
    assert result['build'][2:] == (600, 700)


def test_hub_round_trip_and_preview(monkeypatch, tmp_path):
    monkeypatch.setenv('REEVE_HOME', str(tmp_path))
    from reeve.hub import HubApi
    api = HubApi()
    api.set_overlay_placement('alerts', {'anchor': 'middle-center', 'x': -10, 'y': 5})
    from reeve.paths import load_config
    assert load_config()['overlay']['placement']['alerts'] == {'anchor': 'middle-center', 'x': -10, 'y': 5}
    preview = api.placement_preview(5120, 1440, 1.99)
    assert preview['alerts'] and preview['build']
    assert preview['width'] == 5120
    assert not any(overlaps(a, preview['build']) for a in preview['alerts'])
