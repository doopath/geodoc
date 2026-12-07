"""Task 4: setting out a building by polar and rectangular coordinates
(SPEC.md A.5, task 4).

Corner coordinates are built from the true geometry: a 40 x 20 m rectangle
rotated by 60 degrees around the first corner C1. Setting-out catalogs are
formed from two base points A and B.

Polar element convention (SPEC A.5, task 4 hint topic): for a base point P0
and a building corner Pi, r = |P0Pi| and beta = (alpha(P0P1) - alpha(P0Pi))
mod 360, where P0P1 is the base direction (A->B). Reverse check:
alpha(P0Pi) = alpha(P0P1) - beta; P'i = P0 + r * (cos alpha, sin alpha).
"""
import math

A = (1000.00, 1000.00)
B = (1086.60, 1050.00)
C1 = (1050.00, 1050.00)  # first corner of the building; the rectangle is rotated around it
LONG = 40.0
SHORT = 20.0
AZ_LONG = 60.0  # azimuth of the long axis of the building, deg


def az(p, q):
    """Azimuth from north (X), deg, in 0..360."""
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 360.0


def dist(p, q):
    return math.hypot(q[0] - p[0], q[1] - p[1])


def axes():
    u = (math.cos(math.radians(AZ_LONG)), math.sin(math.radians(AZ_LONG)))
    w = (math.cos(math.radians(AZ_LONG - 90.0)), math.sin(math.radians(AZ_LONG - 90.0)))
    return u, w


def corners():
    u, w = axes()
    c2 = (C1[0] + LONG * u[0], C1[1] + LONG * u[1])
    c4 = (C1[0] + SHORT * w[0], C1[1] + SHORT * w[1])
    c3 = (c2[0] + SHORT * w[0], c2[1] + SHORT * w[1])
    return [("C1", C1), ("C2", c2), ("C3", c3), ("C4", c4)]


def main():
    cn = corners()
    # reference geometry checks
    assert abs(dist(cn[0][1], cn[1][1]) - LONG) < 1e-9
    assert abs(dist(cn[1][1], cn[2][1]) - SHORT) < 1e-9
    assert abs(dist(cn[2][1], cn[3][1]) - LONG) < 1e-9
    assert abs(dist(cn[3][1], cn[0][1]) - SHORT) < 1e-9
    assert abs(az(cn[0][1], cn[1][1]) - AZ_LONG) < 1e-9
    assert abs(az(cn[0][1], cn[3][1]) - (AZ_LONG - 90.0) % 360.0) < 1e-9
    assert abs(dist(cn[0][1], cn[2][1]) - math.hypot(LONG, SHORT)) < 1e-9
    assert abs(dist(cn[1][1], cn[3][1]) - math.hypot(LONG, SHORT)) < 1e-9

    ab = dist(A, B)
    a_ab = az(A, B)
    u, w = axes()

    # rectangular elements: projections onto the building axes from C1
    rect = []
    for name, p in cn:
        dx, dy = p[0] - C1[0], p[1] - C1[1]
        rect.append((name, dx * u[0] + dy * u[1], dx * w[0] + dy * w[1]))
    expected = [(0.0, 0.0), (LONG, 0.0), (LONG, SHORT), (0.0, SHORT)]
    for (_, t, s), (et, es) in zip(rect, expected):
        assert abs(t - et) < 1e-9 and abs(s - es) < 1e-9

    # polar elements from each base point + reverse check
    polar = []
    worst = 0.0
    for base_name, base in (("A", A), ("B", B)):
        for name, p in cn:
            r = dist(base, p)
            beta = (a_ab - az(base, p)) % 360.0
            a_rec = (a_ab - beta) % 360.0
            px = base[0] + r * math.cos(math.radians(a_rec))
            py = base[1] + r * math.sin(math.radians(a_rec))
            miss = math.hypot(px - p[0], py - p[1])
            worst = max(worst, miss)
            polar.append((base_name, name, r, beta, miss))
    assert worst < 0.01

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

    print("## Block 2: observed data")
    print()
    print(f"Базисные точки: A ({A[0]:.2f}; {A[1]:.2f}), B ({B[0]:.2f}; {B[1]:.2f}). "
          f"AB = {ab:.2f} м, α(AB) = {dms(a_ab)}.")
    print()
    print(f"Здание: {LONG:.0f} × {SHORT:.0f} м, азимут длинной оси {AZ_LONG:.0f}°, "
          f"первая вершина C1 ({C1[0]:.2f}; {C1[1]:.2f}).")
    print()
    print("## Block 6: control values")
    print()
    print("| Величина | Значение |")
    print("|----------|----------|")
    for name, p in cn:
        print(f"| Вершина {name} | ({p[0]:.2f}; {p[1]:.2f}) |")
    print(f"| AB | {ab:.2f} м |")
    print(f"| α(AB) | {dms(a_ab)} |")
    for base_name in ("A", "B"):
        rows = [row for row in polar if row[0] == base_name]
        print(f"| r и β от {base_name} | " + "; ".join(f"{name}: r={r:.2f}, β={dms(b)}" for _, name, r, b, _ in rows) + " |")
    print(f"| Невязка обратной проверки (макс.) | {worst:.3f} м (допуск ≤ 0.01 м) |")
    print()
    print("## Block 7: catalogs (reference result)")
    print()
    print("Прямоугольные элементы (от оси здания через C1; t — по длинной оси, s — отступление):")
    print()
    print("| Вершина | t, м | s, м |")
    print("|---------|------|------|")
    for name, t, s in rect:
        print(f"| {name} | {t:.2f} | {s:.2f} |")
    print()
    print("Полярные элементы от базисных точек (β = α(AB) − α(точка), нормировано в 0–360°):")
    print()
    print("| База | Вершина | r, м | β | α(AB) − β = α(точка) |")
    print("|------|---------|------|---|----------------------|")
    for base_name, base in (("A", A), ("B", B)):
        for name, p in cn:
            r = dist(base, p)
            beta = (a_ab - az(base, p)) % 360.0
            print(f"| {base_name} | {name} | {r:.2f} | {dms(beta)} | {dms((a_ab - beta) % 360.0)} |")


if __name__ == "__main__":
    main()