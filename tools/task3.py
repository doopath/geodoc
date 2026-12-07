"""Task 3: leveling run and longitudinal profile (SPEC.md A.5 task 3).

Builds observed height differences (rounded to mm, with an injected closure
error of +12 mm), levels the run as a reference and prints ready markdown
tables for the practice page (blocks 2, 6, 7).

Scheme: BM at the start of the run (H = 100.000 m); 7 stations at pickets
0+000…0+120 spaced 20 m; 7 sections (BM→0+000, 0+000→0+020, …, 0+100→0+120).
The elevation of the last station (0+120) is known from a tie to a second
benchmark (103.500 m) — a documented task assumption, without it the closure
error fh could not be computed.
"""
import math

H_BM = 100.000
H_END_KNOWN = 103.500  # tie of station 0+120 to a second benchmark
N_ST = 7
PICKETS = [f"0+{i * 20:03d}" for i in range(N_ST)]
# true height differences, m (rise and fall of the terrain, sum = +3.500)
H_TRUE = [0.8473, 1.0962, -0.4524, 0.9483, 1.2033, 0.8512, -0.9939]
INJECT_MM = 12  # injected closure error fh, mm
# back/fore rod readings (m) chosen by the script, mm precision
READINGS_Z = [1.542, 1.875, 1.230, 1.654, 1.912, 1.789, 1.450]


def round_mm(m):
    return math.floor(abs(m) * 1000.0 + 0.5) / 1000.0 * (1 if m >= 0 else -1)


def main():
    assert abs(sum(H_TRUE) - 3.500) < 1e-9
    h_obs = [round_mm(h) for h in H_TRUE]
    # deficit compensates the mm-rounding loss so that fh ends up exactly INJECT_MM
    deficit = round((H_END_KNOWN - H_BM + INJECT_MM / 1000.0 - sum(h_obs)) * 1000.0)
    q, rem = divmod(int(deficit), N_ST)
    delta = [q + (1 if i < rem else 0) for i in range(N_ST)]
    assert sum(delta) == int(deficit)
    h_obs = [h + d / 1000.0 for h, d in zip(h_obs, delta)]
    assert round((sum(h_obs) - (H_END_KNOWN - H_BM)) * 1000.0) == INJECT_MM

    sum_h = sum(h_obs)
    fh = sum_h - (H_END_KNOWN - H_BM)
    tol = 40.0 * math.sqrt(N_ST)  # mm
    # corrections: whole mm, largest remainder to the first sections
    fh_mm = round(fh * 1000.0)
    q, rem = divmod(-fh_mm, N_ST)
    v = [q + (1 if i < rem else 0) for i in range(N_ST)]
    assert sum(v) == -fh_mm
    h_adj = [h + vv / 1000.0 for h, vv in zip(h_obs, v)]
    assert abs(sum(h_adj) - 3.500) < 1e-9

    heights = [H_BM]
    for h in h_adj:
        heights.append(heights[-1] + h)

    print("## Block 2: observed data")
    print()
    print(f"BM (начало хода), H = {H_BM:.3f} м. Станции: пикетаж {PICKETS[0]}…{PICKETS[-1]} через 20 м.")
    print(f"Отметка последней станции ({PICKETS[-1]}) известна из связи со вторым репером: {H_END_KNOWN:.3f} м (допущение задачи).")
    print()
    print("| Станция | Пикет | Задний вид З, м | Передний вид П, м |")
    print("|---------|-------|-----------------|-------------------|")
    for i in range(N_ST):
        zp = READINGS_Z[i]
        pp = zp - h_obs[i]
        print(f"| {i + 1} | {PICKETS[i]} | {zp:.3f} | {pp:.3f} |")
    print()
    print("## Block 6: control values")
    print()
    print("| Величина | Значение |")
    print("|----------|----------|")
    print(f"| Σhизм | {sum_h:+.3f} м |")
    print(f"| fh = Σhизм − (Hкон − Hнач) | {fh * 1000.0:+.0f} мм |")
    print(f"| fhдоп = ±40√{N_ST} | ±{tol:.1f} мм |")
    print(f"| Поправки v, мм по секциям | {', '.join(f'{vv:+d}' for vv in v)} |")
    print(f"| Σhур | {sum(h_adj):+.3f} м |")
    print()
    print("## Block 7: leveled elevations")
    print()
    print("| Станция | Пикет | hизм, м | v, мм | hур, м | Отметка, м |")
    print("|---------|-------|---------|-------|--------|------------|")
    for i in range(N_ST):
        print(f"| {i + 1} | {PICKETS[i]} | {h_obs[i]:+.3f} | {v[i]:+d} | {h_adj[i]:+.3f} | {heights[i + 1]:.3f} |")
    print(f"| BM | — | — | — | — | {H_BM:.3f} |")


if __name__ == "__main__":
    main()