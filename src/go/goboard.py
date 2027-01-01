from __future__ import annotations

import copy
from collections.abc import Iterable

from go.gotypes import Player, Point
from go.zobrist import EMPTY_BOARD, HASH_CODE


class GoString:
    """A chain of connected stones of the same color, with its liberties."""

    def __init__(self, color: Player, stones: Iterable[Point], liberties: Iterable[Point]) -> None:
        self.color: Player = color
        self.stones: frozenset[Point] = frozenset(stones)
        self.liberties: frozenset[Point] = frozenset(liberties)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, GoString) and \
            self.color == other.color and \
            self.stones == other.stones and \
            self.liberties == other.liberties

    def __repr__(self) -> str:
        # Sets have no order, so sort the points to get the same output every time.
        stones = ", ".join(f"({p.row}, {p.col})" for p in sorted(self.stones))
        liberties = ", ".join(f"({p.row}, {p.col})" for p in sorted(self.liberties))
        return (
            # id() is unique per live object (its memory address in CPython).
            f"GoString@{id(self):#x}(color={self.color.name}, "
            f"stones=[{stones}], "
            f"liberties=[{liberties}])"
        )

    @property
    def num_liberties(self) -> int:
        return len(self.liberties)

    def with_liberty(self, point: Point) -> GoString:
        new_liberties = self.liberties | set([point])
        return GoString(self.color, self.stones, new_liberties)

    def without_liberty(self, point: Point) -> GoString:
        new_liberties = self.liberties - set([point])
        return GoString(self.color, self.stones, new_liberties)

    def merged_with(self, go_string: GoString) -> GoString:
        assert go_string.color == self.color
        combined_stones = self.stones | go_string.stones
        return GoString(
            self.color,
            combined_stones,
            (self.liberties | go_string.liberties) - combined_stones,
        )


class Board:
    SYMBOLS = {Player.black: "●", Player.white: "○", None: "·"}

    def __init__(self, num_rows: int, num_cols: int) -> None:
        """
        A board is initialized as an empty grid with the specified
        number of rows and columns.
        """
        self.num_rows: int = num_rows
        self.num_cols: int = num_cols
        # Maps each occupied point to its string (None once the string was captured).
        self._grid: dict[Point, GoString | None] = {}
        self._hash = EMPTY_BOARD

    def __eq__(self, other: object) -> bool:
        """Two boards are equal when they have the same size and the same stones."""
        return isinstance(other, Board) and \
            self.num_rows == other.num_rows and \
            self.num_cols == other.num_cols and \
            self._hash == other.zobrist_hash()

    def __str__(self) -> str:
        """The board as text: row 1 at the top, ● black, ○ white, · empty."""
        width = len(str(max(self.num_rows, self.num_cols)))
        header = " ".join(f"{c:>{width}}" for c in range(1, self.num_cols + 1))
        lines = [f"{'':>{width}} {header}"]
        for r in range(1, self.num_rows + 1):
            row = " ".join(
                f"{self.SYMBOLS[self.get(Point(r, c))]:>{width}}"
                for c in range(1, self.num_cols + 1)
            )
            lines.append(f"{r:>{width}} {row}")
        return "\n".join(lines)

    def is_on_grid(self, point: Point) -> bool:
        return 1 <= point.row <= self.num_rows and \
            1 <= point.col <= self.num_cols

    def get(self, point: Point) -> Player | None:
        """
        Returns the content of a point on the board: a Player
        if a stone is on that point, or else None
        """
        string = self._grid.get(point)
        if string is None:
            return None
        return string.color

    def get_go_string(self, point: Point) -> GoString | None:
        """Returns the string containing the stone at `point`, or None if the point is empty."""
        return self._grid.get(point)

    def place_stone(self, player: Player, point: Point) -> None:
        """
        Checking neighboring points for liberties.
        <1> Until this line `place_stone` remains the same.
        <2> You merge any adjacent strings of the same color.
        """
        assert self.is_on_grid(point)
        assert self._grid.get(point) is None
        adjacent_same_color: list[GoString] = []
        adjacent_opposite_color: list[GoString] = []
        liberties: list[Point] = []

        # We examine direct neighbors of this point.
        for neighbor in point.neighbors():
            if not self.is_on_grid(neighbor):
                continue
            neighbor_string = self._grid.get(neighbor)
            if neighbor_string is None:
                liberties.append(neighbor)  # Empty space, add this point to liberties
            elif neighbor_string.color == player:
                if neighbor_string not in adjacent_same_color:  # Check if we have not already identify this string
                    # Neighbor add to same color
                    adjacent_same_color.append(neighbor_string)
            else:
                if neighbor_string not in adjacent_opposite_color:
                    # Neighbor add to opposite color
                    adjacent_opposite_color.append(neighbor_string)
        
        new_string = GoString(player, [point], liberties)           # <1>

        for same_color_string in adjacent_same_color:               # <2>
            new_string = new_string.merged_with(same_color_string)
        for new_string_point in new_string.stones:
            self._grid[new_string_point] = new_string
        
        self._hash ^= HASH_CODE[point, player]                      # <3>
        
        for other_color_string in adjacent_opposite_color:
            replacement = other_color_string.without_liberty(point) # <4>
            if replacement.num_liberties:
                self._replace_string(other_color_string.without_liberty(point))
            else:
                self._remove_string(other_color_string)             # <5>
        # <1> Until this line `place_stone` remains the same.
        # <2> You merge any adjacent strings of the same color.
        # <3> Next, you apply the hash code for this point and player
        # <4> Then you reduce liberties of any adjacent strings of the opposite color.
        # <5> If any opposite color strings now have zero liberties, remove them.

    def zobrist_hash(self) -> int:
        return self._hash

    def show(self, with_strings: bool = False) -> None:
        """Print the board; with `with_strings`, also print each string once."""
        print(self)
        if with_strings:
            # Many points share one GoString, so keep each string object only once (by id).
            strings = {id(s): s for s in self._grid.values() if s is not None}
            for string in strings.values():
                print(string)

    def _replace_string(self, new_string):
        """Updates our Go board grid"""
        for point in new_string.stones:
            self._grid[point] = new_string

    def _remove_string(self, string: GoString) -> None:
        for point in string.stones:
            for neighbor in point.neighbors():      # Removing a string can create liberties for other strings.
                neighbor_string = self._grid.get(neighbor)
                if neighbor_string is None:
                    continue
                if neighbor_string is not string:
                    self._replace_string(neighbor_string.with_liberty(point))
            self._grid[point] = None
            self._hash ^= HASH_CODE[point, string.color]

    def _stones(self) -> dict[Point, Player]:
        """The color of every stone on the board. Captured points (None) are left out."""
        return {point: string.color for point, string in self._grid.items() if string is not None}


