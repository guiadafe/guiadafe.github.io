import asyncio,json,edge_tts
S=json.load(open('amostra/tio.json'))['trechos']
async def um(i,t,r,p,v,_):
    await edge_tts.Communicate(t,'pt-BR-AntonioNeural',rate=f'{r:+d}%',pitch=f'{p:+d}Hz',volume=f'{v:+d}%').save(f'amostra/{i:02d}.mp3')
async def main():
    for i,s in enumerate(S): await asyncio.wait_for(um(i,*s),180)
asyncio.run(main())
