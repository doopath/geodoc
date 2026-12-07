"""Task 5: earthworks on a 20 x 20 m grid (SPEC.md A.5, task 5).

True terrain: an inclined plane plus a Gaussian hill; node elevations are
rounded to 0.01 m. Simplification (allowed by SPEC A.5 with an explicit
note): per-cell volume by the mean-elevation method V = (Hsr - Hpr) * S.
Mixed cells (cut and fill corners in one cell) make the hand method
approximate; the exact cut/fill split is computed by verify_practice.py
through numerical integration of the bilinear surface.
"""
import math

H_PR = 105.00
GRID = 20.0
N_ROW = 4   # rows along X
N_COL = 5   # columns along Y
X0 = 1000.00
Y0 = 1000.00
H0 = 104.0       # plane elevation at row 0
SLOPE = 0.25     # m per row
HILL_A = 1.6     # hill amplitude, m
HILL_CX = 1040.0
HILL_CY = 1040.0
HILL_SIGMA = 25.0


def node(r, c):
    x = X0 + (r - 1) * GRID
    y = Y0 + (c - 1) * GRID
    hill = HILL_A * math.exp(-((x - HILL_CX) ** 2 + (y - HILL_CY) ** 2) / (2.0 * HILL_SIGMA ** 2))
    return round(H0 + SLOPE * r + hill, 2)


def main():
    hs = [[node(r, c) for c in range(1, N_COL + 1)] for r in range(1, N_ROW + 1)]
    cells = []
    mixed = []
    for i in range(1, N_ROW):          # cell row i spans nodes i..i+1
        for j in range(1, N_COL):      # cell column j spans nodes j..j+1
            quad = [hs[i - 1][j - 1], hs[i - 1][j], hs[i][j], hs[i][j - 1]]
            hsr = sum(quad) / 4.0
            d = hsr - H_PR
            v = d * GRID * GRID
            kind = "срез" if v > 0 else ("насыпь" if v < 0 else "—")
            signs = {q > H_PR for q in quad}
            is_mixed = len(signs) > 1
            if is_mixed:
                mixed.append(f"К{i}{j}")
            cells.append((f"К{i}{j}", X0 + (i - 1) * GRID, Y0 + (j - 1) * GRID, hsr, d, v, kind, is_mixed))
    v_cut = sum(v for *_, v, _, _ in cells if v > 0)
    v_fill = abs(sum(v for *_, v, _, _ in cells if v < 0))
    h_min = min(min(row) for row in hs)
    h_max = max(max(row) for row in hs)

    print("## Block 2: observed data")
    print()
    print(f"Сетка {N_COL} × {N_ROW} узла (шаг {GRID:.0f} × {GRID:.0f} м), X₀ = Y₀ = {X0:.0f}; "
          f"проектная отметка Hпр = {H_PR:.2f} м. 12 квадратов.")
    print()
    print("| Строка (X) \\ Столбец (Y) | Y=1000 | Y=1020 | Y=1040 | Y=1060 | Y=1080 |")
    print("|---|---|---|---|---|---|")
    for r in range(1, N_ROW + 1):
        x = X0 + (r - 1) * GRID
        print(f"| X={x:.0f} | " + " | ".join(f"{hs[r - 1][c - 1]:.2f}" for c in range(1, N_COL + 1)) + " |")
    print()
    print("## Block 6: control values")
    print()
    print("| Величина | Значение |")
    print("|----------|----------|")
    print(f"| Диапазон отметок узлов | {h_min:.2f}…{h_max:.2f} м |")
    print(f"| Vcut (срез) | {v_cut:.1f} м³ |")
    print(f"| Vfill (насыпь) | {v_fill:.1f} м³ |")
    print(f"| Баланс (Vcut − Vfill) | {v_cut - v_fill:+.1f} м³ |")
    print(f"| Смешанные квадраты (срез и насыпь) | {', '.join(mixed)} |")
    print()
    print("## Block 7: cell table (reference result)")
    print()
    print("| Квадрат | Низний угол (X; Y) | Hср, м | Hср − Hпр, м | V, м³ | Срез/насыпь |")
    print("|---------|--------------------|--------|--------------|-------|-------------|")
    for name, x, y, hsr, d, v, kind, _ in cells:
        print(f"| {name} | ({x:.0f}; {y:.0f}) | {hsr:.3f} | {d:+.3f} | {v:+.1f} | {kind} |")
    print(f"| **Итого** | — | — | — | **Vcut = {v_cut:.1f}, Vfill = {v_fill:.1f}** | — |")
    print()
    print("Схема сетки (отметки узлов, м):")
    print()
    print("```")
    print("        Y=1000   1020    1040    1060    1080")
    for r in range(1, N_ROW + 1):
        x = X0 + (r - 1) * GRID
        print(f"X={x:.0f}  " + "  ".join(f"{hs[r - 1][c - 1]:6.2f}" for c in range(1, N_COL + 1)))
    print("```")


if __name__ == "__main__":
    main()