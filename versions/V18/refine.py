"""Apply one bounded response to measured insert size and repeated staging."""
from pathlib import Path
import json,subprocess as sp
from metrics import measure
def repair():
    before=measure('Islands')
    assert not before['clip_frames']
    lens=min(92,round(77*.565/before['min_width'],2))
    Path('work/direct.json').write_text(json.dumps({'lens':lens,'old':77,'goal':.565}))
    sp.run(['bash','prepare.sh','IslandsPlus'],check=True)
    after=measure('IslandsPlus')
    assert not after['clip_frames'] and .535<after['min_width']<.72,after
    assert max(abs(y) for r in after['support_mm'].values() for y in r)<.25
    sp.run(['python','grade.py','IslandsPlus'],check=True)
    sp.run(['python','score.py','IslandsPlus'],check=True)
if __name__=='__main__':repair()
