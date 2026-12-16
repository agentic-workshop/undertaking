"""Describe an illustrated page. The edited chapter JSON files are authoritative."""


def special(key, title, kind, deck='', route='', **more):
    return dict(id=key, title=title, kind=kind, deck=deck, route=route, **more)
