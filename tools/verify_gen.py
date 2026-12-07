#!/usr/bin/env python3
"""S12 DoD (SPEC.md:712–735): независимая верификация генератора задач практики.

10 фиксированных seed × 5 семейств (G1–G5), плюс комбинации с явными настройками
сложности (opts: n / nBase / variant / k) на отдельных seed. Вывод JS берётся
node-harness'ом (пишется в /tmp/opencode/gen_harness.mjs, один запуск на все
комбинации).
Контрольные величины пересчитываются независимо на Python из парсинга
dataTable/legend задачи — meta генератора не используется. Имена чекпойнтов
сверяются точно (порядок и написание).

Допуски по имени чекпойнта: объёмы (м³) ≤ 0.5; мм ≤ 0.5; углы в секундах (″)
≤ 1.0; углы в градусах (°) ≤ 1″ (1/3600); M (знаменатель 1/M) ±1;
остальное ≤ 0.01 м. Дополнительно: детерминизм (тот же seed → те же данные),
чувствительность (seed против seed+1 — данные различаются) и абсолютные гейты:
|fβ| ≤ fβдоп, |fh| ≤ fhдоп, M ≥ 2000, невязка обратной проверки G4 ≤ 0.01 м,
Hпр G5 строго между min/max отметок узлов.
"""

import json
import math
import os
import random
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN_JS = os.path.join(ROOT, 'docs', '.vitepress', 'theme', 'practice', 'gen.js')
HARNESS_DIR = '/tmp/opencode'
HARNESS = os.path.join(HARNESS_DIR, 'gen_harness.mjs')

SEEDS = random.Random(20261207).sample(range(1, 10**6), 10)
FAMILIES = ['G1', 'G2', 'G3', 'G4', 'G5']
# Seeds for difficulty combos; must not collide with base/sensitivity seeds.
_taken = set(SEEDS) | {s + 1 for s in SEEDS}
OPTS_SEEDS = [s for s in random.Random(20261208).sample(range(1, 10**6), 12)
              if s not in _taken][:7]
OPTS_COMBOS = [
    {'family': 'G1', 'seed': OPTS_SEEDS[0], 'opts': {'n': 3}},
    {'family': 'G1', 'seed': OPTS_SEEDS[1], 'opts': {'n': 5}},
    {'family': 'G2', 'seed': OPTS_SEEDS[2], 'opts': {'n': 10}},
    {'family': 'G3', 'seed': OPTS_SEEDS[3], 'opts': {'n': 8}},
    {'family': 'G4', 'seed': OPTS_SEEDS[4], 'opts': {'n': 5, 'nBase': 2}},
    {'family': 'G5', 'seed': OPTS_SEEDS[5], 'opts': {'variant': 1, 'k': 6}},
    {'family': 'G5', 'seed': OPTS_SEEDS[6], 'opts': {'variant': 2}},
]

HARNESS_SRC = r"""
import { pathToFileURL } from 'node:url'

const [genUrl, reqJson] = process.argv.slice(2)
const mod = await import(pathToFileURL(genUrl).href)
const { FAMILIES, mulberry32 } = mod
const fams = new Map(FAMILIES.map((f) => [f.id, f]))
const req = JSON.parse(reqJson)

const out = []
for (const { family, seed, opts } of req.combos) {
  const fam = fams.get(family)
  if (!fam) throw new Error(`unknown family: ${family}`)
  const d1 = fam.generate(mulberry32(seed), opts)
  const d2 = fam.generate(mulberry32(seed), opts)
  const deterministic = JSON.stringify(d1) === JSON.stringify(d2)
  const answer = fam.solve(d1)
  out.push({
    family,
    seed,
    opts: opts ?? null,
    data: { legend: d1.legend, dataTable: d1.dataTable, steps: d1.steps },
    answer: { checkpoints: answer.checkpoints, answerMarkdown: answer.answerMarkdown },
    deterministic,
  })
}
console.log(JSON.stringify(out))
"""

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


def rnd(x, digits):
    f = 10 ** digits
    r = math.floor(abs(x) * f + 0.5) / f
    return -r if x < 0 else r


def js_mod(a, b):
    # JS % — остаток со знаком делимого (как fmod), а не modulo.
    return math.fmod(a, b)


DMS_RE = re.compile(r'^(-?)(\d+)°(\d+)′([\d.]+)″$')


