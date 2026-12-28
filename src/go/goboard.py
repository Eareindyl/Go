import copy
from go.gotypes import Player, Point

class GoString:
    def __init__(self, color: Player, stones: set[Point], liberties: set[Point]):
        self.color = color
        self.stones = stones
        self.liberties = liberties

    def remove_liberty(self, point: Point):
        self.liberties.remove(point)

    def add_liberty(self, point: Point):
        self.liberties.add(point)

    def merged_with(self, go_string: GoString):
        assert go_string.color == self.color
        combined_stones = self.stones | go_string.stones
        return GoString(
            self.color,
            combined_stones,
            (self.liberties | go_string.liberties) - combined_stones,
        )

    @property
    def num_liberties(self):
        return len(self.liberties)

    def __eq__(self, other):
        return isinstance(other, GoString) and \
            self.color == other.color and \
            self.stones == other.stones and \
            self.liberties == other.liberties

class Board:
    def __init__(self, num_rows: int, num_cols: int):
        """
        A board is initialized as an empty grid with the specified
        number of rows and columns.
        """
        self.num_rows = num_rows
        self.num_cols = num_cols
        self._grid = {}

    def _remove_string(self, string: GoString):
        for point in string.stones:
            for neighbor in point.neighbors():
                neighbor_string = self._grid.get(neighbor)
                if neighbor_string is None:
                    continue
                if neighbor_string is not string:
                    neighbor_string.add_liberty(point)
            self._grid[point] = None

    def is_on_grid(self, point: Point) -> bool:
        return 1 <= point.row <= self.num_rows and \
            1 <= point.col <= self.num_cols

    def get(self, point) -> GoString | None:
        """
        Returns the content of a point on the board: a Player
        if a stone is on that point, or else None
        """
        string = self._grid.get(point)
        if string is None:
            return None
        return string.color

    def place_stone(self, player: Player, point: Point):
        """
        Checking neighboring points for liberties.
        """
        assert self.is_on_grid(point)
        assert self._grid.get(point) is None
        adjacent_same_color = []
        adjacent_opposite_color = []
        liberties = []
        
        # We examine direct neighbors of this point.
        for neighbor in point.neighbors():
            if not self.is_on_grid(neighbor):
                continue
            neighbor_string = self._grid.get(neighbor)
            if neighbor_string is None:
                liberties.append(neighbor)  # Empty space, add this point to liberties
            elif neighbor_string.color == player:
                if neighbor_string not in adjacent_same_color:
                    # Neighbor add to same color
                    adjacent_same_color.append(neighbor_string)
            else:
                if neighbor_string not in adjacent_opposite_color:
                    # Neighbor add to opposite color
                    adjacent_opposite_color.append(neighbor_string)
        new_string = GoString(player, [point], liberties)

        # Merge any adjacent strings of the same olor
        for same_color_string in adjacent_same_color:
            new_string = new_string.merged_with(same_color_string)
        for new_string_point in new_string.stones:
            self._grid[new_string_point] = new_string
        # Reduce liberties of any adjacent strings of the opposite colour
        for other_color_string in adjacent_opposite_color:
            other_color_string.remove_liberty(point)
        # If any opposite-color strings now have zero liberties, remove them.
        for other_color_string in adjacent_opposite_color:
            if other_color_string.num_liberties == 0:
                self._remove_string(other_color_string)


class Move:
    def __init__(self, 
                 point:Point | None=None, 
                 is_pass:bool=False, 
                 is_resign:bool=False):
        assert (point is not None) ^ is_pass ^ is_resign
        self.point = point
        self.is_play = (self.point is not None)
        self.is_pass = is_pass
        self.is_resign = is_resign

    @classmethod
    def play(cls, point:Point) -> Move:
        return Move(point=point)

    @classmethod
    def pass_turn(cls) -> Move:
        return Move(is_pass=True)

    @classmethod
    def resign(cls) -> Move:
        return Move(is_resign=True)