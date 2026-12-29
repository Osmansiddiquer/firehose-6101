"""
Lab: Autocomplete
"""
import doctest

from text_tokenize import tokenize_sentences


def trie_contains(trie, key):
    """
    Return True if the key has a value in the trie, and False if not. Raise a
    TypeError if the key is not a string.
    """
    raise NotImplementedError


def trie_get(trie, key):
    """
    Return the value of the key. Raise a ValueError if the key has no value in
    the trie, and a TypeError if the key is not a string.
    """
    raise NotImplementedError


def trie_items(trie):
    """
    Return a list with a tuple (key, value) for every key that has a value in
    the trie, in any order.
    """
    raise NotImplementedError


def trie_new():
    """
    Return a new, empty trie.
    """
    raise NotImplementedError


def trie_set(trie, key, value):
    """
    Change the trie so that the key has the given value. Raise a TypeError if
    the key is not a string.
    """
    raise NotImplementedError


def trie_from_dict(inp_dict):
    """
    Return a new trie with the same keys and values as the given dictionary,
    whose keys are strings.

    For example, trie_from_dict({'a': 7, 'ab': 8}) returns:
        {
            'children': {
                'a': {
                    'value': 7,
                    'children': {
                        'b': {
                            'value': 8,
                            'children': {}
                        }
                    }
                }
            }
        }
    """
    raise NotImplementedError


def trie_delete(trie, key):
    """
    Change the trie so that the key has no value any more. Raise a ValueError
    if the key has no value in the trie, and a TypeError if the key is not a
    string.

    Nodes that are no longer needed stay in the trie.
    """
    raise NotImplementedError


def word_frequencies(text):
    """
    Return a trie whose keys are the words in the text (a string), and whose
    values say how many times each word appears in it.
    """
    raise NotImplementedError


def autocomplete(trie, prefix, max_count=None):
    """
    Return the set of the max_count most frequent words in the trie that start
    with the given prefix. If there are fewer, or if max_count is None, return
    all the words that start with the prefix.
    """
    raise NotImplementedError


def word_filter(trie, pattern):
    """
    Return the set of words in the trie that match the pattern. In a pattern,
         * matches any sequence of zero or more characters,
         ? matches any single character,
         and every other character matches only itself.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    doctest.testmod()
