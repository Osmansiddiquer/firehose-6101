"""
Lab: Snekoban
"""
# import json  # you may use this to load the files in the puzzles folder

DIRECTION_VECTOR = {
    "up": (-1, 0),
    "down": (+1, 0),
    "left": (0, -1),
    "right": (0, +1),
}


def make_new_game(level_description):
    """
    Return a game, in a representation of your choice, for the given board.

    The board is a list of rows, each row is a list of cells, and each cell is a
    list of strings that names the objects in it, for example:

    [
        [["wall"], ["computer"], []],
        [["target", "player"], ["target", "computer"], ["wall"]],
    ]

    All the other functions receive what this function returns. The board that
    is passed in is not changed.
    """
    return level_description


def victory_check(game):
    """
    Return True if every target has a computer on it, and False if not. A game
    without any targets is never won. The game is not changed.
    """
    return False


def step_game(game, direction):
    """
    Return a new game: the given one, after the player tries to move one step
    in the given direction, which is "up", "down", "left" or "right". The game
    that is passed in is not changed.
    """
    return game


def dump_game(game):
    """
    Turn a game back into a board: a list of lists of lists of strings, in the
    form that make_new_game takes. The tests use it to see what your game looks
    like. The game is not changed.
    """
    return game


def solve_puzzle(game):
    """
    Return the shortest list of directions that wins the game, such as
    ["up", "left", "left"], or None if the game cannot be won. The game is not
    changed.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    pass
