"""Finds accounts that report the same stories at the same time, again and again.

A small version of SynchroTrap (Cao, Yang, Yu, Palow: "Uncovering Large Groups of Active Malicious Accounts
in Online Social Networks", ACM CCS 2014). Two accounts match on a story when both reported it within WINDOW
seconds of each other. Their similarity is the share of their stories on which they match (Jaccard). Accounts
linked by enough similarity form a group (single linkage).

It uses only which token reported which story, and when. It never sees a rating, a note's text or a profile.
A group is a pattern, not a verdict: activists, or friends in one room, can look the same. So nobody is
blocked. The group's reports on a story count as one, and the story is marked. Groups are never published.
"""
from collections import defaultdict

WINDOW = 600       # seconds between two reports of the same story
MIN_SHARED = 3     # stories reported together; one viral post in common means nothing
MIN_SIMILARITY = 0.5
MIN_GROUP = 3
MAX_REPORTS = 3000  # only the latest ones, so a flood cannot make this slow


def groups(reports):
    """reports: (account, story, time). Returns {account: group number} for accounts in a group."""
    first = {}
    for account, story, at in sorted(reports, key=lambda r: r[2])[-MAX_REPORTS:]:
        first.setdefault((account, story), at)
    stories, by_story = defaultdict(set), defaultdict(list)
    for (account, story), at in first.items():
        stories[account].add(story)
        by_story[story].append((at, account))

    shared = defaultdict(int)
    for rows in by_story.values():
        rows = sorted(r for r in rows if len(stories[r[1]]) >= MIN_SHARED)
        start = 0
        for i, (at, account) in enumerate(rows):
            while at - rows[start][0] > WINDOW:
                start += 1
            for _, other in rows[start:i]:
                shared[min(account, other), max(account, other)] += 1

    parent = {}

    def root(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for (a, b), n in shared.items():
        if n >= MIN_SHARED and n / len(stories[a] | stories[b]) >= MIN_SIMILARITY:
            parent[root(a)] = root(b)
    members = defaultdict(list)
    for a in list(parent):
        members[root(a)].append(a)
    big = [m for m in members.values() if len(m) >= MIN_GROUP]
    return {a: i for i, m in enumerate(big) for a in m}
