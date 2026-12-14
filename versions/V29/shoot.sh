set -eu
mkdir -p "$2"
python printstock.py "$1" "$2"
blender -b -t 9 --factory-startup --python-exit-code 1 -P stage.py -- "$1" "$3" "$4" "$5" "$6" "$2" "$1.json" "${@:7}" > "$2/run.log" 2>&1 || { tail -25 "$2/run.log"; exit 1; }
