"""Conversor local de links (YouTube, Instagram, Facebook, X/Twitter) para MP3/MP4.

Roda no PC e é usado pelo celular na mesma rede Wi-Fi.
"""
import os
import shutil
import socket
import subprocess
import threading
import time
import uuid
from urllib.parse import urlparse

import yt_dlp
from flask import Flask, abort, jsonify, request, send_file, send_from_directory

BASE = os.path.dirname(os.path.abspath(__file__))
PASTA_TMP = os.path.join(BASE, "downloads")
PORTA = 5000
VALIDADE_SEG = 60 * 60  # arquivos somem depois de 1 hora

DOMINIOS = (
    "youtube.com", "youtu.be", "music.youtube.com",
    "instagram.com",
    "facebook.com", "fb.watch", "fb.com",
    "twitter.com", "x.com",
)

FFMPEG = shutil.which("ffmpeg")

app = Flask(__name__, static_folder=os.path.join(BASE, "static"))
tarefas = {}
trava = threading.Lock()


def link_permitido(url: str) -> bool:
    try:
        p = urlparse(url.strip())
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    host = p.hostname.lower()
    return any(host == d or host.endswith("." + d) for d in DOMINIOS)


def atualizar(tid, **campos):
    with trava:
        tarefas[tid].update(campos)


def baixar(tid, url, formato):
    pasta = os.path.join(PASTA_TMP, tid)
    os.makedirs(pasta, exist_ok=True)

    def progresso(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            pct = int(d.get("downloaded_bytes", 0) * 100 / total) if total else 0
            atualizar(tid, etapa="Baixando", progresso=min(pct, 99))
        elif d["status"] == "finished":
            atualizar(tid, etapa="Convertendo", progresso=99)

    opcoes = {
        "outtmpl": os.path.join(pasta, "%(title).80B.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": False,
        "windowsfilenames": True,
        "progress_hooks": [progresso],
    }
    if FFMPEG:
        opcoes["ffmpeg_location"] = FFMPEG

    if formato == "mp3":
        opcoes["format"] = "bestaudio/best"
        opcoes["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
            {"key": "FFmpegMetadata"},
        ]
    else:
        # Prefere H.264 + AAC para tocar em qualquer celular
        opcoes["format"] = (
            "bv*[vcodec^=avc1][height<=1080]+ba[acodec^=mp4a]/"
            "bv*[height<=1080]+ba/b[ext=mp4]/b"
        )
        opcoes["merge_output_format"] = "mp4"
        opcoes["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}]

    try:
        with yt_dlp.YoutubeDL(opcoes) as ydl:
            info = ydl.extract_info(url, download=True)
            titulo = info.get("title") or "arquivo"
        arquivos = [f for f in os.listdir(pasta) if f.lower().endswith("." + formato)]
        if not arquivos:
            raise RuntimeError("A conversão não gerou o arquivo.")
        atualizar(tid, estado="pronto", etapa="Pronto", progresso=100,
                  titulo=titulo, arquivo=os.path.join(pasta, arquivos[0]),
                  nome=arquivos[0])
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        if "login" in msg.lower() or "private" in msg.lower():
            msg = "Esse post é privado ou precisa de login."
        elif "Unsupported URL" in msg:
            msg = "Não encontrei vídeo nesse link."
        else:
            msg = msg.replace("ERROR: ", "")[:200]
        atualizar(tid, estado="erro", etapa="Erro", erro=msg)
        shutil.rmtree(pasta, ignore_errors=True)


def faxina():
    while True:
        time.sleep(300)
        agora = time.time()
        with trava:
            velhas = [t for t, d in tarefas.items() if agora - d["criado"] > VALIDADE_SEG]
            for t in velhas:
                tarefas.pop(t, None)
        for t in velhas:
            shutil.rmtree(os.path.join(PASTA_TMP, t), ignore_errors=True)


@app.get("/")
def inicio():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/manifest.json")
def manifesto():
    return send_from_directory(app.static_folder, "manifest.json")


@app.get("/icone.svg")
def icone():
    return send_from_directory(app.static_folder, "icone.svg")


@app.post("/api/baixar")
def api_baixar():
    dados = request.get_json(silent=True) or {}
    url = str(dados.get("url", "")).strip()
    formato = dados.get("formato")
    if formato not in ("mp3", "mp4"):
        return jsonify(erro="Formato inválido."), 400
    if len(url) > 2000 or not link_permitido(url):
        return jsonify(erro="Use um link do YouTube, Instagram, Facebook ou X/Twitter."), 400
    tid = uuid.uuid4().hex
    with trava:
        tarefas[tid] = {"estado": "rodando", "etapa": "Começando", "progresso": 0,
                        "criado": time.time(), "formato": formato}
    threading.Thread(target=baixar, args=(tid, url, formato), daemon=True).start()
    return jsonify(id=tid)


@app.get("/api/status/<tid>")
def api_status(tid):
    with trava:
        t = tarefas.get(tid)
        if not t:
            abort(404)
        return jsonify({k: t.get(k) for k in ("estado", "etapa", "progresso", "titulo", "erro", "nome")})


@app.get("/api/arquivo/<tid>")
def api_arquivo(tid):
    with trava:
        t = tarefas.get(tid)
    if not t or t.get("estado") != "pronto":
        abort(404)
    return send_file(t["arquivo"], as_attachment=True, download_name=t["nome"])


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def ip_tailscale():
    exe = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    if not os.path.exists(exe):
        return None
    try:
        saida = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, timeout=5)
        return saida.stdout.strip().splitlines()[0] if saida.returncode == 0 and saida.stdout.strip() else None
    except (OSError, subprocess.SubprocessError):
        return None


if __name__ == "__main__":
    shutil.rmtree(PASTA_TMP, ignore_errors=True)
    os.makedirs(PASTA_TMP, exist_ok=True)
    threading.Thread(target=faxina, daemon=True).start()
    if not FFMPEG:
        print("AVISO: ffmpeg não encontrado, a conversão para MP3 não vai funcionar.")
    print("\n  Conversor ligado!")
    print(f"  Em casa (mesmo Wi-Fi):        http://{ip_local()}:{PORTA}")
    ts = ip_tailscale()
    if ts:
        print(f"  Fora de casa (Tailscale):     http://{ts}:{PORTA}")
    else:
        print("  Fora de casa: instale o Tailscale no PC e no celular (veja o README).")
    print("  Para desligar, feche esta janela.\n")
    from waitress import serve  # servidor estável para uso contínuo
    serve(app, host="0.0.0.0", port=PORTA, threads=8)
