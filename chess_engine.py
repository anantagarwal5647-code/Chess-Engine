"""Text-only chess engine. Enter moves like e4, Nf3, exd5, O-O or e8=Q."""
import re
import time

FILES = "abcdefgh"
KNIGHT = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
DIAG = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
ORTHO = [(1, 0), (-1, 0), (0, 1), (0, -1)]
VALUE = {"P": 100, "N": 300, "B": 300, "R": 500, "Q": 900, "K": 0}
MATE = 100000


def name(sq):
    return FILES[sq % 8] + str(sq // 8 + 1)


def text(move):
    frm, to, promo = move
    return name(frm) + name(to) + promo.lower()


def start_position():
    back = "RNBQKBNR"
    board = list(back + "P" * 8 + "." * 32 + "p" * 8 + back.lower())
    # (board, white_to_move, castling_rights, en_passant_square)
    return board, True, "KQkq", None


def step(sq, df, dr):
    f, r = sq % 8 + df, sq // 8 + dr
    return r * 8 + f if 0 <= f < 8 and 0 <= r < 8 else None


def attacked(board, sq, by_white):
    """Is square sq attacked by the given side?"""
    def is_piece(t, kinds):
        return t is not None and board[t] != "." and \
            board[t].isupper() == by_white and board[t].upper() in kinds

    pawn_dir = -1 if by_white else 1
    if any(is_piece(step(sq, df, pawn_dir), "P") for df in (-1, 1)):
        return True
    if any(is_piece(step(sq, *d), "N") for d in KNIGHT):
        return True
    if any(is_piece(step(sq, *d), "K") for d in DIAG + ORTHO):
        return True
    for dirs, kinds in ((DIAG, "BQ"), (ORTHO, "RQ")):
        for d in dirs:
            t = step(sq, *d)
            while t is not None and board[t] == ".":
                t = step(t, *d)
            if is_piece(t, kinds):
                return True
    return False


def in_check(board, white):
    return attacked(board, board.index("K" if white else "k"), not white)


def pseudo_moves(pos):
    board, white, castle, ep = pos
    for sq, piece in enumerate(board):
        if piece == "." or piece.isupper() != white:
            continue
        kind = piece.upper()
        if kind == "P":
            d = 1 if white else -1
            targets = []
            one = step(sq, 0, d)
            if one is not None and board[one] == ".":
                targets.append(one)
                if sq // 8 == (1 if white else 6) and board[one + 8 * d] == ".":
                    targets.append(one + 8 * d)
            for df in (-1, 1):
                t = step(sq, df, d)
                if t is not None and (t == ep or (board[t] != "." and board[t].isupper() != white)):
                    targets.append(t)
            for t in targets:
                for promo in ("QRBN" if t // 8 in (0, 7) else [""]):
                    yield sq, t, promo
            continue
        dirs = {"N": KNIGHT, "B": DIAG, "R": ORTHO}.get(kind, DIAG + ORTHO)
        for d in dirs:
            t = step(sq, *d)
            while t is not None:
                if board[t] == "." or board[t].isupper() != white:
                    yield sq, t, ""
                if board[t] != "." or kind in "NK":
                    break
                t = step(t, *d)
    # Castling
    home = 4 if white else 60
    rook = "R" if white else "r"
    if board[home] == ("K" if white else "k") and not attacked(board, home, not white):
        for flag, rook_sq, empty, path in (
                ("K", home + 3, (1, 2), (1, 2)),
                ("Q", home - 4, (-1, -2, -3), (-1, -2))):
            if (flag if white else flag.lower()) in castle and board[rook_sq] == rook \
                    and all(board[home + i] == "." for i in empty) \
                    and not any(attacked(board, home + i, not white) for i in path):
                yield home, home + path[1], ""


def make(pos, move):
    board, white, castle, ep = pos
    board = board[:]
    frm, to, promo = move
    piece = board[frm]
    board[frm], board[to] = ".", piece
    if piece.upper() == "P":
        if to == ep:
            board[to - (8 if white else -8)] = "."
        if promo:
            board[to] = promo if white else promo.lower()
    if piece.upper() == "K" and abs(to - frm) == 2:
        rf, rt = (frm + 3, frm + 1) if to > frm else (frm - 4, frm - 1)
        board[rt], board[rf] = board[rf], "."
    for sq, flags in ((4, "KQ"), (60, "kq"), (0, "Q"), (7, "K"), (56, "q"), (63, "k")):
        if sq in (frm, to):
            for f in flags:
                castle = castle.replace(f, "")
    new_ep = (frm + to) // 2 if piece.upper() == "P" and abs(to - frm) == 16 else None
    return board, not white, castle, new_ep


def legal_moves(pos):
    return [m for m in pseudo_moves(pos) if not in_check(make(pos, m)[0], pos[1])]


def evaluate(pos):
    """Score from the side-to-move's point of view."""
    board, white = pos[0], pos[1]
    heavy = sum(VALUE[p.upper()] for p in board if p.upper() in "NBRQ")
    endgame = heavy <= 2600
    score = 0
    for sq, p in enumerate(board):
        if p == ".":
            continue
        kind, is_white = p.upper(), p.isupper()
        f, r = sq % 8, sq // 8
        rank = r if is_white else 7 - r
        centre = 6 - (abs(2 * f - 7) + abs(2 * r - 7)) // 2
        v = VALUE[kind]
        if kind == "P":
            v += rank * (12 if endgame else 5) + (15 if f in (3, 4) and rank in (3, 4) else 0)
        elif kind in "NB":
            v += centre * 6 - (20 if rank == 0 else 0)
        elif kind == "K":
            v += centre * 10 if endgame else -rank * 20 + (25 if f in (1, 2, 6) else 0)
        else:
            v += centre
        score += v if is_white else -v
    return score if white else -score


def ordered(board, moves):
    """Try captures and promotions first so alpha-beta prunes more."""
    def key(m):
        frm, to, promo = m
        gain = VALUE[board[to].upper()] * 10 - VALUE[board[frm].upper()] // 10 if board[to] != "." else 0
        return gain + (VALUE[promo] if promo else 0)
    return sorted(moves, key=key, reverse=True)


class TimeUp(Exception):
    pass


def quiesce(pos, alpha, beta, deadline):
    """Keep searching captures so the engine doesn't stop mid-exchange."""
    if time.time() > deadline:
        raise TimeUp
    best = evaluate(pos)
    if best >= beta:
        return best
    alpha = max(alpha, best)
    captures = [m for m in pseudo_moves(pos) if pos[0][m[1]] != "." or m[2]]
    for m in ordered(pos[0], captures):
        child = make(pos, m)
        if in_check(child[0], pos[1]):
            continue
        score = -quiesce(child, -beta, -alpha, deadline)
        if score >= beta:
            return score
        best, alpha = max(best, score), max(alpha, score)
    return best


def negamax(pos, depth, alpha, beta, ply, deadline):
    if depth == 0:
        return quiesce(pos, alpha, beta, deadline)
    best, any_move = -MATE * 2, False
    for m in ordered(pos[0], pseudo_moves(pos)):
        child = make(pos, m)
        if in_check(child[0], pos[1]):
            continue
        any_move = True
        score = -negamax(child, depth - 1, -beta, -alpha, ply + 1, deadline)
        best, alpha = max(best, score), max(alpha, score)
        if alpha >= beta:
            break
    if not any_move:
        return ply - MATE if in_check(pos[0], pos[1]) else 0
    return best


def key_of(pos):
    return "".join(pos[0]), pos[1], pos[2], pos[3]


def best_move(pos, history, seconds=5.0, max_depth=20):
    """Iterative deepening: search depth 1, 2, 3... until time runs out."""
    moves = ordered(pos[0], legal_moves(pos))
    best, best_score, depth_done = moves[0], 0, 0
    deadline = time.time() + seconds
    try:
        for depth in range(1, max_depth + 1):
            alpha, current = -MATE * 2, moves[0]
            for m in moves:
                child = make(pos, m)
                if history.count(key_of(child)) >= 2:
                    score = 0  # this would be a threefold repetition
                else:
                    score = -negamax(child, depth - 1, -MATE * 2, -alpha, 1, deadline)
                if score > alpha:
                    alpha, current = score, m
            best, best_score, depth_done = current, alpha, depth
            moves.remove(best)
            moves.insert(0, best)
            if abs(best_score) > MATE - 100:
                break
    except TimeUp:
        pass
    return best, best_score, depth_done


def san(pos, move, moves):
    """Standard notation for a legal move: e4, Nf3, Bxc4, O-O, e8=Q."""
    board = pos[0]
    frm, to, promo = move
    kind = board[frm].upper()
    capture = board[to] != "." or (kind == "P" and to == pos[3])
    if kind == "K" and abs(to - frm) == 2:
        s = "O-O" if to > frm else "O-O-O"
    elif kind == "P":
        s = (FILES[frm % 8] + "x" if capture else "") + name(to) + ("=" + promo if promo else "")
    else:
        # Say which piece moved if two of the same kind can reach the square
        rivals = [m[0] for m in moves if m[1] == to and m[0] != frm and board[m[0]] == board[frm]]
        which = ""
        if rivals:
            if all(r % 8 != frm % 8 for r in rivals):
                which = FILES[frm % 8]
            elif all(r // 8 != frm // 8 for r in rivals):
                which = str(frm // 8 + 1)
            else:
                which = name(frm)
        s = kind + which + ("x" if capture else "") + name(to)
    child = make(pos, move)
    if in_check(child[0], child[1]):
        s += "+" if legal_moves(child) else "#"
    return s


def parse(raw, moves, pos):
    """Accept e4 / Nf3 style, and also e2e4 style."""
    def clean(s):
        return re.sub(r"[\s+#=!?]", "", s).replace("0", "O")

    s = clean(raw)
    table = [(clean(san(pos, m, moves)), m) for m in moves]
    # Strictest match first, so bxc4 (pawn) and Bxc4 (bishop) stay distinct
    for norm in (lambda t: t,
                 lambda t: t.replace("x", ""),
                 lambda t: t.replace("x", "").replace("-", "").lower()):
        found = [m for t, m in table if norm(t) == norm(s)]
        if len(found) == 1:
            return found[0]
    for m in moves:
        if text(m) == s.replace("-", "").lower():
            return m
    return None


def result(pos, history, quiet_plies):
    """Return a game-over message, or None if the game continues."""
    if not legal_moves(pos):
        if in_check(pos[0], pos[1]):
            return "Checkmate! " + ("Black" if pos[1] else "White") + " wins."
        return "Draw by stalemate."
    if quiet_plies >= 100:
        return "Draw by the fifty-move rule."
    if history.count(key_of(pos)) >= 3:
        return "Draw by threefold repetition."
    others = [(p.upper(), sq) for sq, p in enumerate(pos[0]) if p.upper() not in (".", "K")]
    if not others or (len(others) == 1 and others[0][0] in "NB"):
        return "Draw by insufficient material."
    return None


def main():
    print("Chess engine. Enter moves like e4, Nf3, exd5, O-O or e8=Q. Type 'quit' to exit.")
    colour = ""
    while colour not in ("w", "b"):
        colour = input("Do you play White or Black? (w/b): ").strip().lower()[:1]
    user_white = colour == "w"

    pos = start_position()
    history, quiet = [key_of(pos)], 0
    while True:
        over = result(pos, history, quiet)
        if over:
            print(over)
            return
        if pos[1] == user_white:
            raw = input("Your move: ")
            if raw.strip().lower() == "quit":
                return
            move = parse(raw, legal_moves(pos), pos)
            if move is None:
                print("Invalid move. Please enter a correct move (example: e4 or Nf3).")
                continue
        else:
            move, score, depth = best_move(pos, history)
            print(f"Best move: {san(pos, move, legal_moves(pos))}  (depth {depth}, evaluation {score / 100:+.2f})")
        capture_or_pawn = pos[0][move[1]] != "." or pos[0][move[0]].upper() == "P"
        quiet = 0 if capture_or_pawn else quiet + 1
        pos = make(pos, move)
        history.append(key_of(pos))
        if in_check(pos[0], pos[1]) and legal_moves(pos):
            print("Check!")


if __name__ == "__main__":
    main()
