# Grava content/*.txt em assets/audio/*.mp3 (voz pt-BR-AntonioNeural). Só refaz o texto que mudou.
import asyncio, hashlib, json, pathlib
import edge_tts

VOZ = "pt-BR-AntonioNeural"
SAIDA = pathlib.Path("assets/audio")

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
        for tentativa in range(6):
            try:
                await edge_tts.Communicate(texto, VOZ).save(str(mp3))
                break
            except Exception as e:
                print("falhou", txt.stem, type(e).__name__)
                await asyncio.sleep(5 * (tentativa + 1))
        else:
            mp3.unlink(missing_ok=True)
            falhas.append(txt.stem)
            continue
        manifesto[txt.stem] = chave
        mf.write_text(json.dumps(manifesto, indent=1, sort_keys=True))
        print("gravado", mp3)
    if falhas:
        raise SystemExit("sem áudio: " + " ".join(falhas))

asyncio.run(main())
