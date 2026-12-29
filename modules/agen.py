import re
from datetime import datetime
from modules import data_loader, jadwal_ga, pakar_fuzzy, rute_astar
from modules.intent_classifier import get_classifier, get_evaluasi_model

_SESSIONS: dict[str, dict] = {}

HARI_ID = ["senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu"]

INTENT_LABELS = {
    "sapaan": "Sapaan & Bantuan",
    "penutup": "Penutup",
    "jadwal_kuliah": "Jadwal Kuliah",
    "ruangan_kelas": "Ruangan & Kelas",
    "info_dosen": "Info Dosen",
    "krs": "Syarat KRS",
    "cuti": "Pengajuan Cuti",
    "administrasi": "Administrasi",
    "cek_berkas": "Sistem Pakar — Cek Berkas",
    "bimbingan": "Optimasi Bimbingan (GA)",
    "rute_kampus": "Rute Kampus (A* vs BFS)",
    "prioritas_layanan": "Prioritas Antrean (Fuzzy)",
    "pengumuman": "Pengumuman Kampus",
    "evaluasi_model": "Evaluasi & Modul AI",
    "fallback": "Klarifikasi Pertanyaan",
}


def _get_session(session_id: str) -> dict:
    if session_id not in _SESSIONS:
        _SESSIONS[session_id] = {
            "last_intent": None,
            "last_service": None,
            "docs_by_service": {"cuti": [], "krs": [], "administrasi": []},
        }
    return _SESSIONS[session_id]


def _extract_docs(teks: str) -> list[str]:
    low = teks.lower()
    raw = low.split(":", 1)[1] if ":" in low else low
    # Hapus kata pengantar umum agar nama dokumen tetap bersih
    for pref in [
        "saya sudah punya", "sudah punya", "punya berkas", "berkas saya",
        "cek cuti", "cek krs", "cek administrasi", "cek berkas",
        "cek kelengkapan", "dokumen saya", "sudah ada", "lengkap",
    ]:
        raw = raw.replace(pref, " ")
    parts = re.split(r"[,;+]|\bdan\b|\bserta\b", raw)
    return [p.strip(" .!?").replace(" ", "_") for p in parts if len(p.strip(" .!?")) >= 2]


def _detect_hari(teks: str) -> str | None:
    low = teks.lower()
    if "hari ini" in low:
        return HARI_ID[datetime.now().weekday()]
    if "besok" in low:
        return HARI_ID[(datetime.now().weekday() + 1) % 7]
    for h in HARI_ID:
        if h in low or (h == "jumat" and "jum'at" in low):
            return h
    return None


def _has_academic_keyword(low: str) -> bool:
    return any(
        k in low
        for k in [
            "jadwal", "kuliah", "matkul", "ruang", "lab", "kelas", "dosen",
            "konsultasi", "krs", "cuti", "bimbingan", "surat", "administrasi",
            "loket", "baak", "rute", "arah", "gedung", "antrean", "antri",
            "prioritas", "pengumuman", "tenggat", "berkas", "evaluasi", "svm",
        ]
    )


