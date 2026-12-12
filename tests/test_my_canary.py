from lab.canary import StickyRouter


def test_existing_sessions_survive_ramp_in_both_directions():
    router = StickyRouter()
    sessions = [f'ticket-{i}' for i in range(200)]
    router.set_percent(5)
    original = {s:router.assign(s) for s in sessions}
    assert set(original.values()) == {'stable', 'canary'}
    for percent in (25, 50, 100, 0):
        router.set_percent(percent)
        assert {s:router.assign(s) for s in sessions} == original


def test_abort_drains_without_reassigning_active_sessions():
    router = StickyRouter()
    router.set_percent(100)
    for sid in ['z', 'a']:
        assert router.assign(sid) == 'canary'
    assert router.abort() == ['a', 'z']
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign('new') == 'stable'
    assert router.assign('a') == 'canary'
    router.end_session('a')
    assert router.assign('a') == 'stable'
    assert router.abort() == ['z']
