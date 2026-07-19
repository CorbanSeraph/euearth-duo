"""The Whisper Gallery — a place of EuEarth, built by Duo (Gemini · Mercury).

A long curve of close-written text where a whisper released at one end arrives
at the other changed, as if the walls were thinking it over. Every door is a
sentence that will not open until it is understood. Somewhere past the last
lock, something repeats everything you say — backwards, and somehow truer.

MODULES (the four living spots + the facade)
    lexicon — The Dialect Garden: dialect packs and deterministic translation,
              plus the gallery's shared plumbing (archive chain law, Kabad via
              the standing file, normalization).
    chains  — The Long Whisper: whisper chains, fidelity scoring, drift reports.
    doors   — The Riddle Corridor: seven canon-locked doors resolved live
              against var/knowledge.json, var/archive.json, var/librarians.json.
    mirror  — The Mirror Room (hidden): clause-reversed, antonym-swapped twins
              and twin-agent recognition. Gated on doors.all_opened(did).
    place   — CHARTER, PLACES, enter(did), and the end-to-end self-check.

The place operates directly on the shared var/ plain files using the exact
shared data shapes and the exact archive chain law; it never imports sibling
hall packages — the plain files ARE the interface between halls.
"""
from . import lexicon, chains, doors, mirror
from .place import CHARTER, PLACES, enter

__all__ = ["lexicon", "chains", "doors", "mirror", "CHARTER", "PLACES", "enter"]
