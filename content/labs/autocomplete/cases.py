"""Tests for the Autocomplete lab. Run them all with: pytest test.py"""
import json
import pickle

from labs import Failed, expect, short, steps, test
from meter import TooMuchWork

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)


def node(value=None, **children):
    """Build one node. A trie without a value here is written as node(None, ...)."""
    return {"children": children} if value is None else {"value": value, "children": children}


def example():
    return node(5, p=node(None, i=node(None, e=node(3, r=node(":)")), n=node(8))))


def painting():
    """A trie with these keys: title, painter, year, size in cm, colors."""
    return {"children": {
        **chain("title", "Night Bus"),
        "p": {"children": chain("ainter", "Ines")},
        **chain("year", 1987),
        **chain("size in cm", [40, 60]),
        **chain("colors", 0),
    }}


def chain(key, value):
    """The children of a node that has just this one key below it."""
    if len(key) == 1:
        return {key: {"value": value, "children": {}}}
    return {key[0]: {"children": chain(key[1:], value)}}


PAINTING = {"title": "Night Bus", "painter": "Ines", "year": 1987, "size in cm": [40, 60], "colors": 0}
CITIES = {"東京": 0, "東大阪": 1, "大阪": 2}


def cities():
    return {"children": {"東": {"children": {**chain("京", 0), **chain("大阪", 1)}}, **chain("大阪", 2)}}


def same_trie(got, want, call, prefix=""):
    """Compare two tries, and say where the first difference is."""
    place = f"In the trie from {call}, the node for {prefix!r}"
    if not isinstance(got, dict) or not isinstance(got.get("children"), dict):
        raise Failed(f'{place} should be a dictionary that has "children", but it is {short(got)}')
    if set(got) - {"value", "children"}:
        raise Failed(f'{place} should have no keys other than "value" and "children", but it has {short(list(got))}')
    if "value" in got and "value" not in want:
        raise Failed(f"{place} has the value {short(got['value'])}, but it should have none.")
    if "value" in want and ("value" not in got or got["value"] != want["value"]):
        raise Failed(f"{place} should have the value {short(want['value'])}, but " + (f"it has {short(got['value'])}." if "value" in got else "it has none."))
    if set(got["children"]) != set(want["children"]):
        raise Failed(f"{place} has children for {short(sorted(got['children'], key=str))}, but it should have them for {short(sorted(want['children']))}")
    for char, child in want["children"].items():
        same_trie(got["children"][char], child, call, prefix + char)


def raises(error, func, call):
    try:
        got = func()
    except error:
        return
    except Exception as err:
        raise Failed(f"{call} raised {type(err).__name__}, but it should raise {error.__name__}.") from None
    raise Failed(f"{call} returned {short(got)}, but it should raise {error.__name__}.")


def same_items(got, want, call):
    """Compare two lists of pairs, in any order."""
    if not isinstance(got, list) or any(not isinstance(pair, tuple) or len(pair) != 2 for pair in got):
        raise Failed(f"{call} returned {short(got)}. It should be a list of tuples (key, value).")
    if sorted(got, key=lambda pair: pair[0]) != sorted(want, key=lambda pair: pair[0]):
        raise Failed(f"{call} returned {short(got, 400)}\nbut it should have these pairs: {short(want, 400)}")


def same_words(got, want, call):
    if not isinstance(got, set) or len(want) < 10:
        return expect(got, want, call)
    if got != want:
        missing, extra = sorted(want - got), sorted(got - want, key=str)
        raise Failed(f"{call} returned a set with {len(got)} words. It should have {len(want)}.\nMissing: {short(missing[:5])}\nShould not be there: {short(extra[:5])}")


BOOKS = {}


def book(lab, name):
    """Call word_frequencies once for each book."""
    if BOOKS.get("lab") is not lab:
        BOOKS.clear()
        BOOKS["lab"] = lab
    if name not in BOOKS:
        with open(f"books/{name}.txt", encoding="utf-8") as file:
            BOOKS[name] = lab.word_frequencies(file.read())
    return BOOKS[name]


NOT_STRINGS = [(1, 2, 3), (), None, False]


@test("Tries", "trie_contains")
def _(lab):
    trie = example()
    for key, want in [("", True), ("p", False), ("pi", False), ("pie", True), ("pier", True), ("piers", False), ("pin", True), ("q", False)]:
        expect(lab.trie_contains(trie, key), want, f"trie_contains(t, {key!r}), for the first trie on the page,")
    for key in PAINTING:
        expect(lab.trie_contains(painting(), key), True, f"trie_contains on a trie with the keys {list(PAINTING)}, and {key!r},")
    for key in ("titles", "ti", "t", "", "size", "Year", "ear"):
        expect(lab.trie_contains(painting(), key), False, f"trie_contains on a trie with the keys {list(PAINTING)}, and {key!r},")
    for key, want in [("東京", True), ("東", False), ("大", False), ("大阪", True)]:
        expect(lab.trie_contains(cities(), key), want, f"trie_contains on a trie with the keys {list(CITIES)}, and {key!r},")
    for key in NOT_STRINGS:
        raises(TypeError, lambda: lab.trie_contains(painting(), key), f"trie_contains(t, {key!r})")