def dms_parse(s):
    m = DMS_RE.match(s.strip())
    if not m:
        raise ValueError(f'bad dms string: {s!r}')
    sign = -1.0 if m.group(1) == '-' else 1.0
    return sign * (int(m.group(2)) + int(m.group(3)) / 60.0 + float(m.group(4)) / 3600.0)


def round10sec(deg):
    s = deg * 3600.0
    r = math.floor(abs(s) / 10.0 + 0.5) * 10.0
    return (r if s >= 0 else -r) / 3600.0


def az_deg(p, q):
    deg = (math.atan2(q[1] - p[1], q[0] - p[0]) * 180.0) / math.pi
    return ((deg % 360.0) + 360.0) % 360.0


def divmod_floor(a, b):
    q = math.floor(a / b)
    return q, a - q * b


def tol_for(name):
    if name.endswith('м³'):
        return 0.5
    if name.endswith('мм'):
        return 0.5
    if '″' in name:
        return 1.0
    if '°' in name:
        return 1.0 / 3600.0
    if name.startswith('M ('):
        return 1.0
    return 0.01


def compare(family, seed, js_cps, expected):
    js_names = [cp['name'] for cp in js_cps]
    exp_names = list(expected.keys())
    if js_names != exp_names:
        check(False, f'{family}/{seed}: имена чекпойнтов не совпали\n  js: {js_names}\n  py: {exp_names}')
        return
    for cp in js_cps:
        name = cp['name']
        jv = cp['value']
        if not isinstance(jv, (int, float)) or not math.isfinite(jv):
            check(False, f'{family}/{seed}: {name!r}: не число/неfinite {jv!r}')
            continue
        pv = expected[name]
        tol = tol_for(name)
        if abs(jv - pv) > tol + 1e-12:
            check(False, f'{family}/{seed}: {name!r}: js={jv!r} py={pv!r} '
                         f'|diff|={abs(jv - pv):.3g} > tol={tol}')


def sanity(family, seed, data, answer):
    check(bool(str(data['legend']).strip()), f'{family}/{seed}: пустая легенда')
    check(bool(data['dataTable']['cols']) and bool(data['dataTable']['rows']),
          f'{family}/{seed}: пустая таблица')
    check(bool(data['steps']), f'{family}/{seed}: пустые шаги')
    check(bool(answer['checkpoints']), f'{family}/{seed}: пустые чекпойнты')
    md = str(answer['answerMarkdown'])
    check(bool(md.strip()), f'{family}/{seed}: пустой answerMarkdown')
    check('NaN' not in md and 'undefined' not in md,
          f'{family}/{seed}: NaN/undefined в answerMarkdown')


def verify_g1(data, answer):
    legend = data['legend']
    rows = data['dataTable']['rows']
    m_n = re.search(r'n = (\d+) сторон', legend)
    m_p0 = re.search(r'исходная точка P0 \((\d+); (\d+)\)', legend)
    m_a0 = re.search(r'α\(P0P1\) = (-?\d+)°', legend)
    if not (m_n and m_p0 and m_a0):
        check(False, 'G1: не распарсил легенду (n / P0 / α(P0P1))')
        return None
    n = int(m_n.group(1))
    p0 = [int(m_p0.group(1)), int(m_p0.group(2))]
    alpha0 = int(m_a0.group(1))
    check(len(rows) == n, f'G1: строк {len(rows)} != n={n}')
    if len(rows) != n:
        return None
    beta_obs = []
    sides = []
    for i, row in enumerate(rows):
        check(row[0] == f'P{i}', f'G1: имя вершины {row[0]!r}')
        check(row[2] == f'P{i}P{(i + 1) % n}', f'G1: имя стороны {row[2]!r}')
        beta_obs.append(dms_parse(row[1]))
        sides.append(float(row[3]))
    sum_b = 0.0
    for b in beta_obs:
        sum_b += b
    fb_raw = (sum_b - (n - 2) * 180) * 3600
    fb = rnd(fb_raw, 1)
    v_beta = rnd(-fb / n, 1)
    beta_corr = [b + v_beta / 3600 for b in beta_obs]
    alpha_w = [float(alpha0)]
    for i in range(1, n):
        alpha_w.append(js_mod(alpha_w[i - 1] + 180 - beta_corr[i], 360))
    dx = [sides[i] * math.cos(alpha_w[i] * math.pi / 180.0) for i in range(n)]
    dy = [sides[i] * math.sin(alpha_w[i] * math.pi / 180.0) for i in range(n)]
    f_x = 0.0
    for v in dx:
        f_x += v
    f_y = 0.0
    for v in dy:
        f_y += v
    f_s = math.hypot(f_x, f_y)
    sum_s = 0.0
    for s in sides:
        sum_s += s
    m_den = math.floor(sum_s / f_s + 0.5)
    check(abs(fb_raw) <= 60 * math.sqrt(n) + 1e-6,
          f'G1: |fβ|={fb_raw:.1f}″ превышает fβдоп=±1′·√n={60 * math.sqrt(n):.1f}″')
    check(m_den >= 2000, f'G1: M={m_den} < 2000 (1/Mдоп = 1/2000)')
    return {
        'fβ, ″': fb,
        'vβ, ″': v_beta,
        'fX, м': rnd(f_x, 2),
        'fY, м': rnd(f_y, 2),
        'fS, м': rnd(f_s, 2),
        'M (знаменатель 1/M)': m_den,
    }


