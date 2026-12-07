"""Task 1: closed traverse (SPEC.md A.5 task 1).

Builds observed data from the true geometry (documented roundings and a
systematic angular error), solves the traverse as a reference, and prints
ready markdown tables for the practice page (blocks 2, 6, 7).
"""
import math
import random

PTS = [
    ("M0", 1000.00, 1000.00),
    ("M1", 1420.00, 1180.00),
    ("M2", 1350.00, 1600.00),
    ("M3", 950.00, 1520.00),
    ("M4", 820.00, 1150.00),
]
N = len(PTS)
NOISE_SEED = 12345
NOISE_AMP = 0.05  # m, uniform, documented in the observation journal
SHIFT_SEC = 8.0   # systematic shift per interior angle, deg


def az(x1, y1, x2, y2):
    """Azimuth from north (X) in degrees, atan2(dY, dX)."""
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360.0


def side_len(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def round_min(deg):
    """Round degrees to the nearest minute (half away from zero)."""
    m = deg * 60.0
    r = math.floor(abs(m) + 0.5) * (1 if m >= 0 else -1)
    return r / 60.0


def round_10sec(deg):
    s = deg * 3600.0
    r = math.floor(abs(s) / 10.0 + 0.5) * 10.0 * (1 if s >= 0 else -1)
    return r / 3600.0


def dms(deg, sec_digits=1):
    sign = "-" if deg < 0 else ""
    deg = abs(deg)
    total = round(deg * 3600.0, sec_digits)
    d = int(total // 3600)
    rem = total - d * 3600
    m = int(rem // 60)
    s = round(rem - m * 60, sec_digits)
    if s >= 60.0:
        m += 1
        s -= 60.0
    if m >= 60:
        d += 1
        m -= 60
    return f"{sign}{d}°{m:02d}′{s:.{sec_digits}f}″"


def true_angles():
    out = []
    for i in range(N):
        p, c, n = PTS[(i - 1) % N], PTS[i], PTS[(i + 1) % N]
        a1 = az(c[1], c[2], p[1], p[2])
        a2 = az(c[1], c[2], n[1], n[2])
        d = abs(a1 - a2) % 360.0
        out.append(360.0 - d if d > 180.0 else d)
    return out


def main():
    rng = random.Random(NOISE_SEED)
    sides = []
    for i in range(N):
        a, b = PTS[i], PTS[(i + 1) % N]
        sides.append(side_len(a[1], a[2], b[1], b[2]))
    angles_true = true_angles()

    # observed angles: true value rounded to 1', plus systematic shift
    beta_obs = [round_min(b) + SHIFT_SEC / 3600.0 for b in angles_true]
    # observed sides: true value + noise, rounded to 0.1 m
    noise = [rng.uniform(-NOISE_AMP, NOISE_AMP) for _ in range(N)]
    sides_obs = [round(s + n, 1) for s, n in zip(sides, noise)]
    # initial azimuth: true value rounded to 10"
    alpha0_true = az(*PTS[0][1:], *PTS[1][1:])
    alpha0_obs = round_10sec(alpha0_true)

    # reference solution
    sum_beta = sum(beta_obs)
    fb_sec = (sum_beta - (N - 2) * 180.0) * 3600.0
    fb_tol_sec = 60.0 * math.sqrt(N)
    v_beta = -fb_sec / N  # sec per angle, uniform distribution
    beta_corr = [b + v_beta / 3600.0 for b in beta_obs]

    alpha_w = [alpha0_obs]
    for i in range(1, N):
        alpha_w.append((alpha_w[i - 1] + 180.0 - beta_corr[i]) % 360.0)

    dx = [sides_obs[i] * math.cos(math.radians(alpha_w[i])) for i in range(N)]
    dy = [sides_obs[i] * math.sin(math.radians(alpha_w[i])) for i in range(N)]
    x = [PTS[0][1]]
    y = [PTS[0][2]]
    for i in range(N):
        x.append(x[-1] + dx[i])
        y.append(y[-1] + dy[i])
    fx, fy = x[-1] - PTS[0][1], y[-1] - PTS[0][2]
    fs = math.hypot(fx, fy)
    sum_s = sum(sides_obs)
    rel = fs / sum_s  # = 1/M

    # Bowditch distribution: proportional to side lengths
    v_x = [-fx * s / sum_s for s in sides_obs]
    v_y = [-fy * s / sum_s for s in sides_obs]
    cx, cy = [x[0]], [y[0]]
    for i in range(N):
        cx.append(cx[-1] + v_x[i])
        cy.append(cy[-1] + v_y[i])
    # point i keeps its computed coordinate plus the cumulative Bowditch correction
    adj = [(PTS[i][0], x[i] + (cx[i] - x[0]), y[i] + (cy[i] - y[0])) for i in range(N)]

    print("## Journal (roundings and errors)")
    print()
    print(f"- Angles: true values rounded to 1′, systematic shift +8″ per angle.")
    print(f"- Sides: true values + uniform noise ±{NOISE_AMP:.2f} m (seed {NOISE_SEED}), rounded to 0.1 m.")
    print(f"- Initial azimuth α(M0M1): true value rounded to 10″.")
    print()
    print("| Сторона | Шум, м |")
    print("|---------|--------|")
    for i in range(N):
        print(f"| {PTS[i][0]}{PTS[(i + 1) % N][0]} | {noise[i]:+.3f} |")
    print()
    print("## Block 2: observed data")
    print()
    print("| Вершина | Внутренний угол β, °′″ | Сторона | Длина S, м |")
    print("|---------|------------------------|---------|------------|")
    for i in range(N):
        print(f"| {PTS[i][0]} | {dms(beta_obs[i])} | {PTS[i][0]}{PTS[(i + 1) % N][0]} | {sides_obs[i]:.1f} |")
    print()
    print(f"Начальный дирекционный угол α(M0M1) = {dms(alpha0_obs, 0)}.")
    print()
    print("## Block 6: control values")
    print()
    print("| Величина | Значение |")
    print("|----------|----------|")
    print(f"| Σβизм | {dms(sum_beta)} |")
    print(f"| fβ = Σβизм − (n−2)·180° | {fb_sec:+.0f}″ |")
    print(f"| fβдоп = ±1′·√{N} | ±{fb_tol_sec:.1f}″ (≈ ±{int(fb_tol_sec // 60)}′{fb_tol_sec % 60:.0f}″) |")
    print(f"| Поправка vβ на угол | {v_beta:+.1f}″ |")
    print(f"| ΣS | {sum_s:.1f} м |")
    print(f"| fX | {fx:+.2f} м |")
    print(f"| fY | {fy:+.2f} м |")
    print(f"| fS = √(fX²+fY²) | {fs:.2f} м |")
    print(f"| Относительная точность 1/M | 1/{sum_s / fs:.0f} (допуск 1/2000) |")
    print()
    print("## Block 7: adjusted coordinates")
    print()
    print("| Точка | X ур., м | Y ур., м |")
    print("|-------|----------|----------|")
    for name, xi, yi in adj:
        print(f"| {name} | {xi:.2f} | {yi:.2f} |")


if __name__ == "__main__":
    main()