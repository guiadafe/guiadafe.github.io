# Grava guia/*.txt em assets/guia/*.mp3 (voz Antonio, pausas curtas "C"). Retoma de onde parou.
# Uso: python scripts/gravar_guia.py LOTE TOTAL_DE_LOTES
import asyncio, hashlib, json, pathlib, subprocess, sys, time
import edge_tts
import numpy as np
from generate_audio import VOZ, partes

SR, VIRGULA, PONTO = 24000, 0.11, 0.38
SAIDA = pathlib.Path("assets/guia")
MARCAS = SAIDA / "marcas"
TEMPOS = SAIDA / "tempos"  # [início_ms, fim_ms, palavra falada], já com as pausas encurtadas
INICIO = time.time()

async def falar(texto):
    audio, palavras = b"", []
    async for m in edge_tts.Communicate(texto, VOZ, boundary="WordBoundary").stream():
        if m["type"] == "audio":
            audio += m["data"]
        elif m["type"] == "WordBoundary":
            palavras.append((m["offset"] / 1e7, (m["offset"] + m["duration"]) / 1e7, m["text"]))
    if not palavras:
        raise RuntimeError("sem tempos")
    return audio, palavras

def pcm(mp3):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", "-", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       input=mp3, capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)

def encurtar(x):
    idx = np.flatnonzero(np.abs(x) >= 0.01)
    out, ant, cortes = [], 0, []
    for i in np.flatnonzero(np.diff(idx) > 0.12 * SR):
        a, b = idx[i] + 1, idx[i + 1]
        alvo = int(SR * (PONTO if b - a > 0.6 * SR else VIRGULA))
        if b - a > alvo:
            out.append(x[ant:a + alvo // 2])
            ant = b - (alvo - alvo // 2)
            cortes.append((a + alvo // 2, ant))
    return np.concatenate(out + [x[ant:]]), cortes

def novo_tempo(seg, cortes):
    i = seg * SR
    return round((i - sum(min(i, b) - a for a, b in cortes if a < i)) / SR * 1000)

def salvar(x, destino):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-b:a", "32k", str(destino)], input=x.astype(np.float32).tobytes(), check=True)

def git(*args):
    return subprocess.run(["git", *args]).returncode

def guardar():
    git("add", str(SAIDA))
    if git("diff", "--cached", "--quiet") == 0:
        return
    git("commit", "-qm", "Áudio do Guia gravado")
    for n in range(10):
        if git("pull", "-q", "--rebase") == 0 and git("push", "-q") == 0:
            return
        time.sleep(10 + n * 5)
    raise SystemExit("não consegui guardar")

async def main(lote, total):
    MARCAS.mkdir(parents=True, exist_ok=True)
    TEMPOS.mkdir(exist_ok=True)
    falhas, ultimo = [], time.time()
    fim = {"cap06", "cap07", "cap08", "cap19", "cap21", "cap22", "cap23"}  # texto ainda pode mudar: gravar por último
    for txt in sorted(sorted(pathlib.Path("guia").glob("*.txt"))[lote::total], key=lambda p: p.name[:5] in fim):
        texto = txt.read_text(encoding="utf-8").strip()
        chave = hashlib.sha256((VOZ + "C2\n" + texto).encode()).hexdigest()
        mp3, marca = SAIDA / (txt.stem + ".mp3"), MARCAS / txt.stem
        if mp3.exists() and marca.exists() and marca.read_text() == chave:
            continue
        if time.time() - INICIO > 5 * 3600:
            falhas.append("(tempo esgotado)")
            break
        audio, palavras, antes = [], [], 0.0
        for parte in partes(texto):
            for tentativa in range(6):
                try:
                    som, novas = await asyncio.wait_for(falar(parte), 180)
                    x = pcm(som)
                    audio.append(x)
                    palavras += [(a + antes, b + antes, w) for a, b, w in novas]
                    antes += len(x) / SR
                    break
                except Exception as e:
                    print("falhou", txt.stem, type(e).__name__, flush=True)
                    await asyncio.sleep(5 * (tentativa + 1))
            else:
                falhas.append(txt.stem)
                break
        else:
            curto, cortes = encurtar(np.concatenate(audio))
            salvar(curto, mp3)
            (TEMPOS / (txt.stem + ".json")).write_text(json.dumps(
                [[novo_tempo(a, cortes), novo_tempo(b, cortes), w] for a, b, w in palavras],
                ensure_ascii=False, separators=(",", ":")))
            marca.write_text(chave)
            print("gravado", txt.stem, flush=True)
        if time.time() - ultimo > 900:
            guardar()
            ultimo = time.time()
    guardar()
    if falhas:
        raise SystemExit("sem áudio: " + " ".join(falhas))

asyncio.run(main(int(sys.argv[1]), int(sys.argv[2])))
