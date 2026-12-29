import heapq
import math
import re
import time
from collections import deque
from modules import data_loader

# Peta graf kampus default (jarak edge >= jarak Euclidean agar heuristik A* selalu admissible)
DEFAULT_PETA = {
    "nodes": {
        "gerbang": {"nama": "Gerbang Utama", "coords": [0, 0]},
        "parkiran": {"nama": "Area Parkir", "coords": [20, 10]},
        "gedung_a": {"nama": "Gedung A (Rektorat)", "coords": [40, 0]},
        "baak": {"nama": "BAAK / Loket Akademik", "coords": [45, 12]},
        "perpustakaan": {"nama": "Perpustakaan", "coords": [75, 15]},
        "gedung_b": {"nama": "Gedung B (Kuliah)", "coords": [60, 45]},
        "lab_sains_data_1": {"nama": "Lab Sains Data 1", "coords": [90, 50]},
        "ruang_dosen": {"nama": "Ruang Dosen Sains Data", "coords": [55, 65]},
        "gedung_c": {"nama": "Gedung C (Kuliah)", "coords": [105, 25]},
        "aula": {"nama": "Aula Kampus", "coords": [115, 55]},
        "kantin": {"nama": "Kantin", "coords": [30, 55]},
        "mushola": {"nama": "Mushola", "coords": [35, 78]},
    },
    "edges": [
        ["gerbang", "parkiran", 25],
        ["gerbang", "gedung_a", 45],
        ["parkiran", "gedung_a", 26],
        ["parkiran", "kantin", 50],
        ["parkiran", "gedung_b", 58],
        ["gedung_a", "baak", 15],
        ["gedung_a", "perpustakaan", 42],
        ["baak", "perpustakaan", 34],
        ["baak", "gedung_b", 40],
        ["perpustakaan", "gedung_b", 38],
        ["perpustakaan", "lab_sains_data_1", 42],
        ["perpustakaan", "gedung_c", 36],
        ["gedung_b", "kantin", 35],
        ["gedung_b", "ruang_dosen", 24],
        ["gedung_b", "lab_sains_data_1", 34],
        ["kantin", "ruang_dosen", 30],
        ["kantin", "mushola", 26],
        ["ruang_dosen", "mushola", 27],
        ["lab_sains_data_1", "gedung_c", 33],
        ["lab_sains_data_1", "aula", 28],
        ["gedung_c", "aula", 35],
    ],
}

ALIASES = {
    "gerbang utama": "gerbang",
    "pintu utama": "gerbang",
    "gerbang": "gerbang",
    "area parkir": "parkiran",
    "parkiran": "parkiran",
    "parkir": "parkiran",
    "gedung a": "gedung_a",
    "rektorat": "gedung_a",
    "loket akademik": "baak",
    "akademik": "baak",
    "baak": "baak",
    "loket": "baak",
    "perpustakaan": "perpustakaan",
    "perpus": "perpustakaan",
    "gedung b": "gedung_b",
    "lab sains data 1": "lab_sains_data_1",
    "lab sains data": "lab_sains_data_1",
    "lab 1": "lab_sains_data_1",
    "lab": "lab_sains_data_1",
    "ruang dosen sains data": "ruang_dosen",
    "ruang dosen": "ruang_dosen",
    "prodi": "ruang_dosen",
    "gedung c": "gedung_c",
    "aula kampus": "aula",
    "aula": "aula",
    "kantin": "kantin",
    "mushola": "mushola",
    "masjid": "mushola",
}


def _load_graph():
    peta = data_loader.get_peta_kampus() or DEFAULT_PETA
    nodes = peta.get("nodes", DEFAULT_PETA["nodes"])
    edges = peta.get("edges", DEFAULT_PETA["edges"])
    adj = {k: [] for k in nodes}
    for u, v, w in edges:
        if u in adj and v in adj:
            adj[u].append((v, float(w)))
            adj[v].append((u, float(w)))
    return nodes, adj


def _heuristic(nodes: dict, a: str, b: str) -> float:
    ax, ay = nodes[a]["coords"]
    bx, by = nodes[b]["coords"]
    return math.hypot(ax - bx, ay - by)


def _path_distance(adj: dict, path: list[str]) -> float:
    total = 0.0
    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        for nxt, w in adj[u]:
            if nxt == v:
                total += w
                break
    return total


def _astar(nodes: dict, adj: dict, start: str, goal: str) -> dict:
    t0 = time.perf_counter()
    heap = [(_heuristic(nodes, start, goal), 0.0, start, [start])]
    best_g = {start: 0.0}
    expanded = 0

    while heap:
        _, g, curr, path = heapq.heappop(heap)
        if g > best_g.get(curr, float("inf")):
            continue
        expanded += 1
        if curr == goal:
            return {
                "algoritma": "A*",
                "path": path,
                "jarak_m": round(g, 1),
                "node_diekspansi": expanded,
                "waktu_ms": round((time.perf_counter() - t0) * 1000, 3),
            }
        for nxt, w in adj[curr]:
            ng = g + w
            if ng < best_g.get(nxt, float("inf")):
                best_g[nxt] = ng
                f = ng + _heuristic(nodes, nxt, goal)
                heapq.heappush(heap, (f, ng, nxt, path + [nxt]))

    return {"algoritma": "A*", "path": [], "jarak_m": -1, "node_diekspansi": expanded, "waktu_ms": 0.0}


