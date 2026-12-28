# Grava content/*.txt em assets/audio/*.mp3 (voz pt-BR-AntonioNeural). Só refaz o texto que mudou.
import asyncio, hashlib, json, pathlib
import edge_tts

VOZ = "pt-BR-AntonioNeural"
SAIDA = pathlib.Path("assets/audio")

async def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    mf = SAIDA / ".manifest.json"
    manifesto = json.loads(mf.read_text()) if mf.exists() else {}
    for txt in sorted(pathlib.Path("content").glob("*.txt")):
        texto = txt.read_text(encoding="utf-8").strip()
        chave = hashlib.sha256((VOZ + "\n" + texto).encode()).hexdigest()
        mp3 = SAIDA / (txt.stem + ".mp3")
        if manifesto.get(txt.stem) == chave and mp3.exists():
            continue
        await edge_tts.Communicate(texto, VOZ).save(str(mp3))
        manifesto[txt.stem] = chave
        mf.write_text(json.dumps(manifesto, indent=1, sort_keys=True))
        print("gravado", mp3)

asyncio.run(main())