def verify_g2(data, answer):
    legend = data['legend']
    rows = data['dataTable']['rows']
    m_k = re.search(r'K = (\d+)', legend)
    m_i = re.search(r'i = ([\d.]+) м', legend)
    m_v = re.search(r'v = ([\d.]+) м', legend)
    m_st = re.search(r'Hст = ([\d.]+) м', legend)
    m_sx = re.search(r'станция S \(([\d.]+); ([\d.]+)\)', legend)
    if not (m_k and m_i and m_v and m_st and m_sx):
        check(False, 'G2: не распарсил легенду (K / i / v / Hст / станция)')
        return None
    k = int(m_k.group(1))
    i_h = float(m_i.group(1))
    v_h = float(m_v.group(1))
    h_st = float(m_st.group(1))
    sx = float(m_sx.group(1))
    sy = float(m_sx.group(2))
    expected = {}
    heights = []
    for row in rows:
        name = row[0]
        l = float(row[2])
        a_deg = dms_parse(row[3])
        az = int(row[4].rstrip('°'))
        a_rad = a_deg * math.pi / 180.0
        d = k * l * math.cos(a_rad) ** 2
        h = d * math.tan(a_rad) + i_h - v_h
        h_abs = h_st + h
        heights.append(h_abs)
        az_rad = az * math.pi / 180.0
        x = sx + d * math.cos(az_rad)
        y = sy + d * math.sin(az_rad)
        expected[f'D {name}, м'] = rnd(d, 2)
        expected[f'h {name}, м'] = rnd(h, 2)
        expected[f'H {name}, м'] = rnd(h_abs, 2)
        expected[f'X {name}, м'] = rnd(x, 2)
        expected[f'Y {name}, м'] = rnd(y, 2)
    expected['ΣH, м'] = rnd(sum(heights), 2)
    expected['min H, м'] = rnd(min(heights), 2)
    expected['max H, м'] = rnd(max(heights), 2)
    return expected


def verify_g3(data, answer):
    legend = data['legend']
    rows = data['dataTable']['rows']
    m_n = re.search(r'станций (\d+)', legend)
    m_step = re.search(r'шаг (\d+) м', legend)
    m_bm = re.search(r'BM H = ([\d.]+) м', legend)
    m_end = re.search(r'Hкон = ([\d.]+) м', legend)
    if not (m_n and m_step and m_bm and m_end):
        check(False, 'G3: не распарсил легенду (станций / шаг / BM / Hкон)')
        return None
    n = int(m_n.group(1))
    step = int(m_step.group(1))
    h_bm = int(round(float(m_bm.group(1)) * 1000))
    h_end = int(round(float(m_end.group(1)) * 1000))
    check(len(rows) == n, f'G3: строк {len(rows)} != n={n}')
    if len(rows) != n:
        return None
    h_obs = []
    for i, row in enumerate(rows):
        check(row[0] == str(i + 1), f'G3: номер секции {row[0]!r}')
        check(row[1] == f'0+{i * step:03d}', f'G3: пикет {row[1]!r}')
        h_obs.append(int(round(float(row[2]) * 1000)))
    sum_mm = sum(h_obs)
    fh_mm = sum_mm - (h_end - h_bm)
    tol_mm = rnd(40 * math.sqrt(n), 1)
    q, rem = divmod_floor(-fh_mm, n)
    heights = [h_bm]
    for i in range(n):
        heights.append(heights[i] + h_obs[i] + (q + (1 if i < rem else 0)))
    check(heights[n] == h_end, 'G3: замыкание хода не сошлось (Python-пересчёт)')
    check(abs(fh_mm) <= tol_mm + 1e-9,
          f'G3: |fh|={fh_mm} мм превышает fhдоп=±{tol_mm} мм')
    expected = {
        'Σhизм, м': rnd(sum_mm / 1000, 3),
        'fh, мм': fh_mm,
        'fhдоп, мм': tol_mm,
        'Σhур, м': rnd((h_end - h_bm) / 1000, 3),
    }
    for i in range(n):
        expected[f'отметка 0+{i * step:03d}, м'] = rnd(heights[i + 1] / 1000, 3)
    return expected

