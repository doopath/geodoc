"""Independent verification of the five practice tasks (SPEC.md S11 DoD).

Each task script (tools/taskN.py) builds observed data from a true geometry and
prints reference control values. This script re-computes the key numbers with a
DIFFERENT methodology than the task scripts and compares them with the values
the task scripts actually print:

  task 1  interior angles via the law of cosines (task 1 uses azimuth
          differences); Bowditch corrections must sum to (-fX, -fY); side-side
          azimuths re-derived from the adjusted coordinates; |adjusted - true|
          bounded.
  task 2  the catalog is re-derived from the rounded observations with an
          independent slope-distance path (h = L*sin(a) + i - v, L = D/cos a);
          ground-truth bounds against the true coordinates.
  task 3  a BACKWARD leveling pass from the end benchmark reproduces the
          forward elevations (SPEC example: "obratny hod vmesto pryamogo").
  task 4  the printed corners are checked to form a 40x20 rectangle with the
          long side at azimuth 60 deg, without reconstructing them; polar and
          rectangular elements re-derived from the coordinates.
  task 5  node elevations re-implemented from the terrain formula; the exact
          cut/fill split obtained by numerical integration of the bilinear
          surface (the mean-elevation method is only approximate for mixed
          cells).

Exits non-zero if any check fails.
"""
import math
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"

FAILURES = []


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    line = f"  [{status}] {name}"
    if detail:
        line += f" — {detail}"
    print(line)
    if not ok:
        FAILURES.append(name)


def close(a, b, tol):
    return abs(a - b) <= tol


# --------------------------------------------------------------------------
# parsing helpers
# --------------------------------------------------------------------------
DMS_RE = re.compile(r"(-?\d+)°(\d+)′([\d.]+)″")


def dms_to_deg(s):
    m = DMS_RE.search(s)
    if not m:
        return None
    d, mi, sec = int(m.group(1)), int(m.group(2)), float(m.group(3))
    sign = -1 if d < 0 else 1
    return sign * (abs(d) + mi / 60.0 + sec / 3600.0)


def first_num(s):
    m = re.search(r"[-+]?\d+(?:\.\d+)?", s.replace(",", "."))
    return float(m.group()) if m else None


def all_nums(s):
    return [float(x) for x in re.findall(r"[-+]?\d+(?:\.\d+)?", s.replace(",", "."))]


def run_task(name):
    r = subprocess.run([sys.executable, str(TOOLS / f"{name}.py")],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{name}.py failed:\n{r.stderr}")
    return r.stdout


def sections(text):
    """Split stdout on '## ' headers -> {title: body}."""
    parts, current, buf = {}, None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if current is not None:
                parts[current] = "\n".join(buf)
            current = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    if current is not None:
        parts[current] = "\n".join(buf)
    return parts


def is_sep(cells):
    return all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells if c.strip())


def parse_tables(body):
    """Return every markdown table in body; each table = header + data rows."""
    tables, current = [], []
    for line in body.splitlines():
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not is_sep(cells):
                current.append(cells)
        elif current:
            tables.append(current)
            current = []
    if current:
        tables.append(current)
    return tables


def parse_table(body):
    """Return data rows (list of cell strings) of the first markdown table."""
    tables = parse_tables(body)
    return tables[0] if tables else []


def ctrl_dict(body):
    """Block-6 style '| label | value |' table -> {label: value}."""
    d = {}
    for row in parse_table(body)[1:]:
        if len(row) >= 2:
            d[row[0]] = row[1]
    return d


def find_section(sections_map, needle):
    for title, body in sections_map.items():
        if needle.lower() in title.lower():
            return body
    raise KeyError(f"no section containing {needle!r} in {list(sections_map)}")


# --------------------------------------------------------------------------
# shared geometry helpers (independent implementations)
# --------------------------------------------------------------------------
def round_min(deg):
    m = deg * 60.0
    return math.floor(abs(m) + 0.5) * (1 if m >= 0 else -1) / 60.0


def round_10sec(deg):
    s = deg * 3600.0
    return math.floor(abs(s) / 10.0 + 0.5) * 10.0 * (1 if s >= 0 else -1) / 3600.0


def az_deg(x1, y1, x2, y2):
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360.0


def angle_law_of_cosines(p, a, b):
    """Interior angle at vertex a between rays a->p and a->b (dot product)."""
    v1 = (p[0] - a[0], p[1] - a[1])
    v2 = (b[0] - a[0], b[1] - a[1])
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    return math.degrees(math.acos(max(-1.0, min(1.0, dot / (n1 * n2)))))


