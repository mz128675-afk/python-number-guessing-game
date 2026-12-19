#!/usr/bin/env python3
"""
Number Guessing Game (CLI)
==========================

The computer picks a secret number. You guess it. After every guess you
get two hints: higher/lower, and how "warm" you are (very close, close,
warm, cold, freezing). Pick a difficulty, watch your attempts, and try
to beat your best score.

Best scores and lifetime stats are saved to scores.json next to this
file, so they are still there the next time you run it.

Run it:
    python3 number_guessing_game.py

Test it:
    python3 test_number_guessing_game.py

Tip: set the GUESS_SEED environment variable to make the secret number
repeatable (handy for testing / demos), e.g. GUESS_SEED=42.
"""

import json
import os
import random
import time
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCORES_FILE = os.path.join(BASE_DIR, "scores.json")

# name -> (lowest, highest, max attempts or None for unlimited)
DIFFICULTIES = {
    "Easy": (1, 50, 10),
    "Medium": (1, 100, 8),
    "Hard": (1, 500, 10),
    "Expert": (1, 1000, 12),
}


# ----------------------------------------------------------------------
# Pure game logic (kept separate so the tests can check it directly)
# ----------------------------------------------------------------------

def warmth(guess, secret, low, high):
    """How close a guess is, as a friendly label.

    Distance is measured as a share of the whole range, so the labels
    mean the same thing on Easy (1-50) and Expert (1-1000).
    """
    span = max(high - low, 1)
    share = abs(guess - secret) / span
    if share == 0:
        return "spot on"
    if share <= 0.02:
        return "very close"
    if share <= 0.05:
        return "close"
    if share <= 0.15:
        return "warm"
    if share <= 0.35:
        return "cold"
    return "freezing"


def hint_for(guess, secret, low, high):
    """One hint line for a wrong guess, e.g. 'Too low - go higher (warm).'"""
    if guess == secret:
        return "Correct!"
    direction = "Too low - go higher" if guess < secret else "Too high - go lower"
    return f"{direction} ({warmth(guess, secret, low, high)})."


def par_attempts(low, high):
    """Attempts a perfect halving (binary search) player needs at most."""
    count = high - low + 1
    par = 0
    while (2 ** par) < count:
        par += 1
    return max(par, 1)


def rating(attempts, low, high):
    """Star rating + message for a win, judged against the par score."""
    par = par_attempts(low, high)
    if attempts == 1:
        return 3, "First try! Incredible luck - or pure genius."
    if attempts <= par - 2:
        return 3, "Outstanding! You beat even a perfect halving strategy."
    if attempts <= par:
        return 3, "Excellent! As good as a perfect halving strategy."
    if attempts <= par + 2:
        return 2, "Great job! Close to the perfect strategy."
    if attempts <= par + 4:
        return 1, "Well done! A little more halving will sharpen it."
    return 1, "You got there! Try guessing the middle each time."


def format_time(seconds):
    """Seconds -> m:ss (e.g. 75 -> '1:15')."""
    seconds = max(int(round(seconds)), 0)
    return f"{seconds // 60}:{seconds % 60:02d}"


def parse_guess(text, low, high):
    """Turn typed text into a guess. Returns (value, error_message).

    Exactly one of the two is None. Bad input is explained, never crashes.
    """
    text = (text or "").strip()
    if not text:
        return None, "Please type a number (or Q to give up)."
    try:
        value = int(text)
    except ValueError:
        return None, f"'{text}' is not a whole number. Try again."
    if value < low or value > high:
        return None, f"Out of range - the secret is between {low} and {high}."
    return value, None


# ----------------------------------------------------------------------
# Saved best scores + lifetime stats
# ----------------------------------------------------------------------

def empty_scores():
    return {"best": {}, "games": 0, "wins": 0, "total_attempts": 0}


def sanitise_scores(data):
    """Clean whatever was in scores.json into a safe shape.

    A hand-edited or damaged file must never crash the game: bad values
    are dropped, good ones kept.
    """
    clean = empty_scores()
    if not isinstance(data, dict):
        return clean
    best = data.get("best")
    if isinstance(best, dict):
        for name in DIFFICULTIES:
            entry = best.get(name)
            if isinstance(entry, dict):
                attempts = entry.get("attempts")
                if isinstance(attempts, int) and not isinstance(attempts, bool) \
                        and attempts >= 1:
                    clean["best"][name] = {
                        "attempts": attempts,
                        "date": str(entry.get("date", "")),
                    }
    for key in ("games", "wins", "total_attempts"):
        value = data.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            clean[key] = value
    if clean["wins"] > clean["games"]:
        clean["wins"] = clean["games"]
    return clean


def load_scores(path=SCORES_FILE):
    """Load saved scores. Returns (scores, warning_or_None)."""
    if not os.path.exists(path):
        return empty_scores(), None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return sanitise_scores(json.load(fh)), None
    except (OSError, ValueError):
        return empty_scores(), "scores.json was damaged, so scores start fresh."


def save_scores(scores, path=SCORES_FILE):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(scores, fh, indent=2)


def record_game(scores, difficulty, won, attempts, today=None):
    """Update stats after a finished game.

    Returns True when this win set a new best score for the difficulty.
    A loss, a give-up, or a tie does not replace the best.
    """
    scores["games"] += 1
    scores["total_attempts"] += attempts
    if not won:
        return False
    scores["wins"] += 1
    current = scores["best"].get(difficulty)
    if current is None or attempts < current["attempts"]:
        scores["best"][difficulty] = {
            "attempts": attempts,
            "date": today or date.today().isoformat(),
        }
        return True
    return False


