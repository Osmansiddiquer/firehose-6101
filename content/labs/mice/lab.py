"""
Lab: Mice-sleeper
"""
import doctest


def dump(game, all_keys=False):
    """
    Print a game in a form that is easy to read.

    It shows "board", "dimensions", "state" and "visible", and leaves out
    anything else that you store in the game. To see that, too, use
    all_keys=True.
    """
    keys = sorted(game) if all_keys else ("board", "dimensions", "state", "visible")
    for key in keys:
        value = game[key]
        if isinstance(value, list) and value and isinstance(value[0], list):
            print(f"{key}:")
            for row in value:
                print(f"    {row}")
        else:
            print(f"{key}:", value)


# ---- The game in two dimensions ----


def new_game_2d(nrows, ncolumns, num_mice):
    """
    Return a new game: a dictionary with the keys "dimensions", "state",
    "board" and "visible". There are no mice on the board yet.

    Parameters:
        nrows (int): the number of rows
        ncolumns (int): the number of columns
        num_mice (int): how many mice to add to the board later

    >>> dump(new_game_2d(2, 5, 3))
    board:
        [0, 0, 0, 0, 0]
        [0, 0, 0, 0, 0]
    dimensions: (2, 5)
    state: ongoing
    visible:
        [False, False, False, False, False]
        [False, False, False, False, False]
    """
    raise NotImplementedError


def place_mice_2d(game, num_mice, disallowed):
    """
    Add mice to the game, and update the numbers around them. The mice go to
    the first num_mice different places from random_coordinates that are not in
    disallowed. This function changes the game, and returns None.

    Parameters:
        game (dict): the game
        num_mice (int): how many mice to add
        disallowed (set): the places (row, col) where there may not be a mouse

    >>> game = new_game_2d(2, 3, 2)
    >>> place_mice_2d(game, 2, set())
    >>> dump(game)
    board:
        [0, 2, 'm']
        [0, 2, 'm']
    dimensions: (2, 3)
    state: ongoing
    visible:
        [False, False, False]
        [False, False, False]

    >>> game = new_game_2d(2, 3, 2)
    >>> place_mice_2d(game, 2, {(0, 2), (1, 0)})
    >>> dump(game)
    board:
        [1, 'm', 2]
        [1, 2, 'm']
    dimensions: (2, 3)
    state: ongoing
    visible:
        [False, False, False]
        [False, False, False]
    """
    raise NotImplementedError


def reveal_2d(game, row, col):
    """
    Reveal the cell at (row, col), and return how many cells became visible.

    If there are no mice next to the cell, then its neighbors (up to eight, as
    diagonals count) are revealed in the same way, and so on. The result counts
    all of them.

    If this is the first reveal of the game, then the mice are added to the
    board before anything else happens. The number of mice is the one that was
    given to new_game_2d. No mouse may be in the cell itself or next to it.

    This function also updates the state of the game:
        "lost" if there is a mouse that is visible,
        "won" if all the cells without mice are visible, and no mouse is,
        "ongoing" if neither is the case.

    If the game is already over, or if the cell is already visible, nothing
    happens, and the result is 0.

    Parameters:
        game (dict): the game
        row (int): the row of the cell
        col (int): the column of the cell

    >>> game = new_game_2d(2, 5, 3)
    >>> reveal_2d(game, 0, 4)
    4
    >>> dump(game)
    board:
        ['m', 3, 'm', 1, 0]
        [2, 'm', 2, 1, 0]
    dimensions: (2, 5)
    state: ongoing
    visible:
        [False, False, False, True, True]
        [False, False, False, True, True]
    >>> reveal_2d(game, 1, 0)
    1
    >>> dump(game)
    board:
        ['m', 3, 'm', 1, 0]
        [2, 'm', 2, 1, 0]
    dimensions: (2, 5)
    state: ongoing
    visible:
        [False, False, False, True, True]
        [True, False, False, True, True]
    >>> reveal_2d(game, 0, 1)
    1
    >>> reveal_2d(game, 1, 2)
    1
    >>> game["state"]
    'won'
    """
    raise NotImplementedError


def render_2d(game, all_visible=False):
    """
    Return a picture of the game for the player: a list of rows, where each row
    is a list of strings:
        "_" for a cell that is not visible yet,
        "m" for a mouse,
        " " for a cell without any mice next to it,
        "1", "2" and so on for a cell with mice next to it.

    If all_visible is True, the picture shows every cell, no matter what
    game["visible"] says.

    Parameters:
        game (dict): the game
        all_visible (bool): whether to show all the cells

    >>> game = new_game_2d(2, 5, 3)
    >>> reveal_2d(game, 0, 0)
    4
    >>> render_2d(game)
    [[' ', '1', '_', '_', '_'], [' ', '1', '_', '_', '_']]
    >>> render_2d(game, True)
    [[' ', '1', 'm', 'm', '2'], [' ', '1', '2', '3', 'm']]
    >>> reveal_2d(game, 0, 2)
    1
    >>> render_2d(game)
    [[' ', '1', 'm', '_', '_'], [' ', '1', '_', '_', '_']]
    """
    raise NotImplementedError


# ---- The game in any number of dimensions ----


def new_game_nd(dimensions, num_mice):
    """
    Return a new game: a dictionary with the keys "dimensions", "state",
    "board" and "visible". There are no mice on the board yet.

    Parameters:
        dimensions (tuple): the size of the board in each dimension
        num_mice (int): how many mice to add to the board later

    >>> dump(new_game_nd((2, 3, 2), 2))
    board:
        [[0, 0], [0, 0], [0, 0]]
        [[0, 0], [0, 0], [0, 0]]
    dimensions: (2, 3, 2)
    state: ongoing
    visible:
        [[False, False], [False, False], [False, False]]
        [[False, False], [False, False], [False, False]]
    """
    raise NotImplementedError


