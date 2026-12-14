set -eu
python film.py EncorePlus
python film.py EncorePlus clean
python audit.py Final-V23.mp4 Clean-V23.mp4
python stability.py Final-V23.mp4 Clean-V23.mp4
python verify.py EncorePlus
python hear.py Final-V23.mp4
python comparison.py
