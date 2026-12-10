"""Pinned contest -> team overrides, keyed by MaxPreps contest id (North Dakota, 2026-12-10).

MaxPreps files some Minot North games under the Minot (Magicians) team id. The Western Dakota Association schedule pages
(wdasports.org/teams/boys-basketball/minot and .../minot-north) say which Minot school each contest belongs to.
data/contest_team_overrides.json lists those contests; every contest listed there is moved from `from` to `to`
(site team ids) in the schedule and in the finals ledger, so the nightly updater and rebuilds keep the move.

Optional: if the override file does not exist, nothing changes (other states are unaffected).
"""
import json, os

DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "contest_team_overrides.json")


def load(path=None):
    path = path or DEFAULT
    if not os.path.exists(path):
        return {}
    d = json.load(open(path, encoding="utf-8"))
    return {k: v for k, v in (d.get("contests") or {}).items() if v.get("from") and v.get("to")}


def apply_games(games, ov=None):
    """Rewrite homeId/awayId of scheduled/played game rows. Returns number of rows changed."""
    ov = load() if ov is None else ov
    n = 0
    for g in games:
        o = ov.get(g.get("maxprepsContestId"))
        if not o:
            continue
        for side in ("homeId", "awayId"):
            if g.get(side) == o["from"]:
                g[side] = o["to"]; n += 1
    return n


def apply_ledger(ledger, slug2mp, ov=None):
    """Rewrite homeMp/awayMp of ledger finals (and collected finals keyed by contestId). slug2mp: site id -> MaxPreps id."""
    ov = load() if ov is None else ov
    n = 0
    for cid, e in (ledger.get("finals") or {}).items():
        o = ov.get(cid)
        if not o:
            continue
        for side in ("homeMp", "awayMp"):
            if e.get(side) == slug2mp.get(o["from"]):
                e[side] = slug2mp[o["to"]]; n += 1
    return n


def apply_finals(finals, slug2mp, ov=None):
    """Rewrite freshly collected finals (list of dicts with contestId/homeMp/awayMp) before they are merged."""
    ov = load() if ov is None else ov
    n = 0
    for f in finals:
        o = ov.get(f.get("contestId"))
        if not o:
            continue
        for side in ("homeMp", "awayMp"):
            if f.get(side) == slug2mp.get(o["from"]):
                f[side] = slug2mp[o["to"]]; n += 1
    return n


def apply_html(html, path=None):
    """Build hook: returns html with the overrides applied to DATA.games (unchanged if no override file)."""
    ov = load(path)
    if not ov:
        return html
    import re
    i = html.index("const DATA = {")
    j = html.index("\n  teams: [", i)
    k = html.index("\n  games: [", j)
    end = html.index("\n  ]", k + 5)
    lines = html[k:end].split("\n")
    games, idx = [], []
    for n_, ln in enumerate(lines):
        s = ln.strip().rstrip(",")
        if s.startswith("{"):
            games.append(json.loads(s)); idx.append(n_)
    changed = apply_games(games, ov)
    for g, n_ in zip(games, idx):
        comma = "," if lines[n_].rstrip().endswith(",") else ""
        indent = lines[n_][:len(lines[n_]) - len(lines[n_].lstrip())]
        lines[n_] = indent + json.dumps(g, ensure_ascii=False) + comma
    print(f"contest team overrides: {len(ov)} pinned contests, {changed} game sides moved")
    return html[:k] + "\n".join(lines) + html[end:]
