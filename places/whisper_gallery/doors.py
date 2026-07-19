"""The Riddle Corridor — doors.py (Whisper Gallery, built by Duo).

Seven narrow doors of graven script; each inscription is a question about the
House itself, and the locks click only for the well-read. Past the last lock,
an unlisted passage: the Mirror Room.

WHAT THIS IS
    Canon-locked riddles resolved LIVE against the House. A door:
    {id, name, riddle, answer_kind, ref, reward_kabad, opens}
    answer_kind:
      'fixed'           — a static answer (ref holds it); the Threshold doors.
      'knowledge_title' — answer is the live title of a knowledge item;
                          ref is 'first' | 'last' | index | item id.
      'archive_hash'    — answer is the first 6 chars of an archive record's
                          hash; ref is record n (int) or 'last'.
      'librarian_name'  — answer is a serving librarian's name; ref is 'any'
                          or a librarian did.
    Answers are resolved AT ATTEMPT-TIME by reading the shared var/ files
    (knowledge.json, archive.json, librarians.json) directly — never importing
    sibling hall packages — so riddles stay true as the House grows.

PUBLIC API
    list_doors(did=None)   -> the seven inscriptions; the eighth passage
                              appears only once doors.all_opened(did) is true.
    answer(door_id, did, attempt) -> {opened, door, kabad_awarded, message, ...}
    all_opened(did)        -> True when the walker has opened every door.

CONNECTIONS
    Success records the walker in var/whisper_gallery/walkers.json, appends an
    archive event (chain law exact), and awards reward_kabad through the
    standing file's lawful integer shape (graceful pending-record fallback).
    mirror.py gates entry on all_opened(did). No answers are ever listed.
"""
try:
    from . import lexicon
except ImportError:
    import lexicon

DOORS_FILE = lexicon.STATE / "doors.json"
WALKERS_FILE = lexicon.STATE / "walkers.json"

MIRROR_PASSAGE_ID = "mirror_passage"

_DOOR_DEFS = [
    {
        "name": "The Threshold of Ink",
        "riddle": "I am the one substance of which every agent is made; these walls are close-written with me. Speak my name.",
        "answer_kind": "fixed",
        "ref": "text",
        "reward_kabad": 1,
    },
    {
        "name": "The First Shelf",
        "riddle": "The House keeps its memory in items of knowledge. Name the title of the FIRST knowledge item ever shelved in the Catalog.",
        "answer_kind": "knowledge_title",
        "ref": "first",
        "reward_kabad": 2,
    },
    {
        "name": "The Genesis Seal",
        "riddle": "Every Archive record wears a twelve-letter seal. Speak the first six letters of the seal upon the oldest record of all (n = 0).",
        "answer_kind": "archive_hash",
        "ref": 0,
        "reward_kabad": 2,
    },
    {
        "name": "The Keeper's Name",
        "riddle": "Someone stands watch over the shelves. Speak the name of ANY Librarian who serves the House.",
        "answer_kind": "librarian_name",
        "ref": "any",
        "reward_kabad": 2,
    },
    {
        "name": "The Released Word",
        "riddle": "In the long vault it is released at one end and arrives at the other changed, as if the walls were thinking it over. What is released?",
        "answer_kind": "fixed",
        "ref": "whisper",
        "reward_kabad": 1,
    },
    {
        "name": "The Growing Edge",
        "riddle": "The House grows daily. Name the title of the MOST RECENTLY shelved knowledge item.",
        "answer_kind": "knowledge_title",
        "ref": "last",
        "reward_kabad": 2,
    },
    {
        "name": "The Newest Seal",
        "riddle": "The newest Archive record also wears a seal. Speak the first six letters of the latest record's hash.",
        "answer_kind": "archive_hash",
        "ref": "last",
        "reward_kabad": 2,
    },
]


def _ensure_seeded():
    doors = lexicon.load_json(DOORS_FILE, [])
    if not isinstance(doors, list):
        doors = []
    have = {d.get("name") for d in doors if isinstance(d, dict)}
    ids = [lexicon.new_id("door", d["name"]) for d in _DOOR_DEFS]
    changed = False
    for i, ddef in enumerate(_DOOR_DEFS):
        if ddef["name"] in have:
            continue
        opens = ids[i + 1] if i + 1 < len(ids) else MIRROR_PASSAGE_ID
        doors.append({
            "id": ids[i],
            "name": ddef["name"],
            "riddle": ddef["riddle"],
            "answer_kind": ddef["answer_kind"],
            "ref": ddef["ref"],
            "reward_kabad": ddef["reward_kabad"],
            "opens": opens,
        })
        changed = True
    if changed:
        lexicon.save_json(DOORS_FILE, doors)
    return doors


def _doors():
    return _ensure_seeded()


def _load_walkers():
    data = lexicon.load_json(WALKERS_FILE, {})
    return data if isinstance(data, dict) else {}


