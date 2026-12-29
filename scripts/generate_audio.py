# Grava content/*.txt em assets/audio/*.mp3 (voz pt-BR-AntonioNeural). Só refaz o texto que mudou.
import asyncio, hashlib, json, pathlib
import edge_tts

VOZ = "pt-BR-AntonioNeural"
SAIDA = pathlib.Path("assets/audio")

def partes(texto, maximo=3000):
    """Pedaços curtos, para um tropeço do serviço não travar o texto inteiro."""
    out = [""]
    for linha in texto.split("\n"):
        if out[-1] and len(out[-1]) + len(linha) > maximo:
            out.append("")
        out[-1] += linha + "\n"
    return [p for p in out if p.strip()]

async def falar(texto):
    audio = b""
    async for m in edge_tts.Communicate(texto, VOZ).stream():
        if m["type"] == "audio":
            audio += m["data"]
    return audio

async def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    mf = SAIDA / ".manifest.json"
    manifesto = json.loads(mf.read_text()) if mf.exists() else {}
    falhas = []
    for txt in sorted(pathlib.Path("content").glob("*.txt")):
        texto = txt.read_text(encoding="utf-8").strip()
        chave = hashlib.sha256((VOZ + "\n" + texto).encode()).hexdigest()
        mp3 = SAIDA / (txt.stem + ".mp3")
        if manifesto.get(txt.stem) == chave and mp3.exists():
            continue
        mp3.unlink(missing_ok=True)
        audio = b""
        for n, parte in enumerate(partes(texto)):
            for tentativa in range(6):
                try:
                    audio += await asyncio.wait_for(falar(parte), 180)
                    break
                except Exception as e:
                    print("falhou", txt.stem, n, type(e).__name__, flush=True)
                    await asyncio.sleep(5 * (tentativa + 1))
            else:
                break
        else:
            mp3.write_bytes(audio)
        if not mp3.exists():
            falhas.append(txt.stem)
            continue
        manifesto[txt.stem] = chave
        mf.write_text(json.dumps(manifesto, indent=1, sort_keys=True))
        print("gravado", mp3)
    if falhas:
        raise SystemExit("sem áudio: " + " ".join(falhas))

if __name__ == "__main__":
    asyncio.run(main())