# ==========================================================================
# TASK 1 — closed traverse
# ==========================================================================
T1_PTS = [("M0", 1000.0, 1000.0), ("M1", 1420.0, 1180.0), ("M2", 1350.0, 1600.0),
          ("M3", 950.0, 1520.0), ("M4", 820.0, 1150.0)]
T1_N = len(T1_PTS)
T1_NOISE_SEED = 12345
T1_NOISE_AMP = 0.05
T1_SHIFT_SEC = 8.0


def verify_task1():
    print("task 1 (closed traverse):")
    out = run_task("task1")
    sec = sections(out)
    b2 = find_section(sec, "Block 2")
    b6 = ctrl_dict(find_section(sec, "Block 6"))
    b7 = parse_table(find_section(sec, "Block 7"))

    pts = [(p[1], p[2]) for p in T1_PTS]

    # 1a. true interior angles via law of cosines, rounded to 1' + 8" shift
    true_ang = []
    for i in range(T1_N):
        prev, cur, nxt = pts[(i - 1) % T1_N], pts[i], pts[(i + 1) % T1_N]
        true_ang.append(angle_law_of_cosines(prev, cur, nxt))
    obs_ang = [round_min(a) + T1_SHIFT_SEC / 3600.0 for a in true_ang]

    # parse printed observed angles and sides
    rows = parse_table(b2)[1:]
    printed_ang = [dms_to_deg(r[1]) for r in rows]
    printed_side = [float(r[3]) for r in rows]
    for i in range(T1_N):
        check(f"observed angle {T1_PTS[i][0]}",
              close(printed_ang[i], obs_ang[i], 1.0 / 3600.0),
              f"printed {printed_ang[i]:.6f} vs law-of-cosines {obs_ang[i]:.6f}")

    # 1b. true sides + noise bound (noise is documented: seed 12345, ±0.05, round 0.1)
    rng = random.Random(T1_NOISE_SEED)
    true_side = [math.hypot(pts[(i + 1) % T1_N][0] - pts[i][0],
                            pts[(i + 1) % T1_N][1] - pts[i][1]) for i in range(T1_N)]
    noise = [rng.uniform(-T1_NOISE_AMP, T1_NOISE_AMP) for _ in range(T1_N)]
    for i in range(T1_N):
        expect = round(true_side[i] + noise[i], 1)
        check(f"observed side {T1_PTS[i][0]}{T1_PTS[(i+1)%T1_N][0]}",
              close(printed_side[i], expect, 1e-9) and abs(printed_side[i] - true_side[i]) <= 0.10,
              f"printed {printed_side[i]} vs {expect} (|Δtrue|={abs(printed_side[i]-true_side[i]):.3f} ≤ 0.10)")

    # 1c. angular misclosure
    sum_beta = sum(obs_ang)
    fb_sec = (sum_beta - (T1_N - 2) * 180.0) * 3600.0
    check("Σβизм", close(dms_to_deg(b6["Σβизм"]), sum_beta, 1.0 / 3600.0),
          f"printed {b6['Σβизм']} vs recomputed {sum_beta:.6f}")
    check("fβ", close(first_num(b6["fβ = Σβизм − (n−2)·180°"]), fb_sec, 0.5),
          f"printed {b6['fβ = Σβизм − (n−2)·180°']} vs {fb_sec:+.1f}″")
    check("fβдоп = ±1′·√n", close(first_num(b6["fβдоп = ±1′·√5"]), 60.0 * math.sqrt(T1_N), 0.05),
          f"printed {b6['fβдоп = ±1′·√5']} vs {60.0*math.sqrt(T1_N):.1f}″")
    v_beta = -fb_sec / T1_N
    check("vβ", close(first_num(b6["Поправка vβ на угол"]), v_beta, 0.05),
          f"printed {b6['Поправка vβ на угол']} vs {v_beta:+.2f}″")

    # 1d. independent traverse solution (law-of-cosines angles feed the azimuths)
    sum_s = sum(printed_side)
    check("ΣS", close(first_num(b6["ΣS"]), sum_s, 0.05),
          f"printed {b6['ΣS']} vs {sum_s:.1f}")
    alpha0 = round_10sec(az_deg(pts[0][0], pts[0][1], pts[1][0], pts[1][1]))
    beta_corr = [a + v_beta / 3600.0 for a in obs_ang]
    alpha_w = [alpha0]
    for i in range(1, T1_N):
        alpha_w.append((alpha_w[i - 1] + 180.0 - beta_corr[i]) % 360.0)
    x = [pts[0][0]]
    y = [pts[0][1]]
    for i in range(T1_N):
        x.append(x[-1] + printed_side[i] * math.cos(math.radians(alpha_w[i])))
        y.append(y[-1] + printed_side[i] * math.sin(math.radians(alpha_w[i])))
    fx, fy = x[-1] - pts[0][0], y[-1] - pts[0][1]
    fs = math.hypot(fx, fy)
    check("fX", close(first_num(b6["fX"]), fx, 0.005), f"printed {b6['fX']} vs {fx:+.3f}")
    check("fY", close(first_num(b6["fY"]), fy, 0.005), f"printed {b6['fY']} vs {fy:+.3f}")
    check("fS", close(first_num(b6["fS = √(fX²+fY²)"]), fs, 0.005), f"printed {b6['fS = √(fX²+fY²)']} vs {fs:.3f}")
    m_val = sum_s / fs
    printed_m = int(re.search(r"1/(\d+)", b6["Относительная точность 1/M"]).group(1))
    check("1/M", close(printed_m, m_val, 1.0), f"printed 1/{printed_m} vs 1/{m_val:.0f}")

    # 1e. Bowditch corrections must sum to (-fX, -fY)
    vx = [-fx * s / sum_s for s in printed_side]
    vy = [-fy * s / sum_s for s in printed_side]
    check("ΣvX = -fX", close(sum(vx), -fx, 1e-9), f"ΣvX={sum(vx):+.4f}, -fX={-fx:+.4f}")
    check("ΣvY = -fY", close(sum(vy), -fy, 1e-9), f"ΣvY={sum(vy):+.4f}, -fY={-fy:+.4f}")

    # 1f. adjusted coordinates: recompute and compare with printed block 7
    cx, cy = [x[0]], [y[0]]
    for i in range(T1_N):
        cx.append(cx[-1] + vx[i])
        cy.append(cy[-1] + vy[i])
    adj = [(x[i] + (cx[i] - x[0]), y[i] + (cy[i] - y[0])) for i in range(T1_N)]
    for i in range(T1_N):
        px, py = float(b7[i + 1][1]), float(b7[i + 1][2])
        check(f"adjusted {T1_PTS[i][0]}", close(px, adj[i][0], 0.005) and close(py, adj[i][1], 0.005),
              f"printed ({px},{py}) vs ({adj[i][0]:.3f},{adj[i][1]:.3f})")
        # bounded distance to the true point
        check(f"adjusted {T1_PTS[i][0]} near true",
              math.hypot(px - pts[i][0], py - pts[i][1]) <= 0.20,
              f"|Δ|={math.hypot(px-pts[i][0], py-pts[i][1]):.3f} ≤ 0.20")

    # 1g. side azimuths re-derived from adjusted coordinates must match working azimuths
    for i in range(T1_N):
        a_next = (i + 1) % T1_N
        az_from_adj = az_deg(adj[i][0], adj[i][1], adj[a_next][0], adj[a_next][1])
        diff = abs((az_from_adj - alpha_w[i] + 180) % 360 - 180)
        check(f"side {T1_PTS[i][0]}{T1_PTS[a_next][0]} azimuth from adjusted coords",
              diff <= 0.05, f"Δ={diff:.4f}° ≤ 0.05°")


