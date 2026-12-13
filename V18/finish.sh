set -eu
for n in "$@"; do
  until test -s "work/$n/plates/359.jpg"; do sleep 5; done
  sleep 1
  python film.py "$n"
  python audit.py "$n-V18.mp4"
done
