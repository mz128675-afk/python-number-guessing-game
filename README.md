# Python Number Guessing Game (CLI)

The computer picks a secret number — you hunt it down. After every guess you get two hints: **higher/lower**, and how warm you are (**freezing → cold → warm → close → very close**). Four difficulties, an attempts counter, a star rating for every win, and your best score for each difficulty saved between runs.

## Features

- **4 difficulties** — Easy (1–50, 10 attempts), Medium (1–100, 8), Hard (1–500, 10), Expert (1–1000, 12). Every limit is set so a smart halving strategy can always win
- **Two hints per guess** — direction (too low / too high) plus a warmth label based on distance as a share of the range, so "warm" means the same on every difficulty
- **Attempts counter** — "Guess 3 of 8 (6 left)"; repeating a guess or typing nonsense **never uses an attempt**
- **Star rating** — your win is judged against the "par" score (what a perfect halving / binary-search player needs: 6 on Easy, 7 on Medium, 9 on Hard, 10 on Expert), with your guess history and time taken
- **Best scores saved** — fewest attempts per difficulty (with the date) plus lifetime stats (games, wins, win rate, average attempts) in `scores.json`; a damaged file starts fresh with a warning instead of crashing, and hand-edited values are cleaned up
- **Validation on every input** — wrong menu choice, non-number, decimal, or out-of-range guess is explained and re-asked, never crashes; type `Q` to give up and see the number
- **How-to-play screen** with the halving pro tip, and a **reset scores** option with confirmation

## Tech used

- Python 3 — standard library only (`random`, `json`, `os`, `time`, `datetime`), no extra packages to install
- Functions, loops, conditionals and dictionaries; the game logic (hints, warmth, rating, score saving) is kept in small pure functions so the tests can check it directly
- `GUESS_SEED` environment variable makes the secret number repeatable for demos and testing

## How to run

```bash
python3 number_guessing_game.py
```

Pick a difficulty and start guessing. Best scores are saved automatically to `scores.json` after every game.

To check the code works:

```bash
python3 test_number_guessing_game.py
```

## Sample run

A Medium game (secret number 82, fixed with `GUESS_SEED=42` so the run is repeatable): a bad menu choice and a non-number guess are rejected without using attempts, a repeated guess is refused, then 50 → 75 → 90 → 82 wins in 4 attempts with a 3-star rating and a new best score. Full terminal output is in [`sample_run.txt`](sample_run.txt).

```
$ GUESS_SEED=42 python3 number_guessing_game.py

Welcome to the Number Guessing Game!
I pick a secret number, you hunt it down with hints.

  1. Play a game
  2. How to play
  3. Best scores
  4. Reset scores
  5. Exit
Enter choice (1-5): 1

Choose a difficulty:
  1. Easy    1-50, 10 attempts
  2. Medium  1-100, 8 attempts
  3. Hard    1-500, 10 attempts
  4. Expert  1-1000, 12 attempts
  5. Back to menu
Enter choice (1-5): 2

Medium game: I am thinking of a number between 1 and 100.
You have 8 attempts. Type Q to give up.
Guess 1 of 8 (8 left): 50
Too low - go higher (cold).
Guess 2 of 8 (7 left): 75
Too low - go higher (warm).
Guess 3 of 8 (6 left): 90
Too high - go lower (warm).
Guess 4 of 8 (5 left): 82

Correct! The number was 82.
You got it in 4 attempt(s), time 0:00.
***  Outstanding! You beat even a perfect halving strategy.
Your guesses: 50, 75, 90, 82
New best score for Medium!
```
