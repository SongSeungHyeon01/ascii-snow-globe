#!/usr/bin/env python3
"""ASCII Snow Globe ☃

터미널에서 실행:   python snow_globe.py
- 눈이 내려 바닥에 쌓이고, 일정 시간마다(또는 스페이스/엔터) 스노우볼을 흔듭니다.
- 종료: Ctrl+C (또는 q)
"""
import math
import os
import random
import shutil
import sys
import time

# ── 화면 크기 / 지오메트리 ──────────────────────────────────────
W, H = 64, 25
CX, CY = 32, 11          # 유리구 중심
RX, RY = 21, 10          # 문자 비율(세로 ≈ 가로 2배) 때문에 RX ≈ 2*RY
BASE_Y = CY + RY - 1     # 받침대 시작 행
GROUND_Y = CY + 6        # 눈 바닥 기본 높이
FPS = 20
SHAKE_EVERY = 16.0       # 초마다 자동으로 흔들기
SHAKE_TIME = 1.3
N_FLAKES = 55


def col(n):
    return f"\x1b[38;5;{n}m"


RESET = "\x1b[0m"
C_GLASS = col(117)
C_GLARE = col(195)
C_SNOW = col(231)
C_SNOW_DIM = col(252)
C_GROUND = col(255)
C_GROUND2 = col(250)
C_BASE = col(130)
C_BASE_DARK = col(94)
C_TEXT = col(220)
C_TREE = col(34)
C_TREE2 = col(28)
C_STAR = col(226)
C_TRUNK = col(94)
C_HAT = col(196)
C_HAT_BAND = col(231)
C_FACE = col(231)
C_NOSE = col(208)
C_ARM = col(130)
C_BTN = col(240)
C_SKY = col(60)

# ── 유리 외곽선 (행 단위로 깔끔한 ASCII 원) ──────────────────────
outline = {}
TOP_Y = CY - RY


def half_w(yb):
    """행 경계 yb(실수)에서 타원의 반폭."""
    v = 1 - ((yb - CY) / RY) ** 2
    return RX * math.sqrt(v) if v > 0 else 0.0


MIRROR = {"/": "\\", "\\": "/"}
row_bounds = {}
for y in range(TOP_Y, BASE_Y):
    if y < CY:   # 위쪽 절반: 이 행 아래 경계 ~ 위 경계
        outer, inner = half_w(y + 0.5), half_w(y - 0.5)
    else:        # 아래쪽 절반
        outer, inner = half_w(y - 0.5), half_w(y + 0.5)
    a = CX - round(outer)
    b = CX - round(inner)
    if y == TOP_Y:
        for x in range(a + 1, 2 * CX - a):
            outline[(x, y)] = "_"
        row_bounds[y] = None
        continue
    L = b - a
    if L <= 0:
        left = "|"
    elif L == 1:
        left = "/" if y < CY else "\\"
    else:
        left = (".-" + "-" * (L - 3) + "'")[:L] if y < CY else ("'-" + "-" * (L - 3) + ".")[:L]
        if L == 2:
            left = ".'" if y < CY else "'."
    for i, ch in enumerate(left):
        outline[(a + i, y)] = ch
        outline[(2 * CX - a - i, y)] = MIRROR.get(ch, ch)
    row_bounds[y] = (a + len(left) - 1, 2 * CX - a - len(left) + 1)


def inside_ellipse(x, y):
    return ((x - CX) / RX) ** 2 + ((y - CY) / RY) ** 2 < 1.0


interior = {
    (x, y)
    for y, bnd in row_bounds.items() if bnd
    for x in range(bnd[0] + 1, bnd[1])
}

# ── 유리 안 오브젝트 (트리 + 눈사람) ─────────────────────────────
TREE = [
    ("   *   ", "   S   "),
    ("  /^\\  ", "  GgG  "),
    (" /^^^\\ ", " GgggG "),
    ("/^^^^^\\", "GgggggG"),
    ("  |||  ", "  TTT  "),
]
SNOWMAN = [
    ("   ___   ", "   HHH   "),
    (" _|___|_ ", " HHBBBHH "),
    ("  (o>o)  ", "  FFNFF  "),
    (" \\( : )/ ", " AFFbFFA "),
    (" (  :  ) ", " FFFbFFF "),
]
PALETTE = {
    "S": C_STAR, "G": C_TREE, "g": C_TREE2, "T": C_TRUNK,
    "H": C_HAT, "B": C_HAT_BAND, "F": C_FACE, "N": C_NOSE,
    "A": C_ARM, "b": C_BTN,
}

objects = {}


def place(art, left, bottom):
    top = bottom - len(art) + 1
    for r, (line, cmap) in enumerate(art):
        for c_, ch in enumerate(line):
            if ch != " ":
                objects[(left + c_, top + r)] = (ch, PALETTE[cmap[c_]])


