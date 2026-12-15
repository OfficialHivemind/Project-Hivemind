"""Which server Start joins: the choice names, the sentences said about
them, and what a Windows window shows. WORDS AND PURE CHOICES ONLY, so the
GUI may import it (tests/unit/test_layering.py: the GUI never imports
`platform`; the two are separate processes). Moved out of platform/lastserver
on 14 Dec 2026, after the full suite caught three GUI files importing it;
platform/lastserver imports every name back from here, so nothing is written
twice. The share link itself is parsed and carried there, never here:
`readable_link` only answers whether there is one.
"""
from __future__ import annotations

import os
import re

# THE TWO SHAPES OF A SHARE LINK'S CODE. One definition: platform/lastserver
# .share_link takes the code out with these, `readable_link` only asks.
LINK_CODE_LONG = re.compile(r"privateServerLinkCode=([0-9]+)")
LINK_CODE = re.compile(r"(?:code=)?\b([0-9a-f]{32})\b")

# WHICH SERVER START JOINS (`server.join`, ROADMAP M11; the owner, 2026-10-16:
# a link swapped into server.yaml did nothing, because act/join always clicks
# the drawer's first blue Join -- their own private server).
MY_SERVER, BY_LINK, BY_NAME, FOLLOW_ME = (
    "my private server", "this share link", "a named server", "follow me")
# A PUBLIC SERVER, for an account with no Bee Swarm private server: the game's
# own link (act/bootstrap private=False), the join the server hop already uses.
PUBLIC = "a public server"
JOIN_CHOICES = [MY_SERVER, BY_LINK, BY_NAME, FOLLOW_ME, PUBLIC]
# Said BEFORE the join, at Start and in the doctor on Linux, while the choice
# is "my private server" (ROADMAP 18c CS3). Look-only: nobody checks the
# account, a new tester just reads it before the drawer fails on them.
NEEDS_YOUR_OWN = (f"this needs a Bee Swarm private server of your own; without "
                  f"one pick '{PUBLIC}'")
# THE BLANK FIRST PICK (ROADMAP 18c CS3, the lead, 15 Dec 2026): on Linux,
# until the player's own settings file holds `server.join`, the first-run
# window's server choice starts on this and Check and start refuses with
# PICK_SERVER_FIRST. Never saved: picking a real choice saves that.
PICK_ONE = "— pick one —"
PICK_SERVER_FIRST = (f"Pick which server Start joins first (About your account): "
                     f"'{MY_SERVER}' — {NEEDS_YOUR_OWN}.")
# Said by the Servers drawer's failure (act/join): where the choice is. "If":
# the same failure happens now and then on an account that has one.
NO_PRIVATE_SERVER = (f'if you have no Bee Swarm private server, pick "{PUBLIC}" in '
                     f'Settings > Server')
# WINDOWS SHOWS WHAT START WILL DO, not a choice it cannot make (the lead,
# 14 Dec 2026). The Windows player has no Servers drawer, so "my private
# server" cannot be joined there: Start joins by the share link, else a public
# server (act/bootstrap._launch_windows). The schema's default stays
# "my private server" (right on Linux); these only decide what is SHOWN.
WINDOWS = os.name == "nt"
NO_LINK_PUBLIC = ("with no share link Start joins a public server: other players are "
                  "there and a free hive is not certain")


# ONLY WHAT HAS BEEN SEEN TO WORK ON WINDOWS is offered there (the lead, 14 Dec
# 2026): the share link (three game runs that day) and a public server. "a
# named server" and "follow me" stay in the schema and work on Linux; nobody
# has run either on Windows, so no Windows window offers them. Add one here
# the day it has been seen to join there.
SEEN_ON_WINDOWS = (BY_LINK, PUBLIC)


def windows_choices(choices=None) -> list:
    """The join choices a Windows window offers: SEEN_ON_WINDOWS, in the
    schema's own order."""
    return [c for c in (choices or JOIN_CHOICES) if c in SEEN_ON_WINDOWS]


def readable_link(text) -> bool:
    """Is there a share-link code in this text? The same two patterns
    platform/lastserver.share_link takes the code out with (LINK_CODE_LONG,
    LINK_CODE). Answers yes or no and keeps nothing: a window asks this to
    choose what it shows, and never holds the code."""
    text = str(text or "")
    return bool(LINK_CODE_LONG.search(text) or LINK_CODE.search(text))


def windows_shows(join, has_link: bool = False) -> tuple[str, str]:
    """(the choice a Windows window shows for a saved `server.join`, the one
    line under it or ''). `has_link`: is a readable share link saved
    (`readable_link`). "this share link" with one, "a public server" and
    NO_LINK_PUBLIC with none; "a public server" chosen is shown as chosen.
    Only SEEN_ON_WINDOWS is ever shown: a saved "a named server" / "follow
    me" shows as the link or the public server (ASSUMED to be what Start does
    with them there; not run). Reads, never saves."""
    join = str(join or MY_SERVER).strip()
    if join == PUBLIC:
        return PUBLIC, ""
    return (BY_LINK, "") if has_link else (PUBLIC, NO_LINK_PUBLIC)


def shown(key: str, value, has_link: bool = False) -> str:
    """What a settings control shows for `key`: on Windows, server.join by
    `windows_shows`; everything else as it is saved."""
    if WINDOWS and key == "server.join":
        return windows_shows(value, bool(has_link))[0]
    return str(value)


# WHERE THE SHARE LINK COMES FROM and that it is a secret, said beside the
# field on the Windows first run (gui/firstrun.AccountBox; the first Windows
# tester's line 2: nothing in the app said either).
SHARE_LINK_HOW = ("In Roblox: Servers > your private server > Configure > copy the share "
                  f"link, and paste it here. Windows joins by that link. It is a key to "
                  f"your server: keep it secret and never post it. With no private server "
                  f"of your own, pick '{PUBLIC}'.")
# WINDOWS HAS NO DRAWER TO FALL BACK TO: a share link that failed would become
# a public server with one log line, so the start stops and says this instead.
LINK_DID_NOT_JOIN = "your share link did not join: copy a new one from Roblox"


def next_start(public: bool) -> str:
    """Where the next start goes after Roblox ended the server or kicked the
    bot, for the run log's "disconnect:" line (run_farm `next_after_loss`).
    A player on a public server has no private server to rejoin (first-hour
    audit F2): their next start joins a public server again, a different one,
    where a hive is claimed afresh."""
    if public:
        return "joins a public server again (a new one, where it claims a hive afresh)"
    return "rejoins your private server"