def verify_g4(data, answer):
    legend = data['legend']
    rows = data['dataTable']['rows']
    m_a = re.search(r'A \(([\d.]+); ([\d.]+)\)', legend)
    if not m_a:
        check(False, 'G4: не распарсил базисную точку A')
        return None
    ax = float(m_a.group(1))
    ay = float(m_a.group(2))
    bases = [('A', ax, ay)]
    if 'базисные точки' in legend:
        m_b = re.search(r'B \(([\d.]+); ([\d.]+)\)', legend)
        m_ab = re.search(r'α\(AB\) = (\d+°\d+′[\d.]+″)', legend)
        if not (m_b and m_ab):
            check(False, 'G4: не распарсил B / α(AB)')
            return None
        bx = float(m_b.group(1))
        by = float(m_b.group(2))
        alpha_ref = dms_parse(m_ab.group(1))
        bases.append(('B', bx, by))
    else:
        m_a0 = re.search(r'α₀ = (-?\d+)°', legend)
        if not m_a0:
            check(False, 'G4: не распарсил α₀')
            return None
        alpha_ref = float(m_a0.group(1))
    check(3 <= len(rows) <= 5, f'G4: строк {len(rows)} вне диапазона [3, 5]')
    if not (3 <= len(rows) <= 5):
        return None
    points = [(row[0], float(row[1]), float(row[2])) for row in rows]
    worst = 0.0
    expected = {}
    for base_name, bx0, by0 in bases:
        for pname, px, py in points:
            dx = px - bx0
            dy = py - by0
            r = rnd(math.hypot(dx, dy), 2)
            az = az_deg([bx0, by0], [px, py])
            beta = round10sec(js_mod(alpha_ref - az, 360))
            az_rec = js_mod(alpha_ref - beta, 360)
            rad = az_rec * math.pi / 180.0
            rx = bx0 + r * math.cos(rad)
            ry = by0 + r * math.sin(rad)
            miss = math.hypot(rx - px, ry - py)
            worst = max(worst, miss)
            expected[f'r {base_name} {pname}, м'] = r
            expected[f'β {base_name} {pname}, °'] = beta
    check(worst <= 0.01 + 1e-9, f'G4: невязка обратной проверки {worst:.4f} м > 0.01 м')
    expected['max обратная проверка, м'] = rnd(worst, 3)
    return expected


