import random
import re
import time
from modules import data_loader

HARI_LIST = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
SLOT_JAM = [
    ("08:00", "09:00"),
    ("09:00", "10:00"),
    ("10:00", "11:00"),
    ("13:00", "14:00"),
    ("14:00", "15:00"),
    ("15:00", "16:00"),
]


def _to_menit(hhmm: str) -> int:
    m = re.findall(r"(\d{1,2})[:.](\d{2})", str(hhmm))
    if not m:
        return -1
    return int(m[0][0]) * 60 + int(m[0][1])


def _parse_range(jam_str: str) -> tuple[int, int]:
    matches = re.findall(r"(\d{1,2})[:.](\d{2})", str(jam_str))
    if len(matches) >= 2:
        start = int(matches[0][0]) * 60 + int(matches[0][1])
        end = int(matches[1][0]) * 60 + int(matches[1][1])
        return start, end
    return -1, -1


def _overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    if a_start < 0 or a_end < 0 or b_start < 0 or b_end < 0:
        return False
    return a_start < b_end and b_start < a_end


def _siapkan_data():
    dosen_raw = data_loader.get_dosen()
    ruang_raw = data_loader.get_ruangan()
    jadwal_raw = data_loader.get_jadwal()

    if not dosen_raw:
        dosen_raw = [
            {"nama": "Dosen Pembimbing A", "jam_konsultasi": [{"hari": "Senin", "jam": "09:00-11:00", "ruangan": "Ruang Dosen"}]},
            {"nama": "Dosen Pembimbing B", "jam_konsultasi": [{"hari": "Rabu", "jam": "13:00-15:00", "ruangan": "Ruang Dosen"}]},
        ]
    if not ruang_raw:
        ruang_raw = [
            {"nama": "Ruang Diskusi 1", "gedung": "Gedung B", "status": "kosong"},
            {"nama": "Lab Sains Data 1", "gedung": "Gedung B", "status": "kosong"},
        ]

    slot_pool = [(hari, jm, js) for hari in HARI_LIST for (jm, js) in SLOT_JAM]
    return dosen_raw, ruang_raw, jadwal_raw, slot_pool