place(TREE, CX - 13, GROUND_Y - 1)
place(SNOWMAN, CX + 2, GROUND_Y - 1)

# ── 바닥 눈 (열마다 높이) ───────────────────────────────────────
base_top = {}
for x in range(W):
    ys = [y for y in range(GROUND_Y, BASE_Y) if (x, y) in interior]
    if ys:
        base_top[x] = min(ys)
top = dict(base_top)
settle = {x: 0 for x in base_top}
MAX_PILE = 2

# ── 받침대 ─────────────────────────────────────────────────────
base_cells = {}


def put_centered(y, text, color_fn):
    left = CX - len(text) // 2
    for i, ch in enumerate(text):
        base_cells[(left + i, y)] = (ch, color_fn(i, ch))


bw = 2 * RX - 8
put_centered(BASE_Y, "_/" + "‾" * (bw - 2) + "\\_", lambda i, ch: C_BASE_DARK)
msg = "".join(c + "\0" if ord(c) > 0x1100 else c for c in "퇴근  축하해")  # 한글은 터미널에서 2칸, 폭을 짝수로 맞춰 정중앙에
row = "|" + msg.center(bw + 2) + "|"
put_centered(BASE_Y + 1, row,
             lambda i, ch: C_BASE if ch == "|" else C_TEXT)
put_centered(BASE_Y + 2, "/" + "_" * (bw + 2) + "\\", lambda i, ch: C_BASE)
put_centered(BASE_Y + 3, "‾" * (bw + 6), lambda i, ch: C_BASE_DARK)

# 유리 반사광
glare = {}
for i in range(5):
    t = math.pi * (1.13 + 0.05 * i)
    gx = round(CX + 0.8 * RX * math.cos(t))
    gy = round(CY + 0.8 * RY * math.sin(t))
    if (gx, gy) in interior:
        glare[(gx, gy)] = ("'" if i in (0, 4) else "/", C_GLARE)

# 배경 별
sky = [(x, y) for y in range(BASE_Y + 4) for x in range(W)
       if not inside_ellipse(x, y) and (x, y) not in outline
       and (x, y) not in base_cells]
stars = random.sample(sky, 22)
star_phase = {s: random.random() * 6.28 for s in stars}


# ── 눈송이 ─────────────────────────────────────────────────────
class Flake:
    __slots__ = ("x", "y", "vx", "vy", "term", "ch", "seed")

    def __init__(self, anywhere=False):
        self.reset(anywhere)

    def reset(self, anywhere=False):
        cells = list(free_cells(anywhere))
        x, y = random.choice(cells)
        self.x = x + random.random() - 0.5
        self.y = float(y)
        self.vx = 0.0
        self.vy = random.uniform(0.05, 0.2)
        self.term = random.uniform(0.12, 0.3)
        self.ch = random.choice("**.·+")
        self.seed = random.random() * 100


def blocked(x, y):
    if (x, y) not in interior:
        return True
    if (x, y) in objects:
        return True
    if x in top and y >= top[x]:
        return True
    return False


TOP_ROWS = range(CY - RY + 1, CY - RY + 5)


def free_cells(anywhere):
    rows = range(H) if anywhere else TOP_ROWS
    return [(x, y) for (x, y) in interior if y in rows and not blocked(x, y)]


def land(x):
    """눈송이가 x열 바닥에 내려앉음 → 일정량 모이면 쌓임."""
    if x not in top:
        return
    settle[x] += 1
    if settle[x] < 4:
        return
    settle[x] = 0
    # 이웃보다 이미 높으면 낮은 쪽으로 흘려보냄
    nbrs = [n for n in (x - 1, x + 1) if n in top]
    lower = [n for n in nbrs if top[n] > top[x]]
    if lower:
        tgt = max(lower, key=lambda n: top[n])
    else:
        tgt = x
    ny = top[tgt] - 1
    if top[tgt] > base_top[tgt] - MAX_PILE and (tgt, ny) in interior \
            and (tgt, ny) not in objects:
        top[tgt] = ny


flakes = [Flake(anywhere=True) for _ in range(N_FLAKES)]


def shake():
    for x in top:
        top[x] = base_top[x]
        settle[x] = 0
    for f in flakes:
        f.vy = -random.uniform(0.6, 1.6)
        f.vx = random.uniform(-1.6, 1.6)