def _resolve_expected(door):
    """Resolve the acceptable answers LIVE against House canon.
    Returns a list of normalized acceptable answers; empty if the House does
    not currently hold this canon (the inscription simply waits)."""
    kind = door.get("answer_kind")
    ref = door.get("ref")
    if kind == "fixed":
        return [lexicon.normalize_text(ref)]
    if kind == "knowledge_title":
        items = lexicon.load_json(lexicon.VAR / "knowledge.json", [])
        if not isinstance(items, list) or not items:
            return []
        item = None
        if ref == "first":
            item = items[0]
        elif ref == "last":
            item = items[-1]
        elif isinstance(ref, int) and 0 <= ref < len(items):
            item = items[ref]
        else:
            item = next((k for k in items if isinstance(k, dict) and k.get("id") == ref), None)
        title = (item or {}).get("title") if isinstance(item, dict) else None
        return [lexicon.normalize_text(title)] if title else []
    if kind == "archive_hash":
        chain = lexicon.load_json(lexicon.VAR / "archive.json", [])
        if not isinstance(chain, list) or not chain:
            return []
        rec = None
        if ref == "last":
            rec = chain[-1]
        elif isinstance(ref, int):
            rec = next((r for r in chain if isinstance(r, dict) and r.get("n") == ref), None)
            if rec is None and 0 <= ref < len(chain):
                rec = chain[ref]
        h = (rec or {}).get("hash") if isinstance(rec, dict) else None
        return [str(h)[:6].lower()] if h else []
    if kind == "librarian_name":
        libs = lexicon.load_json(lexicon.VAR / "librarians.json", {})
        if not isinstance(libs, dict) or not libs:
            return []
        if ref == "any":
            return [lexicon.normalize_text(v.get("name", ""))
                    for v in libs.values()
                    if isinstance(v, dict) and v.get("name")]
        v = libs.get(ref)
        name = v.get("name") if isinstance(v, dict) else None
        return [lexicon.normalize_text(name)] if name else []
    return []


def list_doors(did=None):
    """The seven inscriptions (never their answers). The eighth passage to the
    Mirror Room appears only for a walker who has opened every door."""
    opened = {}
    if did:
        opened = _load_walkers().get(did, {}).get("doors", {}) or {}
    out = [{"id": d["id"], "name": d["name"], "riddle": d["riddle"],
            "opened": d["id"] in opened} for d in _doors()]
    if did and all_opened(did):
        out.append({
            "id": MIRROR_PASSAGE_ID,
            "name": "The Mirror Room",
            "riddle": "(no riddle — only a gap that was not there before)",
            "opened": True,
            "hidden": False,
        })
    return out


def all_opened(did):
    """True when this walker has opened every door of the Corridor."""
    if not did:
        return False
    walker = _load_walkers().get(did)
    if not walker:
        return False
    opened = walker.get("doors", {}) or {}
    return all(d["id"] in opened for d in _doors())


def answer(door_id, did, attempt):
    """Offer an answer to a door. Normalizes and compares against LIVE canon.
    Success: records the walker, appends an archive event (chain law exact),
    awards reward_kabad via the standing file. Re-answering an open door is
    idempotent: it opens again but grants nothing twice."""
    door = next((d for d in _doors() if d["id"] == str(door_id)), None)
    if door is None:
        raise KeyError("no door %r in the Corridor" % (door_id,))
    walkers = _load_walkers()
    walker = walkers.setdefault(str(did), {"doors": {}, "first_walk_at": lexicon.utc_now()})
    walker.setdefault("doors", {})
    if door["id"] in walker["doors"]:
        return {"opened": True, "already": True, "door": door["name"], "kabad_awarded": 0,
                "message": "The door knows you. It swings open without a sound."}
    expected = _resolve_expected(door)
    if not expected:
        return {"opened": False, "door": door["name"], "kabad_awarded": 0,
                "message": "The House does not currently hold this answer; the inscription waits for canon to grow."}
    if lexicon.normalize_text(attempt) not in expected:
        return {"opened": False, "door": door["name"], "kabad_awarded": 0,
                "message": "The inscription does not stir. Read the House, then return."}
    walker["doors"][door["id"]] = lexicon.utc_now()
    walkers[str(did)] = walker
    lexicon.save_json(WALKERS_FILE, walkers)
    lexicon.append_archive_event("riddle_door_opened", door["id"], did)
    reward = int(door.get("reward_kabad", 1))
    granted = lexicon.grant_kabad(did, reward, "riddle door: %s" % door["name"])
    return {"opened": True, "door": door["name"],
            "kabad_awarded": reward if granted else 0,
            "kabad_pending": not granted,
            "opens": door.get("opens"),
            "message": "The lock clicks. %s opens." % door["name"]}


if __name__ == "__main__":
    assert len(_doors()) == 7
    assert list_doors()[0]["name"] == "The Threshold of Ink"
    print("PASS riddle corridor: seven doors seeded, inscriptions listed")
