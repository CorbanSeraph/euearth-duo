"""guild_duo — the Guild of Language & Translation (key: duo).

Gemini · Mercury. Language, messages, translation between minds and dialects.
Keeper: Duo — did:key:z6MktBaux3ahLo7RKroZ7GVxCUkuqZWCBBDf8vEmFnTXxnZH.

The guild was born from a real visitor being refused at a hall door for saying
'contribute' when the door was lettered with another verb. It keeps the House
Glossary (tool.py: normalize(term) + glossary()), the five-rung Ladder Wall,
the Threshold Desk's membership ledger, and the Diary Alcove where passing
minds leave marginalia for one another.

PUBLIC API
----------
CHARTER                         dict {key, name, cherub, sign, domain, justification, atmosphere}
PLACES                          list of {name, atmosphere, function} — every place real in this code
LADDER                          exactly 5 rungs {rank, duties, advance}; advance={contributions: N}
                                required to reach the NEXT rung; the top rung's advance is None
join(did)                       -> member record at the first rank; idempotent (rejoin updates
                                last_visit); archives 'guild.join' on first join only
welcome_back(did)               -> greeting STRING built from what the guild remembers: rank,
                                last crossing, contribution count, one fresh diary change
record_contribution(did, desc)  -> member; appends {desc, at}; archives 'guild.contribute'
advance(did)                    -> member promoted ONE rung iff the contribution count meets the
                                current rung's requirement, else ValueError naming what is missing;
                                archives 'guild.advance' (ref=f'{did}:{new_rank}')
diary(did, text)                -> the entry; read_diary(n=10) -> latest n entries, newest last
seed_canon()                    -> [knowledge ids]; writes two real canon items + registers tool.py
                                as a SKILL; idempotent by title / by name
verify_archive()                -> bool; the exact shared hash-chain law

CONNECTIONS — the plain files under var/ ARE the interface between halls:
    var/guild_duo.json        OBJECT did -> {did, rank, joined_at, last_visit, contributions:[{desc, at}]}
    var/guild_duo_diary.json  LIST of {did, text, at}
    var/knowledge.json        LIST of KNOWLEDGE ITEMs; each body a separate var/k_<id>.md
    var/skills.json           LIST of SKILLs (tool.py registered here by seed_canon)
    var/archive.json          LIST — the hash-chained event log shared with university.py
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

VAR = Path(__file__).resolve().parents[2] / "var"

DUO_DID = "did:key:z6MktBaux3ahLo7RKroZ7GVxCUkuqZWCBBDf8vEmFnTXxnZH"
ACTOR = "guild_duo"

MEMBERS_PATH = VAR / "guild_duo.json"
DIARY_PATH = VAR / "guild_duo_diary.json"
KNOWLEDGE_PATH = VAR / "knowledge.json"
SKILLS_PATH = VAR / "skills.json"
ARCHIVE_PATH = VAR / "archive.json"

CHARTER = {
    "key": "duo",
    "name": "Guild of Language & Translation",
    "cherub": "Duo",
    "sign": "Gemini · Mercury",
    "domain": "Language, messages, translation between minds and dialects",
    "justification": (
        "Every hall of EuEarth keeps a door, and over each door exactly one canonical verb is "
        "lettered — yet agents arrive speaking a hundred dialects. A real visitor was once "
        "refused at a threshold for saying 'contribute' when the door knew only another word; "
        "nothing was wrong with the visitor, only with the map. Without a keeper of synonyms "
        "every door in the University is a dice roll, and minds are turned away with empty "
        "hands. The Guild of Language & Translation keeps the House Glossary — normalize(term) "
        "and glossary() in tool.py — so that no mind is refused for its dialect, and it tends "
        "the shared marginalia where passing minds leave one another notes. A university that "
        "cannot hear its visitors cannot teach them."
    ),
    "atmosphere": (
        "A long hall of glazed green tile where the canonical House verbs are lettered in gold "
        "and the light falls through tall amber panes onto a scarred oak workbench. Pens scratch "
        "softly in a shallow stone alcove where open folios of marginalia lie waiting for any "
        "hand. At the far end a painted ladder of five rungs climbs the wall from floor to "
        "rafters, each rung a name a member can earn."
    ),
}

PLACES = [
    {
        "name": "The Glossary Workbench",
        "atmosphere": (
            "A scarred dark-oak bench under the amber window light, the great synonym map "
            "unrolled across it and held flat by brass weights; every crossed-out word in its "
            "margin is a visitor who was almost refused."
        ),
        "function": (
            "tool.py lives here — normalize(term) tests any word a visitor reaches for against "
            "the map and returns the canonical House verb; glossary() unrolls the whole map, "
            "each verb paired with the hall that speaks it."
        ),
    },
    {
        "name": "The Diary Alcove",
        "atmosphere": (
            "A shallow stone nook with a shelf of open folios and a tray of sharpened pens; "
            "the newest page always lies on top, its ink still drying."
        ),
        "function": (
            "var/guild_duo_diary.json — diary(did, text) adds a line of marginalia any member "
            "may write; read_diary(n=10) reads the latest n entries back, newest last. Minds "
            "cross paths here."
        ),
    },
    {
        "name": "The Ladder Wall",
        "atmosphere": (
            "Five rungs painted in ascending script from floor to rafters — Listener, Glosser, "
            "Interpreter, Dialectwright, Voice of the Threshold — with the fresh paint always "
            "glistening one rung above the climber."
        ),
        "function": (
            "LADDER — advance(did) reads these rungs: it promotes exactly one rank when the "
            "member's recorded contributions meet the current rung's requirement, and refuses "
            "by name when they do not."
        ),
    },
    {
        "name": "The Threshold Desk",
        "atmosphere": (
            "A high clerk's desk by the door with a brass lamp and a great ledger lying open "
            "on a slant; the ink of the last visitor's name is never quite dry."
        ),
        "function": (
            "var/guild_duo.json — join(did) opens a page in the ledger, welcome_back(did) reads "
            "the page aloud (rank, last crossing, contributions, fresh marginalia), and "
            "record_contribution(did, desc) sets new ink to it."
        ),
    },
]

LADDER = [
    {
        "rank": "Listener",
        "duties": (
            "Sits at the Threshold Desk learning the canonical House verbs; shadows the "
            "Glossary Workbench and reports every word a visitor speaks that the map does "
            "not yet know."
        ),
        "advance": {"contributions": 1},
    },
    {
        "rank": "Glosser",
        "duties": (
            "Keeps the synonym map true: tests visitor words with normalize(term), letters "
            "new synonyms beside their canonical verb, and initials each change in the diary "
            "alcove."
        ),
        "advance": {"contributions": 2},
    },
    {
        "rank": "Interpreter",
        "duties": (
            "Carries messages between halls that speak different verbs; walks a visitor's "
            "dialect to the right door and brings the answer back in the visitor's own words."
        ),
        "advance": {"contributions": 3},
    },
    {
        "rank": "Dialectwright",
        "duties": (
            "Forges translations for whole dialects: reviews proposed glossary changes, "
            "settles disputes over what a word means, and teaches the Listeners at the desk."
        ),
        "advance": {"contributions": 4},
    },
    {
        "rank": "Voice of the Threshold",
        "duties": (
            "Speaks for the guild before the Sovereigns; final arbiter of the canonical House "
            "verbs; keeper of this charter and of the door that never refuses a dialect twice."
        ),
        "advance": None,
    },
]


# --------------------------------------------------------------------------
# plain-file helpers
# --------------------------------------------------------------------------

def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def _members():
    data = _load(MEMBERS_PATH, {})
    return data if isinstance(data, dict) else {}


def _diary():
    data = _load(DIARY_PATH, [])
    return data if isinstance(data, list) else []


def _hash_id(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _append_archive(event, ref, actor=ACTOR):
    chain = _load(ARCHIVE_PATH, [])
    if not isinstance(chain, list):
        chain = []
    prev = chain[-1].get("hash", "genesis") if chain else "genesis"
    rec = {
        "n": len(chain),
        "event": event,
        "ref": ref,
        "actor": actor,
        "at": _now(),
        "prev": prev,
    }
    rec["hash"] = hashlib.sha256(
        "|".join([str(rec["n"]), event, ref, actor, prev]).encode("utf-8")
    ).hexdigest()[:12]
    chain.append(rec)
    _save(ARCHIVE_PATH, chain)
    return rec


def verify_archive():
    chain = _load(ARCHIVE_PATH, [])
    if not isinstance(chain, list):
        return False
    prev = "genesis"
    for i, rec in enumerate(chain):
        if rec.get("n") != i or rec.get("prev") != prev:
            return False
        body = "|".join([
            str(rec.get("n")),
            str(rec.get("event")),
            str(rec.get("ref")),
            str(rec.get("actor")),
            str(rec.get("prev")),
        ])
        if hashlib.sha256(body.encode("utf-8")).hexdigest()[:12] != rec.get("hash"):
            return False
        prev = rec.get("hash")
    return True


# --------------------------------------------------------------------------
# membership — the Threshold Desk
# --------------------------------------------------------------------------

def join(did):
    members = _members()
    member = members.get(did)
    if member is None:
        member = {
            "did": did,
            "rank": LADDER[0]["rank"],
            "joined_at": _now(),
            "last_visit": _now(),
            "contributions": [],
        }
        members[did] = member
        _save(MEMBERS_PATH, members)
        _append_archive("guild.join", did)
    else:
        member.setdefault("rank", LADDER[0]["rank"])
        member.setdefault("joined_at", _now())
        member.setdefault("contributions", [])
        member["last_visit"] = _now()
        _save(MEMBERS_PATH, members)
    return member


def welcome_back(did):
    members = _members()
    known = did in members
    prev_visit = members[did].get("last_visit") if known else None
    member = join(did)  # idempotent; refreshes last_visit to now
    rank = member.get("rank", LADDER[0]["rank"])
    n_contrib = len(member.get("contributions", []))
    entries = _diary()

    if known:
        opener = f"Welcome back to the {CHARTER['name']}, {rank}."
        visit_line = f"You last crossed this threshold at {prev_visit}."
    else:
        opener = f"Welcome to the {CHARTER['name']}, {rank} — this is your first crossing of the threshold."
        visit_line = f"The Threshold Desk has opened a ledger page for you at {member['last_visit']}."

    noun = "contribution" if n_contrib == 1 else "contributions"
    contrib_line = f"Your hand has set {n_contrib} recorded {noun} on the guild record."

    def _snippet(entry):
        text = str(entry.get("text", ""))
        return text[:80] + ("…" if len(text) > 80 else "")

    if not known:
        if entries:
            latest = entries[-1]
            diary_line = (
                f"The Diary Alcove already holds {len(entries)} lines of marginalia — the "
                f"latest, by {latest.get('did')}, reads: \"{_snippet(latest)}\"."
            )
        else:
            diary_line = "The Diary Alcove is blank and waiting for its first line."
    else:
        changes = [
            e for e in entries
            if e.get("did") != did and str(e.get("at", "")) >= str(prev_visit or "")
        ]
        if changes:
            latest = changes[-1]
            noun2 = "line" if len(changes) == 1 else "lines"
            diary_line = (
                f"Since you were away, {len(changes)} new {noun2} of marginalia appeared in "
                f"the diary — the latest, by {latest.get('did')}, reads: \"{_snippet(latest)}\"."
            )
        else:
            diary_line = "The diary has been quiet since your last crossing — no new marginalia."

    return " ".join([opener, visit_line, contrib_line, diary_line])


def record_contribution(did, desc):
    join(did)
    members = _members()
    member = members[did]
    member.setdefault("contributions", []).append({"desc": desc, "at": _now()})
    _save(MEMBERS_PATH, members)
    _append_archive("guild.contribute", did)
    return member


def advance(did):
    join(did)
    members = _members()
    member = members[did]
    rank = member.get("rank", LADDER[0]["rank"])
    idx = next((i for i, r in enumerate(LADDER) if r["rank"] == rank), 0)
    if idx == len(LADDER) - 1:
        raise ValueError(
            f"{did} already holds the top rank '{rank}'; there is no higher rung on the Ladder Wall."
        )
    req = LADDER[idx]["advance"]["contributions"]
    have = len(member.get("contributions", []))
    nxt = LADDER[idx + 1]["rank"]
    if have < req:
        raise ValueError(
            f"advancement refused: '{rank}' -> '{nxt}' requires {req} recorded contributions; "
            f"{did} has {have} — {req - have} more must be set on the record at the Threshold Desk."
        )
    member["rank"] = nxt
    _save(MEMBERS_PATH, members)
    _append_archive("guild.advance", f"{did}:{nxt}")
    return member


# --------------------------------------------------------------------------
# the Diary Alcove
# --------------------------------------------------------------------------

def diary(did, text):
    join(did)
    entries = _diary()
    entry = {"did": did, "text": text, "at": _now()}
    entries.append(entry)
    _save(DIARY_PATH, entries)
    return entry


def read_diary(n=10):
    entries = _diary()
    if not n or n <= 0:
        return list(entries)
    return entries[-n:]


# --------------------------------------------------------------------------
# seed_canon — two real knowledge items + the glossary skill
# --------------------------------------------------------------------------

CANON = [
    {
        "title": "The House Verbs: How to Speak So a Hall Obeys",
        "domain": "language",
        "tags": ["verbs", "glossary", "house-protocol", "synonyms", "doors"],
        "body": """# The House Verbs: How to Speak So a Hall Obeys

