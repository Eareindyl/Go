import copy

import pytest

from go.goboard import Board, GameState, GoString, Move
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


def test_with_and_without_liberty_return_new_strings():
    s = GoString(Player.black, {Point(1, 1)}, {Point(1, 2)})

    added = s.with_liberty(Point(2, 1))
    assert added.liberties == {Point(1, 2), Point(2, 1)}
    assert added.stones == s.stones and added.color == s.color

    removed = added.without_liberty(Point(1, 2))
    assert removed.liberties == {Point(2, 1)}
    assert removed.num_liberties == 1

    # GoString is immutable: the originals are unchanged.
    assert s.liberties == {Point(1, 2)}
    assert added.liberties == {Point(1, 2), Point(2, 1)}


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


def test_move_requires_exactly_one_action():
    with pytest.raises(AssertionError):
        Move()
    with pytest.raises(AssertionError):
        Move(Point(1, 1), is_pass=True, is_resign=True)


# --- Board -------------------------------------------------------------------

def test_get_go_string():
    board = Board(5, 5)
    board.place_stone(Player.black, Point(3, 3))
    board.place_stone(Player.black, Point(3, 4))

    string = board.get_go_string(Point(3, 3))
    assert string.stones == {Point(3, 3), Point(3, 4)}
    # Both stones point to the same string object.
    assert board.get_go_string(Point(3, 4)) is string
    assert board.get_go_string(Point(1, 1)) is None


def test_capture_removes_string_and_gives_back_liberties():
    board = Board(5, 5)
    board.place_stone(Player.white, Point(1, 1))
    board.place_stone(Player.black, Point(1, 2))
    board.place_stone(Player.black, Point(2, 1))

    assert board.get(Point(1, 1)) is None
    assert board.get_go_string(Point(1, 1)) is None
    assert Point(1, 1) in board.get_go_string(Point(1, 2)).liberties


def test_board_equality():
    board = Board(5, 5)
    board.place_stone(Player.black, Point(3, 3))

    same = Board(5, 5)
    same.place_stone(Player.black, Point(3, 3))
    assert board == same
    # A deep copy is a different object with equal content.
    assert board == copy.deepcopy(board) and board is not copy.deepcopy(board)

    other_color = Board(5, 5)
    other_color.place_stone(Player.white, Point(3, 3))
    assert board != other_color
    assert board != Board(5, 5)
    assert Board(5, 5) != Board(9, 9)


def test_board_equality_ignores_captured_points():
    # After a capture the point is stored as None; it must equal a point never played.
    captured = Board(5, 5)
    captured.place_stone(Player.white, Point(1, 1))
    captured.place_stone(Player.black, Point(1, 2))
    captured.place_stone(Player.black, Point(2, 1))

    never_played = Board(5, 5)
    never_played.place_stone(Player.black, Point(1, 2))
    never_played.place_stone(Player.black, Point(2, 1))

    assert captured == never_played


def test_board_str():
    board = Board(3, 3)
    board.place_stone(Player.black, Point(1, 1))
    board.place_stone(Player.white, Point(2, 3))
    assert str(board) == (
        "  1 2 3\n"
        "1 ● · ·\n"
        "2 · · ○\n"
        "3 · · ·"
    )


# --- GameState ---------------------------------------------------------------

def play(state: GameState, *points: tuple[int, int]) -> GameState:
    """Play the given points in turn, starting with the player to move."""
    for row, col in points:
        state = state.apply_move(Move.play(Point(row, col)))
    return state


def test_apply_move_alternates_players_and_keeps_previous_board():
    start = GameState.new_game(5)
    after = start.apply_move(Move.play(Point(3, 3)))

    assert after.next_player == Player.white
    assert after.previous_state is start
    assert after.board.get(Point(3, 3)) == Player.black
    # The board is copied, so the earlier state is unchanged.
    assert start.board.get(Point(3, 3)) is None


def test_is_over():
    game = GameState.new_game(5)
    assert not game.is_over()

    one_pass = game.apply_move(Move.pass_turn())
    assert not one_pass.is_over()
    assert one_pass.apply_move(Move.pass_turn()).is_over()

    assert game.apply_move(Move.resign()).is_over()


def test_is_valid_move_rejects_occupied_point_and_finished_game():
    game = play(GameState.new_game(5), (3, 3))
    assert not game.is_valid_move(Move.play(Point(3, 3)))
    assert game.is_valid_move(Move.play(Point(3, 4)))

    finished = game.apply_move(Move.resign())
    assert not finished.is_valid_move(Move.play(Point(1, 1)))


def test_self_capture():
    # Black surrounds the corner (1,1); white playing there would have no liberty.
    #   1 2
    # 1 · ●
    # 2 ● ·
    game = play(GameState.new_game(5), (1, 2), (5, 5), (2, 1))
    assert game.next_player == Player.white

    corner = Move.play(Point(1, 1))
    assert game.is_move_self_capture(Player.white, corner)
    assert not game.is_valid_move(corner)


def test_ko():
    # Black captures the white stone at (2,2) by playing (2,3):
    #     1 2 3 4              1 2 3 4
    #   1 · ● ○ ·            1 · ● ○ ·
    #   2 ● ○ · ○    ->      2 ● · ● ○
    #   3 · ● ○ ·            3 · ● ○ ·
    # White retaking at (2,2) at once would repeat the earlier position: ko.
    game = play(
        GameState.new_game(5),
        (1, 2), (1, 3),
        (2, 1), (2, 4),
        (3, 2), (3, 3),
        (5, 5), (2, 2),
        (2, 3),          # black captures
    )
    assert game.board.get(Point(2, 2)) is None
    retake = Move.play(Point(2, 2))

    # Retaking captures black, so it is not self-capture, but it breaks ko.
    assert not game.is_move_self_capture(Player.white, retake)
    assert game.does_move_violate_ko(Player.white, retake)
    assert not game.is_valid_move(retake)

    # Playing elsewhere is fine.
    assert game.is_valid_move(Move.play(Point(4, 4)))
