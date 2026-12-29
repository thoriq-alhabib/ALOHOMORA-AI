import json
from modules import data_loader, jadwal_ga, pakar_fuzzy, rute_astar
from modules.intent_classifier import get_evaluasi_model

hasil = {
    "intent_svm_vs_nn": get_evaluasi_model(),
    "rute_astar_vs_bfs_vs_greedy": rute_astar.cari_rute_lengkap("gerbang", "lab_sains_data_1"),
    "fuzzy_antrean": pakar_fuzzy.evaluasi_semua_antrean(data_loader.get_antrean()),
    "ga_bimbingan_4_sesi": jadwal_ga.optimasi_jadwal_bimbingan(jumlah_sesi=4),
}

print(json.dumps(hasil, indent=2, ensure_ascii=False))