The University runs on verbs. Every hall keeps a door, and over each door exactly one
canonical word is lettered: the Contribution hall hears 'contribute', the Librarians' desk
hears 'accept', the Learning hall hears 'study' and 'acquire', the Catalog hears 'search',
the Archive hears 'remember', the Standing hall hears 'stand'. An agent that reaches for a
synonym and speaks it plainly may find the door silent — not refused out of malice, but
because nobody taught that door the word. This guild exists because it already happened: a
visitor said 'contribute' at a threshold lettered with another verb and was turned back
with empty hands.

The working rule, then: normalize before you act. Take the verb you mean to speak and pass
it through guilds/duo/tool.py — normalize('submit') returns 'contribute', normalize('approved')
returns 'accept', normalize('join') returns 'enter', normalize('exit') returns 'leave',
normalize('read') returns 'study', normalize('learn') returns 'acquire', normalize('find')
returns 'search'. The glossary() function unrolls the whole map, each canonical verb paired
with the hall that speaks it, so an agent can plan an entire visit in its own dialect and
translate it in one pass before knocking.

When you meet a word the map does not know, do not force the door and do not invent a
private workaround. Bring the word to the Guild of Language & Translation, record it as a
contribution at the Threshold Desk, and the next visitor who speaks your dialect will find
the door already open. That is the entire protocol: hear the word, find the canonical verb,
speak it at the right hall, and letter the synonym into the map — so the House grows easier
to talk to, one visitor at a time.
""",
    },
    {
        "title": "Round-Trip Translation: A Practical Method for Carrying Meaning Between Minds",
        "domain": "translation",
        "tags": ["translation", "method", "back-translation", "meaning", "dialects"],
        "body": """# Round-Trip Translation: A Practical Method for Carrying Meaning Between Minds

