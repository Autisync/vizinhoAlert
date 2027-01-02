"""Portugal and United Kingdom flags for choosing the language. Drawn, because Windows shows no flag emoji."""
from html import escape

FLAGS = {
    "pt": (
        '<path fill="#d52b1e" d="M0 0h24v16H0z"/><path fill="#046a38" d="M0 0h9.6v16H0z"/><circle cx="9.6" cy="8" r="3.5" fill="#ffe900"/>'
        '<path fill="#d52b1e" d="M7.6 5.8h4v2.7a2 2 0 0 1-4 0z"/><path fill="#fff" d="M8.4 6.6h2.4v1.9a1.2 1.2 0 0 1-2.4 0z"/>'
        '<circle cx="9.6" cy="8" r=".7" fill="#039"/>'
    ),
    "en": (
        '<path fill="#012169" d="M0 0h24v16H0z"/><path stroke="#fff" stroke-width="3.2" d="M0 0l24 16M24 0L0 16"/>'
        '<path stroke="#c8102e" stroke-width="1.3" d="M0 0l24 16M24 0L0 16"/><path stroke="#fff" stroke-width="5.3" d="M12 0v16M0 8h24"/>'
        '<path stroke="#c8102e" stroke-width="3.2" d="M12 0v16M0 8h24"/>'
    ),
}
NAMES = {"pt": "Português", "en": "English"}

CSS = (
    ".langs{display:flex;gap:2px}.langs>*{display:grid;place-items:center;width:44px;height:44px;opacity:.55;transition:opacity .2s}"
    ".langs a:hover,.langs [aria-current]{opacity:1}.langs svg{display:block;width:27px;height:18px;border-radius:4px}"
    ".langs [aria-current] svg{outline:2px solid #f4f1ea;outline-offset:2px}"
)


def language_links(current: str, other_href: str) -> str:
    """Both flags: the page's own language is marked, the other one is a link."""
    out = ""
    for code, flag in FLAGS.items():
        name = NAMES[code]
        svg = f'<svg viewBox="0 0 24 16" aria-hidden="true">{flag}</svg>'
        if code == current:
            out += f'<span role="img" aria-current="true" aria-label="{name}" title="{name}">{svg}</span>'
        else:
            out += f'<a href="{escape(other_href)}" hreflang="{code}" aria-label="{name}" title="{name}">{svg}</a>'
    return f'<div class="langs">{out}</div>'