def step(t, shaking):
    g = 0.035
    for f in flakes:
        if shaking:
            f.vx += random.uniform(-0.4, 0.4)
            f.vy += random.uniform(-0.35, 0.15)
        wind = 0.12 * math.sin(t * 0.9 + f.seed) + 0.05 * math.sin(t * 2.3 + f.seed * 2)
        f.vx += (wind - f.vx) * (0.02 if shaking else 0.08)
        f.vy = min(f.vy + g, f.term if not shaking else 1.2)

        nx, ny = f.x + f.vx, f.y + f.vy
        cx, cy = round(nx), int(math.floor(ny))
        if not blocked(cx, cy):
            f.x, f.y = nx, ny
            continue
        # 부딪힘
        cur = (round(f.x), int(math.floor(f.y)))
        if f.vy > 0 and abs(f.vy) < 0.7 and cy > cur[1]:
            # 아래로 떨어지다 막힘 → 착지
            if cx in top and cy >= top[cx] and (cx, cy) not in objects:
                land(cx)
            f.reset()
            continue
        # 유리벽/물체에 튕김
        f.vx *= -0.5
        f.vy *= -0.3
        if blocked(*cur):
            f.reset()


def render(t, shaking, jitter):
    grid = [[(" ", "") for _ in range(W)] for _ in range(H)]

    def setc(x, y, v):
        if 0 <= x < W and 0 <= y < H:
            grid[y][x] = v

    for (x, y) in stars:
        ph = math.sin(t * 2.0 + star_phase[(x, y)])
        if ph > 0.6:
            setc(x, y, ("+" if ph > 0.92 else ".", C_SKY))
    for x, ty in top.items():
        for y in range(ty, BASE_Y):
            if (x, y) in interior:
                if y < base_top[x]:
                    setc(x, y, ("░", C_SNOW))
                elif y == base_top[x]:
                    setc(x, y, ("▄" if top[x] == base_top[x] else "█", C_GROUND))
                else:
                    setc(x, y, ("█", C_GROUND2))
    for k, v in objects.items():
        setc(*k, v)
    for k, v in glare.items():
        setc(*k, v)
    for f in flakes:
        x, y = round(f.x), int(math.floor(f.y))
        if (x, y) in interior and grid[y][x][0] == " ":
            setc(x, y, (f.ch, C_SNOW if f.ch in "*+" else C_SNOW_DIM))
    for k, ch in outline.items():
        setc(*k, (ch, C_GLASS))
    for k, v in base_cells.items():
        setc(*k, v)

    cols = shutil.get_terminal_size((80, 30)).columns
    pad = " " * max(0, (cols - W) // 2 + jitter)
    out = []
    for row in grid:
        line, last = [pad], None
        for ch, c_ in row:
            if ch == "\0":
                continue
            if c_ != last and ch != " ":
                line.append(c_ or RESET)
                last = c_
            line.append(ch)
        line.append(RESET + "\x1b[K")
        out.append("".join(line))
    hint = "space/enter: 흔들기   q / Ctrl+C: 종료"
    out.append(" " * max(0, (cols - W) // 2) + col(242) + hint.center(W) + RESET + "\x1b[K")
    return "\n".join(out)


# ── 키 입력 (선택) ─────────────────────────────────────────────
class Keys:
    def __init__(self):
        self.mode = None
        if not sys.stdin.isatty():
            return
        try:
            import msvcrt  # Windows
            self.msvcrt = msvcrt
            self.mode = "win"
        except ImportError:
            try:
                import termios
                import tty
                self.fd = sys.stdin.fileno()
                self.old = termios.tcgetattr(self.fd)
                tty.setcbreak(self.fd)
                self.mode = "unix"
            except Exception:
                self.mode = None

    def get(self):
        if self.mode == "win":
            if self.msvcrt.kbhit():
                return self.msvcrt.getwch()
        elif self.mode == "unix":
            import select
            if select.select([sys.stdin], [], [], 0)[0]:
                return sys.stdin.read(1)
        return None

    def close(self):
        if self.mode == "unix":
            import termios
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)


def main():
    frames_limit = None
    if "--frames" in sys.argv:
        frames_limit = int(sys.argv[sys.argv.index("--frames") + 1])
    if os.name == "nt":
        os.system("")  # Windows 콘솔 ANSI 활성화
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    keys = Keys()
    sys.stdout.write("\x1b[2J\x1b[?25l")
    start = time.time()
    last_shake = start - SHAKE_EVERY + 6  # 시작 6초 뒤 첫 흔들기
    n = 0
    try:
        while frames_limit is None or n < frames_limit:
            now = time.time()
            k = keys.get()
            if k in ("q", "Q"):
                break
            if k in (" ", "\r", "\n") or now - last_shake > SHAKE_EVERY:
                last_shake = now
                shake()
            shaking = now - last_shake < SHAKE_TIME
            jitter = random.choice((-2, -1, 1, 2)) if shaking and now - last_shake < 0.8 else 0
            step(now - start, shaking)
            sys.stdout.write("\x1b[H" + render(now - start, shaking, jitter))
            sys.stdout.flush()
            n += 1
            time.sleep(max(0.0, 1 / FPS - (time.time() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        keys.close()
        sys.stdout.write(RESET + "\x1b[?25h\n")


if __name__ == "__main__":
    main()
