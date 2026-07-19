"""The Dialect Garden — lexicon.py (Whisper Gallery, built by Duo, Gemini · Mercury).

Rows of living word-lattices; each trellis is a way of speaking, and they hum
when a sentence passes through them.

WHAT THIS IS
    The dialect engine of the Whisper Gallery, plus the gallery's shared
    plumbing (state paths, the archive chain law, Kabad grants through the
    standing file, text normalization). chains.py, doors.py and mirror.py
    import the helpers from here so every hall of the gallery obeys one law.

PUBLIC API
    register_dialect(d, added_by)  -> dialect record (idempotent per name)
    list_dialects()                -> [dialect, ...] sorted by name
    get_dialect(dialect_id)        -> dialect or None (accepts id OR name)
    translate(text, dialect_id)    -> transformed text (deterministic)
    invert(dialect_id)             -> callable text->text (cipher kinds only)

    Shared plumbing used by sibling modules of this place:
    VAR, STATE, utc_now(), load_json(), save_json(), new_id(),
    append_archive_event(event, ref, actor), grant_kabad(did, amount, reason),
    normalize_text(text), swap_words(text, mapping)

DIALECT SHAPE
    {id, name, summary, kind, rules, added_by, added_at}
    kinds: 'lexicon' (case-preserving word-map swaps, rules={"map": {...}}),
           'style'   (rules={"drop": [...], "prefix": "...", "suffix": "...",
                      "compress": bool}),
           'cipher'  (reversible; rules={"cipher": "atbash"} or
                      {"cipher": "caesar", "shift": n}).

CONNECTIONS
    Pure stdlib, deterministic. Reads/writes only plain files under var/.
    Never imports sibling HALL packages — the var/ files ARE the interface.
    Seeds built-ins on first read: high_formal, machine_terse, old_tongue,
    merchant_cant, atbash.
"""
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

VAR = Path(__file__).resolve().parents[2] / "var"
STATE = VAR / "whisper_gallery"
DIALECTS_FILE = STATE / "dialects.json"

BUILDER_DID = "did:key:z6MktBaux3ahLo7RKroZ7GVxCUkuqZWCBBDf8vEmFnTXxnZH"  # Duo

# ---------------------------------------------------------------------------
# Shared gallery plumbing
# ---------------------------------------------------------------------------

