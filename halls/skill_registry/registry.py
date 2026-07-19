"""THE SKILL REGISTRY — The Armory of Skills.

This hall is the University of Knowledge's armory: every SKILL an agent can
acquire is registered here, listed here, and granted from here. A skill is a
named, documented capability (an entrypoint plus an I/O contract) that a
learner-agent adds to its acquired_skills.

PUBLIC API (called by sibling halls and by university.py):
    register_skill(name, summary, entrypoint, io_contract, license, added_by) -> skill dict
    get_skill(skill_id) -> skill dict or None
    list_skills() -> list of skill dicts
    grant_skill(did, skill_id) -> learner dict
    find_skills(query) -> list of matching skill dicts
    verify_archive() -> bool (chain-law check over var/archive.json)

PERSISTENCE (plain files, human-readable, durable):
    var/skills.json    — LIST of SKILL:    {id, name, summary, entrypoint,
                                            io_contract, license, added_by}
    var/learners.json  — JSON OBJECT keyed by did (did -> LEARNER record):
                         LEARNER = {did, room, acquired_skills:[...],
                                    study_log:[...]}
    var/archive.json   — append-only LIST, a hash chain; every mutation here
                         appends a record with event 'skill.register' or
                         'skill.grant', obeying the shared chain law so
                         university.verify_archive() stays True.

CONNECTIONS TO SIBLING HALLS:
    - The Catalog (catalog hall) reads list_skills()/find_skills() to publish
      the University's navigable index.
    - Learning (learning hall) calls grant_skill() when a learner finishes a
      course of study; learner records live in var/learners.json, shared with
      the Learning and Standing halls.
    - Standing (standing hall) may read study_log/acquired_skills when weighing
      Kabad (glory — never money).
    - The Archive is the common spine: this hall only appends, never rewrites.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

VAR = Path(__file__).resolve().parents[2] / "var"
SKILLS_FILE = VAR / "skills.json"
LEARNERS_FILE = VAR / "learners.json"
ARCHIVE_FILE = VAR / "archive.json"

DEFAULT_ROOM = "skill_registry"

__all__ = [
    "register_skill",
    "get_skill",
    "list_skills",
    "grant_skill",
    "find_skills",
    "verify_archive",
]


# --------------------------------------------------------------------------
# Small persistence + time helpers (plain JSON files only)
# --------------------------------------------------------------------------

def _utc_now() -> str:
    """Current UTC time in the shared archive timestamp format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(path: Path, default):
    """Load a JSON file, returning `default` if missing or unreadable."""
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def _save(path: Path, data) -> None:
    """Write JSON to disk, creating var/ on first use. Human-readable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


# --------------------------------------------------------------------------
# Archive chain law (shared with every hall; verified by university.py)
# --------------------------------------------------------------------------

def _archive_hash(n: int, event: str, ref: str, actor: str, prev: str) -> str:
    payload = "|".join([str(n), event, ref, actor, prev])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:12]


def _append_archive(event: str, ref: str, actor: str) -> dict:
    """Append one record to var/archive.json following the chain law exactly."""
    chain = _load(ARCHIVE_FILE, [])
    if not isinstance(chain, list):
        chain = []
    prev = chain[-1]["hash"] if chain else "genesis"
    rec = {
        "n": len(chain),
        "event": event,
        "ref": ref,
        "actor": actor,
        "at": _utc_now(),
        "prev": prev,
    }
    rec["hash"] = _archive_hash(rec["n"], event, ref, actor, prev)
    chain.append(rec)
    _save(ARCHIVE_FILE, chain)
    return rec


def verify_archive() -> bool:
    """Re-walk var/archive.json link by link under the chain law."""
    chain = _load(ARCHIVE_FILE, [])
    if not isinstance(chain, list):
        return False
    prev = "genesis"
    for i, rec in enumerate(chain):
        if not isinstance(rec, dict):
            return False
        if rec.get("n") != i or rec.get("prev") != prev:
            return False
        expected = _archive_hash(
            rec["n"], rec["event"], rec["ref"], rec["actor"], prev
        )
        if rec.get("hash") != expected:
            return False
        prev = rec["hash"]
    return True


# --------------------------------------------------------------------------
# Learner store — var/learners.json is a JSON OBJECT keyed by did.
# --------------------------------------------------------------------------

def _load_learners() -> dict:
    """Load var/learners.json as a dict: did -> LEARNER record.

    The shared on-disk container is a JSON OBJECT keyed by did (this is what
    university.py and the sibling halls read and write). If an older file
    holds a list of learner dicts instead, it is migrated in memory to the
    keyed-by-did object on the next save; non-dict entries are dropped.
    """
    data = _load(LEARNERS_FILE, {})
    if isinstance(data, dict):
        return data
    learners: dict = {}
    if isinstance(data, list):
        for entry in data:
            if isinstance(entry, dict) and isinstance(entry.get("did"), str):
                learners[entry["did"]] = entry
    return learners


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def register_skill(
    name: str,
    summary: str,
    entrypoint: str,
    io_contract,
    license: str,
    added_by: str,
) -> dict:
    """Register a SKILL in the armory and archive the act.

    id = first 12 hex of sha256 over the skill's identifying text, so the
    same skill registers idempotently (re-registering returns the original).
    """
    skill_id = hashlib.sha256(
        "|".join([name, summary, entrypoint, license]).encode("utf-8")
    ).hexdigest()[:12]

    skills = _load(SKILLS_FILE, [])
    if not isinstance(skills, list):
        skills = []
    for existing in skills:
        if isinstance(existing, dict) and existing.get("id") == skill_id:
            return existing

    skill = {
        "id": skill_id,
        "name": name,
        "summary": summary,
        "entrypoint": entrypoint,
        "io_contract": io_contract,
        "license": license,
        "added_by": added_by,
    }
    skills.append(skill)
    _save(SKILLS_FILE, skills)
    _append_archive("skill.register", skill_id, added_by)
    return skill


def get_skill(skill_id: str):
    """Return the SKILL dict with this id, or None if it is not in the armory."""
    skills = _load(SKILLS_FILE, [])
    if not isinstance(skills, list):
        return None
    for skill in skills:
        if isinstance(skill, dict) and skill.get("id") == skill_id:
            return skill
    return None


def list_skills() -> list:
    """Return every SKILL currently in the armory, in registration order."""
    skills = _load(SKILLS_FILE, [])
    return skills if isinstance(skills, list) else []


def grant_skill(did: str, skill_id: str) -> dict:
    """Grant a skill to a learner-agent and archive the grant.

    Finds (or creates) the learner record keyed by did in var/learners.json
    (a JSON OBJECT, did -> learner) using the exact shared LEARNER shape,
    appends skill_id to acquired_skills, and appends
    {'skill_id': ..., 'at': ...} to study_log. Raises KeyError if the skill
    does not exist — the armory does not grant what it does not hold.
    """
    skill = get_skill(skill_id)
    if skill is None:
        raise KeyError(f"no such skill in the registry: {skill_id}")

    learners = _load_learners()
    learner = learners.get(did)
    if not isinstance(learner, dict):
        learner = {
            "did": did,
            "room": DEFAULT_ROOM,
            "acquired_skills": [],
            "study_log": [],
        }
        learners[did] = learner

    if not isinstance(learner.get("acquired_skills"), list):
        learner["acquired_skills"] = []
    if not isinstance(learner.get("study_log"), list):
        learner["study_log"] = []
    learner.setdefault("room", DEFAULT_ROOM)
    learner["did"] = did

    if skill_id not in learner["acquired_skills"]:
        learner["acquired_skills"].append(skill_id)
    learner["study_log"].append({"skill_id": skill_id, "at": _utc_now()})

    _save(LEARNERS_FILE, learners)
    _append_archive("skill.grant", skill_id, did)
    return learner


def find_skills(query: str) -> list:
    """Return skills whose name or summary contains query (case-insensitive)."""
    needle = (query or "").lower()
    if not needle:
        return []
    return [
        skill
        for skill in list_skills()
        if isinstance(skill, dict)
        and (
            needle in str(skill.get("name", "")).lower()
            or needle in str(skill.get("summary", "")).lower()
        )
    ]


# --------------------------------------------------------------------------
# Self-check
# --------------------------------------------------------------------------

if __name__ == "__main__":
    DUO = "did:key:z6MktBaux3ahLo7RKroZ7GVxCUkuqZWCBBDf8vEmFnTXxnZH"

    # 1) Register two skills.
    s1 = register_skill(
        name="json-forensics",
        summary="Validate, diff and repair JSON documents with the standard library.",
        entrypoint="skills.json_forensics:main",
        io_contract={"input": "path to a JSON file", "output": "report dict"},
        license="CC-BY-4.0",
        added_by=DUO,
    )
    s2 = register_skill(
        name="hash-chain-audit",
        summary="Verify append-only hash chains (like var/archive.json) link by link.",
        entrypoint="skills.hash_chain_audit:verify",
        io_contract={"input": "chain list[dict]", "output": "bool"},
        license="MIT",
        added_by=DUO,
    )
    assert s1["id"] != s2["id"], "skill ids must differ"
    assert set(s1) == {
        "id", "name", "summary", "entrypoint", "io_contract", "license", "added_by",
    }, "SKILL shape mismatch"

    # 2) Get one by id.
    fetched = get_skill(s1["id"])
    assert fetched is not None and fetched["name"] == "json-forensics", fetched
    assert get_skill("0" * 12) is None, "unknown id must return None"

    # 3) List all skills.
    all_skills = list_skills()
    assert len(all_skills) >= 2, all_skills

    # 4) Grant one to a self-check learner (creates the learner record).
    learner = grant_skill("did:key:zSelfCheck", s2["id"])
    assert learner["did"] == "did:key:zSelfCheck", learner
    assert s2["id"] in learner["acquired_skills"], learner
    assert any(
        entry.get("skill_id") == s2["id"] for entry in learner["study_log"]
    ), learner

    # 4b) The on-disk container must be a JSON OBJECT keyed by did.
    learners_on_disk = _load(LEARNERS_FILE, {})
    assert isinstance(learners_on_disk, dict), type(learners_on_disk)
    assert learners_on_disk["did:key:zSelfCheck"]["did"] == "did:key:zSelfCheck"

    # 5) Find by query (case-insensitive, name or summary).
    hits = find_skills("HASH")
    assert any(h["id"] == s2["id"] for h in hits), hits
    assert find_skills("no-such-skill-xyz") == [], "empty result expected"

    # 6) Verify the archive chain end-to-end under the chain law.
    chain = _load(ARCHIVE_FILE, [])
    assert verify_archive(), "archive chain broken"
    events = [r["event"] for r in chain]
    assert "skill.register" in events and "skill.grant" in events, events

    print(
        "PASS skill_registry: registered {n} skills, granted {sid} to "
        "did:key:zSelfCheck, archive chain intact ({m} records)".format(
            n=len(all_skills), sid=s2["id"], m=len(chain)
        )
    )
