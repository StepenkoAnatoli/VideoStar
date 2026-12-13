import json,hashlib,sys
from pathlib import Path
def read(k):return json.loads(Path(k+'.json').read_text())
def verify(geo,scene,movie,winner):
    issues=[]
    if geo['travel_x']<.1 or geo['moving']<10 or scene['thick']<.87*scene['meshes'] or scene['reopen_error']>.0002 or scene['meshes']!=geo['mesh_count']:issues.append('3D evidence')
    if geo['clip_frames'] or geo['min_width']<(.535 if winner else .42):issues.append('price crop')
    if any(max(map(abs,p))>.25 for p in geo['support_mm'].values()) or max(geo['slip_mm'].values())>.25:issues.append('contact')
    if movie['video']!=[1080,1920,'24/1','360','yuv420p','bt709'] or movie['audio'][:2]!=['48000',2] or abs(float(movie['audio'][2])-15)>.05:issues.append('delivery')
    if float(movie['measured']['input_tp'])>-1 or abs(float(movie['measured']['input_i'])+16)>2:issues.append('audio')
    if any(x['flags']['still_pairs']>5 or len(x['flags']['flat'])>=6 or len(x['flags']['bright'])>=6 for x in movie['shots']):issues.append('image')
    if winner and (scene['bones']<13 or len(movie['shots'])!=7):issues.append('performance')
    return issues
def validate():
    results={}
    for n in ['Watch','Rain','Islands','Final','Clean']:
        winner=n in ['Final','Clean']
        source='IslandsPlus' if winner else n
        geo=read(source+'-geometry');scene=read(source+'-scene');movie=read(n+'-V18')
        issues=verify(geo,scene,movie,winner)
        assert movie['sha256']==hashlib.sha256(Path(n+'-V18.mp4').read_bytes()).hexdigest()
        results[n]=dict(issues=issues,attention_frames=sorted(set(geo['step_review']+[i for x in movie['shots'] for i in x['flags']['jump']])),lufs=movie['measured']['input_i'],peak=movie['measured']['input_tp'],width=geo['min_width'])
    Path('gate.json').write_text(json.dumps(results,indent=2))
    print(results)
    assert not any(r['issues'] for r in results.values())
    assert read('Signal-scene')['frames']==read('temporal')['Signal']['frames']==24
if __name__=='__main__':validate()
