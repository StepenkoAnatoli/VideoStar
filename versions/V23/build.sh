#!/bin/bash
set -eu
cd "$(dirname "$0")"
if test -d work;then echo "Build in a fresh copy to protect existing outputs";exit 1;fi
export OPENBLAS_NUM_THREADS=1
python models.py
python voices.py Encore Deep Glaze EncorePlus
python score.py Encore Deep Glaze EncorePlus
for n in Deep Glaze Encore EncorePlus;do
    bash proof.sh "$n"
    bash check.sh "$n"
    if test "$n" != EncorePlus;then
        bash draft.sh "$n"
        python verify.py "$n"
    fi
done
python -m unittest test_studio
python audition.py
bash render.sh EncorePlus
blender -b work/EncorePlus/EncorePlus.blend -t 5 --python-exit-code 1 -P sequence.py
python composite.py
bash deliver.sh
python proof_reel.py
python guide.py
