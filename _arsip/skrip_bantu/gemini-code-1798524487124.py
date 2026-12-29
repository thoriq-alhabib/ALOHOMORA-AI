from pathlib import Path
import re
import time
import urllib.request

SCRIPT_DIR = Path(__file__).resolve().parent
NAMA_FILE = "Virtual Tour Universitas PGRI Sumatera Barat.html"

kandidat_folder = [SCRIPT_DIR, Path.cwd(), Path.home() / "Downloads"]
HTML_FILE = next(
    (d / NAMA_FILE for d in kandidat_folder if (d / NAMA_FILE).is_file()),
    None,
)

if HTML_FILE is None:
    for d in kandidat_folder:
        hasil = [p for p in d.glob("*Virtual Tour*.htm*") if p.is_file()]
        if hasil:
            HTML_FILE = hasil[0]
            break

if HTML_FILE is None:
    raise FileNotFoundError(
        "File HTML tidak ditemukan di data/, chatbot ai/, maupun Downloads. "
        "Pindahkan file ke folder data/ atau isi HTML_FILE secara manual."
    )

print(f"[INFO] Membaca file: {HTML_FILE}")

OUT_PANORAMA = SCRIPT_DIR / "aset_tour" / "panorama"
OUT_LAINNYA = SCRIPT_DIR / "aset_tour" / "lainnya"
OUT_PANORAMA.mkdir(parents=True, exist_ok=True)
OUT_LAINNYA.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0"}

def bersihkan_nama(teks: str) -> str:
    teks = re.sub(r'[<>:"/\\|?*]+', "_", teks.strip())
    return re.sub(r"\s+", "_", teks)

def unduh(url: str, tujuan: Path):
    if tujuan.exists():
        print(f"[SKIP] Sudah ada: {tujuan.name}")
        return
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            tujuan.write_bytes(resp.read())
        print(f"[OK] {tujuan.name}")
    except Exception as e:
        print(f"[GAGAL] {url} -> {e}")
    time.sleep(0.3)

html = HTML_FILE.read_text(encoding="utf-8", errors="ignore")

# 1. Ambil 34 panorama beserta nama ruangannya
scenes = re.findall(
    r'"title":\s*"([^"]+)"[^{}]*?"panorama":\s*"(https?://[^"]+)"',
    html,
    flags=re.S,
)
panorama_urls = set()
for i, (judul, url) in enumerate(scenes, start=1):
    panorama_urls.add(url)
    nama_file = url.rsplit("/", 1)[-1]
    tujuan = OUT_PANORAMA / f"{i:02d}_{bersihkan_nama(judul)}_{nama_file}"
    unduh(url, tujuan)

# 2. Ambil aset absolut lain di HTML (logo.png, backsound.mp3, dll.)
semua_url = set(re.findall(r'https://tour\.upgrisba\.ac\.id/[^\s"\'<>)]+', html))
aset_tambahan = sorted(
    u for u in semua_url
    if u not in panorama_urls and not u.endswith("/")
)
for url in aset_tambahan:
    nama_file = url.rsplit("/", 1)[-1]
    unduh(url, OUT_LAINNYA / nama_file)

print(f"Selesai! Cek folder: {SCRIPT_DIR / 'aset_tour'}")