def verify_g5(data, answer):
    legend = data['legend']
    rows = data['dataTable']['rows']
    expected = {}
    if 'Поперечники' in legend:
        m_l = re.search(r'L = (\d+) м', legend)
        if not m_l:
            check(False, 'G5: не распарсил L')
            return None
        L = int(m_l.group(1))
        areas = [int(row[1]) for row in rows]
        k = len(areas)
        check(3 <= k <= 6, f'G5: поперечников {k} вне диапазона [3, 6]')
        total = 0.0
        for i in range(k - 1):
            v = (L * (areas[i] + areas[i + 1])) / 2
            total += v
            expected[f'V {i + 1}–{i + 2}, м³'] = rnd(v, 1)
        expected['V всего, м³'] = rnd(total, 1)
        return expected
    m_pr = re.search(r'Hпр = ([\d.]+) м', legend)
    if not m_pr:
        check(False, 'G5: не распарсил Hпр')
        return None
    h_pr = float(m_pr.group(1))
    cols = data['dataTable']['cols']
    check(cols == ['X \\ Y', 'Y=1000', 'Y=1020', 'Y=1040'], f'G5: unexpected cols {cols}')
    check(len(rows) == 3, f'G5: строк {len(rows)} != 3')
    if len(rows) != 3:
        return None
    grid = []
    for i, row in enumerate(rows):
        check(row[0] == f'X={1000 + i * 20}', f'G5: подпись строки {row[0]!r}')
        grid.append([float(c) for c in row[1:4]])
    h_flat = [v for row in grid for v in row]
    check(min(h_flat) < h_pr < max(h_flat),
          f'G5: Hпр={h_pr} не строго между min={min(h_flat)} и max={max(h_flat)}')
    cell_names = ['К11', 'К12', 'К21', 'К22']
    v_cut = 0.0
    v_fill = 0.0
    ci = 0
    for i in range(2):
        for j in range(2):
            quad = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            hsr = sum(quad) / 4
            d = hsr - h_pr
            v = d * 400
            if v > 0:
                v_cut += v
            elif v < 0:
                v_fill += -v
            expected[f'Hср {cell_names[ci]}, м'] = rnd(hsr, 3)
            ci += 1
    balance = v_cut - v_fill
    expected['Vcut, м³'] = rnd(v_cut, 1)
    expected['Vfill, м³'] = rnd(v_fill, 1)
    expected['Баланс, м³'] = rnd(balance, 1)
    return expected


def main():
    os.makedirs(HARNESS_DIR, exist_ok=True)
    with open(HARNESS, 'w', encoding='utf-8') as fh:
        fh.write(HARNESS_SRC.lstrip('\n'))

    combos = [{'family': fid, 'seed': s} for s in SEEDS for fid in FAMILIES]
    combos += [{'family': fid, 'seed': s + 1} for s in SEEDS for fid in FAMILIES]
    combos += OPTS_COMBOS
    proc = subprocess.run(
        ['node', HARNESS, GEN_JS, json.dumps({'combos': combos})],
        capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        print('node harness failed:')
        print(proc.stderr)
        print('RESULT: FAIL')
        return 1
    try:
        records = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        print(f'не распарсился вывод harness: {exc}')
        print('RESULT: FAIL')
        return 1
    check(len(records) == len(combos),
          f'harness вернул {len(records)} записей вместо {len(combos)}')
    by_key = {(r['family'], r['seed']): r for r in records}
    verifiers = {'G1': verify_g1, 'G2': verify_g2, 'G3': verify_g3,
                 'G4': verify_g4, 'G5': verify_g5}

    for s in SEEDS:
        for fid in FAMILIES:
            rec = by_key.get((fid, s))
            if rec is None:
                check(False, f'{fid}/{s}: нет записи от harness')
                continue
            check(rec['deterministic'] is True,
                  f'{fid}/{s}: generate недетерминирован при том же seed')
            data = rec['data']
            answer = rec['answer']
            sanity(fid, s, data, answer)
            expected = verifiers[fid](data, answer)
            if expected is not None:
                compare(fid, s, answer['checkpoints'], expected)

    for rec in records:
        if not rec.get('opts'):
            continue
        fid, s = rec['family'], rec['seed']
        check(rec['deterministic'] is True,
              f'{fid}/{s} opts={rec["opts"]}: generate недетерминирован')
        sanity(fid, s, rec['data'], rec['answer'])
        expected = verifiers[fid](rec['data'], rec['answer'])
        if expected is not None:
            compare(fid, s, rec['answer']['checkpoints'], expected)

    for s in SEEDS:
        for fid in FAMILIES:
            a = by_key.get((fid, s))
            b = by_key.get((fid, s + 1))
            if a is None or b is None:
                continue
            da = json.dumps(a['data'], sort_keys=True, ensure_ascii=False)
            db = json.dumps(b['data'], sort_keys=True, ensure_ascii=False)
            check(da != db, f'{fid}/{s}: seed и seed+1 дали одинаковые данные')

    print(f'Seeded: {SEEDS}')
    if failures:
        for msg in failures:
            print(f'FAIL: {msg}')
        print(f'RESULT: FAIL ({len(failures)} проблем)')
        return 1
    print(f'Проверено: {len(SEEDS)} seed × {len(FAMILIES)} семейства = {len(SEEDS) * len(FAMILIES)} задач '
          f'+ {len(OPTS_COMBOS)} комбинаций с настройками сложности')
    print('RESULT: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main())