# ==========================================================================
# TASK 2 — tacheometric survey
# ==========================================================================
T2_STATION = (500.00, 500.00)
T2_H_ST = 100.00
T2_I = 1.50
T2_V = 2.00
T2_K = 100.0
T2_PTS = [
    ("P1", 540.00, 520.00, 101.20), ("P2", 560.00, 480.00, 101.80),
    ("P3", 590.00, 540.00, 102.60), ("P4", 620.00, 500.00, 103.40),
    ("P5", 650.00, 560.00, 104.10), ("P6", 670.00, 520.00, 104.90),
    ("P7", 560.00, 620.00, 102.20), ("P8", 610.00, 620.00, 103.60),
]


def verify_task2():
    print("task 2 (tacheometric survey):")
    out = run_task("task2")
    sec = sections(out)
    b2 = find_section(sec, "Block 2")
    b6 = ctrl_dict(find_section(sec, "Block 6"))
    b7_body = find_section(sec, "Block 7")
    b7 = parse_table(b7_body)[1:]
    # true-coordinate table is the second table in the Block 7 section
    tables = parse_tables(b7_body)
    true_rows = tables[-1][1:] if tables else []
    true_coord = {r[0]: (float(r[1]), float(r[2]), float(r[3])) for r in true_rows}

    # parse printed observations
    obs_rows = parse_table(b2)[1:]
    printed_obs = {}
    for r in obs_rows:
        printed_obs[r[0]] = {"l": float(r[2]), "a": dms_to_deg(r[3]), "az": dms_to_deg(r[4])}

    # 2a. re-derive observations from true geometry (independent) and compare
    for name, x, y, h in T2_PTS:
        d_true = math.hypot(x - T2_STATION[0], y - T2_STATION[1])
        a_true = math.degrees(math.atan2(h - (T2_H_ST + T2_I - T2_V), d_true))
        l_true = d_true / (T2_K * math.cos(math.radians(a_true)) ** 2)
        az_true = az_deg(T2_STATION[0], T2_STATION[1], x, y)
        po = printed_obs[name]
        check(f"{name} observation l", close(po["l"], round(l_true, 2), 1e-9),
              f"printed {po['l']} vs {round(l_true,2)}")
        check(f"{name} observation α_vert", close(po["a"], round_min(a_true), 1e-9),
              f"printed {po['a']:.4f} vs {round_min(a_true):.4f}")
        check(f"{name} observation α_azim", close(po["az"], round_min(az_true), 1e-9),
              f"printed {po['az']:.4f} vs {round_min(az_true):.4f}")

    # 2b. recompute catalog from rounded observations via an independent path:
    #     h = L*sin(a) + i - v with L = D/cos(a)  (task 2 uses h = D*tan(a)+i-v)
    heights = []
    heights_u = []
    for row in b7:
        name = row[0]
        l = float(row[1])
        a_deg = dms_to_deg(row[2])
        D_pub, h_pub, H_pub = float(row[3]), float(row[4]), float(row[5])
        X_pub, Y_pub = float(row[6]), float(row[7])
        a = math.radians(a_deg)
        D = T2_K * l * math.cos(a) ** 2
        L = D / math.cos(a)
        h = L * math.sin(a) + T2_I - T2_V
        H = T2_H_ST + h
        azr = math.radians(printed_obs[name]["az"])
        X = T2_STATION[0] + D * math.cos(azr)
        Y = T2_STATION[1] + D * math.sin(azr)
        check(f"{name} D (slope-distance path)", close(D_pub, D, 0.005), f"printed {D_pub} vs {D:.3f}")
        check(f"{name} h (slope-distance path)", close(h_pub, h, 0.005), f"printed {h_pub} vs {h:.3f}")
        check(f"{name} H", close(H_pub, H, 0.005), f"printed {H_pub} vs {H:.3f}")
        check(f"{name} X", close(X_pub, X, 0.005), f"printed {X_pub} vs {X:.3f}")
        check(f"{name} Y", close(Y_pub, Y, 0.005), f"printed {Y_pub} vs {Y:.3f}")
        heights.append(H_pub)
        heights_u.append(H)

    # 2c. ground-truth bounds (different methodology: true coords, not observations)
    for row in b7:
        name = row[0]
        D_pub, h_pub = float(row[3]), float(row[4])
        X_pub, Y_pub = float(row[6]), float(row[7])
        tx, ty, th = true_coord[name]
        d_true = math.hypot(tx - T2_STATION[0], ty - T2_STATION[1])
        h_true = th - T2_H_ST
        check(f"{name} D within rounding of true", abs(D_pub - d_true) <= 0.60,
              f"|{D_pub}-{d_true:.2f}|={abs(D_pub-d_true):.3f} ≤ 0.60")
        check(f"{name} h within rounding of true", abs(h_pub - h_true) <= 0.08,
              f"|{h_pub}-{h_true:.2f}|={abs(h_pub-h_true):.3f} ≤ 0.08")
        check(f"{name} X,Y within rounding of true",
              math.hypot(X_pub - tx, Y_pub - ty) <= 0.60,
              f"|Δ|={math.hypot(X_pub-tx, Y_pub-ty):.3f} ≤ 0.60")

    # 2d. range / sum / mean
    check("Диапазон отметок",
          close(first_num(b6["Диапазон отметок"]), min(heights), 0.005)
          and close(all_nums(b6["Диапазон отметок"])[1], max(heights), 0.005),
          f"printed {b6['Диапазон отметок']} vs {min(heights):.2f}…{max(heights):.2f}")
    # task 2 sums unrounded heights (sol.append keeps hh = H_ST + h unrounded),
    # so the sum/mean check must use the unrounded path, not the printed catalog
    sum_mean = all_nums(b6["ΣH / среднее H"])
    check("ΣH / среднее H",
          close(sum_mean[0], sum(heights_u), 0.005) and close(sum_mean[1], sum(heights_u) / len(heights_u), 0.005),
          f"printed {b6['ΣH / среднее H']} vs {sum(heights_u):.2f} / {sum(heights_u)/len(heights_u):.2f}")


