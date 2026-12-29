import time
from modules import data_loader

# 14 intent x 15-16 kalimat (213 contoh) — memenuhi syarat >= 8 intent x 15 kalimat
DEFAULT_DATASET: dict[str, list[str]] = {
    "sapaan": [
        "halo", "hai", "hello", "assalamualaikum", "assalamu'alaikum",
        "selamat pagi", "selamat siang", "selamat sore", "selamat malam",
        "permisi kak", "halo min", "hai bot", "apa kabar", "pagi asisten",
        "halo alohomora",
    ],
    "penutup": [
        "terima kasih", "makasih ya", "makasih banyak", "thanks", "thank you",
        "oke sip makasih", "sudah cukup", "sampai jumpa", "dadah", "bye",
        "oke paham terima kasih", "siap terima kasih infonya", "nuhun ya",
        "cukup dulu ya", "good bye",
    ],
    "jadwal_kuliah": [
        "jadwal kuliah hari ini apa saja", "jadwal mata kuliah minggu ini",
        "kuliah hari senin ada apa", "besok ada kuliah jam berapa",
        "matkul hari rabu apa", "jam kuliah kecerdasan buatan",
        "jadwal perkuliahan semester 3", "hari kamis masuk jam berapa",
        "jadwal kuliah selasa di mana", "ada jadwal kuliah hari jumat",
        "tampilkan semua jadwal kuliah", "daftar mata kuliah minggu ini",
        "kuliah data mining hari apa", "jam mulai kuliah pagi",
        "cek jadwal kelas hari ini", "mata kuliah yang diajarkan minggu ini",
    ],
    "ruangan_kelas": [
        "status ruangan saat ini", "ruangan mana yang sedang kosong",
        "lab sains data 1 sedang dipakai tidak", "lokasi ruang kuliah dimana",
        "ruangan yang tersedia sekarang", "kapasitas ruangan gedung b",
        "cek ruang kelas yang kosong", "kelas kosong untuk diskusi",
        "apakah lab 1 tersedia hari ini", "daftar ruangan dan gedung",
        "ruangan mana yang bisa dipinjam", "info ruang kuliah gedung a",
        "gedung mana ruangannya kosong", "status pemakaian lab komputer",
        "ruang rapat mahasiswa yang kosong",
    ],
    "info_dosen": [
        "jam konsultasi dosen pembimbing kapan", "kontak dan jadwal dosen pa",
        "siapa dosen pengampu kecerdasan buatan", "kapan bisa menemui dosen",
        "info dosen sains data", "ruangan dosen ada dimana",
        "jam buka konsultasi dosen wali", "jadwal ketemu dosen pembimbing",
        "mata kuliah yang diampu dosen", "kapan dosen ada di kampus",
        "tampilkan daftar dosen dan jam konsultasi", "dosen mengajar matkul apa saja",
        "waktu konsultasi akademik dosen", "jadwal bimbingan di ruang dosen",
        "cara menghubungi dosen pengampu",
    ],
    "krs": [
        "apa syarat mengisi krs", "bagaimana prosedur pengisian krs",
        "syarat pengajuan krs semester baru", "kapan batas waktu isi krs",
        "cara revisi krs di siakad", "berkas untuk mengisi krs apa saja",
        "alur persetujuan krs dosen pa", "krs saya belum disetujui",
        "lokasi loket pengurusan krs", "panduan pengisian kartu rencana studi",
        "minimal syarat wajib krs", "apa saja dokumen untuk krs",
        "siapa yang menyetujui krs", "tata cara batal tambah krs",
        "syarat perbaikan krs",
    ],
    "cuti": [
        "bagaimana cara mengajukan cuti", "syarat cuti akademik kuliah",
        "prosedur pengajuan cuti semester", "dokumen wajib untuk cuti",
        "kapan bisa mengajukan cuti kuliah", "alur surat cuti akademik",
        "tempat mengurus formulir cuti", "apa saja berkas cuti kuliah",
        "berapa lama proses pengajuan cuti", "tata cara izin cuti satu semester",
        "syarat mahasiswa cuti", "formulir cuti diambil dimana",
        "panduan mengurus cuti akademik", "prosedur cuti ke baak",
        "info layanan cuti mahasiswa",
    ],
    "administrasi": [
        "cara mengurus surat aktif kuliah", "syarat surat keterangan mahasiswa",
        "lokasi loket administrasi akademik", "prosedur legalisir ijazah dan khs",
        "cara minta surat pengantar magang", "layanan administrasi prodi dimana",
        "alur pengurusan surat keterangan", "jam buka loket baak",
        "dokumen surat izin penelitian", "bagaimana prosedur administrasi kampus",
        "cara cetak ulang khs dan transkrip", "urus surat pindah atau rekomendasi",
        "persyaratan surat aktif mahasiswa", "layanan persuratan akademik",
        "ke mana mengurus surat resmi kampus",
    ],
    "cek_berkas": [
        "cek cuti formulir cuti transkrip", "cek krs bukti ukt khs",
        "saya sudah punya formulir cuti", "berkas saya lengkap belum",
        "tolong periksa kelengkapan berkas cuti", "cek kelayakan pengajuan saya",
        "dokumen yang saya miliki transkrip dan ktm", "apakah syarat saya sudah cukup",
        "periksa berkas administrasi saya", "sudah punya bukti bayar ukt",
        "cek dokumen krs saya", "kelengkapan berkas cuti saya",
        "punya berkas formulir dan khs", "apakah saya layak mengajukan cuti",
        "reset berkas yang tercatat",
    ],
    "bimbingan": [
        "rekomendasi waktu bimbingan tanpa bentrok", "atur jadwal bimbingan skripsi",
        "optimasi slot bimbingan dosen", "susun jadwal bimbingan 5 mahasiswa",
        "carikan waktu bimbingan yang kosong", "penjadwalan bimbingan otomatis",
        "bimbingan proposal tanpa tabrakan ruang", "jadwalkan bimbingan tugas akhir",
        "algoritma genetika untuk jadwal bimbingan", "buatkan jadwal bimbingan kelompok",
        "cari slot bimbingan yang tidak bentrok", "atur ulang jam bimbingan mahasiswa",
        "bimbingan 4 mahasiswa kapan enaknya", "solusi bentrok jadwal bimbingan",
        "optimalkan waktu bimbingan dan ruangan", "slot bimbingan terbaik minggu ini",
    ],
    "rute_kampus": [
        "rute terpendek antar gedung kampus", "jalan tercepat dari gerbang ke lab sains data 1",
        "arah ke perpustakaan dari gedung a", "rute ke baak dari parkiran",
        "cara menuju gedung c dari kantin", "jarak terdekat ke aula kampus",
        "jalur terpendek ke ruang dosen", "navigasi dari gerbang ke gedung b",
        "petunjuk arah ke mushola dari kantin", "pencarian rute a star antar gedung",
        "rute paling singkat menuju lab 1", "dari gerbang utama ke perpustakaan lewat mana",
        "bandingkan rute a star dan bfs", "posisi dan arah menuju gedung a",
        "rute tercepat di dalam kampus", "tunjukkan jalur ke loket akademik",
    ],
    "prioritas_layanan": [
        "status antrean dan prioritas layanan", "berapa panjang antrean baak sekarang",
        "estimasi waktu tunggu loket akademik", "layanan mana yang paling mendesak",
        "cek kepadatan antrean cuti", "antrean krs ramai tidak hari ini",
        "nilai prioritas fuzzy layanan", "berapa lama antri surat aktif",
        "urutan prioritas antrean kampus", "kondisi antrean administrasi saat ini",
        "status antrean semua layanan", "antrean mana yang paling sepi",
        "tingkat risiko keterlambatan layanan", "prioritas pengurusan berkas",
        "seberapa padat antrean sekarang",
    ],
    "pengumuman": [
        "ada pengumuman terbaru", "info terbaru akademik kampus",
        "berita dan tenggat penting", "deadline pembayaran ukt kapan",
        "pengumuman minggu ini apa saja", "jadwal libur dan kalender akademik",
        "batas akhir revisi krs", "informasi penting dari prodi",
        "pengumuman ujian tengah semester", "ada edaran baru dari kampus",
        "info tenggat pengumpulan berkas", "berita resmi sains data upgrisba",
        "cek papan pengumuman digital", "pemberitahuan akademik terbaru",
        "hal penting apa yang harus diperhatikan",
    ],
    "evaluasi_model": [
        "evaluasi model chatbot", "perbandingan svm dan jaringan saraf",
        "berapa akurasi model intent", "tampilkan fitur dan modul ai",
        "bantuan cara pakai chatbot", "kamu bisa melakukan apa saja",
        "siapa yang membuat chatbot ini", "metrik evaluasi semua modul",
        "status modul hibrida sdt16016", "bandingkan akurasi tf dan svm",
        "menu bantuan alohomora ai", "penjelasan arsitektur chatbot",
        "lihat performa algoritma chatbot", "fitur apa saja yang tersedia",
        "info sistem dan dataset intent",
    ],
}


