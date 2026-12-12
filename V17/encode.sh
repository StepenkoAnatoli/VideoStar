set -eu
for n in "$@"; do
  until test -s work/$n/plates/359.jpg; do sleep 3; done
  python film.py "$n"
  if [ "$n" = PipPlus ]; then python film.py "$n" clean; fi
done
