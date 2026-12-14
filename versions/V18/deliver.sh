set -eu
python plates.py IslandsPlus
python temporal.py
python insert.py
python film.py IslandsPlus
python film.py IslandsPlus clean
python audit.py Final-V18.mp4 Clean-V18.mp4
