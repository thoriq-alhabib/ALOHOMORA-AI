from flask import Flask, jsonify, render_template, request
from modules import data_loader, jadwal_ga, pakar_fuzzy, rute_astar
from modules.agen import _SESSIONS, jawab_pesan
from modules.intent_classifier import get_classifier, get_evaluasi_model

app = Flask(__name__)

# Inisialisasi model intent (SVM + Neural Net) saat server mulai
get_classifier()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    pesan = (data.get("message") or "").strip()
    session_id = (data.get("session_id") or "default").strip()
    if not pesan:
        return jsonify({"reply": "Silakan ketik pertanyaan terlebih dahulu.", "intent": "empty"}), 400
    hasil = jawab_pesan(pesan, session_id=session_id)
    return jsonify(hasil)


@app.route("/reset", methods=["POST"])
def reset():
    data = request.get_json(silent=True) or {}
    session_id = (data.get("session_id") or "default").strip()
    _SESSIONS.pop(session_id, None)
    return jsonify({"ok": True})


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({
        "aplikasi": "ALOHOMORA AI - SDT16016 UPGRISBA",
        "agen": "Goal-Based Agent",
        "data_files": data_loader.get_status_data(),
        "intent_model": get_evaluasi_model(),
    })


@app.route("/api/evaluasi", methods=["GET"])
def api_evaluasi():
    return jsonify({
        "intent_classifier": get_evaluasi_model(),
        "rute_demo": rute_astar.cari_rute_lengkap("gerbang", "lab_sains_data_1"),
        "fuzzy_antrean": pakar_fuzzy.evaluasi_semua_antrean(data_loader.get_antrean()),
        "ga_bimbingan": jadwal_ga.optimasi_jadwal_bimbingan(jumlah_sesi=4),
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)