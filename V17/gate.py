"""Release checks. A candidate may carry warnings into a repair pass."""
from pathlib import Path
import json,sys,hashlib
def read(k):return json.loads(Path(k+'.json').read_text())
def check(scene,geo,movie,final=False):
    problems=[]
    if scene['reopen_error']>.0002 or scene['thick']<50 or scene['thick']<.85*scene['meshes'] or scene['meshes']!=geo['mesh_count']:problems.append('missing volume or scene mismatch')
    if geo['camera_travel']<.25 or geo['moving_meshes']<4 or scene['lights']<2:problems.append('missing spatial animation')
    if geo['unsupported']:problems.append('support gap')
    if final and (scene['bones']<8 or geo['label'][2]<.535 or geo['label'][0]<.08 or geo['label'][1]>.92):problems.append('performance or insert')
    if movie['video']!=[1080,1920,'24/1','360','yuv420p','bt709'] or movie['audio'][:2]!=['48000',2] or abs(float(movie['audio'][2])-15)>.05:problems.append('delivery')
    if float(movie['measured']['input_tp'])>-1 or abs(float(movie['measured']['input_i'])+16)>2:problems.append('sound')
    if any(s['flags']['still_pairs']>5 or s['flags']['flat'] or s['flags']['bright'] for s in movie['shots']):problems.append('picture')
    return problems
if __name__=='__main__':
    records={}
    for key in ['Factory','Pip','Vault','Final','Clean']:
        n='PipPlus' if key in ['Final','Clean'] else key
        movie=read(key+'-V17');source=Path(key+'-V17.mp4')
        assert movie['sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
        issues=check(read(n+'-scene'),read(n+'-geometry'),movie,n=='PipPlus')
        records[key]={'issues':issues,'inspect_events':[i for s in movie['shots'] for i in s['flags']['jump']]}
    print(records)
    Path('gate.json').write_text(json.dumps(records,indent=2))
    assert all(not v['issues'] for k,v in records.items() if k!='Pip')
