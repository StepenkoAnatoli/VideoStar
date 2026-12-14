set -eu
python V16/film.py "$1"
check(){
 python V12/src/quality.py "V16/$1-V16.mp4" --source V12/source.json > "V16/$1.json"
 python V16/sample.py "$1"
}
check "$1"
if [ "$1" = Final ];then check Clean;fi