def place_mice_nd(game, num_mice, disallowed):
    """
    Add mice to the game, and update the numbers around them. The mice go to
    the first num_mice different places from random_coordinates that are not in
    disallowed. This function changes the game, and returns None.

    Parameters:
        game (dict): the game
        num_mice (int): how many mice to add
        disallowed (set): the places where there may not be a mouse, as tuples

    >>> game = new_game_nd((2, 3, 2), 2)
    >>> place_mice_nd(game, 2, set())
    >>> dump(game)
    board:
        [['m', 2], ['m', 2], [1, 1]]
        [[2, 2], [2, 2], [1, 1]]
    dimensions: (2, 3, 2)
    state: ongoing
    visible:
        [[False, False], [False, False], [False, False]]
        [[False, False], [False, False], [False, False]]

    >>> game = new_game_nd((2, 3, 2), 2)
    >>> place_mice_nd(game, 2, {(0, 0, 0), (1, 2, 1)})
    >>> dump(game)
    board:
        [[2, 2], ['m', 2], [1, 1]]
        [['m', 2], [2, 2], [1, 1]]
    dimensions: (2, 3, 2)
    state: ongoing
    visible:
        [[False, False], [False, False], [False, False]]
        [[False, False], [False, False], [False, False]]
    """
    raise NotImplementedError


def reveal_nd(game, coordinates):
    """
    Reveal the cell at the given coordinates, and return how many cells became
    visible.

    If there are no mice next to the cell, then its neighbors are revealed in
    the same way, and so on. The result counts all of them.

    If this is the first reveal of the game, then the mice are added to the
    board before anything else happens. The number of mice is the one that was
    given to new_game_nd. No mouse may be in the cell itself or next to it.

    This function also updates the state of the game:
        "lost" if there is a mouse that is visible,
        "won" if all the cells without mice are visible, and no mouse is,
        "ongoing" if neither is the case.

    If the game is already over, or if the cell is already visible, nothing
    happens, and the result is 0.

    Parameters:
        game (dict): the game
        coordinates (tuple): the place of the cell

    >>> game = new_game_nd((2, 5, 2), 3)
    >>> reveal_nd(game, (0, 4, 0))
    8
    >>> dump(game)
    board:
        [[2, 'm'], [3, 3], [1, 1], [1, 1], [0, 0]]
        [[2, 'm'], [3, 3], ['m', 1], [1, 1], [0, 0]]
    dimensions: (2, 5, 2)
    state: ongoing
    visible:
        [[False, False], [False, False], [False, False], [True, True], [True, True]]
        [[False, False], [False, False], [False, False], [True, True], [True, True]]
    >>> reveal_nd(game, (0, 0, 0))
    1
    >>> reveal_nd(game, (0, 0, 1))
    1
    >>> dump(game)
    board:
        [[2, 'm'], [3, 3], [1, 1], [1, 1], [0, 0]]
        [[2, 'm'], [3, 3], ['m', 1], [1, 1], [0, 0]]
    dimensions: (2, 5, 2)
    state: lost
    visible:
        [[True, True], [False, False], [False, False], [True, True], [True, True]]
        [[False, False], [False, False], [False, False], [True, True], [True, True]]
    """
    raise NotImplementedError


def render_nd(game, all_visible=False):
    """
    Return a picture of the game for the player: nested lists with the same
    shape as the board, whose items are strings:
        "_" for a cell that is not visible yet,
        "m" for a mouse,
        " " for a cell without any mice next to it,
        "1", "2" and so on for a cell with mice next to it.

    If all_visible is True, the picture shows every cell, no matter what
    game["visible"] says.

    Parameters:
        game (dict): the game
        all_visible (bool): whether to show all the cells

    >>> game = new_game_nd((2, 5, 2), 3)
    >>> reveal_nd(game, (0, 4, 0))
    8
    >>> render_nd(game)
    [[['_', '_'], ['_', '_'], ['_', '_'], ['1', '1'], [' ', ' ']],
     [['_', '_'], ['_', '_'], ['_', '_'], ['1', '1'], [' ', ' ']]]
    >>> render_nd(game, True)
    [[['2', 'm'], ['3', '3'], ['1', '1'], ['1', '1'], [' ', ' ']],
     [['2', 'm'], ['3', '3'], ['m', '1'], ['1', '1'], [' ', ' ']]]
    """
    raise NotImplementedError


def random_coordinates(dimensions):
    """
    A generator that never ends. It yields random places on a board with the
    given dimensions, as tuples. Places can come more than once.

    For the same dimensions it always yields the same places in the same order,
    so that the tests can check your boards. To get others, set
    random_coordinates.seed to a positive number.

    You do not need to change this function.
    """
    state = random_coordinates.seed or 610_100_007 + 7919 * sum(dimensions)
    while True:
        place = []
        for size in dimensions:
            state = state * 48271 % 2147483647
            place.append(state * size // 2147483647)
        yield tuple(place)


random_coordinates.seed = None


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # It checks all the examples in the docstrings.
    FLAGS = doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS
    doctest.testmod(optionflags=FLAGS)

    # To check only one function, remove the line above and use this instead:
    # doctest.run_docstring_examples(render_2d, globals(), optionflags=FLAGS)
