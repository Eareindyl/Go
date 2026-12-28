from go.gotypes import Player, Point


def test_player_other():
    assert Player.black.other == Player.white
    assert Player.white.other == Player.black


def test_point_neighbors():
    neighbors = Point(row=2, col=3).neighbors()
    assert set(neighbors) == {Point(1, 3), Point(3, 3), Point(2, 2), Point(2, 4)}
