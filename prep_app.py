"""Сбор данных для приложений Ж, И, К, Л, М."""
import csv, json
from collections import defaultdict
from pathlib import Path
import numpy as np
from engine.influence import build_influence
from engine.measurement.loaders import load_agents, load_observations

RU = {"jpn":"Япония","chn":"КНР","usa":"США","kor":"Корея","prk":"КНДР",
      "twn":"Тайвань","phl":"Филиппины","ind":"Индия","aus":"Австралия","idn":"Индонезия"}
KINDS = {"none":"нет","contact":"сопр.","dispute":"спор","sovereignty":"госуд."}

a = load_agents('data/agents.csv'); o = load_observations('data/observations.csv', a)
inf = build_influence(a, o, 'data/relations.csv')
codes = sorted(a)

grid, weights = [], []
for x in codes:
    row = [RU[x]]
    for y in codes:
        rel = inf.relations.get((x, y))
        row.append("\u2014" if x == y else (KINDS.get(rel.kind, "нет") if rel else "нет"))
    grid.append(row)
W = inf.weights(2022)
for x in codes:
    weights.append([RU[x]] + [f"{W[x][y]:.2f}".replace(".", ",") for y in codes])

ev = list(csv.DictReader(open('data/events.csv', encoding='utf-8-sig')))
KIND = {"incident":"Отдельное происшествие","pattern":"Длящийся порядок",
        "legal":"Правовой акт","uncertain":"Разряд не установлен",
        "confirmed_zero":"Подтверждённое отсутствие","unresolved_gap":"Неразрешённый пробел"}
kc = defaultdict(int)
for e in ev: kc[e["event_type"]] += 1
evkind = [[KIND.get(k, k), str(v)] for k, v in sorted(kc.items(), key=lambda x: -x[1])]
yc = defaultdict(int)
for e in ev: yc[str(e["date"])[:4]] += 1
evyear = [[y, str(yc[y])] for y in sorted(yc)]
inc = [e for e in ev if e["event_type"] == "incident"]
sample = [[str(e["date"])[:7],
           f'{RU.get(e["agent_a"], e["agent_a"])} \u2013 {RU.get(e["agent_b"], e["agent_b"])}',
           e["action"], e["description"]] for e in inc[:6]]

fine = json.loads(Path('map_grid_fine.json').read_text(encoding='utf-8'))
TH = np.array(fine['threat']); TR = np.array(fine['trust'])
keep = np.array(fine['keep']); rev = np.array(fine['rev']); s23 = fine['s23']
band = (keep < s23) & (rev >= s23)
fine_rows = []
for j, tr in enumerate(TR):
    idx = [i for i in range(len(TH)) if band[i, j]]
    if idx:
        lo, hi = TH[idx[0]], TH[idx[-1]]
        fine_rows.append([f"{tr:.2f}".replace(".", ","), str(len(idx)),
                          f"{lo:.2f}".replace(".", ","), f"{hi:.2f}".replace(".", ","),
                          f"{hi-lo+0.02:.3f}".replace(".", ",")])
    else:
        fine_rows.append([f"{tr:.2f}".replace(".", ","), "\u2014", "\u2014", "\u2014", "\u2014"])

coarse = json.loads(Path('map_grid.json').read_text(encoding='utf-8'))
CTH = np.round(np.arange(0.70, 1.86, 0.115), 3)
CTR = np.round(np.arange(0.35, 1.66, 0.13), 3)
ck = np.array(coarse['keep']); cr = np.array(coarse['rev'])
diff = cr - ck
diff_rows = [[f"{CTH[i]:.2f}".replace(".", ",")] +
             [f"{diff[i, j]:.4f}".replace(".", ",") for j in range(len(CTR))]
             for i in range(len(CTH))]
keep_rows = [[f"{CTH[i]:.2f}".replace(".", ",")] +
             [f"{ck[i, j]:.3f}".replace(".", ",") for j in range(len(CTR))]
             for i in range(len(CTH))]

json.dump({"codes": [RU[c] for c in codes], "grid": grid, "weights": weights,
           "evkind": evkind, "evyear": evyear, "sample": sample, "nev": str(len(ev)),
           "fine_rows": fine_rows, "diff_rows": diff_rows, "keep_rows": keep_rows,
           "trust_head": [f"{v:.2f}".replace(".", ",") for v in CTR],
           "s23": f"{s23:.4f}".replace(".", ","),
           "diff_min": f"{diff.min():.4f}".replace(".", ","),
           "diff_max": f"{diff.max():.4f}".replace(".", ",")},
          open('app_data.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('данные собраны, событий', len(ev), 'узлов сгущённых', keep.shape)