def _load_dataset() -> tuple[list[str], list[str], dict[str, int]]:
    custom = data_loader.get_dataset_intent()
    source = custom if (custom and len(custom) >= 2) else DEFAULT_DATASET
    texts, labels = [], []
    counts = {}
    for intent, sents in source.items():
        clean = [str(s).strip().lower() for s in sents if str(s).strip()]
        counts[intent] = len(clean)
        for s in clean:
            texts.append(s)
            labels.append(intent)
    return texts, labels, counts


class IntentClassifierService:
    def __init__(self):
        self.ready = False
        self.nn_engine = "keyword-fallback"
        self.vectorizer = None
        self.svm_model = None
        self.nn_model = None
        self.classes: list[str] = []
        self.dataset_counts: dict[str, int] = {}
        self.evaluasi: dict = {}
        self._train()

    def _train(self):
        texts, labels, counts = _load_dataset()
        self.dataset_counts = counts
        try:
            import numpy as np
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.metrics import accuracy_score, f1_score
            from sklearn.model_selection import train_test_split
            from sklearn.neural_network import MLPClassifier
            from sklearn.calibration import CalibratedClassifierCV
            from sklearn.calibration import CalibratedClassifierCV
            from sklearn.svm import SVC
        except ImportError:
            self.evaluasi = {
                "status": "scikit-learn belum terpasang",
                "jumlah_intent": len(counts),
                "total_kalimat": len(texts),
                "nn_engine": self.nn_engine,
            }
            return

        self.classes = sorted(set(labels))
        label_to_idx = {lbl: i for i, lbl in enumerate(self.classes)}
        idx_to_label = {i: lbl for lbl, i in label_to_idx.items()}

        X_train_t, X_test_t, y_train, y_test = train_test_split(
            texts, labels, test_size=0.25, random_state=42, stratify=labels
        )

        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        X_train = self.vectorizer.fit_transform(X_train_t)
        X_test = self.vectorizer.transform(X_test_t)

        # 1. Latih pembanding SVM
        t0 = time.perf_counter()
        self.svm_model = CalibratedClassifierCV(
            SVC(kernel="linear", C=2.0, random_state=42),
            cv=3,
            ensemble=False,
        )
        self.svm_model.fit(X_train, y_train)
        svm_train_ms = round((time.perf_counter() - t0) * 1000, 2)

        t1 = time.perf_counter()
        y_pred_svm = self.svm_model.predict(X_test)
        svm_infer_ms = round((time.perf_counter() - t1) * 1000, 3)

        # 2. Latih Jaringan Saraf (TensorFlow -> PyTorch -> sklearn MLPClassifier)
        nn_train_ms = 0.0
        nn_infer_ms = 0.0
        y_pred_nn = None
        y_train_idx = np.array([label_to_idx[y] for y in y_train])
        X_train_dense = X_train.toarray().astype("float32")
        X_test_dense = X_test.toarray().astype("float32")

        # Opsi A: TensorFlow / Keras (jika terpasang)
        try:
            import tensorflow as tf
            tf.get_logger().setLevel("ERROR")
            t0 = time.perf_counter()
            model = tf.keras.Sequential([
                tf.keras.layers.Input(shape=(X_train_dense.shape[1],)),
                tf.keras.layers.Dense(64, activation="relu"),
                tf.keras.layers.Dropout(0.2),
                tf.keras.layers.Dense(len(self.classes), activation="softmax"),
            ])
            model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
            model.fit(X_train_dense, y_train_idx, epochs=45, batch_size=16, verbose=0)
            nn_train_ms = round((time.perf_counter() - t0) * 1000, 2)
            t1 = time.perf_counter()
            probs = model.predict(X_test_dense, verbose=0)
            nn_infer_ms = round((time.perf_counter() - t1) * 1000, 3)
            y_pred_nn = [idx_to_label[int(np.argmax(p))] for p in probs]
            self.nn_model = ("tf", model)
            self.nn_engine = "TensorFlow-Keras"
        except Exception:
            self.nn_model = None

        # Opsi B: PyTorch (jika TF tidak ada tetapi PyTorch terpasang)
        if self.nn_model is None:
            try:
                import torch
                import torch.nn as nn
                torch.manual_seed(42)
                t0 = time.perf_counter()
                model = nn.Sequential(
                    nn.Linear(X_train_dense.shape[1], 64),
                    nn.ReLU(),
                    nn.Dropout(0.2),
                    nn.Linear(64, len(self.classes)),
                )
                opt = torch.optim.Adam(model.parameters(), lr=0.015)
                loss_fn = nn.CrossEntropyLoss()
                Xt = torch.tensor(X_train_dense)
                yt = torch.tensor(y_train_idx, dtype=torch.long)
                model.train()
                for _ in range(120):
                    opt.zero_grad()
                    loss = loss_fn(model(Xt), yt)
                    loss.backward()
                    opt.step()
                nn_train_ms = round((time.perf_counter() - t0) * 1000, 2)
                model.eval()
                t1 = time.perf_counter()
                with torch.no_grad():
                    logits = model(torch.tensor(X_test_dense))
                    preds = torch.argmax(logits, dim=1).numpy()
                nn_infer_ms = round((time.perf_counter() - t1) * 1000, 3)
                y_pred_nn = [idx_to_label[int(i)] for i in preds]
                self.nn_model = ("torch", model)
                self.nn_engine = "PyTorch-MLP"
            except Exception:
                self.nn_model = None

        # Opsi C: scikit-learn MLPClassifier (otomatis jika TF/Torch belum tersedia)
        if self.nn_model is None:
            t0 = time.perf_counter()
            mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=500, random_state=42)
            mlp.fit(X_train, y_train)
            nn_train_ms = round((time.perf_counter() - t0) * 1000, 2)
            t1 = time.perf_counter()
            y_pred_nn = mlp.predict(X_test)
            nn_infer_ms = round((time.perf_counter() - t1) * 1000, 3)
            self.nn_model = ("sklearn_mlp", mlp)
            self.nn_engine = "MLP-NeuralNet (sklearn)"

        self.evaluasi = {
            "status": "siap",
            "jumlah_intent": len(counts),
            "total_kalimat": len(texts),
            "data_latih": len(X_train_t),
            "data_uji": len(X_test_t),
            "minimal_per_intent": min(counts.values()) if counts else 0,
            "svm": {
                "model": "SVM (LinearSVC/SVC TF-IDF)",
                "akurasi_pct": round(accuracy_score(y_test, y_pred_svm) * 100, 1),
                "f1_macro_pct": round(f1_score(y_test, y_pred_svm, average="macro") * 100, 1),
                "latih_ms": svm_train_ms,
                "infer_uji_ms": svm_infer_ms,
            },
            "neural_net": {
                "model": self.nn_engine,
                "akurasi_pct": round(accuracy_score(y_test, y_pred_nn) * 100, 1),
                "f1_macro_pct": round(f1_score(y_test, y_pred_nn, average="macro") * 100, 1),
                "latih_ms": nn_train_ms,
                "infer_uji_ms": nn_infer_ms,
            },
        }
        self.ready = True

    def prediksi(self, teks: str) -> dict:
        if not self.ready:
            return {"intent": "fallback", "confidence": 0.0, "model": "fallback", "kandidat": []}

        import numpy as np

        vec = self.vectorizer.transform([teks.lower().strip()])
        svm_probs = self.svm_model.predict_proba(vec)[0]
        svm_classes = list(self.svm_model.classes_)
        svm_top_idx = int(np.argmax(svm_probs))
        svm_intent = svm_classes[svm_top_idx]
        svm_conf = float(svm_probs[svm_top_idx])

        # Prediksi Neural Net
        kind, model = self.nn_model
        if kind == "tf":
            nn_probs = model.predict(vec.toarray().astype("float32"), verbose=0)[0]
            nn_classes = self.classes
        elif kind == "torch":
            import torch
            with torch.no_grad():
                logits = model(torch.tensor(vec.toarray().astype("float32")))
                nn_probs = torch.softmax(logits, dim=1).numpy()[0]
            nn_classes = self.classes
        else:
            nn_probs = model.predict_proba(vec)[0]
            nn_classes = list(model.classes_)

        nn_top_idx = int(np.argmax(nn_probs))
        nn_intent = nn_classes[nn_top_idx]
        nn_conf = float(nn_probs[nn_top_idx])

        # Gabungkan skor 50:50 atau pilih yang confidence tertinggi
        if nn_conf >= svm_conf:
            chosen_intent, chosen_conf, model_name = nn_intent, nn_conf, self.nn_engine
            top_probs, top_classes = nn_probs, nn_classes
        else:
            chosen_intent, chosen_conf, model_name = svm_intent, svm_conf, "SVM-TFIDF"
            top_probs, top_classes = svm_probs, svm_classes

        order = np.argsort(top_probs)[::-1][:3]
        kandidat = [
            {"intent": top_classes[i], "confidence": round(float(top_probs[i]), 3)}
            for i in order
        ]

        return {
            "intent": chosen_intent,
            "confidence": round(chosen_conf, 3),
            "model": model_name,
            "svm_pred": {"intent": svm_intent, "confidence": round(svm_conf, 3)},
            "nn_pred": {"intent": nn_intent, "confidence": round(nn_conf, 3)},
            "kandidat": kandidat,
        }


_INSTANCE: IntentClassifierService | None = None


def get_classifier() -> IntentClassifierService:
    global _INSTANCE
    if _INSTANCE is None:
        _INSTANCE = IntentClassifierService()
    return _INSTANCE


def get_evaluasi_model() -> dict:
    return get_classifier().evaluasi