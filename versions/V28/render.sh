set -eu
python display.py
g++ -O3 -fopenmp -shared -fPIC clean.cpp -o clean.so
bash shot.sh pocket 900 6 1 36 shots save
python finish.py shots 1 36
for i in 37 38 39 40 41; do
    bash shot.sh pocket 1200 10 "$i" "$i" "angle$i"
    python finish.py "angle$i" "$i" "$i"
    cp angle$i/clean/*.png shots/clean/
done