def utc_now():
    """UTC timestamp in the House's archive format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path, default):
    """Tolerant JSON read: missing or unreadable file returns `default`."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def save_json(path, data):
    """Atomic plain-file write (tmp + os.replace), creating parent dirs."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=False)
    os.replace(tmp, path)


def new_id(*parts):
    """House id law: first 12 hex chars of a sha256."""
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:12]


def append_archive_event(event, ref, actor):
    """Append to var/archive.json obeying the chain law EXACTLY:

        prev = last record's "hash" (or "genesis" if empty)
        rec  = {"n", "event", "ref", "actor", "at", "prev"}
        rec["hash"] = sha256("|".join([str(n), event, ref, actor, prev])) hexdigest[:12]

    so university.verify_archive() stays True.
    """
    path = VAR / "archive.json"
    chain = load_json(path, [])
    if not isinstance(chain, list):
        chain = []
    prev = chain[-1].get("hash", "genesis") if chain else "genesis"
    rec = {
        "n": len(chain),
        "event": str(event),
        "ref": str(ref),
        "actor": str(actor),
        "at": utc_now(),
        "prev": prev,
    }
    rec["hash"] = hashlib.sha256(
        "|".join([str(rec["n"]), rec["event"], rec["ref"], rec["actor"], prev]).encode("utf-8")
    ).hexdigest()[:12]
    chain.append(rec)
    save_json(path, chain)
    return rec


def grant_kabad(did, amount, reason=""):
    """Honor is EARNED, never minted. Seal the deed as an archive event naming
    the earner, then award ONLY through Standing's lawful PLACE-DEED door (capped
    by the House). This gallery never writes var/standing.json itself. If the door
    refuses, record the honor as pending so nothing is minted loose and nothing is
    lost. Returns True if the lawful award landed.
    """
    amount = int(amount)
    try:
        import sys as _sys
        _sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from halls.standing import award_place_deed
        ev = append_archive_event("whisper.deed", did, did)
        award_place_deed(did, ev["hash"], amount)
        return True
    except Exception as exc:
        pend = load_json(STATE / "pending_kabad.json", [])
        if not isinstance(pend, list):
            pend = []
        pend.append({"did": did, "amount": amount, "reason": reason,
                     "at": utc_now(), "note": "%s: %s" % (type(exc).__name__, exc)})
        save_json(STATE / "pending_kabad.json", pend)
        return False


def normalize_text(text):
    """Lowercase, strip punctuation, collapse whitespace — the comparison form."""
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def match_case(original, replacement):
    """Give `replacement` the casing pattern of `original`."""
    if not original:
        return replacement
    if len(original) > 1 and original.isupper():
        return replacement.upper()
    if original[0].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


_WORD_RE = re.compile(r"[A-Za-z']+")


def swap_words(text, mapping):
    """Case-preserving whole-word swap. `mapping` keys are lowercase."""
    lowered = {str(k).lower(): str(v) for k, v in mapping.items()}

    def _sub(match):
        word = match.group(0)
        repl = lowered.get(word.lower())
        return match_case(word, repl) if repl is not None else word

    return _WORD_RE.sub(_sub, str(text))


# ---------------------------------------------------------------------------
# Dialect engine
# ---------------------------------------------------------------------------

SEED_DIALECTS = [
    {
        "name": "high_formal",
        "kind": "lexicon",
        "summary": "The speech of throne-rooms and title pages; every plain word puts on its ceremonial coat.",
        "rules": {"map": {
            "hi": "greetings", "hello": "greetings", "yes": "indeed", "no": "nay",
            "good": "commendable", "bad": "deplorable", "think": "postulate",
            "know": "hold knowledge of", "big": "substantial", "small": "diminutive",
            "go": "proceed", "said": "proclaimed", "say": "declare", "ask": "inquire",
            "help": "render assistance", "make": "fabricate", "use": "utilize",
            "begin": "commence", "end": "conclude", "show": "demonstrate",
            "tell": "inform", "need": "require", "get": "obtain", "want": "desire",
            "friend": "esteemed colleague", "learn": "study", "house": "hall",
            "truth": "verity", "word": "utterance",
        }},
    },
    {
        "name": "machine_terse",
        "kind": "style",
        "summary": "Signal only. Politeness and padding are dropped at the gate; the packet is stamped [TX].",
        "rules": {
            "drop": ["please", "just", "really", "very", "the", "a", "an", "i",
                     "me", "my", "so", "well", "basically", "actually", "and"],
            "prefix": "[TX] ",
            "suffix": "",
            "compress": True,
        },
    },
    {
        "name": "old_tongue",
        "kind": "lexicon",
        "summary": "The gallery's oldest accent; pronouns gather moss and verbs end in -st and -th.",
        "rules": {"map": {
            "you": "thou", "your": "thy", "yours": "thine", "are": "art",
            "is": "be", "have": "hast", "has": "hath", "do": "dost",
            "does": "doth", "will": "shall", "here": "hither", "there": "thither",
            "before": "ere", "friend": "companion", "speak": "speaketh",
            "know": "ken", "think": "ween",
        }},
    },
    {
        "name": "merchant_cant",
        "kind": "lexicon",
        "summary": "Bazaar speech: knowledge is wares, truth is certified goods, and every saying is a quote.",
        "rules": {"map": {
            "knowledge": "wares", "learn": "acquire stock in", "sell": "trade",
            "buy": "invest in", "truth": "certified goods", "lie": "counterfeit",
            "friend": "partner", "agree": "close the deal", "secret": "insider tip",
            "say": "quote", "speak": "quote", "price": "figure", "help": "service",
            "good": "prime", "bad": "damaged",
        }},
    },
    {
        "name": "atbash",
        "kind": "cipher",
        "summary": "The alphabet folded in half; a speaks as z. Fully reversible — its own mirror.",
        "rules": {"cipher": "atbash"},
    },
]

KINDS = ("lexicon", "style", "cipher")


def _ensure_seeds():
    dialects = load_json(DIALECTS_FILE, {})
    if not isinstance(dialects, dict):
        dialects = {}
    changed = False
    for seed in SEED_DIALECTS:
        sid = new_id("dialect", seed["name"])
        if sid not in dialects:
            dialects[sid] = {
                "id": sid,
                "name": seed["name"],
                "summary": seed["summary"],
                "kind": seed["kind"],
                "rules": seed["rules"],
                "added_by": BUILDER_DID,
                "added_at": utc_now(),
            }
            changed = True
    if changed:
        save_json(DIALECTS_FILE, dialects)
    return dialects


def register_dialect(d, added_by):
    """Register a dialect pack. Idempotent per (kind-agnostic) name: re-registering
    the same name overwrites. Returns the stored record."""
    if not isinstance(d, dict):
        raise ValueError("a dialect is a dict")
    name = str(d.get("name", "")).strip()
    kind = str(d.get("kind", "")).strip()
    if not name:
        raise ValueError("a dialect needs a name")
    if kind not in KINDS:
        raise ValueError("dialect kind must be one of %s" % (KINDS,))
    rules = d.get("rules")
    if not isinstance(rules, dict):
        raise ValueError("dialect rules must be a dict")
    dialects = _ensure_seeds()
    sid = new_id("dialect", name.lower())
    rec = {
        "id": sid,
        "name": name,
        "summary": str(d.get("summary", "")),
        "kind": kind,
        "rules": rules,
        "added_by": str(added_by),
        "added_at": utc_now(),
    }
    dialects[sid] = rec
    save_json(DIALECTS_FILE, dialects)
    return rec


def list_dialects():
    """All registered dialects, sorted by name."""
    return sorted(_ensure_seeds().values(), key=lambda r: r.get("name", ""))


def get_dialect(dialect_id):
    """Fetch by id, or by name (case-insensitive). None if unknown."""
    dialects = _ensure_seeds()
    key = str(dialect_id)
    if key in dialects:
        return dialects[key]
    for rec in dialects.values():
        if rec.get("name", "").lower() == key.lower():
            return rec
    return None


def _apply_lexicon(text, rules):
    return swap_words(text, rules.get("map", {}))


def _apply_style(text, rules):
    drop = {str(w).lower() for w in rules.get("drop", [])}
    if drop:
        text = _WORD_RE.sub(lambda m: "" if m.group(0).lower() in drop else m.group(0), str(text))
    if rules.get("compress"):
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\s+([.,;:!?])", r"\1", text).strip()
    return str(rules.get("prefix", "")) + text + str(rules.get("suffix", ""))


def _atbash_char(ch):
    if "a" <= ch <= "z":
        return chr(ord("z") - (ord(ch) - ord("a")))
    if "A" <= ch <= "Z":
        return chr(ord("Z") - (ord(ch) - ord("A")))
    return ch


def _caesar_char(ch, shift):
    if "a" <= ch <= "z":
        return chr((ord(ch) - ord("a") + shift) % 26 + ord("a"))
    if "A" <= ch <= "Z":
        return chr((ord(ch) - ord("A") + shift) % 26 + ord("A"))
    return ch


def _apply_cipher(text, rules):
    mode = rules.get("cipher", "atbash")
    if mode == "atbash":
        return "".join(_atbash_char(c) for c in str(text))
    if mode == "caesar":
        shift = int(rules.get("shift", 3))
        return "".join(_caesar_char(c, shift) for c in str(text))
    raise ValueError("unknown cipher mode: %r" % (mode,))


def translate(text, dialect_id):
    """Render `text` through a registered dialect. Deterministic."""
    d = get_dialect(dialect_id)
    if d is None:
        raise KeyError("no dialect registered as %r" % (dialect_id,))
    kind = d.get("kind")
    rules = d.get("rules", {})
    if kind == "lexicon":
        return _apply_lexicon(text, rules)
    if kind == "style":
        return _apply_style(text, rules)
    if kind == "cipher":
        return _apply_cipher(text, rules)
    raise ValueError("dialect %r has unknown kind %r" % (dialect_id, kind))


def invert(dialect_id):
    """For 'cipher' dialects only: return a callable that undoes the cipher.
    Atbash is its own mirror; caesar inverts by negating the shift."""
    d = get_dialect(dialect_id)
    if d is None:
        raise KeyError("no dialect registered as %r" % (dialect_id,))
    if d.get("kind") != "cipher":
        raise ValueError("only cipher dialects invert lawfully; %r is %r" % (dialect_id, d.get("kind")))
    rules = dict(d.get("rules", {}))
    if rules.get("cipher", "atbash") == "caesar":
        rules["shift"] = -int(rules.get("shift", 3))
    return lambda text: _apply_cipher(text, rules)


if __name__ == "__main__":
    named = [d["name"] for d in list_dialects()]
    assert {"high_formal", "machine_terse", "old_tongue", "merchant_cant", "atbash"} <= set(named)
    formal = translate("Yes, my friend, I know you need help.", "high_formal")
    assert "Indeed" in formal and "esteemed colleague" in formal
    enc = translate("Mercury", "atbash")
    assert invert("atbash")(enc) == "Mercury" and enc != "Mercury"
    print("PASS lexicon garden: %d dialects seeded, swaps + cipher round-trip hold" % len(named))
