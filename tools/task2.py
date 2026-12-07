"""Task 2: tacheometric survey (SPEC.md A.5 task 2).

Builds observed data (stadia readings l, vertical angles, azimuths) from the
true geometry of 8 points on a gentle slope, solves the survey as a reference
and prints ready markdown tables for the practice page (blocks 2, 6, 7).
"""
import math

STATION = (500.00, 500.00)
H_ST = 100.00  # m, instrument height above station mark
I_HI = 1.50    # m, instrument height
V_HI = 2.00    # m, rod height
K = 100.0      # stadia multiplier

# true geometry: name, kind, X, Y, H (m)
PTS = [
    ("P1", "граница участка", 540.00, 520.00, 101.20),
    ("P2", "граница участка", 560.00, 480.00, 101.80),
    ("P3", "угол здания", 590.00, 540.00, 102.60),
    ("P4", "угол здания", 620.00, 500.00, 103.40),
    ("P5", "угол здания", 650.00, 560.00, 104.10),
    ("P6", "угол здания", 670.00, 520.00, 104.90),
    ("P7", "дерево", 560.00, 620.00, 102.20),
    ("P8", "дерево", 610.00, 620.00, 103.60),
]


def round_min(deg):
    m = deg * 60.0
    r = math.floor(abs(m) + 0.5) * (1 if m >= 0 else -1)
    return r / 60.0


def az(x1, y1, x2, y2):
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360.0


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


def main():
    obs = []
    for name, kind, x, y, h in PTS:
        d_true = math.hypot(x - STATION[0], y - STATION[1])
        a_true = math.degrees(math.atan2(h - (H_ST + I_HI - V_HI), d_true))
        l_true = d_true / (K * math.cos(math.radians(a_true)) ** 2)
        az_true = az(*STATION, x, y)
        obs.append({
            "name": name, "kind": kind,
            "l": round(l_true, 2),
            "a": round_min(a_true),
            "az": round_min(az_true),
            "d_true": d_true, "h_true": h,
            "x_true": x, "y_true": y,
        })

    sol = []
    for o in obs:
        a = math.radians(o["a"])
        d = K * o["l"] * math.cos(a) ** 2
        h = d * math.tan(a) + I_HI - V_HI
        hh = H_ST + h
        azr = math.radians(o["az"])
        x = STATION[0] + d * math.cos(azr)
        y = STATION[1] + d * math.sin(azr)
        sol.append((o, d, h, hh, x, y))

    heights = [s[3] for s in sol]
    print("## Block 2: observed data")
    print()
    print(f"Станция S (500.00; 500.00), Hст = {H_ST:.2f} м, i = {I_HI:.2f} м, v = {V_HI:.2f} м, K = {K:.0f}.")
    print()
    print("| Точка | Вид | l, м | α верт., °′″ | α азим., °′″ |")
    print("|-------|-----|------|--------------|--------------|")
    for o in obs:
        print(f"| {o['name']} | {o['kind']} | {o['l']:.2f} | {dms(o['a'])} | {dms(o['az'])} |")
    print()
    print("## Block 6: control values")
    print()
    print("| Величина | Значение |")
    print("|----------|----------|")
    for o, d, h, hh, x, y in sol[:3]:
        print(f"| {o['name']}: D | {d:.2f} м |")
    for o, d, h, hh, x, y in sol[:3]:
        print(f"| {o['name']}: h | {h:+.2f} м |")
    for o, d, h, hh, x, y in sol[:3]:
        print(f"| {o['name']}: H | {hh:.2f} м |")
    print(f"| Диапазон отметок | {min(heights):.2f}…{max(heights):.2f} м |")
    print(f"| ΣH / среднее H | {sum(heights):.2f} м / {sum(heights) / len(heights):.2f} м |")
    print()
    print("## Block 7: catalog (reference result)")
    print()
    print("| Точка | l, м | α верт. | D, м | h, м | H, м | X, м | Y, м |")
    print("|-------|------|---------|------|------|------|------|------|")
    for o, d, h, hh, x, y in sol:
        print(f"| {o['name']} | {o['l']:.2f} | {dms(o['a'])} | {d:.2f} | {h:+.2f} | {hh:.2f} | {x:.2f} | {y:.2f} |")
    print()
    print("True coordinates for comparison (journal, not given to the student):")
    print()
    print("| Точка | X ист., м | Y ист., м | H ист., м |")
    print("|-------|-----------|-----------|-----------|")
    for o in obs:
        print(f"| {o['name']} | {o['x_true']:.2f} | {o['y_true']:.2f} | {o['h_true']:.2f} |")


if __name__ == "__main__":
    main()