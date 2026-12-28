import pytest

from go.goboard import GoString, Move
from go.gotypes import Player, Point


def test_merged_with_combines_stones_and_drops_shared_liberties():
    # Two adjacent black stones at (1,1) and (1,2): each one's position is
    # the other's liberty, so the merged string must not list it as one.
    a = GoString(Player.black, {Point(1, 1)}, {Point(1, 2), Point(2, 1)})
    b = GoString(Player.black, {Point(1, 2)}, {Point(1, 1), Point(1, 3), Point(2, 2)})

    merged = a.merged_with(b)

    assert merged.color == Player.black
    assert merged.stones == {Point(1, 1), Point(1, 2)}
    assert merged.liberties == {Point(2, 1), Point(1, 3), Point(2, 2)}
    assert merged.num_liberties == 3


def test_add_and_remove_liberty():
    s = GoString(Player.black, {Point(1, 1)}, {Point(1, 2)})

    s.add_liberty(Point(2, 1))
    assert s.liberties == {Point(1, 2), Point(2, 1)}

    s.remove_liberty(Point(1, 2))
    assert s.liberties == {Point(2, 1)}
    assert s.num_liberties == 1


def test_merged_with_rejects_different_colors():
    a = GoString(Player.black, {Point(1, 1)}, set())
    b = GoString(Player.white, {Point(1, 2)}, set())
    with pytest.raises(AssertionError):
        a.merged_with(b)


def test_move_constructors():
    play = Move.play(Point(3, 3))
    assert play.is_play and not play.is_pass and not play.is_resign
    assert play.point == Point(3, 3)

    pass_move = Move.pass_turn()
    assert pass_move.is_pass and not pass_move.is_play and pass_move.point is None

    resign = Move.resign()
    assert resign.is_resign and not resign.is_play and resign.point is None


def test_move_requires_an_action():
    with pytest.raises(AssertionError):
        Move()