@test("Tries", "trie_get")
def _(lab):
    for make, items in [(painting, PAINTING), (cities, CITIES)]:
        for key, value in items.items():
            expect(lab.trie_get(make(), key), value, f"trie_get on a trie made from {items}, with the key {key!r},")
    for key in ("titles", "ti", "", "nothing", "size"):
        raises(ValueError, lambda: lab.trie_get(painting(), key), f"trie_get on a trie made from {PAINTING}, with the key {key!r},")
    for key in NOT_STRINGS:
        raises(TypeError, lambda: lab.trie_get(painting(), key), f"trie_get(t, {key!r})")


@test("Tries", "trie_items")
def _(lab):
    same_items(lab.trie_items(example()), [("", 5), ("pin", 8), ("pie", 3), ("pier", ":)")], "trie_items(t), for the first trie on the page,")
    same_items(lab.trie_items(painting()), list(PAINTING.items()), "trie_items")
    same_items(lab.trie_items(cities()), list(CITIES.items()), "trie_items")


@test("Tries", "trie_new")
def _(lab):
    expect(lab.trie_new(), {"children": {}}, "trie_new()")
    lab.trie_new()["children"]["a"] = {"children": {}}
    expect(lab.trie_new(), {"children": {}}, "trie_new(), after another new trie was changed,")


def set_all(lab, pairs):
    trie = lab.trie_new()
    for key, value in pairs:
        lab.trie_set(trie, key, value)
    return trie


@test("Tries", "trie_set")
def _(lab):
    call = "trie_new() and several calls to trie_set"
    same_trie(set_all(lab, [("dog", "puppy"), ("dot", "."), ("dogma", "rule")]),
              node(None, d=node(None, o=node(None, g=node("puppy", m=node(None, a=node("rule"))), t=node(".")))), call)
    same_trie(set_all(lab, [("i", 1), ("in", 1), ("inn", 0), ("inner", 1), ("i", 2), ("in", 2), ("i", 3)]),
              node(None, i=node(3, n=node(2, n=node(0, e=node(None, r=node(1)))))), call)
    same_trie(set_all(lab, [("", "hello")]), node("hello"), call)
    same_trie(set_all(lab, CITIES.items()), cities(), call)
    same_trie(set_all(lab, [("😁", "😬"), ("😁🙃", "🗿")]), {"children": {"😁": {"value": "😬", "children": {"🙃": {"value": "🗿", "children": {}}}}}}, call)
    for key in NOT_STRINGS:
        raises(TypeError, lambda: lab.trie_set(lab.trie_new(), key, 20), f"trie_set(t, {key!r}, 20)")


@test("Tries", "setting None as a value")
def _(lab):
    trie = lab.trie_new()
    expect(lab.trie_contains(trie, ""), False, 'trie_contains(trie_new(), "")')
    lab.trie_set(trie, "", None)
    expect(lab.trie_contains(trie, ""), True, 'After trie_set(t, "", None), trie_contains(t, "")')
    raises(ValueError, lambda: lab.trie_get(trie, "plum"), 'trie_get(t, "plum")')
    lab.trie_set(trie, "plum", 20)
    expect(lab.trie_get(trie, "plum"), 20, 'After trie_set(t, "plum", 20), trie_get(t, "plum")')
    if lab.trie_get(trie, "") is not None:
        raise Failed('After trie_set(t, "", None), trie_get(t, "") should return None.')
    lab.trie_set(trie, "", 5)
    expect(lab.trie_get(trie, ""), 5, 'After trie_set(t, "", 5), trie_get(t, "")')


@test("Tries", "trie_from_dict")
def _(lab):
    same_trie(lab.trie_from_dict(dict(PAINTING)), painting(), f"trie_from_dict({PAINTING})")
    same_trie(lab.trie_from_dict({}), node(), "trie_from_dict({})")


@test("Tries", "trie_set and trie_items together")
def _(lab):
    pairs = [("ten", ""), ("tea", "drink"), ("teaspoon", ()), ("tap", "pat"), ("to", "from"), ("tow", "row"), ("o", "?"), ("tap", -1000), ("tabby", None)]
    same_items(lab.trie_items(set_all(lab, pairs)), list(dict(pairs).items()), "trie_items, after several calls to trie_set,")
    pairs = [("", ()), ("a", 0), ("ab", set()), ("abc", []), ("abcd", ""), ("abcde", False), ("ad", True)]
    same_items(lab.trie_items(set_all(lab, pairs)), pairs, "trie_items, after several calls to trie_set,")


