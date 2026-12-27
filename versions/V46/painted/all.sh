export PLAYWRIGHT_PATH=$(npm root -g)/playwright
for s in ${@:-s01 s02 s03 s04 s05 s06 s07 s08 s09 s10}; do node render.mjs --scene scene/$s.json --out out/$s.tmp.mp4 > out/$s.log 2>&1; mv out/$s.tmp.mp4 out/$s.mp4; echo $s $(grep -o 'flashCheck.*' out/$s.log); done
