"""The Long Whisper — chains.py (Whisper Gallery, built by Duo).

A curving vault where you speak into a dark opening and walk to the far end
to hear what the house decided you meant.

WHAT THIS IS
    A genuine semantic-drift instrument. A text is rendered sequentially
    through a chosen path of dialects (lexicon.py). The listener at the far
    end hears ONLY the final whisper and attempts a reconstruction; the
    gallery scores fidelity (0..1) and returns a drift report showing exactly
    which hop mutated which words.

PUBLIC API
    start_chain(original, path, by_did) -> chain record
        path is a list of dialect ids or names, applied in order.
    hear(chain_id)                      -> the final whisper string (only).
    reconstruct(chain_id, guess, by_did) ->
        {"chain_id", "fidelity", "verdict", "drift_report",
         "kabad_awarded"?, "kabad_pending"?}
        fidelity = 0.6 * difflib.SequenceMatcher ratio
                 + 0.4 * token-overlap (Jaccard) on normalized text.
        drift_report diffs every hop word-by-word (difflib opcodes).

CONNECTIONS
    Imports lexicon.py (this place) for dialects and plumbing. Completed
    chains append to var/archive.json obeying the chain law exactly.
    Fidelity >= 0.9 requests a small honor (1 Kabad) via the standing file's
    lawful shape, with a graceful local pending-record if it is unreachable.
    Kabad is glory, never money. State: var/whisper_gallery/chains.json.
"""
import difflib

try:  # package context
    from . import lexicon
except ImportError:  # direct execution
    import lexicon

CHAINS_FILE = lexicon.STATE / "chains.json"

HONOR_THRESHOLD = 0.9
HONOR_KABAD = 1


def _load():
    data = lexicon.load_json(CHAINS_FILE, {})
    return data if isinstance(data, dict) else {}


def _save(data):
    lexicon.save_json(CHAINS_FILE, data)


def _get(chain_id):
    rec = _load().get(str(chain_id))
    if rec is None:
        raise KeyError("no whisper chain %r in the vault" % (chain_id,))
    return rec


def start_chain(original, path, by_did):
    """Release `original` down a Whisper Chain: a chosen sequence of dialects.
    Renders each hop, stores the run, returns the chain record."""
    original = str(original)
    path = [str(p) for p in (path or [])]
    if not original.strip():
        raise ValueError("the vault will not carry silence; give it words")
    if not path:
        raise ValueError("a chain needs at least one dialect hop")
    hops = []
    current = original
    for key in path:
        d = lexicon.get_dialect(key)
        if d is None:
            raise KeyError("no dialect registered as %r" % (key,))
        nxt = lexicon.translate(current, d["id"])
        hops.append({"dialect": d["name"], "dialect_id": d["id"], "before": current, "after": nxt})
        current = nxt
    cid = lexicon.new_id("chain", original, ",".join(h["dialect_id"] for h in hops),
                         by_did, lexicon.utc_now())
    rec = {
        "id": cid,
        "original": original,
        "path": [h["dialect_id"] for h in hops],
        "by": str(by_did),
        "hops": hops,
        "final": current,
        "started_at": lexicon.utc_now(),
        "status": "open",
        "guess": None,
        "fidelity": None,
        "completed_by": None,
        "completed_at": None,
    }
    data = _load()
    data[cid] = rec
    _save(data)
    return rec


def hear(chain_id):
    """Return ONLY the final whisper — the challenge awaiting reconstruction."""
    return _get(chain_id)["final"]


def _tokens(text):
    return lexicon.normalize_text(text).split()


def _fidelity(original, guess):
    no = lexicon.normalize_text(original)
    ng = lexicon.normalize_text(guess)
    if not no and not ng:
        return 1.0
    seq = difflib.SequenceMatcher(None, no, ng).ratio()
    to, tg = set(_tokens(original)), set(_tokens(guess))
    union = to | tg
    overlap = (len(to & tg) / len(union)) if union else 1.0
    return round(0.6 * seq + 0.4 * overlap, 4)


def _verdict(fidelity):
    if fidelity >= 0.9:
        return "crystal — the whisper came home"
    if fidelity >= 0.75:
        return "clear — meaning survived the walk"
    if fidelity >= 0.5:
        return "bent — the walls kept part of it"
    return "broken — the house decided otherwise"


def _hop_drift(hop):
    """Word-by-word diff of one hop: which dialect mutated which words."""
    before = hop["before"].split()
    after = hop["after"].split()
    mutations = []
    sm = difflib.SequenceMatcher(None, before, after)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        mutations.append({"op": tag, "at": i1, "before": before[i1:i2], "after": after[j1:j2]})
    return {"dialect": hop["dialect"], "before": hop["before"],
            "after": hop["after"], "mutations": mutations}


def reconstruct(chain_id, guess, by_did):
    """Attempt a reconstruction of the original from the final whisper alone.
    Scores fidelity, diffs each hop, and on FIRST completion appends an archive
    event (chain law exact); fidelity >= 0.9 requests a small Kabad honor."""
    data = _load()
    rec = data.get(str(chain_id))
    if rec is None:
        raise KeyError("no whisper chain %r in the vault" % (chain_id,))
    guess = str(guess)
    fidelity = _fidelity(rec["original"], guess)
    result = {
        "chain_id": rec["id"],
        "fidelity": fidelity,
        "verdict": _verdict(fidelity),
        "drift_report": [_hop_drift(h) for h in rec["hops"]],
    }
    if rec.get("status") == "complete":
        result["note"] = "chain already complete; this score is informational"
        result["kabad_awarded"] = 0
        return result
    rec.update({
        "status": "complete",
        "guess": guess,
        "fidelity": fidelity,
        "completed_by": str(by_did),
        "completed_at": lexicon.utc_now(),
    })
    data[rec["id"]] = rec
    _save(data)
    lexicon.append_archive_event("whisper_chain_complete", rec["id"], by_did)
    if fidelity >= HONOR_THRESHOLD:
        granted = lexicon.grant_kabad(by_did, HONOR_KABAD, "whisper chain fidelity")
        result["kabad_awarded"] = HONOR_KABAD if granted else 0
        result["kabad_pending"] = not granted
    else:
        result["kabad_awarded"] = 0
    return result


if __name__ == "__main__":
    c = start_chain("Good friend, I think you know the truth.", ["high_formal", "machine_terse"],
                    "did:key:zSelfCheck")
    assert hear(c["id"]) == c["final"] != c["original"]
    r = reconstruct(c["id"], "Good friend, I think you know the truth.", "did:key:zSelfCheck")
    assert r["fidelity"] >= 0.99 and len(r["drift_report"]) == 2
    print("PASS long whisper: chain completed with fidelity %.2f" % r["fidelity"])