def _route_intent(pesan: str, session: dict) -> tuple[dict, bool]:
    """Return (hasil_intent, ada_sapaan_awalan)."""
    low = pesan.lower().strip()
    ada_sapaan = any(
        re.search(rf"\b{w}\b", low)
        for w in ["halo", "hai", "hi", "hey", "hello", "assalamualaikum", "pagi", "siang", "sore", "malam"]
    )

    # 1. Override deterministik untuk perintah eksplisit & reset
    if "reset berkas" in low or "hapus berkas" in low:
        return {"intent": "cek_berkas", "confidence": 0.99, "model": "rule-context", "kandidat": []}, False

    if (
        low.startswith("cek ")
        or "berkas saya" in low
        or "punya berkas" in low
        or "sudah punya" in low
    ):
        if any(k in low for k in ["jadwal", "kuliah", "ruang", "antrean", "pengumuman", "dosen", "rute"]):
            pass
        else:
            return {"intent": "cek_berkas", "confidence": 0.96, "model": "rule-context", "kandidat": []}, False

    if ada_sapaan and not _has_academic_keyword(low) and len(low.split()) <= 5:
        return {"intent": "sapaan", "confidence": 0.98, "model": "rule-greeting", "kandidat": []}, False

    if any(k in low for k in ["terima kasih", "makasih", "thanks", "thank you", "sampai jumpa", "dadah", "bye"]) and not _has_academic_keyword(low):
        return {"intent": "penutup", "confidence": 0.96, "model": "rule-closing", "kandidat": []}, False

    # 2. Prediksi ML (Neural Net vs SVM)
    clf = get_classifier()
    pred = clf.prediksi(pesan)

    # 3. Guardrail kata kunci jelas saat confidence ML rendah atau belum siap
    if pred["confidence"] < 0.34 or pred["intent"] == "fallback":
        kw_map = [
            ("rute_kampus", ["rute", "arah", "terpendek", "gerbang", "gedung", "a*", "bfs", "menuju"]),
            ("bimbingan", ["bimbingan", "genetika", "skripsi", "bentrok", "optimasi"]),
            ("prioritas_layanan", ["antrean", "antri", "prioritas", "fuzzy", "mendesak", "tunggu"]),
            ("cuti", ["cuti"]),
            ("krs", ["krs"]),
            ("administrasi", ["surat", "administrasi", "loket", "baak", "legalisir", "aktif"]),
            ("info_dosen", ["dosen", "konsultasi", "pa", "pembimbing"]),
            ("ruangan_kelas", ["ruang", "ruangan", "kelas", "lab", "kosong"]),
            ("jadwal_kuliah", ["jadwal", "kuliah", "matkul"]),
            ("pengumuman", ["pengumuman", "info terbaru", "berita", "tenggat", "deadline"]),
            ("evaluasi_model", ["evaluasi", "akurasi", "svm", "fitur", "modul", "bantuan", "siapa kamu"]),
        ]
        for intent, keys in kw_map:
            if any(k in low for k in keys):
                pred = {"intent": intent, "confidence": 0.80, "model": "hybrid-keyword", "kandidat": pred.get("kandidat", [])}
                break

        # Follow-up berkas singkat tepat setelah user bertanya soal cuti/krs/administrasi
        if (
            pred["intent"] == "fallback"
            and session.get("last_intent") in ("cuti", "krs", "administrasi")
            and len(low.split()) <= 8
        ):
            pred = {"intent": "cek_berkas", "confidence": 0.72, "model": "context-followup", "kandidat": []}

    return pred, (ada_sapaan and pred["intent"] not in ("sapaan", "penutup"))


