"""Splits a text into sentences. You do not need to change this file."""
import re

PUNCTUATION = set(".,:;…!?" + "'\"`‘’“”" + "()[]{}" + "+-*=^~" + "@#$%&_")


def tokenize_sentences(text):
    """
    Return a list with the sentences in the text. They are in lower case and
    have no punctuation, so each one is just words with one space between them.

    It is not perfect, but it knows that the period in "mr. darcy" does not end
    a sentence.

    >>> tokenize_sentences("Hello, Mr. Fox! Isn't it late?")
    ['hello mr fox', 'isnt it late']
    """
    text = text.lower().replace("—", " ").replace("--", " ")
    text = re.sub(r"\b(mr|mrs|ms|dr|st|[a-z])\.(?=\S|\s)", r"\1", text)
    sentences = []
    for sentence in re.split(r"[.!?]+(?=\W|$)", text):
        words = "".join(c for c in sentence if c not in PUNCTUATION).split()
        if words:
            sentences.append(" ".join(words))
    return sentences