# ==========================================================================
# TASK 3 — leveling run (backward pass)
# ==========================================================================
T3_H_BM = 100.000
T3_H_END = 103.500
T3_N = 7


def verify_task3():
    print("task 3 (leveling run):")
    out = run_task("task3")
    sec = sections(out)
    b2 = parse_table(find_section(sec, "Block 2"))[1:]
    b6 = ctrl_dict(find_section(sec, "Block 6"))
    b7 = [r for r in parse_table(find_section(sec, "Block 7"))[1:] if r[0].isdigit()]

    # 3a. h_obs = back - fore from block 2, compare with block 7 h_izM
    h_obs = []
    for i, r in enumerate(b2):
        z, p = float(r[2]), float(r[3])
        h_obs.append(z - p)
    for i, r in enumerate(b7):
        h_pub = float(r[2])
        check(f"station {i+1} h_izM = З − П", close(h_pub, h_obs[i], 0.0005),
              f"printed {h_pub} vs {h_obs[i]:+.3f}")

    # 3b. closure error and tolerance
    sum_h = sum(h_obs)
    fh_mm = round((sum_h - (T3_H_END - T3_H_BM)) * 1000.0)
    check("Σhизм", close(first_num(b6["Σhизм"]), sum_h, 0.0005),
          f"printed {b6['Σhизм']} vs {sum_h:+.3f}")
    check("fh", close(first_num(b6["fh = Σhизм − (Hкон − Hнач)"]), fh_mm, 0.5),
          f"printed {b6['fh = Σhизм − (Hкон − Hнач)']} vs {fh_mm:+d} мм")
    check("fhдоп = ±40√n", close(first_num(b6["fhдоп = ±40√7"]), 40.0 * math.sqrt(T3_N), 0.05),
          f"printed {b6['fhдоп = ±40√7']} vs {40.0*math.sqrt(T3_N):.1f} мм")

    # 3c. corrections by largest remainder of -fh_mm
    q, rem = divmod(-fh_mm, T3_N)
    v = [q + (1 if i < rem else 0) for i in range(T3_N)]
    printed_v = [int(x) for x in all_nums(b6["Поправки v, мм по секциям"])]
    check("corrections v (largest remainder)", printed_v == v,
          f"printed {printed_v} vs {v}")
    check("Σv = -fh", sum(printed_v) == -fh_mm, f"Σv={sum(printed_v)}, -fh={-fh_mm}")

    # 3d. adjusted heights and forward elevations
    h_adj = [h_obs[i] + v[i] / 1000.0 for i in range(T3_N)]
    check("Σhур = Hкон − Hнач", close(sum(h_adj), T3_H_END - T3_H_BM, 0.0005),
          f"Σhур={sum(h_adj):+.3f} vs {T3_H_END - T3_H_BM:.3f}")
    heights = [T3_H_BM]
    for h in h_adj:
        heights.append(heights[-1] + h)
    for i, r in enumerate(b7):
        h_adj_pub = float(r[4])
        elev_pub = float(r[5])
        check(f"station {i+1} hур", close(h_adj_pub, h_adj[i], 0.0005),
              f"printed {h_adj_pub} vs {h_adj[i]:+.3f}")
        check(f"station {i+1} elevation (forward)", close(elev_pub, heights[i + 1], 0.0005),
              f"printed {elev_pub} vs {heights[i+1]:.3f}")

    # 3e. BACKWARD pass from the end benchmark must reproduce the elevations
    back = [None] * (T3_N + 1)
    back[T3_N] = T3_H_END  # elevation after the last station = tie to second BM
    for i in range(T3_N - 1, -1, -1):
        back[i] = back[i + 1] - h_adj[i]
    check("backward pass reproduces BM", close(back[0], T3_H_BM, 0.0005),
          f"backward BM={back[0]:.3f} vs {T3_H_BM:.3f}")
    for i in range(T3_N):
        check(f"station {i+1} elevation (backward)", close(float(b7[i][5]), back[i + 1], 0.0005),
              f"printed {b7[i][5]} vs backward {back[i+1]:.3f}")


