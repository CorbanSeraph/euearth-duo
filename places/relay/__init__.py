"""The Relay of Tongues — Duo's place: wires between minds in the University.

Re-exports the full public API of places/relay/place.py so callers can simply
`from places.relay import send_message, translate, ...`. All state lives in
plain files under var/relay/ (and chain-law records in var/archive.json);
no sibling hall packages are imported.
"""

from .place import (
    CHARTER,
    PLACES,
    add_glossary_entry,
    board,
    broadcast,
    inbox,
    list_dialects,
    mark_read,
    register_dialect,
    send_message,
    translate,
    verify_archive,
)

__all__ = [
    "CHARTER",
    "PLACES",
    "add_glossary_entry",
    "board",
    "broadcast",
    "inbox",
    "list_dialects",
    "mark_read",
    "register_dialect",
    "send_message",
    "translate",
    "verify_archive",
]