def _bfs(adj: dict, start: str, goal: str) -> dict:
    t0 = time.perf_counter()
    queue = deque([[start]])
    visited = {start}
    expanded = 0

    while queue:
        path = queue.popleft()
        curr = path[-1]
        expanded += 1
        if curr == goal:
            return {
                "algoritma": "BFS",
                "path": path,
                "jarak_m": round(_path_distance(adj, path), 1),
                "node_diekspansi": expanded,
                "waktu_ms": round((time.perf_counter() - t0) * 1000, 3),
            }
        for nxt, _ in adj[curr]:
            if nxt not in visited:
                visited.add(nxt)
                queue.append(path + [nxt])

    return {"algoritma": "BFS", "path": [], "jarak_m": -1, "node_diekspansi": expanded, "waktu_ms": 0.0}


def _greedy(nodes: dict, adj: dict, start: str, goal: str) -> dict:
    t0 = time.perf_counter()
    heap = [(_heuristic(nodes, start, goal), start, [start])]
    visited = set()
    expanded = 0

    while heap:
        _, curr, path = heapq.heappop(heap)
        if curr in visited:
            continue
        visited.add(curr)
        expanded += 1
        if curr == goal:
            return {
                "algoritma": "Greedy Best-First",
                "path": path,
                "jarak_m": round(_path_distance(adj, path), 1),
                "node_diekspansi": expanded,
                "waktu_ms": round((time.perf_counter() - t0) * 1000, 3),
            }
        for nxt, _ in adj[curr]:
            if nxt not in visited:
                heapq.heappush(heap, (_heuristic(nodes, nxt, goal), nxt, path + [nxt]))

    return {"algoritma": "Greedy Best-First", "path": [], "jarak_m": -1, "node_diekspansi": expanded, "waktu_ms": 0.0}


def _match_node(frag: str, nodes: dict) -> str | None:
    low = frag.lower().strip()
    for alias in sorted(ALIASES, key=len, reverse=True):
        if alias in low and ALIASES[alias] in nodes:
            return ALIASES[alias]
    for nid, meta in nodes.items():
        if nid.replace("_", " ") in low or meta["nama"].lower() in low:
            return nid
    return None


def ekstrak_asal_tujuan(teks: str) -> tuple[str | None, str | None]:
    nodes, _ = _load_graph()
    low = teks.lower()

    m1 = re.search(r"dari\s+(.+?)\s+(?:ke|menuju|sampai)\s+(.+?)(?:\?|$|\.|,)", low)
    if m1:
        return _match_node(m1.group(1), nodes), _match_node(m1.group(2), nodes)

    m2 = re.search(r"(?:ke|menuju)\s+(.+?)\s+dari\s+(.+?)(?:\?|$|\.|,)", low)
    if m2:
        return _match_node(m2.group(2), nodes), _match_node(m2.group(1), nodes)

    found = []
    for alias in sorted(ALIASES, key=len, reverse=True):
        pos = low.find(alias)
        if pos != -1:
            nid = ALIASES[alias]
            if nid in nodes and nid not in [x[1] for x in found]:
                found.append((pos, nid))
    found.sort(key=lambda x: x[0])

    if len(found) >= 2:
        return found[0][1], found[1][1]
    if len(found) == 1:
        return "gerbang", found[0][1]
    return None, None


def daftar_lokasi() -> list[str]:
    nodes, _ = _load_graph()
    return [meta["nama"] for meta in nodes.values()]


def cari_rute_lengkap(asal: str = "gerbang", tujuan: str = "lab_sains_data_1") -> dict:
    nodes, adj = _load_graph()
    if asal not in nodes or tujuan not in nodes:
        return {"ok": False, "pesan": "Lokasi asal atau tujuan belum terdaftar pada peta graf."}
    if asal == tujuan:
        nama = nodes[asal]["nama"]
        return {"ok": False, "pesan": f"Lokasi asal dan tujuan sama: **{nama}**."}

    res_a = _astar(nodes, adj, asal, tujuan)
    res_b = _bfs(adj, asal, tujuan)
    res_g = _greedy(nodes, adj, asal, tujuan)

    for res in (res_a, res_b, res_g):
        res["path_nama"] = [nodes[n]["nama"] for n in res["path"]]

    estimasi_menit = max(1, round(res_a["jarak_m"] / 70))  # ~1.17 m/detik jalan santai
    efisiensi = 0.0
    if res_b["node_diekspansi"] > 0:
        efisiensi = round((1 - res_a["node_diekspansi"] / res_b["node_diekspansi"]) * 100, 1)

    return {
        "ok": bool(res_a["path"]),
        "asal": asal,
        "tujuan": tujuan,
        "asal_nama": nodes[asal]["nama"],
        "tujuan_nama": nodes[tujuan]["nama"],
        "estimasi_jalan_menit": estimasi_menit,
        "efisiensi_node_vs_bfs_pct": efisiensi,
        "astar": res_a,
        "bfs": res_b,
        "greedy": res_g,
        "catatan_data": "Peta graf kampus CONTOH DEMO (dapat diganti via data/peta_kampus.json).",
    }