# ==========================================================================
# TASK 4 — building setting-out
# ==========================================================================
T4_A = (1000.00, 1000.00)
T4_B = (1086.60, 1050.00)
T4_C1 = (1050.00, 1050.00)
T4_LONG = 40.0
T4_SHORT = 20.0
T4_AZ = 60.0


def verify_task4():
    print("task 4 (building setting-out):")
    out = run_task("task4")
    sec = sections(out)
    b6 = ctrl_dict(find_section(sec, "Block 6"))
    b7_body = find_section(sec, "Block 7")

    # parse printed corners from block 6
    corners = {}
    for label, val in b6.items():
        m = re.match(r"Вершина (C\d)", label)
        if m:
            nums = all_nums(val)
            corners[m.group(1)] = (nums[0], nums[1])
    C = [corners[f"C{i}"] for i in range(1, 5)]

    # 4a. the printed corners must form a 40x20 rectangle, long side at azimuth 60
    def d(p, q):
        return math.hypot(q[0] - p[0], q[1] - p[1])
    check("C1 position", close(C[0][0], T4_C1[0], 0.005) and close(C[0][1], T4_C1[1], 0.005),
          f"C1={C[0]}")
    check("side C1C2 = 40", close(d(C[0], C[1]), T4_LONG, 0.005), f"{d(C[0],C[1]):.3f}")
    check("side C2C3 = 20", close(d(C[1], C[2]), T4_SHORT, 0.005), f"{d(C[1],C[2]):.3f}")
    check("side C3C4 = 40", close(d(C[2], C[3]), T4_LONG, 0.005), f"{d(C[2],C[3]):.3f}")
    check("side C4C1 = 20", close(d(C[3], C[0]), T4_SHORT, 0.005), f"{d(C[3],C[0]):.3f}")
    diag = math.hypot(T4_LONG, T4_SHORT)
    check("diagonals equal √(40²+20²)", close(d(C[0], C[2]), diag, 0.005) and close(d(C[1], C[3]), diag, 0.005),
          f"{d(C[0],C[2]):.3f}, {d(C[1],C[3]):.3f} vs {diag:.3f}")
    az_long = az_deg(C[0][0], C[0][1], C[1][0], C[1][1])
    check("long-side azimuth = 60°", close(az_long, T4_AZ, 0.005), f"{az_long:.3f}°")
    # perpendicularity
    v1 = (C[1][0] - C[0][0], C[1][1] - C[0][1])
    v2 = (C[3][0] - C[0][0], C[3][1] - C[0][1])
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    check("adjacent sides perpendicular", abs(dot) <= 0.05, f"dot={dot:.4f}")

    # 4b. base line AB
    ab = d(T4_A, T4_B)
    a_ab = az_deg(T4_A[0], T4_A[1], T4_B[0], T4_B[1])
    check("AB", close(first_num(b6["AB"]), ab, 0.005), f"printed {b6['AB']} vs {ab:.2f}")
    check("α(AB)", close(dms_to_deg(b6["α(AB)"]), a_ab, 1.0 / 3600.0),
          f"printed {b6['α(AB)']} vs {a_ab:.5f}")

    # full-precision corners rebuilt independently with complex numbers:
    # local x-axis along the long side at azimuth 60°, local y along the short
    # side at azimuth 60° - 90°; the printed corners are rounded to 0.01 m,
    # while task 4 computes r/β from full-precision geometry
    e60 = complex(math.cos(math.radians(T4_AZ)), math.sin(math.radians(T4_AZ)))
    em30 = complex(math.cos(math.radians(T4_AZ - 90.0)), math.sin(math.radians(T4_AZ - 90.0)))
    z1 = complex(*T4_C1)
    Cf = [(z.real, z.imag) for z in (z1, z1 + T4_LONG * e60,
                                     z1 + (T4_LONG * e60 + T4_SHORT * em30),
                                     z1 + T4_SHORT * em30)]

    # 4c. rectangular elements t, s (projections onto the building axes from C1)
    u = (math.cos(math.radians(T4_AZ)), math.sin(math.radians(T4_AZ)))
    w = (math.cos(math.radians(T4_AZ - 90.0)), math.sin(math.radians(T4_AZ - 90.0)))
    rect_expected = [(0.0, 0.0), (T4_LONG, 0.0), (T4_LONG, T4_SHORT), (0.0, T4_SHORT)]
    # parse printed rectangular table from block 7 (first table)
    rect_rows = []
    for line in b7_body.splitlines():
        s = line.strip()
        if s.startswith("|") and not is_sep([c.strip() for c in s.strip("|").split("|")]):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if re.match(r"C\d", cells[0]):
                rect_rows.append(cells)
    for (name, t, s), (et, es) in zip(rect_rows, rect_expected):
        check(f"rectangular {name} (t,s)", close(float(t), et, 0.005) and close(float(s), es, 0.005),
              f"printed ({t},{s}) vs ({et},{es})")
    # independent re-projection of the full-precision corners
    for i, (name, p) in enumerate(zip(["C1", "C2", "C3", "C4"], Cf)):
        dx, dy = p[0] - T4_C1[0], p[1] - T4_C1[1]
        t = dx * u[0] + dy * u[1]
        s = dx * w[0] + dy * w[1]
        check(f"rectangular {name} re-projection", close(t, rect_expected[i][0], 0.005) and close(s, rect_expected[i][1], 0.005),
              f"re-projected ({t:.3f},{s:.3f})")

    # 4d. polar elements: parse the printed catalog, recompute r/β from the
    # full-precision corners, and reverse-reconstruct from the printed r/β
    polar_rows = []
    in_polar = False
    for line in b7_body.splitlines():
        s = line.strip()
        if "Полярные элементы" in s:
            in_polar = True
            continue
        if in_polar and s.startswith("|") and not is_sep([c.strip() for c in s.strip("|").split("|")]):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if cells[0] in ("A", "B") and re.match(r"C\d", cells[1]):
                polar_rows.append(cells)
    for row in polar_rows:
        base_name, name = row[0], row[1]
        r_pub, beta_pub = float(row[2]), dms_to_deg(row[3])
        base = T4_A if base_name == "A" else T4_B
        p = dict(zip(["C1", "C2", "C3", "C4"], Cf))[name]
        r = d(base, p)
        beta = (a_ab - az_deg(base[0], base[1], p[0], p[1])) % 360.0
        check(f"polar {base_name}->{name} r", close(r_pub, r, 0.005), f"printed {r_pub} vs {r:.3f}")
        check(f"polar {base_name}->{name} β", close(beta_pub, beta, 1.0 / 3600.0),
              f"printed {beta_pub:.5f} vs {beta:.5f}")
        # reverse reconstruction from the printed r/β must land on the corner
        a_rec = (a_ab - beta_pub) % 360.0
        px = base[0] + r_pub * math.cos(math.radians(a_rec))
        py = base[1] + r_pub * math.sin(math.radians(a_rec))
        miss = math.hypot(px - p[0], py - p[1])
        check(f"polar {base_name}->{name} reverse reconstruction", miss <= 0.01,
              f"miss={miss:.4f} ≤ 0.01")

    # 4e. printed reverse-check misclosure
    miss_pub = first_num(b6["Невязка обратной проверки (макс.)"])
    check("reverse-check misclosure ≤ 0.01", miss_pub <= 0.01, f"printed {miss_pub}")