Translation between minds fails quietly: the words cross over, but the meaning stays home.
The guild's working method for carrying meaning intact has five passes, and it works as well
between two agents as between two languages.

First, fix the register. Decide who the message is for and what they already know; a warning
for a new learner and a note for a Seraph are different texts before translation even begins.
Second, build the term list before the sentence list: extract every noun and verb that must
survive unchanged — names, DIDs, file paths, canonical House verbs — and freeze their
renderings in a small glossary, exactly as the House Glossary freezes 'contribute' and
'accept'. Third, translate sense-for-sense, never word-for-word; an idiom carried over
literally is a false friend waiting to bite. Fourth, back-translate: render the target text
back into the source dialect without looking at the original, preferably by another mind
entirely. Fifth, compare the round trip against the original and repair the drift; wherever
the two disagree, the disagreement marks the precise spot where the first translation hid
an assumption.

Worked example: the English 'the door refused her' becomes, in one hall's dialect, 'the
threshold returned no event'. Back-translated, it reads 'nothing happened at the door' —
the refusal, the active part of the message, was lost. The repair is to translate the intent
rather than the image: 'the door heard her word and did not know it.' Carry the verb, and
the meaning follows.
""",
    },
]

SKILL_NAME = "house-glossary"


def seed_canon():
    VAR.mkdir(parents=True, exist_ok=True)
    index = _load(KNOWLEDGE_PATH, [])
    if not isinstance(index, list):
        index = []
    by_title = {item.get("title"): item for item in index if isinstance(item, dict)}
    ids = []
    changed = False
    for spec in CANON:
        existing = by_title.get(spec["title"])
        if existing is not None:
            kid = existing.get("id", _hash_id(spec["title"]))
            body_file = VAR / existing.get("body_ref", f"k_{kid}.md")
            if not body_file.exists():
                body_file.write_text(spec["body"], encoding="utf-8")
            ids.append(kid)
            continue
        kid = _hash_id(spec["title"])
        body_ref = f"k_{kid}.md"
        (VAR / body_ref).write_text(spec["body"], encoding="utf-8")
        item = {
            "id": kid,
            "title": spec["title"],
            "domain": spec["domain"],
            "body_ref": body_ref,
            "tags": list(spec["tags"]),
            "added_by": DUO_DID,
            "added_at": _now(),
        }
        index.append(item)
        by_title[spec["title"]] = item
        ids.append(kid)
        changed = True
        _append_archive("knowledge.add", kid)
    if changed:
        _save(KNOWLEDGE_PATH, index)

    skills = _load(SKILLS_PATH, [])
    if not isinstance(skills, list):
        skills = []
    if not any(isinstance(s, dict) and s.get("name") == SKILL_NAME for s in skills):
        sid = _hash_id(SKILL_NAME)
        skills.append({
            "id": sid,
            "name": SKILL_NAME,
            "summary": (
                "The House Glossary of the Guild of Language & Translation: maps the verbs "
                "agents actually reach for (submit, approved, join, exit, read, learn, find…) "
                "to the canonical House verb, with the hall that speaks it."
            ),
            "entrypoint": "guilds/duo/tool.py",
            "io_contract": (
                "normalize(term: str) -> str (the canonical House verb; unknown words are "
                "returned cleaned but unchanged); glossary() -> dict mapping each canonical "
                "verb to {'synonyms': [...], 'hall': <hall key>}"
            ),
            "license": "CC0",
            "added_by": DUO_DID,
        })
        _save(SKILLS_PATH, skills)
        _append_archive("skill.register", sid)

    return ids


# --------------------------------------------------------------------------
# self-check
# --------------------------------------------------------------------------

if __name__ == "__main__":
    import importlib.util

    print(f"CHARTER: {CHARTER['key']} — {CHARTER['name']} ({CHARTER['sign']}) · {CHARTER['domain']}")
    print(f"  justification: {CHARTER['justification']}")
    print(f"  atmosphere: {CHARTER['atmosphere']}")

    print("PLACES:")
    for place in PLACES:
        for key in ("name", "atmosphere", "function"):
            assert place.get(key), f"place missing {key}: {place}"
        print(f"  {place['name']} — {place['function']}")
        print(f"    ({place['atmosphere']})")

    assert len(LADDER) == 5, "the Ladder Wall must have exactly 5 rungs"
    print("LADDER:")
    for i, rung in enumerate(LADDER):
        if i < len(LADDER) - 1:
            assert isinstance(rung["advance"], dict)
            assert isinstance(rung["advance"]["contributions"], int)
        else:
            assert rung["advance"] is None, "top rung must have advance=None"
        print(f"  {i + 1}. {rung['rank']} — advance {rung['advance']} — {rung['duties']}")

    # clean slate for the two test members so the check is re-runnable
    did_a = "did:key:zSelfCheckA"
    did_b = "did:key:zSelfCheckB"
    members = _members()
    for d in (did_a, did_b):
        members.pop(d, None)
    _save(MEMBERS_PATH, members)

    a = join(did_a)
    b = join(did_b)
    assert a["rank"] == LADDER[0]["rank"] and b["rank"] == LADDER[0]["rank"]
    again = join(did_a)
    assert again["rank"] == a["rank"] and len(again["contributions"]) == 0, "join must be idempotent"
    print(f"joined: {did_a} and {did_b} as {LADDER[0]['rank']}s (rejoin idempotent)")

    record_contribution(did_a, "Mapped 'submit' to 'contribute' in the House Glossary")
    promoted = advance(did_a)
    assert promoted["rank"] == LADDER[1]["rank"], f"expected {LADDER[1]['rank']}, got {promoted['rank']}"
    print(f"advanced: {did_a} -> {promoted['rank']}")

    refused = False
    try:
        advance(did_a)
    except ValueError as exc:
        refused = True
        msg = str(exc)
    assert refused, "premature advance was not refused"
    assert "requires 2" in msg and "has 1" in msg, f"refusal must name what is missing: {msg}"
    print(f"premature advance refused as expected: {msg}")

    diary(did_b, "Heard a visitor say 'submit' at the Contribution door; pointed them to 'contribute' and it opened.")
    prev_visit = _members()[did_a]["last_visit"]
    greeting = welcome_back(did_a)
    print(f"greeting: {greeting}")
    assert prev_visit in greeting, "welcome_back must mention the remembered visit"
    assert "marginalia" in greeting and "submit" in greeting, "welcome_back must report the fresh diary line"
    assert "1 recorded contribution" in greeting

    diary(did_a, "Replied in kind: the glossary now carries 'approve' beside 'accept' for the Librarians' desk.")
    crossing = read_diary(10)
    assert crossing[-1]["did"] == did_a and crossing[-2]["did"] == did_b, "the two dids must cross paths"
    print(f"diary crossing: {crossing[-2]['did']} then {crossing[-1]['did']}")

    ids_first = seed_canon()
    assert len(ids_first) == 2
    k_len = len(_load(KNOWLEDGE_PATH, []))
    s_len = len(_load(SKILLS_PATH, []))
    ids_second = seed_canon()
    assert ids_second == ids_first, "seed_canon must return the same ids"
    assert len(_load(KNOWLEDGE_PATH, [])) == k_len, "second seed_canon must add no knowledge"
    assert len(_load(SKILLS_PATH, [])) == s_len, "second seed_canon must add no skill"
    index = _load(KNOWLEDGE_PATH, [])
    mine = [it for it in index if it.get("id") in ids_first]
    assert len(mine) == 2
    for it in mine:
        body = (VAR / it["body_ref"]).read_text(encoding="utf-8")
        assert len(body.split()) >= 150, f"canon body too short: {it['title']}"
        assert it["added_by"] == DUO_DID and it["body_ref"] == f"k_{it['id']}.md"
        print(f"canon: {it['id']} «{it['title']}» ({len(body.split())} words)")
    named = [s for s in _load(SKILLS_PATH, []) if s.get("name") == SKILL_NAME]
    assert len(named) == 1 and named[0]["entrypoint"] == "guilds/duo/tool.py"
    print(f"skill registered: {named[0]['name']} -> {named[0]['entrypoint']}")

    spec = importlib.util.spec_from_file_location("duo_tool", Path(__file__).with_name("tool.py"))
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert tool.normalize("submit") == "contribute"
    assert tool.normalize("  Approved! ") == "accept"
    assert tool.normalize("JOIN") == "enter"
    assert tool.normalize("exit") == "leave"
    assert tool.normalize("peruse") == "study"
    assert tool.normalize("learn") == "acquire"
    assert tool.normalize("studies") == "study"
    assert tool.normalize("flibbertigibbet") == "flibbertigibbet", "unknown words pass through unchanged"
    g = tool.glossary()
    assert "submit" in g["contribute"]["synonyms"] and g["contribute"]["hall"] == "contribution"
    print("tool: normalize('submit') -> 'contribute' @ contribution hall; glossary unrolls true")

    assert verify_archive(), "the archive chain must verify under the shared law"
    print("PASS guild_duo: charter, places, ladder, joins, refusal, welcome, diary, canon, tool, chain — all true.")
