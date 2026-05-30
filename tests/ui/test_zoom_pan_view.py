from pixel_art_rebuilder.ui.zoom_pan_view import ViewState


def test_view_state_fields():
    state = ViewState(zoom=3.5, pan_x=12.0, pan_y=-8.0)
    assert state.zoom == 3.5
    assert state.pan_x == 12.0
    assert state.pan_y == -8.0
