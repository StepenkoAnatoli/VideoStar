set -eu
python temporal.py
python film.py StarPlus
python film.py StarPlus clean
python audit.py Final-V21.mp4 Clean-V21.mp4
python stability.py Final-V21.mp4 Clean-V21.mp4
python hear.py Final-V21.mp4
python comparison.py