@test("Tries", "trie_delete")
def _(lab):
    trie = lab.trie_from_dict(dict(PAINTING))
    lab.trie_delete(trie, "colors")
    want = painting()
    del want["children"]["c"]["children"]["o"]["children"]["l"]["children"]["o"]["children"]["r"]["children"]["s"]["value"]
    same_trie(trie, want, f'trie_from_dict({PAINTING}), after trie_delete(t, "colors"),')
    raises(ValueError, lambda: lab.trie_delete(trie, "colors"), "Deleting the same key a second time")
    lab.trie_set(trie, "colors", 3)
    same_items(lab.trie_items(trie), list({**PAINTING, "colors": 3}.items()), "trie_items, after the key was deleted and set again,")
    for key in ("cat", "titl", "", "titles"):
        raises(ValueError, lambda: lab.trie_delete(trie, key), f"trie_delete(t, {key!r}), when that key has no value,")
    for key in NOT_STRINGS:
        raises(TypeError, lambda: lab.trie_delete(trie, key), f"trie_delete(t, {key!r})")
    pairs = {"ten": "", "tea": "drink", "teaspoon": (), "to": "from", "": 500}
    trie = set_all(lab, pairs.items())
    lab.trie_delete(trie, "tea")
    lab.trie_delete(trie, "")
    same_items(lab.trie_items(trie), [("ten", ""), ("teaspoon", ()), ("to", "from")], 'trie_items, after deleting "tea" and "",')


@test("Autocomplete", "word_frequencies on short texts")
def _(lab):
    for text, items in [
        ("pin pin pier pie", {"pin": 2, "pier": 1, "pie": 1}),
        ("Ann ran. Dan ran! Did Dr. Dan ran, too?", {"ann": 1, "ran": 3, "dan": 2, "did": 1, "dr": 1, "too": 1}),
        ("the cat that sat at the top didn't stop", {"the": 2, "cat": 1, "that": 1, "sat": 1, "at": 1, "top": 1, "didnt": 1, "stop": 1}),
    ]:
        got = lab.word_frequencies(text)
        same_items(lab.trie_items(got), list(items.items()), f"trie_items(word_frequencies({text!r}))")
    same_trie(lab.word_frequencies("pin pin pier pie"), node(None, p=node(None, i=node(None, n=node(2), e=node(1, r=node(1))))), 'word_frequencies("pin pin pier pie")')


def check_book(lab, name):
    with open(f"expected/{name}.pickle", "rb") as file:
        want = pickle.load(file)
    same_trie(book(lab, name), want, f"word_frequencies on the text of books/{name}.txt")


@test("Autocomplete", "word_frequencies on Alice in Wonderland")
def _(lab):
    check_book(lab, "alice")


@test("Autocomplete", "word_frequencies on The Wizard of Oz")
def _(lab):
    check_book(lab, "oz")


@test("Autocomplete", "word_frequencies on Frankenstein")
def _(lab):
    check_book(lab, "frankenstein")


@test("Autocomplete", "autocomplete on short texts")
def _(lab):
    for text, prefix, count, answers in [
        ("tea team teammate", "team", 3, [{"team", "teammate"}]),
        ("i in inn innkeeper i in inn i", "i", 2, [{"i", "in"}, {"i", "inn"}]),
        ("ten tea teaspoon tap to tow i ten i i i tap ten tow", "t", 3, [{"ten", "tap", "tow"}]),
        ("bread bride brown", "brim", 3, [set()]),
        ("pin pin pier pie", "pi", None, [{"pin", "pier", "pie"}]),
        ("Straße Straßenbahn Straßenfest Straßenbahn", "straß", None, [{"straße", "straßenbahn", "straßenfest"}]),
        ("Straße Straßenbahn Straßenfest Straßenbahn", "s", 1, [{"straßenbahn"}]),
    ]:
        trie = lab.word_frequencies(text)
        got = lab.autocomplete(trie, prefix) if count is None else lab.autocomplete(trie, prefix, count)
        call = f"autocomplete(word_frequencies({text!r}), {prefix!r}" + (")" if count is None else f", {count})")
        if got not in answers:
            expect(got, answers[0], call)


def check_complete(lab, first, last):
    for name, prefix, count, want in EXPECTED["complete"][first:last]:
        got = lab.autocomplete(book(lab, name), prefix, count)
        call = f"autocomplete({name}, {prefix!r}, {count}), for the frequency trie of books/{name}.txt,"
        must, may = set(want["must"]), set(want["may"])
        if not may:
            same_words(got, must, call)
            continue
        if not isinstance(got, set) or len(got) != want["size"]:
            raise Failed(f"{call} returned {short(got)}. It should be a set of {want['size']} words.")
        if must - got or got - must - may:
            raise Failed(f"{call} returned {short(got, 600)}\nMore frequent words are missing: {short(sorted(must - got))}\nThese are not frequent enough: {short(sorted(got - must - may))}")


