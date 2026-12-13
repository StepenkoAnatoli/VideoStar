set -eu
export LP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
jobs=4
for ((i=0;i<jobs;i++)); do
 python render.py "$i" "$jobs" &
 pids[i]=$!
done
for pid in "${pids[@]}"; do wait "$pid"; done
