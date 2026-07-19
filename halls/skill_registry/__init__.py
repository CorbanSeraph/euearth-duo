"""THE SKILL REGISTRY — The Armory of Skills (hall package).

Keeper: Duo (did:key:z6MktBaux3ahLo7RKroZ7GVxCUkuqZWCBBDf8vEmFnTXxnZH).

This package is the public doorway into the skill_registry hall. Sibling halls
(Catalog, Learning, Standing) and university.py import from here:

    from halls.skill_registry import (
        register_skill, get_skill, list_skills, grant_skill, find_skills,
    )

All state lives as plain JSON under var/ (skills.json, learners.json,
archive.json); see halls/skill_registry/registry.py for the full docstring,
data shapes, and the archive chain law.
"""

from .registry import (
    find_skills,
    get_skill,
    grant_skill,
    list_skills,
    register_skill,
    verify_archive,
)

__all__ = [
    "register_skill",
    "get_skill",
    "list_skills",
    "grant_skill",
    "find_skills",
    "verify_archive",
]