def _format_evaluasi_ringkas() -> str:
    ev = get_evaluasi_model()
    rute_demo = rute_astar.cari_rute_lengkap("gerbang", "lab_sains_data_1")
    ga_demo = jadwal_ga.optimasi_jadwal_bimbingan(jumlah_sesi=4)
    antrean_demo = pakar_fuzzy.evaluasi_semua_antrean(data_loader.get_antrean())

    baris = [
        "**Ringkasan 6 Modul AI Hibrida (SDT16016 UPGRISBA):**",
        f"- **Agen Berbasis Tujuan:** aktif (`modules/agen.py` + `data/*.json` real-time).",
        f"- **Dataset Intent:** {ev.get('jumlah_intent', 0)} intent, {ev.get('total_kalimat', 0)} kalimat (min. {ev.get('minimal_per_intent', 0)}/intent).",
    ]
    if ev.get("status") == "siap":
        svm = ev["svm"]
        nn = ev["neural_net"]
        baris.append(
            f"- **SVM vs Jaringan Saraf:** SVM akurasi **{svm['akurasi_pct']}%** (F1 {svm['f1_macro_pct']}%) | "
            f"{nn['model']} akurasi **{nn['akurasi_pct']}%** (F1 {nn['f1_macro_pct']}%)."
        )
    else:
        baris.append(f"- **Model ML:** {ev.get('status', 'belum siap')}.")

    if rute_demo.get("ok"):
        baris.append(
            f"- **Rute A* vs BFS (Gerbang -> Lab Sains Data 1):** "
            f"A* **{rute_demo['astar']['jarak_m']} m** ({rute_demo['astar']['node_diekspansi']} node) vs "
            f"BFS {rute_demo['bfs']['jarak_m']} m ({rute_demo['bfs']['node_diekspansi']} node)."
        )
    baris.append(
        f"- **Logika Fuzzy Antrean:** {len(antrean_demo)} layanan dievaluasi "
        f"(tertinggi: **{antrean_demo[0]['jenis_layanan'].upper()}** skor {antrean_demo[0]['skor']}/100)."
        if antrean_demo
        else "- **Logika Fuzzy Antrean:** siap digunakan."
    )
    baris.append(
        f"- **Algoritma Genetika (4 sesi bimbingan):** fitness **{ga_demo['fitness']}**, "
        f"bentrok **{ga_demo['jumlah_bentrok']}**, konvergen gen-{ga_demo['konvergen_di_generasi']} ({ga_demo['waktu_ms']} ms)."
    )
    baris.append("\n**Tim Pengembang:** M. Thoriq Al Habib, Siti Nurhaliza Firsha, M. Hagil Ramdan.")
    return "\n".join(baris)


def format_baris_jadwal(item: dict) -> str:
    nama_mk = item.get("mata_kuliah") or "-"
    kode = item.get("kode_mk")
    smt = item.get("semester")
    sks = item.get("sks")
    kelas = item.get("kelas")
    dosen = item.get("dosen")
    hari = item.get("hari")
    mulai = item.get("jam_mulai")
    selesai = item.get("jam_selesai")
    ruangan = item.get("ruangan")

    bagian_waktu = []
    if hari:
        bagian_waktu.append(str(hari))
    if mulai and selesai:
        bagian_waktu.append(f"{mulai}-{selesai}")
    elif mulai:
        bagian_waktu.append(str(mulai))

    info_mk = []
    if kode:
        info_mk.append(f"`{kode}`")
    if smt is not None:
        info_mk.append(f"Sem {smt}")
    if sks is not None:
        info_mk.append(f"{sks} SKS")
    if kelas:
        info_mk.append(f"Kelas {kelas}")

    detail = [str(x) for x in (ruangan, dosen) if x]

    teks = f"**{nama_mk}**"
    if info_mk:
        teks += f" ({', '.join(info_mk)})"
    if detail:
        teks += f" — {', '.join(detail)}"

    if bagian_waktu:
        return f"- {' '.join(bagian_waktu)}: {teks}"
    return f"- {teks}"


