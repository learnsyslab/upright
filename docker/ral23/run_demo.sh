#!/bin/bash
# Sec. VII of the RA-L 2023 paper: the authors' simulation configurations, then the comparison with Fig. 5 and 6.
# Environment: UPRIGHT_OUT (results directory, default a fresh temporary one)
#              UPRIGHT_CONFIGS (other configurations, relative to upright_cmd/config: table only, no verdict)
#              UPRIGHT_LIMIT (time limit of one simulation in seconds, default 1200)
source /home/upright/catkin_ws/devel/setup.bash
# upright_cmd imports the Python part of upright_ros_interface, whose C++ nodes (real robot) are not built
# (Pinocchio's Python module is outside the default path of ROS, see the README of mobile_manipulation_central)
export PYTHONPATH="/home/upright/catkin_ws/src/upright/upright_ros_interface/src:/opt/ros/noetic/lib/python3.8/site-packages:$PYTHONPATH"
OUT=${UPRIGHT_OUT:-$(mktemp -d)}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
SIM=ral23/simulations
DEFAULT="$SIM/none $SIM/upward $SIM/full $SIM/robust $SIM/full_with_fixture $SIM/robust_with_fixture"
DEFAULT="$DEFAULT $SIM/wedge/robust_with_wedge $SIM/wedge/frictionless_with_wedge"
mkdir -p "$OUT"
for config in ${UPRIGHT_CONFIGS:-$DEFAULT}; do
    name=$(basename "$config")
    mkdir -p "$OUT/$name"
    echo "[demo] $(date +%T) load $(cut -d' ' -f1-3 /proc/loadavg)  $config"
    timeout "${UPRIGHT_LIMIT:-1200}" python3 "$HERE/run_sim.py" "$config" --out "$OUT/$name" > "$OUT/$name/run.log" 2>&1
    echo "[demo] exit code $?: $(grep -a -E '^\[run_sim\]' "$OUT/$name/run.log" | tail -1)"
done
if [ -n "$UPRIGHT_CONFIGS" ]; then
    exec python3 "$HERE/evaluate.py" "$OUT" --summary-only
fi
CONFIG_DIR=$(rospack find upright_cmd)
python3 "$CONFIG_DIR/scripts/tools/compute_minimum_mu.py" --config "$CONFIG_DIR/config/$SIM/wedge/robust_with_wedge.yaml" \
    > "$OUT/minimum_mu.txt" 2>&1
exec python3 "$HERE/evaluate.py" "$OUT"
