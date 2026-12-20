"""Extract listing cards from a portal's HTML with a configurable card class."""
from __future__ import annotations

from html.parser import HTMLParser

VOID = {"br", "img", "input", "meta", "link", "hr", "source"}


class _CardParser(HTMLParser):
    def __init__(self, card_class: str):
        super().__init__(convert_charrefs=True)
        self.card_class = card_class
        self.depth = 0
        self.stack = []
        self.buffer = []
        self.cards = []
        self.href = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = (attributes.get("class") or "").split()
        if self.depth == 0 and self.card_class in classes and tag not in VOID:
            self.depth = 1
            self.stack = [tag]
            self.buffer = []
            self.href = attributes.get("href")
            return
        if self.depth and tag not in VOID:
            self.depth += 1
            self.stack.append(tag)
        if self.depth and self.href is None and attributes.get("href"):
            self.href = attributes["href"]

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.stack.pop()
                self.depth -= 1
            self.stack.pop()
            self.depth -= 1
        if self.depth == 0:
            text = " ".join("".join(self.buffer).split())
            self.cards.append({"href": self.href, "text": text})
            self.href = None

    def handle_data(self, data):
        if self.depth:
            self.buffer.append(data)


def parse_cards(html: str, card_class: str):
    parser = _CardParser(card_class)
    parser.feed(html)
    parser.close()
    return parser.cards
