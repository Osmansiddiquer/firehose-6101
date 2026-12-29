"""
Lab: Bacon Number

A film database is a list of tuples (actor_id_1, actor_id_2, film_id). Each one
says that the two actors were both in that film.
"""
import pickle


def transform_data(raw_data):
    """
    Return the film database in a form that makes the functions below fast.
    It is called once for each database. You choose what it returns.
    """
    return raw_data


def acted_together(transformed_data, actor_id_1, actor_id_2):
    """Return True if the two actors were ever in the same film, else False."""
    raise NotImplementedError


def actors_with_bacon_number(transformed_data, num):
    """Return the set of IDs of all actors whose Bacon number is num."""
    raise NotImplementedError


def bacon_path(transformed_data, actor_id):
    """
    Return a shortest list of actor IDs that connects Kevin Bacon to the given
    actor, including both ends, or None if there is no such path.
    """
    raise NotImplementedError


def actor_to_actor_path(transformed_data, actor_id_1, actor_id_2):
    """
    Return a shortest list of actor IDs that connects the first actor to the
    second, including both ends, or None if there is no such path.
    """
    raise NotImplementedError


def actor_path(transformed_data, actor_id_1, goal_test_function):
    """
    Return a shortest list of actor IDs that connects the given actor to any
    actor for which goal_test_function(actor_id) is True, including both ends,
    or None if there is no such path.
    """
    raise NotImplementedError


def actors_connecting_films(transformed_data, film1, film2):
    """
    Return a shortest list of actor IDs that starts with an actor in film1 and
    ends with an actor in film2, or None if there is no such path.
    """
    raise NotImplementedError


# Your own tests. Replace each "assert False". The parameter db_tiny is the
# result of calling transform_data on the data in resources/tiny.pickle.


def test_tiny_bacon_number_00(db_tiny):
    assert False


def test_tiny_bacon_number_01(db_tiny):
    assert False


def test_tiny_bacon_number_02(db_tiny):
    assert False


def test_tiny_bacon_path(db_tiny):
    assert False


def test_tiny_actor_to_actor_path(db_tiny):
    assert False


def test_tiny_actor_path(db_tiny):
    assert False


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # Use it to look at the data, and to answer the questions on the page.
    with open("resources/small.pickle", "rb") as f:
        smalldb = pickle.load(f)
    print(len(smalldb), "records, such as", smalldb[0])
