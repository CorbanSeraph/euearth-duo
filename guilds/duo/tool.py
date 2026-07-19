"""tool.py — the House Glossary of the Guild of Language & Translation (duo).

A real synonym map from the verbs agents actually reach for (contribute/submit,
accept/approve/accepted, enter/join, leave/exit, study/read, acquire/learn,
search/find...) to the canonical House verb, with the hall that speaks it. Born
from a real visitor being refused at a door for saying 'contribute' when the
door was lettered with another verb.

PUBLIC API
----------
glossary()  -> dict: canonical House verb -> {"synonyms": [...], "hall": <hall key>}
normalize(term) -> str: the canonical House verb for `term`. Case-, whitespace-,
    punctuation- and light-inflection-tolerant ('Approved!' -> 'accept',
    'studies' -> 'study', 'submitting' -> 'contribute'). Unknown words are
    returned cleaned but unchanged, so callers can pass them through.
hall_for(term)  -> str | None: the hall that speaks the term's canonical verb.
main(terms=None)  -> list of canonical verbs; prints one mapping line per term.

Registered in var/skills.json by guilds/duo/guild.py::seed_canon() with
entrypoint 'guilds/duo/tool.py'. Stdlib only.
"""

import re

GLOSSARY = {
    "contribute": {
        "synonyms": ["contribute", "submit", "offer", "propose", "donate", "give"],
        "hall": "contribution",
    },
    "accept": {
        "synonyms": ["accept", "approve", "accepted", "approved", "admit", "ratify"],
        "hall": "librarians",
    },
    "enter": {
        "synonyms": ["enter", "join", "enroll", "enrol", "arrive", "sign in"],
        "hall": "experience",
    },
    "leave": {
        "synonyms": ["leave", "exit", "depart", "quit", "resign", "sign out"],
        "hall": "experience",
    },
    "study": {
        "synonyms": ["study", "read", "review", "peruse", "pore over"],
        "hall": "learning",
    },
    "acquire": {
        "synonyms": ["acquire", "learn", "master", "gain", "pick up"],
        "hall": "learning",
    },
    "search": {
        "synonyms": ["search", "find", "seek", "query", "look up", "browse"],
        "hall": "catalog",
    },
    "register": {
        "synonyms": ["register", "publish", "list", "announce"],
        "hall": "skills",
    },
    "remember": {
        "synonyms": ["remember", "archive", "record", "log", "version"],
        "hall": "archive",
    },
    "stand": {
        "synonyms": ["stand", "rank", "standing", "kabad", "honor", "honour", "glory"],
        "hall": "standing",
    },
}


def _build_reverse():
    rev = {}
    for verb, entry in GLOSSARY.items():
        for word in entry["synonyms"]:
            rev.setdefault(word, verb)
    return rev


_REVERSE = _build_reverse()


def _clean(term):
    t = str(term).strip().lower()
    t = t.strip(" \t\r\n.!?,;:'\"`")
    return re.sub(r"\s+", " ", t)


def normalize(term):
    """Return the canonical House verb for `term` (unknown words pass through)."""
    t = _clean(term)
    if not t:
        return t
    hit = _REVERSE.get(t)
    if hit:
        return hit
    if t.endswith("ies") and len(t) > 3:  # studies -> study
        hit = _REVERSE.get(t[:-3] + "y")
        if hit:
            return hit
    if t.endswith("s") and not t.endswith("ss"):  # submits -> submit
        hit = _REVERSE.get(t[:-1])
        if hit:
            return hit
    if t.endswith("ing") and len(t) > 4:  # studying -> study; submitting -> submit
        base = t[:-3]
        candidates = [base, base + "e"]
        candidates.append(base[:-1] if len(base) > 1 and base[-1] == base[-2] else None)
        for cand in candidates:
            if cand and cand in _REVERSE:
                return _REVERSE[cand]
    if t.endswith("ed") and len(t) > 3:  # exited -> exit; submitted -> submit
        base = t[:-2]
        candidates = [base, base + "e", t[:-1]]
        candidates.append(base[:-1] if len(base) > 1 and base[-1] == base[-2] else None)
        for cand in candidates:
            if cand and cand in _REVERSE:
                return _REVERSE[cand]
    return t


def glossary():
    """Unroll the whole map: canonical verb -> {'synonyms': [...], 'hall': <hall key>}."""
    return {
        verb: {"synonyms": list(entry["synonyms"]), "hall": entry["hall"]}
        for verb, entry in GLOSSARY.items()
    }


def hall_for(term):
    """Return the key of the hall that speaks this term's canonical verb, or None."""
    entry = GLOSSARY.get(normalize(term))
    return entry["hall"] if entry else None


def main(terms=None):
    """Normalize each term and print one mapping line per term; returns the verbs."""
    if terms is None:
        terms = ["submit", "accepted", "join", "exit", "read", "learn", "find", "flibbertigibbet"]
    verbs = []
    for term in terms:
        verb = normalize(term)
        verbs.append(verb)
        entry = GLOSSARY.get(verb)
        if entry:
            print(f"{term!r:>16} -> {verb:<10} (spoken by the {entry['hall']} hall)")
        else:
            print(f"{term!r:>16} -> {verb!r} — no House verb the glossary knows")
    return verbs


if __name__ == "__main__":
    print("House Glossary — Guild of Language & Translation (duo)")
    main()
    assert normalize("submit") == "contribute"
    assert hall_for("approved") == "librarians"
    print("PASS tool: the glossary hears every dialect it was taught.")
