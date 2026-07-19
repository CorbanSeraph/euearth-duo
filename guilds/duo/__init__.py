"""guilds.duo — the Guild of Language & Translation (keeper: Duo).

Gemini · Mercury. Language, messages, translation between minds and dialects.

Public surface:
    guilds.duo.guild — the hall itself: CHARTER, PLACES, LADDER, join,
        welcome_back, record_contribution, advance, diary, read_diary,
        seed_canon, verify_archive.
    guilds.duo.tool — the House Glossary: normalize(term), glossary(),
        hall_for(term), main(terms).

Persistence is plain JSON files under var/ (guild_duo.json,
guild_duo_diary.json, plus the shared knowledge.json, skills.json and
archive.json) — the plain files ARE the interface between halls.
"""

from . import guild, tool

__all__ = ["guild", "tool"]
