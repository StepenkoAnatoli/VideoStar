set -eu
python temporal.py
bash finish.sh WishPlus
python verify.py WishPlus
