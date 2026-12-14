"""Compare normalized decoded samples with the stored V21 benchmark."""
from pathlib import Path
import json
def summarize(p):
    r=json.loads(p.read_text())
    shots=r['shots']
    pairs=[s['range'][1]-s['range'][0] for s in shots]
    return {'size':r['video'][:2],'frames':r['frames'],'shots':len(shots),
            'still_pairs':sum(s['flags']['still_pairs'] for s in shots),
            'within_shot_motion':round(sum(n*s['mean_motion'] for n,s in zip(pairs,shots))/sum(pairs),2),
            'lowest_shot_contrast':min(s['min_contrast'] for s in shots),
            'LUFS':float(r['measured']['input_i']),'dBTP':float(r['measured']['input_tp'])}
if __name__=='__main__':
    paths=[Path('Final-V21.json')]+[Path(f'{k}-V22.json') for k in ('Moon','Coral','Lumen','Seconds','Final','Clean')]
    result={p.stem:summarize(p) for p in paths}
    Path('comparison.json').write_text(json.dumps(result,indent=2))