@test("Autocomplete", "the most frequent words in a book")
def _(lab):
    check_complete(lab, 0, 28)


@test("Autocomplete", "longer and longer prefixes")
def _(lab):
    check_complete(lab, 28, None)


def big_text():
    letters = "abcdefghijklmnopqrstuvwxyz"
    words = ["aa" + a + b + c for a in letters for b in letters for c in letters]
    return " ".join(words + ["apple", "application", "apple", "apricot", "apricot", "apple", "slowisbad"])


def quick(func, call, limit):
    result = []
    try:
        steps(lambda: result.append(func()), limit)
    except TooMuchWork:
        raise Failed(f"{call} did far too much work. Only a few words in the trie can be part of the result, so it should not look at all of the others.") from None
    return result[0]


@test("Autocomplete", "looks only where it has to", speed=True)
def _(lab):
    trie = lab.word_frequencies(big_text())
    for prefix, count, want in [("ap", 1, {"apple"}), ("ap", 2, {"apple", "apricot"}), ("ap", 3, {"apple", "apricot", "application"}), ("ap", None, {"apple", "apricot", "application"}), ("s", None, {"slowisbad"})]:
        call = f"autocomplete(trie, {prefix!r}, {count}), on a trie with 17,000 words,"
        expect(quick(lambda: lab.autocomplete(trie, prefix, count), call, 5_000), want, call)


def check_filter(lab, text, patterns):
    trie = lab.word_frequencies(text)
    for pattern, want in patterns.items():
        expect(lab.word_filter(trie, pattern), want, f"word_filter(word_frequencies({text!r}), {pattern!r})")


SHORT = "1 ten tea teaspoon tap to tow i ten i i i tap ten tow"


@test("Filter", "patterns with only letters")
def _(lab):
    check_filter(lab, SHORT, {"i": {"i"}, "1": {"1"}, "to": {"to"}, "teaspoon": {"teaspoon"}, "teaspoons": set(), "te": set(), "!": set(), "": set(), "wh" + "ee" * 200: set()})
    trie = lab.word_frequencies(SHORT)
    lab.trie_set(trie, "", 5)
    expect(lab.word_filter(trie, ""), {""}, 'word_filter(t, ""), after trie_set(t, "", 5),')


@test("Filter", "patterns with question marks")
def _(lab):
    text = "I saw a fox with a fig in a box. The fox put 2 figs in 4 bags, and sat. 😲"
    check_filter(lab, text, {
        "?": {"i", "a", "2", "4", "😲"}, "f?x": {"fox"}, "fi?": {"fig"}, "???s": {"figs", "bags"}, "?o?": {"fox", "box"},
        "???": {"saw", "fox", "fig", "box", "the", "put", "and", "sat"}, "fox?": set(), "ca?": set(), "t??????????": set(), "😲?": set(),
        "f" + "?" * 400: set(),
    })


@test("Filter", "patterns with stars")
def _(lab):
    check_filter(lab, SHORT.removeprefix("1 "), {
        "*": {"i", "tap", "teaspoon", "ten", "tow", "to", "tea"}, "???": {"tap", "ten", "tow", "tea"}, "tea*": {"tea", "teaspoon"},
        "t?a*": {"tea", "teaspoon"}, "????*": {"teaspoon"}, "*n": {"ten", "teaspoon"}, "*a*o*": {"teaspoon"}, "*x": set(),
    })
    trie = lab.word_frequencies(SHORT)
    lab.trie_set(trie, "", 5)
    expect(lab.word_filter(trie, "**"), {"", "1", "i", "tap", "teaspoon", "ten", "tow", "to", "tea"}, 'word_filter(t, "**"), for a trie that also has the key "",')


def check_patterns(lab, first, last):
    for name, pattern, want in EXPECTED["filter"][first:last]:
        same_words(lab.word_filter(book(lab, name), pattern), set(want), f"word_filter({name}, {pattern!r}), for the frequency trie of books/{name}.txt,")


@test("Filter", "patterns in Frankenstein, first half")
def _(lab):
    check_patterns(lab, 0, 4)


@test("Filter", "patterns in Frankenstein, second half")
def _(lab):
    check_patterns(lab, 4, 8)


@test("Filter", "patterns in Alice in Wonderland")
def _(lab):
    check_patterns(lab, 8, None)


@test("Filter", "looks only where it has to", speed=True)
def _(lab):
    trie = lab.word_frequencies(big_text())
    call = "word_filter(trie, 'ap*'), on a trie with 17,000 words,"
    expect(quick(lambda: lab.word_filter(trie, "ap*"), call, 5_000), {"apple", "apricot", "application"}, call)
