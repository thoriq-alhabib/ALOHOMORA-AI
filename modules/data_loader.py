import json
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _read_json(filename: str, default):
    path = DATA_DIR / filename
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def _extract_items(data) -> list[dict]:
    """Ambil list item dari JSON berbentuk list langsung maupun {'_meta': ..., 'items': [...]}."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("items", "data"):
            val = data.get(key)
            if isinstance(val, list):
                return val
    return []


def _extract_meta(data) -> dict:
    if isinstance(data, dict) and isinstance(data.get("_meta"), dict):
        return data["_meta"]
    return {}


def get_jadwal() -> list[dict]:
    return _extract_items(_read_json("jadwal_kuliah.json", []))


def get_ruangan() -> list[dict]:
    return _extract_items(_read_json("ruangan.json", []))


def get_dosen() -> list[dict]:
    return _extract_items(_read_json("dosen.json", []))


def get_layanan() -> list[dict]:
    return _extract_items(_read_json("layanan_akademik.json", []))


def get_antrean() -> list[dict]:
    return _extract_items(_read_json("status_antrean.json", []))


def get_pengumuman() -> list[dict]:
    return _extract_items(_read_json("pengumuman.json", []))


def get_peta_kampus() -> dict | None:
    data = _read_json("peta_kampus.json", None)
    if isinstance(data, dict) and "nodes" in data and "edges" in data:
        return data
    return None


def get_dataset_intent() -> dict | None:
    data = _read_json("dataset_intent.json", None)
    if not isinstance(data, dict):
        return None
    if isinstance(data.get("items"), dict):
        return data["items"]
    cleaned = {k: v for k, v in data.items() if k != "_meta" and isinstance(v, list)}
    return cleaned or None


def get_status_data() -> list[dict]:
    files = [
        "jadwal_kuliah.json",
        "ruangan.json",
        "dosen.json",
        "layanan_akademik.json",
        "status_antrean.json",
        "pengumuman.json",
        "peta_kampus.json",
        "dataset_intent.json",
    ]
    info = []
    for name in files:
        path = DATA_DIR / name
        if path.exists():
            raw = _read_json(name, None)
            meta = _extract_meta(raw)
            items = _extract_items(raw)
            mtime = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            info.append({
                "file": name,
                "tersedia": True,
                "jumlah_item": len(items) if items else None,
                "status_data": meta.get("status_data", "-"),
                "diperbarui": mtime,
            })
        else:
            info.append({
                "file": name,
                "tersedia": False,
                "jumlah_item": 0,
                "status_data": "-",
                "diperbarui": "-",
            })
    return info