# ----------------------------------------------------------------------
# Interactive game
# ----------------------------------------------------------------------

def make_rng():
    seed = os.environ.get("GUESS_SEED")
    if seed is not None:
        try:
            return random.Random(int(seed))
        except ValueError:
            pass
    return random.Random()


def ask(prompt):
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return "q"


def choose_difficulty():
    names = list(DIFFICULTIES)
    print("\nChoose a difficulty:")
    for i, name in enumerate(names, 1):
        low, high, limit = DIFFICULTIES[name]
        print(f"  {i}. {name:<7} {low}-{high}, {limit} attempts")
    print("  5. Back to menu")
    while True:
        choice = ask("Enter choice (1-5): ").strip()
        if choice == "5":
            return None
        if choice in ("1", "2", "3", "4"):
            return names[int(choice) - 1]
        print("Please enter a number from 1 to 5.")


def play_round(difficulty, scores, rng):
    low, high, limit = DIFFICULTIES[difficulty]
    secret = rng.randint(low, high)
    guesses = []
    started = time.time()

    print(f"\n{difficulty} game: I am thinking of a number between {low} and {high}.")
    print(f"You have {limit} attempts. Type Q to give up.")
    best = scores["best"].get(difficulty)
    if best:
        print(f"Your best on {difficulty}: {best['attempts']} attempt(s).")

    while True:
        left = limit - len(guesses)
        text = ask(f"Guess {len(guesses) + 1} of {limit} ({left} left): ")
        if text.strip().lower() in ("q", "quit", "give up"):
            print(f"You gave up. The number was {secret}.")
            record_game(scores, difficulty, False, len(guesses))
            save_scores(scores)
            return
        value, error = parse_guess(text, low, high)
        if error:
            print(error)
            continue
        if value in guesses:
            print(f"You already tried {value} - that does not use an attempt.")
            continue
        guesses.append(value)

        if value == secret:
            elapsed = format_time(time.time() - started)
            stars, message = rating(len(guesses), low, high)
            print(f"\nCorrect! The number was {secret}.")
            print(f"You got it in {len(guesses)} attempt(s), time {elapsed}.")
            print(f"{'*' * stars}{' ' * (3 - stars)}  {message}")
            print(f"Your guesses: {', '.join(str(g) for g in guesses)}")
            if record_game(scores, difficulty, True, len(guesses)):
                print(f"New best score for {difficulty}!")
            save_scores(scores)
            return

        print(hint_for(value, secret, low, high))
        if len(guesses) >= limit:
            print(f"\nOut of attempts! The number was {secret}.")
            print(f"Your guesses: {', '.join(str(g) for g in guesses)}")
            print("Tip: always guess the middle of what is left - "
                  f"on {difficulty} that wins in at most "
                  f"{par_attempts(low, high)} attempts.")
            record_game(scores, difficulty, False, len(guesses))
            save_scores(scores)
            return


def show_scores(scores):
    print("\nBest scores (fewest attempts):")
    any_best = False
    for name, (low, high, limit) in DIFFICULTIES.items():
        best = scores["best"].get(name)
        if best:
            any_best = True
            when = f" on {best['date']}" if best["date"] else ""
            print(f"  {name:<7} {low}-{high}: {best['attempts']} attempt(s){when}")
        else:
            print(f"  {name:<7} {low}-{high}: not won yet")
    if not any_best:
        print("  Win a game to set your first best score.")
    games = scores["games"]
    if games:
        win_rate = round(scores["wins"] * 100 / games)
        average = scores["total_attempts"] / games
        print(f"\nLifetime: {games} game(s), {scores['wins']} win(s) "
              f"({win_rate}% win rate), average {average:.1f} attempts per game.")
    else:
        print("\nLifetime: no games played yet.")


def show_how_to_play():
    print("\nHow to play:")
    print("  1. Pick a difficulty - bigger range, more attempts.")
    print("  2. Type a guess. You are told higher or lower, plus how warm")
    print("     you are: freezing, cold, warm, close, very close.")
    print("  3. Repeating a guess or typing nonsense never uses an attempt.")
    print("  4. Type Q at any guess to give up (the number is revealed).")
    print("  5. Win in as few attempts as you can - your best score for")
    print("     each difficulty is saved in scores.json.")
    print("\nPro tip: always guess the middle of the range that is left.")
    print("On Medium (1-100) that always wins within 7 attempts.")


def main():
    scores, warning = load_scores()
    rng = make_rng()
    print("\nWelcome to the Number Guessing Game!")
    print("I pick a secret number, you hunt it down with hints.")
    if warning:
        print(warning)

    while True:
        print("\n  1. Play a game")
        print("  2. How to play")
        print("  3. Best scores")
        print("  4. Reset scores")
        print("  5. Exit")
        choice = ask("Enter choice (1-5): ").strip()
        if choice == "1":
            difficulty = choose_difficulty()
            if difficulty:
                play_round(difficulty, scores, rng)
        elif choice == "2":
            show_how_to_play()
        elif choice == "3":
            show_scores(scores)
        elif choice == "4":
            confirm = ask("Delete all best scores and stats? (y/n): ").strip().lower()
            if confirm == "y":
                scores = empty_scores()
                save_scores(scores)
                print("Scores reset. Fresh start!")
            else:
                print("Reset cancelled - scores kept.")
        elif choice == "5":
            print("Thanks for playing. Goodbye!")
            return
        else:
            print("Please enter a number from 1 to 5.")


if __name__ == "__main__":
    main()