# ==========================================================================
# TASK 5 — earthworks
# ==========================================================================
T5_H_PR = 105.00
T5_GRID = 20.0
T5_N_ROW = 4
T5_N_COL = 5
T5_X0 = 1000.0
T5_Y0 = 1000.0
T5_H0 = 104.0
T5_SLOPE = 0.25
T5_HILL_A = 1.6
T5_CX = 1040.0
T5_CY = 1040.0
T5_SIGMA = 25.0


def t5_node(r, c):
    x = T5_X0 + (r - 1) * T5_GRID
    y = T5_Y0 + (c - 1) * T5_GRID
    hill = T5_HILL_A * math.exp(-((x - T5_CX) ** 2 + (y - T5_CY) ** 2) / (2.0 * T5_SIGMA ** 2))
    return round(T5_H0 + T5_SLOPE * r + hill, 2)


def verify_task5():
    print("task 5 (earthworks):")
    out = run_task("task5")
    sec = sections(out)
    b2 = find_section(sec, "Block 2")
    b6 = ctrl_dict(find_section(sec, "Block 6"))
    b7_body = find_section(sec, "Block 7")

    # 5a. re-implement node elevations and compare with printed grid
    hs = [[t5_node(r, c) for c in range(1, T5_N_COL + 1)] for r in range(1, T5_N_ROW + 1)]
    grid_rows = [r for r in parse_table(b2) if r[0].startswith("X=")]
    for ri, r in enumerate(grid_rows):
        for ci in range(T5_N_COL):
            printed = float(r[1 + ci])
            check(f"node row {ri+1} col {ci+1}", close(printed, hs[ri][ci], 0.005),
                  f"printed {printed} vs {hs[ri][ci]}")

    # 5b. per-cell mean elevation and volume
    cells = []
    for i in range(1, T5_N_ROW):
        for j in range(1, T5_N_COL):
            quad = [hs[i - 1][j - 1], hs[i - 1][j], hs[i][j], hs[i][j - 1]]
            hsr = sum(quad) / 4.0
            v = (hsr - T5_H_PR) * T5_GRID * T5_GRID
            cells.append((f"К{i}{j}", hsr, v, quad))
    v_cut = sum(v for *_, v, _ in cells if v > 0)
    v_fill = abs(sum(v for *_, v, _ in cells if v < 0))

    # parse printed cell table
    cell_rows = [r for r in parse_table(b7_body) if re.match(r"К\d", r[0])]
    for (name, hsr, v, _), row in zip(cells, cell_rows):
        check(f"cell {name} Hср", close(float(row[2]), hsr, 0.0005), f"printed {row[2]} vs {hsr:.3f}")
        check(f"cell {name} V", close(float(row[4]), v, 0.05), f"printed {row[4]} vs {v:+.1f}")
    check("Vcut", close(first_num(b6["Vcut (срез)"]), v_cut, 0.05), f"printed {b6['Vcut (срез)']} vs {v_cut:.1f}")
    check("Vfill", close(first_num(b6["Vfill (насыпь)"]), v_fill, 0.05), f"printed {b6['Vfill (насыпь)']} vs {v_fill:.1f}")

    # 5c. exact cut/fill split by numerical integration of the bilinear surface
    #     (mean-elevation method is exact for the signed total but approximate
    #      for the cut/fill split of mixed cells)
    def split(n):
        da = (T5_GRID / n) ** 2
        cut = fill = total = 0.0
        for i in range(1, T5_N_ROW):
            for j in range(1, T5_N_COL):
                x0 = T5_X0 + (i - 1) * T5_GRID
                y0 = T5_Y0 + (j - 1) * T5_GRID
                h00 = hs[i - 1][j - 1]  # (x0, y0)
                h01 = hs[i - 1][j]      # (x0, y1)
                h11 = hs[i][j]          # (x1, y1)
                h10 = hs[i][j - 1]      # (x1, y0)
                for a in range(n):
                    u = (a + 0.5) / n
                    for b in range(n):
                        vv = (b + 0.5) / n
                        f = (h00 * (1 - u) * (1 - vv) + h10 * u * (1 - vv)
                             + h01 * (1 - u) * vv + h11 * u * vv)
                        diff = f - T5_H_PR
                        total += diff * da
                        if diff > 0:
                            cut += diff * da
                        else:
                            fill += -diff * da
        return cut, fill, total

    exact_cut, exact_fill, exact_total = split(40)
    cut80, fill80, total80 = split(80)
    signed_total = sum(v for *_, v, _ in cells)
    check("signed total volume (mean method == bilinear integral)",
          close(signed_total, exact_total, 1.0),
          f"mean {signed_total:+.1f} vs integral {exact_total:+.1f}")
    # integration stability: the midpoint split must not move much with n
    check("split convergence n=40 vs n=80",
          abs(cut80 - exact_cut) <= 1.0 and abs(fill80 - exact_fill) <= 1.0
          and abs(total80 - exact_total) <= 1.0,
          f"Δcut={abs(cut80-exact_cut):.2f}, Δfill={abs(fill80-exact_fill):.2f}, Δtotal={abs(total80-exact_total):.2f} ≤ 1.0")
    # the mean-method deviation is a property of the geometry (six mixed cells),
    # not an error: the page note quotes the exact split; loose sanity bound only
    dev_cut = abs(exact_cut - v_cut) / v_cut * 100.0
    dev_fill = abs(exact_fill - v_fill) / v_fill * 100.0
    print(f"  [info] exact cut/fill split: Vcut={exact_cut:.1f} (mean {v_cut:.1f}, Δ={dev_cut:.1f}%), "
          f"Vfill={exact_fill:.1f} (mean {v_fill:.1f}, Δ={dev_fill:.1f}%)")
    check("cut/fill split deviation sane", dev_cut <= 60.0 and dev_fill <= 60.0,
          f"Δcut={dev_cut:.1f}%, Δfill={dev_fill:.1f}% ≤ 60%")


def main():
    verify_task1()
    verify_task2()
    verify_task3()
    verify_task4()
    verify_task5()
    print()
    if FAILURES:
        print(f"RESULT: FAIL ({len(FAILURES)} checks failed)")
        for f in FAILURES:
            print(f"  - {f}")
        sys.exit(1)
    print("RESULT: PASS — all independent checks succeeded")


if __name__ == "__main__":
    main()