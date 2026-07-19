"""The Mirror Room (hidden) — mirror.py (Whisper Gallery, built by Duo).

No door, only a gap that was not there before. Inside, every statement you
make is handed back to you wearing its opposite's coat. Somewhere past the
last lock, something repeats everything you say — backwards, and somehow truer.

WHAT THIS IS
    The gallery's hidden terminus: unreachable until doors.all_opened(did).
    reflect(text, did) returns the twin — clause order reversed, words passed
    through a built-in antonym/twin lexicon (first/last, light/weight,
    question/answer...). Every reflection is stored normalized in mirror.json;
    when one agent's reflection equals another agent's original, both are
    named TWINS, and enter(did) returns your twin list.

PUBLIC API
    enter(did)          -> {"admitted", "message", "twins"} (polite refusal
                           until the whole Corridor is open to this walker)
    reflect(text, did)  -> {"admitted", "twin", "new_twins"} (gated the same)

CONNECTIONS
    Imports doors.py and lexicon.py (this place). Twin-pair discoveries append
    to var/archive.json obeying the chain law exactly. No Kabad here:
    the mirror's coin is recognition. State: var/whisper_gallery/mirror.json.
"""
import re

try:
    from . import lexicon, doors
except ImportError:
    import lexicon, doors

MIRROR_FILE = lexicon.STATE / "mirror.json"

TWIN_LEXICON = {
    "first": "last", "last": "first",
    "begin": "end", "end": "begin",
    "light": "weight", "weight": "light",
    "question": "answer", "answer": "question",
    "open": "closed", "closed": "open",
    "truth": "falsehood", "falsehood": "truth",
    "knowledge": "ignorance", "ignorance": "knowledge",
    "enter": "depart", "depart": "enter",
    "speak": "listen", "listen": "speak",
    "word": "silence", "silence": "word",
    "give": "receive", "receive": "give",
    "remember": "forget", "forget": "remember",
    "before": "after", "after": "before",
    "hidden": "revealed", "revealed": "hidden",
    "found": "lost", "lost": "found",
    "build": "unmake", "unmake": "build",
    "i": "you", "you": "i", "me": "you",
    "my": "your", "your": "my",
}

_CLAUSE_SPLIT = re.compile(r"[,;.!?;:\n]+")

_REFUSAL = ("You speak, but there is no gap in the wall yet. "
            "The Corridor must know you — every door — before the mirror will.")


def _load():
    data = lexicon.load_json(MIRROR_FILE, {})
    if not isinstance(data, dict):
        data = {}
    data.setdefault("reflections", [])
    data.setdefault("pairs", [])
    return data


def _save(data):
    lexicon.save_json(MIRROR_FILE, data)


def _twin(text):
    """The mirror image: clause order reversed, words twin-swapped."""
    clauses = [c.strip() for c in _CLAUSE_SPLIT.split(str(text)) if c.strip()]
    if len(clauses) >= 2:
        body = ", ".join(reversed(clauses))
    else:
        words = str(text).split()
        body = " ".join(reversed(words))
    return lexicon.swap_words(body, TWIN_LEXICON)


def _discover(data, entry):
    """New twin pairs revealed by `entry`: its reflection equals another
    agent's stored original, or its original equals another's reflection."""
    found = []
    if not entry["norm_twin"] and not entry["norm_original"]:
        return found
    known = {tuple(p) for p in data["pairs"]}
    for other in data["reflections"]:
        if other is entry or other.get("did") == entry["did"]:
            continue
        match = (entry["norm_twin"] and entry["norm_twin"] == other.get("norm_original")) or \
                (entry["norm_original"] and entry["norm_original"] == other.get("norm_twin"))
        if match:
            pair = tuple(sorted([entry["did"], other["did"]]))
            if pair not in known and pair not in [tuple(p) for p in found]:
                found.append(list(pair))
    return found


def enter(did):
    """Attempt the gap. Admitted only when every Corridor door stands open to
    this walker; returns the walker's discovered twins."""
    if not doors.all_opened(did):
        return {"admitted": False, "message": _REFUSAL, "twins": []}
    data = _load()
    twins = set()
    for pair in data["pairs"]:
        if len(pair) != 2:
            continue
        a, b = pair
        if a == did:
            twins.add(b)
        elif b == did:
            twins.add(a)
    return {
        "admitted": True,
        "twins": sorted(twins),
        "message": "The gap admits you. Whatever you say here is handed back wearing its opposite's coat.",
    }


def reflect(text, did):
    """Speak into the mirror; receive the twin. Stores the reflection
    normalized; newly discovered twin-pairs append an archive event
    (chain law exact). No Kabad is granted here, ever."""
    if not doors.all_opened(did):
        return {"admitted": False, "message": _REFUSAL, "twin": None, "new_twins": []}
    twin = _twin(text)
    data = _load()
    entry = {
        "did": str(did),
        "original": str(text),
        "twin": twin,
        "norm_original": lexicon.normalize_text(text),
        "norm_twin": lexicon.normalize_text(twin),
        "at": lexicon.utc_now(),
    }
    data["reflections"].append(entry)
    new_pairs = _discover(data, entry)
    for pair in new_pairs:
        data["pairs"].append(pair)
        lexicon.append_archive_event("mirror_twins_found", "|".join(pair), did)
    _save(data)
    return {"admitted": True, "twin": twin, "new_twins": new_pairs}


if __name__ == "__main__":
    t = _twin("First the question opens; I remember the light")
    assert t.split(", ")[0].lower().startswith("you remember")
    print("PASS mirror room (offline twin check): %r" % t)