class Move:
    def __init__(self,
                 point: Point | None = None,
                 is_pass: bool = False,
                 is_resign: bool = False) -> None:
        # Exactly one of: play a point, pass, or resign.
        assert [point is not None, is_pass, is_resign].count(True) == 1
        self.point: Point | None = point
        self.is_play: bool = (self.point is not None)
        self.is_pass: bool = is_pass
        self.is_resign: bool = is_resign

    @classmethod
    def play(cls, point: Point) -> Move:
        return Move(point=point)

    @classmethod
    def pass_turn(cls) -> Move:
        return Move(is_pass=True)

    @classmethod
    def resign(cls) -> Move:
        return Move(is_resign=True)


class GameState:
    def __init__(self,
             board: Board,
             next_player: Player,
             previous: GameState | None,
             move: Move | None) -> None:
        self.board: Board = board
        self.next_player: Player = next_player
        self.previous_state: GameState | None = previous
        if previous is None:
            self.previous_states: frozenset[tuple[Player, int]] = frozenset()
        else:
            self.previous_states = frozenset(
                previous.previous_states |
                {(previous.next_player, previous.board.zobrist_hash())}
            )
        self.last_move: Move | None = move
        
    @classmethod
    def new_game(cls, board_size: int | tuple[int, int]) -> GameState:
        if isinstance(board_size, int):
            board_size = (board_size, board_size)
        board = Board(*board_size)
        return GameState(board, Player.black, None, None)

    @property
    def situation(self) -> tuple[Player, Board]:
        return (self.next_player, self.board)

    def apply_move(self, move: Move) -> GameState:
        if move.is_play:
            next_board = copy.deepcopy(self.board)
            next_board.place_stone(self.next_player, move.point)
        else:
            next_board = self.board
        return GameState(next_board, self.next_player.other, self, move)

    def is_over(self) -> bool:
        if self.last_move is None:
            return False
        if self.last_move.is_resign:
            return True
        second_last_move = self.previous_state.last_move
        if second_last_move is None:
            return False
        return self.last_move.is_pass and second_last_move.is_pass

    def is_valid_move(self, move: Move) -> bool:
        if self.is_over():
            return False
        if move.is_pass or move.is_resign:
            return True
        return (
            self.board.get(move.point) is None and                      # Point is free
            not self.is_move_self_capture(self.next_player, move) and   # Not a self capture
            not self.does_move_violate_ko(self.next_player, move)       # Not a ko situation
        )

    def is_move_self_capture(self, player: Player, move: Move) -> bool:
        if not move.is_play:
            return False
        next_board = copy.deepcopy(self.board)
        next_board.place_stone(player, move.point)
        new_string = next_board.get_go_string(move.point)
        return new_string.num_liberties == 0

    def does_move_violate_ko(self, player: Player, move: Move) -> bool:
        """Correct but slow (recursive deepcopy)"""
        if not move.is_play:
            return False
        next_board = copy.deepcopy(self.board)
        next_board.place_stone(player, move.point)
        next_situation = (player.other, next_board.zobrist_hash())
        return next_situation in self.previous_states