def jawab_pesan(pesan: str, session_id: str = "default") -> dict:
    session = _get_session(session_id)
    hasil_intent, ada_sapaan = _route_intent(pesan, session)
    intent = hasil_intent["intent"]
    low = pesan.lower().strip()
    suggestions: list[str] = []

    if intent == "sapaan":
        balasan = (
            "Halo! Senang bisa membantu. Aku **ALOHOMORA AI**, asisten akademik Sains Data UPGRISBA "
            "(agen berbasis tujuan dengan data `data/*.json` real-time).\n\n"
            "Kamu ingin mengecek apa hari ini?\n"
            "1. Jadwal kuliah, ruangan kosong, atau jam konsultasi dosen?\n"
            "2. Rute terpendek antar gedung kampus (**A* vs BFS**)?\n"
            "3. Syarat **KRS, cuti, administrasi**, atau cek kelengkapan berkas (**Sistem Pakar**)?\n"
            "4. Prioritas antrean (**Fuzzy**), jadwal bimbingan (**GA**), atau **evaluasi model (SVM vs NN)**?"
        )
        suggestions = [
            "Jadwal kuliah hari ini apa saja?",
            "Rute terpendek antar gedung kampus",
            "Rekomendasi waktu bimbingan tanpa bentrok",
            "Bagaimana cara mengajukan cuti?",
        ]

    elif intent == "penutup":
        balasan = (
            "Sama-sama! Semoga urusan akademikmu lancar. Kalau ada jadwal, berkas, rute kampus, "
            "atau antrean lain yang mau dicek, langsung ketik lagi ya."
        )
        suggestions = ["Jadwal kuliah hari ini apa saja?", "Ada pengumuman terbaru?"]

    elif intent == "jadwal_kuliah":
        items = data_loader.get_jadwal()
        if not items:
            balasan = "Data jadwal kuliah belum tersedia di `data/jadwal_kuliah.json`."
        else:
            target_hari = _detect_hari(low)
            filtered = [x for x in items if target_hari and str(x.get("hari", "")).lower() == target_hari]
            # Filter juga berdasarkan nama mata kuliah/dosen jika disebut
            if not filtered:
                for x in items:
                    mk = str(x.get("mata_kuliah", "")).lower()
                    dsn = str(x.get("dosen", "")).lower()
                    if any(w in low for w in mk.split() if len(w) >= 4) or any(w in low for w in dsn.split() if len(w) >= 4):
                        filtered.append(x)

            ada_hari = any(x.get("hari") for x in items)

            if not ada_hari:
                judul = (
                    "**Daftar mata kuliah 2026 Ganjil** "
                    "_(hari, jam, dan ruangan belum tersedia di data KRS)_:"
                )
                dipakai = items
            elif target_hari and filtered:
                judul = f"**Jadwal kuliah hari {target_hari.capitalize()}:**"
                dipakai = filtered
            elif target_hari and not filtered:
                judul = f"Tidak ada jadwal khusus hari **{target_hari.capitalize()}**; berikut seluruh jadwal yang tercatat:"
                dipakai = items
            elif filtered:
                judul = "**Jadwal kuliah yang cocok:**"
                dipakai = filtered
            else:
                judul = "**Jadwal kuliah tercatat:**"
                dipakai = items

            baris = [format_baris_jadwal(x) for x in dipakai]
            balasan = judul + "\n" + "\n".join(baris)
        session["last_intent"] = intent
        suggestions = ["Ruangan mana yang kosong?", "Jam konsultasi dosen pembimbing kapan?", "Ada pengumuman terbaru?"]

    elif intent == "ruangan_kelas":
        items = data_loader.get_ruangan()
        if not items:
            balasan = "Data ruangan belum tersedia di `data/ruangan.json`."
        else:
            cari_kosong = any(k in low for k in ["kosong", "tersedia", "bisa dipakai", "pinjam"])
            filtered = [
                x for x in items
                if (cari_kosong and any(s in str(x.get("status", "")).lower() for s in ["kosong", "tersedia"]))
                or (str(x.get("nama", "")).lower() in low and bool(x.get("nama")))
                or (str(x.get("gedung", "")).lower() in low and bool(x.get("gedung")))
            ]
            dipakai = filtered if filtered else items
            prefix = (
                "**Ruangan yang sesuai pencarian:**"
                if filtered
                else "**Status seluruh ruangan saat ini:**"
            )
            baris = []
            for x in dipakai:
                nama = x.get("nama") or x.get("ruangan") or "Ruangan"
                gedung = x.get("gedung")
                kapasitas = x.get("kapasitas")
                status = x.get("status")

                info = []
                if gedung:
                    info.append(str(gedung))
                if kapasitas not in (None, ""):
                    info.append(f"kapasitas {kapasitas}")

                label_info = f" ({', '.join(info)})" if info else ""
                label_status = f": status `{status}`" if status else ""
                baris.append(f"- **{nama}**{label_info}{label_status}")

            balasan = prefix + "\n" + "\n".join(baris)
        session["last_intent"] = intent
        suggestions = ["Rute dari gerbang ke Lab Sains Data 1", "Jadwal kuliah hari ini apa saja?"]

    elif intent == "info_dosen":
        items = data_loader.get_dosen()
        if not items:
            balasan = "Data dosen belum tersedia di `data/dosen.json`."
        else:
            filtered = [
                d for d in items
                if any(w in low for w in str(d.get("nama", "")).lower().split() if len(w) >= 4)
                or any(str(mk).lower() in low for mk in d.get("mata_kuliah", []))
            ]
            dipakai = filtered if filtered else items
            baris = []
            for d in dipakai:
                nama_dsn = d.get("nama") or "Dosen"
                mk_list = d.get("mata_kuliah") or []
                jk_list = d.get("jam_konsultasi") or []
                jk = ", ".join(
                    f"{j.get('hari', '-')} {j.get('jam', '-')} ({j.get('ruangan', '-')})"
                    for j in jk_list
                )
                baris.append(
                    f"- **{nama_dsn}** | MK: {', '.join(mk_list) if mk_list else '-'} | Konsultasi: {jk if jk else 'Belum tercatat'}"
                )
            balasan = "**Informasi dosen & jam konsultasi:**\n" + "\n".join(baris)
        session["last_intent"] = intent
        suggestions = ["Rekomendasi waktu bimbingan tanpa bentrok", "Jadwal kuliah hari ini apa saja?"]

    elif intent in ("krs", "cuti", "administrasi"):
        items = data_loader.get_layanan()
        cocok = next((x for x in items if str(x.get("jenis", "")).lower() == intent), None)
        session["last_intent"] = intent
        session["last_service"] = intent
        if cocok:
            syarat = cocok["syarat_wajib"]
            balasan = (
                f"**Layanan {intent.upper()} (CONTOH DEMO):**\n"
                f"- **Syarat wajib:** {', '.join(syarat)}\n"
                f"- **Prosedur:** {cocok['prosedur']}\n"
                f"- **Lokasi:** {cocok['lokasi']}\n\n"
                f"Mau dicek kelengkapan berkasnya dengan **Sistem Pakar**? Ketik misalnya:\n"
                f"`cek {intent}: {', '.join(syarat[:2])}`"
            )
            suggestions = [
                f"cek {intent}: {syarat[0]}",
                f"Status antrean dan prioritas layanan",
                "Ada pengumuman terbaru?",
            ]
        else:
            balasan = f"Data layanan `{intent}` belum ditemukan di `data/layanan_akademik.json`."

    elif intent == "cek_berkas":
        layanan_target = session.get("last_service") or "cuti"
        for nama_layanan in ("cuti", "krs", "administrasi"):
            if nama_layanan in low:
                layanan_target = nama_layanan
                break
        session["last_service"] = layanan_target
        session["last_intent"] = "cek_berkas"

        if "reset berkas" in low or "hapus berkas" in low:
            session["docs_by_service"][layanan_target] = []
            balasan = f"Daftar berkas tercatat untuk layanan **{layanan_target.upper()}** sudah direset."
            suggestions = [f"Bagaimana cara mengajukan {layanan_target}?"]
        else:
            items = data_loader.get_layanan()
            cocok = next((x for x in items if str(x.get("jenis", "")).lower() == layanan_target), None)
            docs = _extract_docs(pesan)
            existing = session["docs_by_service"].setdefault(layanan_target, [])
            if docs:
                existing = sorted(set(existing + docs))
                session["docs_by_service"][layanan_target] = existing

            if cocok:
                hasil_pakar = pakar_fuzzy.evaluasi_kelayakan_layanan(
                    layanan_target, cocok["syarat_wajib"], existing
                )
                baris = [
                    f"**Sistem Pakar — Kelayakan {layanan_target.upper()} ({hasil_pakar['status']}, {hasil_pakar['persentase']}%):**",
                    f"- **Berkas terpenuhi:** {', '.join(hasil_pakar['terpenuhi']) if hasil_pakar['terpenuhi'] else '-'}",
                    f"- **Masih kurang:** {', '.join(hasil_pakar['kurang']) if hasil_pakar['kurang'] else 'Tidak ada (lengkap)'}",
                    f"- **Aturan aktif:** `{hasil_pakar['aturan_terpicu'][0]}`",
                    f"- **Rekomendasi:** {hasil_pakar['rekomendasi']}",
                ]
                balasan = "\n".join(baris)
                if hasil_pakar["kurang"]:
                    next_doc = hasil_pakar["kurang"][0]
                    suggestions = [
                        f"cek {layanan_target}: {next_doc}",
                        "Status antrean dan prioritas layanan",
                        f"reset berkas {layanan_target}",
                    ]
                else:
                    suggestions = [
                        "Status antrean dan prioritas layanan",
                        "Rute dari gerbang ke BAAK",
                    ]
            else:
                balasan = f"Data aturan syarat layanan `{layanan_target}` belum ditemukan."

    elif intent == "bimbingan":
        session["last_intent"] = intent
        m_jml = re.search(r"\b([1-9]|10)\b", low)
        jml = int(m_jml.group(1)) if m_jml else 4
        hasil_ga = jadwal_ga.optimasi_jadwal_bimbingan(jumlah_sesi=jml)
        baris = [
            f"- **{s['sesi']}:** {s['hari']} `{s['jam']}` — {s['ruangan']} ({s['dosen']})"
            for s in hasil_ga["jadwal"]
        ]
        balasan = (
            f"**Optimasi Jadwal Bimbingan — Algoritma Genetika ({jml} sesi):**\n"
            + "\n".join(baris)
            + f"\n\n**Evaluasi GA:** Fitness `{hasil_ga['fitness']}` | Bentrok `{hasil_ga['jumlah_bentrok']}` | "
            f"Sesuai jam konsultasi `{hasil_ga['sesuai_jam_konsultasi']}/{jml}` | "
            f"Konvergen gen-{hasil_ga['konvergen_di_generasi']} (`{hasil_ga['waktu_ms']} ms`)."
        )
        suggestions = [
            "Atur jadwal bimbingan 6 mahasiswa",
            "Jam konsultasi dosen pembimbing kapan?",
            "Status ruangan saat ini",
        ]

    elif intent == "rute_kampus":
        session["last_intent"] = intent
        asal, tujuan = rute_astar.ekstrak_asal_tujuan(pesan)
        dipakai_default = False
        if not asal or not tujuan:
            asal, tujuan = "gerbang", "lab_sains_data_1"
            dipakai_default = True

        res = rute_astar.cari_rute_lengkap(asal, tujuan)
        if not res["ok"]:
            balasan = res["pesan"] + "\n\n**Lokasi tersedia:** " + ", ".join(rute_astar.daftar_lokasi())
            suggestions = ["Rute dari gerbang ke Lab Sains Data 1", "Rute dari parkiran ke BAAK"]
        else:
            a, b, g = res["astar"], res["bfs"], res["greedy"]
            header = (
                f"**Contoh Rute Kampus ({res['asal_nama']} -> {res['tujuan_nama']}):**"
                if dipakai_default
                else f"**Rute Terpendek ({res['asal_nama']} -> {res['tujuan_nama']}):**"
            )
            balasan = (
                f"{header}\n"
                f"- **A* (Optimal):** {' -> '.join(a['path_nama'])} (**{a['jarak_m']} m**, ~{res['estimasi_jalan_menit']} menit, `{a['node_diekspansi']}` node, `{a['waktu_ms']} ms`)\n"
                f"- **BFS (Pembanding):** {' -> '.join(b['path_nama'])} ({b['jarak_m']} m, `{b['node_diekspansi']}` node, `{b['waktu_ms']} ms`)\n"
                f"- **Greedy Best-First:** {' -> '.join(g['path_nama'])} ({g['jarak_m']} m, `{g['node_diekspansi']}` node, `{g['waktu_ms']} ms`)\n\n"
                f"Efisiensi ekspansi node A* vs BFS: **{res['efisiensi_node_vs_bfs_pct']}%**. "
                f"_(Ketik asal & tujuan bebas, mis: `rute dari kantin ke aula`.)_"
            )
            suggestions = [
                "Rute dari parkiran ke BAAK",
                "Rute dari gedung A ke ruang dosen",
                "Rute dari kantin ke perpustakaan",
            ]

    elif intent == "prioritas_layanan":
        session["last_intent"] = intent
        antrean_raw = data_loader.get_antrean()
        if not antrean_raw:
            balasan = "Data antrean belum tersedia di `data/status_antrean.json`."
        else:
            ranked = pakar_fuzzy.evaluasi_semua_antrean(antrean_raw)
            baris = [
                f"- **{x['jenis_layanan'].upper()}:** skor fuzzy **{x['skor']}/100** (`{x['kategori']}`) — "
                f"{x['jumlah_antrean']} antrean, est. ~{x['estimasi_total_menit']} menit. {x['saran']}"
                for x in ranked
            ]
            balasan = (
                "**Prioritas Antrean Layanan — Logika Fuzzy Mamdani (CONTOH DEMO):**\n"
                + "\n".join(baris)
            )
        suggestions = ["Bagaimana cara mengajukan cuti?", "Apa syarat mengisi KRS?", "Evaluasi model chatbot"]

    elif intent == "pengumuman":
        session["last_intent"] = intent
        items = data_loader.get_pengumuman()
        if not items:
            balasan = "Belum ada pengumuman terbaru di `data/pengumuman.json`."
        else:
            baris = []
            for x in items:
                if x.get("tenggat"):
                    info_tgl = f"tenggat `{x['tenggat']}`"
                elif x.get("tanggal"):
                    info_tgl = f"tanggal `{x['tanggal']}`"
                else:
                    info_tgl = "info terbaru"
                baris.append(f"- **{x.get('judul', 'Pengumuman')}** ({info_tgl}): {x.get('isi', '-')}")
            balasan = "**Pengumuman terbaru:**\n" + "\n".join(baris)
        suggestions = ["Apa syarat mengisi KRS?", "Jadwal kuliah hari ini apa saja?"]

    elif intent == "evaluasi_model":
        session["last_intent"] = intent
        balasan = _format_evaluasi_ringkas()
        suggestions = [
            "Rute dari gerbang ke Lab Sains Data 1",
            "Rekomendasi waktu bimbingan tanpa bentrok",
            "Status antrean dan prioritas layanan",
        ]

    else:
        kandidat = hasil_intent.get("kandidat", [])[:2]
        saran_kandidat = [
            f"Coba tanyakan topik **{INTENT_LABELS.get(k['intent'], k['intent'])}**"
            for k in kandidat
            if k["intent"] not in ("fallback", "penutup")
        ]
        catatan_tebak = f"\n\nDugaan terdekat: {', '.join(saran_kandidat)}." if saran_kandidat else ""
        balasan = (
            "Maaf, aku belum yakin dengan maksud pertanyaanmu."
            f"{catatan_tebak}\n"
            "Pilih salah satu topik di bawah atau ketik pertanyaan akademik seperti jadwal, ruangan, dosen, rute gedung, KRS/cuti, bimbingan, antrean, atau pengumuman."
        )
        suggestions = [
            "Jadwal kuliah hari ini apa saja?",
            "Rute terpendek antar gedung kampus",
            "Bagaimana cara mengajukan cuti?",
            "Evaluasi model chatbot",
        ]

    if ada_sapaan:
        balasan = "Halo! " + balasan

    return {
        "reply": balasan,
        "intent": intent,
        "intent_label": INTENT_LABELS.get(intent, intent),
        "confidence": hasil_intent.get("confidence", 0.0),
        "model": hasil_intent.get("model", "hybrid"),
        "suggestions": suggestions,
    }