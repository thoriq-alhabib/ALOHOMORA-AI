import re

# Sinonim sederhana agar pengecekan berkas menerima input bahasa alami
DOC_SYNONYMS = {
    "formulir": ["formulir", "form", "blanko"],
    "cuti": ["cuti"],
    "krs": ["krs"],
    "khs": ["khs"],
    "transkrip": ["transkrip", "nilai"],
    "ukt": ["ukt", "spp", "bayar", "pembayaran", "lunas"],
    "ktm": ["ktm", "kartu mahasiswa"],
    "ktp": ["ktp"],
    "pa": ["pa", "wali", "pembimbing"],
    "surat": ["surat", "pengantar", "permohonan", "aktif"],
    "persetujuan": ["persetujuan", "acc", "ttd", "tanda tangan"],
}


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", " ", text.lower().replace("_", " ")).strip()


def _doc_matches(syarat: str, input_doc: str) -> bool:
    s_norm = _normalize(syarat)
    d_norm = _normalize(input_doc)
    if not d_norm:
        return False
    if s_norm == d_norm or d_norm in s_norm or s_norm in d_norm:
        return True
    s_tokens = set(s_norm.split())
    d_tokens = set(d_norm.split())
    if len(d_tokens) >= 1 and len(s_tokens & d_tokens) >= max(1, min(len(s_tokens), 2)):
        return True
    for group in DOC_SYNONYMS.values():
        if any(g in s_norm for g in group) and any(g in d_norm for g in group):
            # Pastikan tidak terlalu umum: cocokkan jika salah satu kata unik juga sama
            if "cuti" in s_norm and "cuti" not in d_norm and "formulir" not in d_norm:
                continue
            return True
    return False


def evaluasi_kelayakan_layanan(jenis: str, syarat_wajib: list[str], dokumen_dimiliki: list[str]) -> dict:
    """Sistem pakar IF-THEN untuk memeriksa kelayakan berkas layanan akademik."""
    terpenuhi = []
    kurang = []

    for s in syarat_wajib:
        if any(_doc_matches(s, d) for d in dokumen_dimiliki):
            terpenuhi.append(s)
        else:
            kurang.append(s)

    total = max(1, len(syarat_wajib))
    persentase = round(len(terpenuhi) / total * 100)
    aturan_terpicu = []

    if len(kurang) == 0:
        status = "LAYAK DIPROSES"
        layak = True
        aturan_terpicu.append(
            f"R1: JIKA seluruh {len(syarat_wajib)} syarat {jenis.upper()} terpenuhi MAKA LAYAK DIPROSES."
        )
        rekomendasi = f"Semua berkas {jenis.upper()} sudah lengkap. Silakan lanjut ke loket / verifikasi dosen PA."
    elif persentase >= 50:
        status = "HAMPIR LENGKAP"
        layak = False
        aturan_terpicu.append(
            f"R2: JIKA ≥50% syarat {jenis.upper()} terpenuhi ({persentase}%) tetapi ada kekurangan MAKA HAMPIR LENGKAP."
        )
        rekomendasi = f"Lengkapi {len(kurang)} berkas tersisa sebelum mengajukan {jenis.upper()}: {', '.join(kurang)}."
    else:
        status = "BELUM LENGKAP"
        layak = False
        aturan_terpicu.append(
            f"R3: JIKA <50% syarat {jenis.upper()} terpenuhi ({persentase}%) MAKA BELUM LENGKAP."
        )
        rekomendasi = f"Siapkan terlebih dahulu syarat wajib berikut: {', '.join(kurang)}."

    return {
        "jenis": jenis,
        "status": status,
        "layak": layak,
        "persentase": persentase,
        "terpenuhi": terpenuhi,
        "kurang": kurang,
        "aturan_terpicu": aturan_terpicu,
        "rekomendasi": rekomendasi,
    }


def _trimf(x: float, a: float, b: float, c: float) -> float:
    if x <= a or x >= c:
        return 1.0 if (a == b and x == a) or (b == c and x == c) else 0.0
    if x == b:
        return 1.0
    if x < b:
        return (x - a) / (b - a) if b != a else 1.0
    return (c - x) / (c - b) if c != b else 1.0


def _trapmf(x: float, a: float, b: float, c: float, d: float) -> float:
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return (x - a) / (b - a) if b != a else 1.0
    return (d - x) / (d - c) if d != c else 1.0


def _estimasi_urgensi_dari_status(status_teks: str) -> float:
    s = (status_teks or "").lower()
    if any(k in s for k in ["kritis", "penuh", "mendesak", "darurat", "macet"]):
        return 8.5
    if any(k in s for k in ["padat", "ramai", "sibuk", "tinggi"]):
        return 7.0
    if any(k in s for k in ["sedang", "normal", "cukup"]):
        return 5.0
    if any(k in s for k in ["sepi", "lancar", "kosong", "rendah", "tenang"]):
        return 2.5
    return 5.0


