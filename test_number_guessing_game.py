#!/usr/bin/env python3
"""Tests for number_guessing_game.py - run: python3 test_number_guessing_game.py"""

import json
import os
import random
import tempfile

import number_guessing_game as game

passed = 0
failed = []


def check(label, condition):
    global passed
    if condition:
        passed += 1
    else:
        failed.append(label)
        print(f"FAIL: {label}")


# --- difficulties -----------------------------------------------------
check("4 difficulties", len(game.DIFFICULTIES) == 4)
check("easy is 1-50 / 10", game.DIFFICULTIES["Easy"] == (1, 50, 10))
check("medium is 1-100 / 8", game.DIFFICULTIES["Medium"] == (1, 100, 8))
check("hard is 1-500 / 10", game.DIFFICULTIES["Hard"] == (1, 500, 10))
check("expert is 1-1000 / 12", game.DIFFICULTIES["Expert"] == (1, 1000, 12))
for name, (low, high, limit) in game.DIFFICULTIES.items():
    check(f"{name} is winnable by halving (limit >= par)",
          limit >= game.par_attempts(low, high))

# --- warmth labels (Medium 1-100, secret 50) --------------------------
check("warmth spot on", game.warmth(50, 50, 1, 100) == "spot on")
check("warmth very close (dist 1)", game.warmth(51, 50, 1, 100) == "very close")
check("warmth close (dist 4)", game.warmth(46, 50, 1, 100) == "close")
check("warmth warm (dist 10)", game.warmth(60, 50, 1, 100) == "warm")
check("warmth cold (dist 30)", game.warmth(80, 50, 1, 100) == "cold")
check("warmth freezing (dist 49)", game.warmth(99, 50, 1, 100) == "freezing")
# Same relative distance, different range -> same label
check("warmth scales with range",
      game.warmth(600, 500, 1, 1000) == game.warmth(60, 50, 1, 100))

# --- hints ------------------------------------------------------------
check("hint correct", game.hint_for(50, 50, 1, 100) == "Correct!")
check("hint too low", game.hint_for(10, 50, 1, 100).startswith("Too low"))
check("hint too high", game.hint_for(90, 50, 1, 100).startswith("Too high"))
check("hint includes warmth", "(warm)" in game.hint_for(60, 50, 1, 100))

# --- par + rating -----------------------------------------------------
check("par 1-50 is 6", game.par_attempts(1, 50) == 6)
check("par 1-100 is 7", game.par_attempts(1, 100) == 7)
check("par 1-500 is 9", game.par_attempts(1, 500) == 9)
check("par 1-1000 is 10", game.par_attempts(1, 1000) == 10)
check("rating first try 3 stars", game.rating(1, 1, 100)[0] == 3)
check("rating at par 3 stars", game.rating(7, 1, 100)[0] == 3)
check("rating par+1 is 2 stars", game.rating(8, 1, 100)[0] == 2)
check("rating par+3 is 1 star", game.rating(10, 1, 100)[0] == 1)
check("rating very slow still 1 star", game.rating(20, 1, 100)[0] == 1)

# A halving player always wins inside the limit, every difficulty.
for name, (low, high, limit) in game.DIFFICULTIES.items():
    worst = 0
    for secret in range(low, high + 1):
        lo, hi, tries = low, high, 0
        while True:
            guess = (lo + hi) // 2
            tries += 1
            if guess == secret:
                break
            if guess < secret:
                lo = guess + 1
            else:
                hi = guess - 1
        worst = max(worst, tries)
    check(f"halving always wins {name} within {limit} (worst {worst})",
          worst <= limit)

# --- parse_guess ------------------------------------------------------
check("parse ok", game.parse_guess("42", 1, 100) == (42, None))
check("parse trims spaces", game.parse_guess("  7 ", 1, 100) == (7, None))
check("parse edge low", game.parse_guess("1", 1, 100) == (1, None))
check("parse edge high", game.parse_guess("100", 1, 100) == (100, None))
check("parse empty rejected", game.parse_guess("", 1, 100)[0] is None)
check("parse letters rejected", game.parse_guess("abc", 1, 100)[0] is None)
check("parse decimal rejected", game.parse_guess("4.5", 1, 100)[0] is None)
check("parse zero out of range", "Out of range" in game.parse_guess("0", 1, 100)[1])
check("parse 101 out of range", "Out of range" in game.parse_guess("101", 1, 100)[1])
check("parse negative out of range", game.parse_guess("-5", 1, 100)[0] is None)

# --- time formatting --------------------------------------------------
check("time 0", game.format_time(0) == "0:00")
check("time 9", game.format_time(9) == "0:09")
check("time 75", game.format_time(75) == "1:15")
check("time 600", game.format_time(600) == "10:00")

# --- scores: record / best --------------------------------------------
scores = game.empty_scores()
check("first win is new best",
      game.record_game(scores, "Medium", True, 6, today="2026-12-18") is True)
check("best stored", scores["best"]["Medium"] == {"attempts": 6, "date": "2026-12-18"})
check("worse win is not new best",
      game.record_game(scores, "Medium", True, 7) is False)
check("best unchanged after worse win", scores["best"]["Medium"]["attempts"] == 6)
check("tie is not new best", game.record_game(scores, "Medium", True, 6) is False)
check("better win is new best", game.record_game(scores, "Medium", True, 4) is True)
check("loss is not new best", game.record_game(scores, "Easy", False, 10) is False)
check("loss sets no best", "Easy" not in scores["best"])
check("games counted", scores["games"] == 5)
check("wins counted", scores["wins"] == 4)
check("attempts totalled", scores["total_attempts"] == 6 + 7 + 6 + 4 + 10)

# --- scores: sanitise / save / load -----------------------------------
dirty = {
    "best": {"Medium": {"attempts": 5, "date": "2026-12-01"},
             "Easy": {"attempts": "three"},
             "Nope": {"attempts": 2},
             "Hard": {"attempts": True}},
    "games": 3, "wins": 9, "total_attempts": -4,
}
clean = game.sanitise_scores(dirty)
check("sanitise keeps good best", clean["best"].get("Medium", {}).get("attempts") == 5)
check("sanitise drops text attempts", "Easy" not in clean["best"])
check("sanitise drops unknown difficulty", "Nope" not in clean["best"])
check("sanitise drops bool attempts", "Hard" not in clean["best"])
check("sanitise caps wins at games", clean["wins"] == 3)
check("sanitise drops negative total", clean["total_attempts"] == 0)
check("sanitise non-dict", game.sanitise_scores([1, 2]) == game.empty_scores())
check("sanitise None", game.sanitise_scores(None) == game.empty_scores())

with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "scores.json")
    loaded, warning = game.load_scores(path)
    check("missing file -> empty, no warning",
          loaded == game.empty_scores() and warning is None)
    game.save_scores(scores, path)
    loaded, warning = game.load_scores(path)
    check("save/load round-trip", loaded == scores and warning is None)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("{not json!!")
    loaded, warning = game.load_scores(path)
    check("corrupt file -> empty + warning",
          loaded == game.empty_scores() and warning is not None)

# --- seeded secret is repeatable --------------------------------------
check("seeded rng repeatable",
      random.Random(42).randint(1, 100) == random.Random(42).randint(1, 100))

print(f"\n{passed} passed, {len(failed)} failed")
if failed:
    raise SystemExit(1)
print("All tests passed.")
