# ♟️ Chess Engine

A text-only chess engine written in Python. You enter a move and it replies with what it considers the best one. There is no board display, so keep a real board or chess app beside you.

## Features
- Accepts standard notation (`e4`, `Nf3`, `exd5`, `O-O`, `e8=Q`)
- Rejects invalid moves and asks again
- Supports castling, en passant and promotion
- Detects checkmate, stalemate and other draws
- No external libraries

## Requirements
Python 3.6 or newer

## How to Run
```bash
python chess_engine.py
```
Choose your colour (`w` or `b`). The engine plays the other side, so enter only your own moves. Type `quit` to exit.

## Example
```
Do you play White or Black? (w/b): w
Your move: e4
Best move: Nc6  (depth 5, evaluation +0.00)
```
The evaluation is from the engine's point of view: positive means it thinks it is ahead.

## How It Works
1. **Move generation:** finds all legal moves.
2. **Evaluation:** scores material and piece placement.
3. **Search:** minimax (negamax form) with alpha-beta pruning.
4. **Iterative deepening:** searches deeper until about 5 seconds pass.
5. **Quiescence search:** follows captures before judging a position.

## Limitations
- No opening book or endgame tables
- Suited to casual play, far weaker than engines like Stockfish

## Credits
Built with help from Claude (AI).
