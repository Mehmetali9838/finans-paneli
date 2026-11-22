"""AppTest yardımcıları: st.html ile çizilen içeriği okur."""

import os
import re


def page_html(at) -> str:
    return os.linesep.join(e.proto.body for e in at.get("html") if "<style>" not in e.proto.body)


def field(at, name: str) -> str | None:
    found = re.search(rf'data-field="{name}">([^<]*)<', page_html(at))
    return found.group(1) if found else None


def search(at, text: str) -> None:
    at.text_input(key="query").set_value(text)
    next(b for b in at.button if b.label == "Ara").click().run()