def hitung_prioritas_fuzzy(
    jumlah_antrean: int,
    estimasi_menit_per_orang: float = 5.0,
    urgensi: float | None = None,
    status_teks: str = "",
) -> dict:
    """Logika Fuzzy Mamdani (defuzzifikasi centroid) untuk prioritas antrean layanan (0-100)."""
    estimasi_total = max(0.0, float(jumlah_antrean) * float(estimasi_menit_per_orang))
    u = float(urgensi) if urgensi is not None else _estimasi_urgensi_dari_status(status_teks)
    q = max(0.0, float(jumlah_antrean))

    # Fuzzifikasi
    q_mu = {
        "sedikit": _trapmf(q, 0, 0, 3, 7),
        "sedang": _trimf(q, 4, 10, 16),
        "padat": _trapmf(q, 12, 17, 100, 100),
    }
    w_mu = {
        "cepat": _trapmf(estimasi_total, 0, 0, 15, 35),
        "normal": _trimf(estimasi_total, 20, 45, 75),
        "lama": _trapmf(estimasi_total, 55, 85, 500, 500),
    }
    u_mu = {
        "rendah": _trapmf(u, 0, 0, 2, 5),
        "sedang": _trimf(u, 3, 5.5, 8),
        "tinggi": _trapmf(u, 6, 8, 10, 10),
    }

    # Rule base (min untuk AND, max untuk agregasi)
    out_strength = {
        "rendah": max(
            min(q_mu["sedikit"], w_mu["cepat"]),
            min(q_mu["sedikit"], u_mu["rendah"]),
        ),
        "sedang": max(
            min(q_mu["sedang"], w_mu["normal"]),
            min(q_mu["sedikit"], w_mu["normal"]),
            min(q_mu["sedang"], w_mu["cepat"], u_mu["sedang"]),
        ),
        "tinggi": max(
            min(q_mu["padat"], w_mu["normal"]),
            min(q_mu["sedang"], w_mu["lama"]),
            min(q_mu["sedang"], u_mu["tinggi"]),
        ),
        "mendesak": max(
            min(q_mu["padat"], w_mu["lama"]),
            min(q_mu["padat"], u_mu["tinggi"]),
            min(w_mu["lama"], u_mu["tinggi"]),
        ),
    }

    # Defuzzifikasi centroid pada domain 0..100
    num = 0.0
    den = 0.0
    for z in range(0, 101):
        mu_r = min(out_strength["rendah"], _trapmf(z, 0, 0, 20, 40))
        mu_s = min(out_strength["sedang"], _trimf(z, 25, 50, 72))
        mu_t = min(out_strength["tinggi"], _trimf(z, 55, 76, 92))
        mu_m = min(out_strength["mendesak"], _trapmf(z, 78, 90, 100, 100))
        mu_agg = max(mu_r, mu_s, mu_t, mu_m)
        num += z * mu_agg
        den += mu_agg

    skor = round(num / den, 1) if den > 0 else 25.0

    if skor >= 76:
        kategori = "Sangat Mendesak"
        saran = "Datang lebih awal / ajukan secara daring jika tersedia, atau hubungi staf."
    elif skor >= 56:
        kategori = "Tinggi"
        saran = "Antrean cukup berat; siapkan seluruh berkas lengkap agar tidak mengulang."
    elif skor >= 35:
        kategori = "Sedang"
        saran = "Waktu tunggu masih wajar; datang di luar jam sibuk (mis. pagi awal)."
    else:
        kategori = "Rendah"
        saran = "Layanan relatif lancar dan bisa langsung diproses."

    return {
        "skor": skor,
        "kategori": kategori,
        "estimasi_total_menit": round(estimasi_total),
        "urgensi": round(u, 1),
        "derajat_keanggotaan": {k: round(v, 2) for k, v in out_strength.items()},
        "saran": saran,
    }


def evaluasi_semua_antrean(antrean_list: list[dict]) -> list[dict]:
    hasil = []
    for item in antrean_list:
        jml = item.get("jumlah_antrean", 0)
        est = item.get("estimasi_menit_per_orang", 5)
        st = item.get("status", "normal")
        fz = hitung_prioritas_fuzzy(jml, est, status_teks=st)
        hasil.append({
            "jenis_layanan": item.get("jenis_layanan", "umum"),
            "jumlah_antrean": jml,
            "status": st,
            **fz,
        })
    hasil.sort(key=lambda x: x["skor"], reverse=True)
    return hasil