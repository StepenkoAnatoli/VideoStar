set -eu
python plates.py GlowPlus
python temporal.py
bash finish.sh GlowPlus