def _hitung_fitness(kromosom, dosen_raw, ruang_raw, jadwal_raw, slot_pool) -> tuple[float, int, int]:
    """Kembalikan (fitness, jumlah_bentrok, sesuai_jam_konsultasi)."""
    fitness = 1000.0
    bentrok = 0
    cocok_konsul = 0

    terpakai_dosen = set()
    terpakai_ruang = set()
    beban_dosen = {}

    for s_idx, r_idx, d_idx in kromosom:
        hari, jm, js = slot_pool[s_idx]
        s_start, s_end = _to_menit(jm), _to_menit(js)
        ruang = ruang_raw[r_idx]
        dosen = dosen_raw[d_idx]
        nama_ruang = str(ruang.get("nama", "")).lower().strip()
        nama_dosen = str(dosen.get("nama", "")).lower().strip()
        status_ruang = str(ruang.get("status", "")).lower()

        # Hard: bentrok sesama sesi bimbingan
        if (s_idx, d_idx) in terpakai_dosen:
            fitness -= 120
            bentrok += 1
        terpakai_dosen.add((s_idx, d_idx))

        if (s_idx, r_idx) in terpakai_ruang:
            fitness -= 120
            bentrok += 1
        terpakai_ruang.add((s_idx, r_idx))

        # Hard: ruangan rusak / tidak tersedia
        if any(k in status_ruang for k in ["rusak", "perbaikan", "maintenance", "tutup"]):
            fitness -= 100
            bentrok += 1

        # Hard: bentrok terhadap jadwal_kuliah.json real-time
        for jk in jadwal_raw:
            if str(jk.get("hari", "")).lower().strip() != hari.lower():
                continue
            j_start = _to_menit(jk.get("jam_mulai", ""))
            j_end = _to_menit(jk.get("jam_selesai", ""))
            if not _overlap(s_start, s_end, j_start, j_end):
                continue
            if nama_dosen and nama_dosen in str(jk.get("dosen", "")).lower():
                fitness -= 120
                bentrok += 1
            if nama_ruang and nama_ruang in str(jk.get("ruangan", "")).lower():
                fitness -= 120
                bentrok += 1

        # Soft: bonus jika sesuai jam konsultasi dosen
        for cons in dosen.get("jam_konsultasi", []):
            if str(cons.get("hari", "")).lower().strip() == hari.lower():
                c_start, c_end = _parse_range(cons.get("jam", ""))
                if _overlap(s_start, s_end, c_start, c_end):
                    fitness += 20
                    cocok_konsul += 1
                    break

        # Soft: hindari ruangan berstatus "terpakai" bila ada ruang kosong
        if "terpakai" in status_ruang or "dipakai" in status_ruang:
            fitness -= 8

        beban_dosen[d_idx] = beban_dosen.get(d_idx, 0) + 1

    # Soft: pemerataan beban dosen
    if dosen_raw and beban_dosen:
        maks = max(beban_dosen.values())
        ideal = max(1, (len(kromosom) + len(dosen_raw) - 1) // len(dosen_raw))
        if maks > ideal:
            fitness -= (maks - ideal) * 10

    return round(fitness, 1), bentrok, cocok_konsul


def optimasi_jadwal_bimbingan(
    jumlah_sesi: int = 4,
    pop_size: int = 40,
    generations: int = 80,
    mutation_rate: float = 0.2,
    seed: int = 42,
) -> dict:
    """Jalankan Algoritma Genetika untuk menyusun slot bimbingan bebas bentrok."""
    t0 = time.perf_counter()
    rng = random.Random(seed)
    jumlah_sesi = max(1, min(10, int(jumlah_sesi)))

    dosen_raw, ruang_raw, jadwal_raw, slot_pool = _siapkan_data()
    n_slot, n_ruang, n_dosen = len(slot_pool), len(ruang_raw), len(dosen_raw)

    def random_gene():
        return (rng.randrange(n_slot), rng.randrange(n_ruang), rng.randrange(n_dosen))

    populasi = [[random_gene() for _ in range(jumlah_sesi)] for _ in range(pop_size)]

    best_krom = None
    best_eval = (-1e9, 999, 0)
    konvergen_gen = 0

    for gen in range(1, generations + 1):
        dinilai = [
            (k, *_hitung_fitness(k, dosen_raw, ruang_raw, jadwal_raw, slot_pool))
            for k in populasi
        ]
        dinilai.sort(key=lambda x: x[1], reverse=True)

        if dinilai[0][1] > best_eval[0]:
            best_krom = [g for g in dinilai[0][0]]
            best_eval = (dinilai[0][1], dinilai[0][2], dinilai[0][3])
            konvergen_gen = gen

        # Elitisme: simpan 2 solusi terbaik
        next_pop = [dinilai[0][0], dinilai[1][0]]

        def tournament():
            kandidat = rng.sample(dinilai, k=min(3, len(dinilai)))
            kandidat.sort(key=lambda x: x[1], reverse=True)
            return kandidat[0][0]

        while len(next_pop) < pop_size:
            p1, p2 = tournament(), tournament()
            if jumlah_sesi > 1:
                cut = rng.randint(1, jumlah_sesi - 1)
                anak = p1[:cut] + p2[cut:]
            else:
                anak = list(p1)
            anak = [random_gene() if rng.random() < mutation_rate else g for g in anak]
            next_pop.append(anak)

        populasi = next_pop

    hasil_jadwal = []
    for idx, (s_idx, r_idx, d_idx) in enumerate(best_krom or [], start=1):
        hari, jm, js = slot_pool[s_idx]
        hasil_jadwal.append({
            "sesi": f"Bimbingan {idx}",
            "hari": hari,
            "jam": f"{jm}-{js}",
            "ruangan": ruang_raw[r_idx].get("nama", "Ruang"),
            "dosen": dosen_raw[d_idx].get("nama", "Dosen"),
        })

    return {
        "jadwal": hasil_jadwal,
        "fitness": best_eval[0],
        "jumlah_bentrok": best_eval[1],
        "sesuai_jam_konsultasi": best_eval[2],
        "jumlah_sesi": jumlah_sesi,
        "pop_size": pop_size,
        "generasi": generations,
        "konvergen_di_generasi": konvergen_gen,
        "waktu_ms": round((time.perf_counter() - t0) * 1000, 2),
    }