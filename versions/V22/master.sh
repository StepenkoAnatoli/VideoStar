set -eu
python film.py LumenPlus
python film.py LumenPlus clean
python audit.py Final-V22.mp4 Clean-V22.mp4
python stability.py Final-V22.mp4 Clean-V22.mp4
python hear.py Final-V22.mp4
