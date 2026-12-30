# upright (Heins and Schoellig, "Keep It Upright: Model Predictive Control for Nonprehensile Object
# Transportation With Obstacle Avoidance on a Mobile Manipulator", RA-L 2023) on ROS 1 Noetic, CPU only, headless.
#
# This image does not hold the code of the current main: it fetches the tag of the paper, heins-ral23-submission
# (June 2023), and the commits of the OCS2 fork, mobile_manipulation_central, universal_robot and pyb_utils that were
# current at that date (mobile_manipulation_central: 5 May 2023, the last commit before it renamed the tray transform
# that the tag uses). The build context is only this folder.
#
# Build, from the root of the repository:   docker build -t upright-ral23 docker/ral23
# Demo:    docker run --rm upright-ral23
#          keep the results: add  -v <out>:/out -e UPRIGHT_OUT=/out   (<out> writable by uid 1000)
#
# Known limit: configurations with dynamic obstacles (sudden_obstacle, projectile) do not work with the Pinocchio 3 of
# today's apt, whose appendModel() orders the joints differently from Pinocchio 2.x; the default demo has none
# (tests and a remedy: "Test of this branch" in REPLICATION_LOG.md).
FROM ros:noetic-ros-base-focal

ENV DEBIAN_FRONTEND=noninteractive

# The image's ROS apt source (snapshots.ros.org) answers 403: use packages.ros.org with the current ROS key.
RUN rm -f /etc/apt/sources.list.d/ros1-snapshots.list \
    && apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
       -o /usr/share/keyrings/ros-archive-keyring.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros/ubuntu focal main" \
       > /etc/apt/sources.list.d/ros1-latest.list \
    && apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake git pkg-config python3-pip python3-catkin-tools libgtest-dev \
        libeigen3-dev libboost-all-dev libglpk-dev libgmp-dev liburdfdom-dev liboctomap-dev libassimp-dev \
        ros-noetic-eigenpy ros-noetic-hpp-fcl ros-noetic-pinocchio ros-noetic-pybind11-catkin \
        ros-noetic-cmake-modules ros-noetic-tf ros-noetic-urdf ros-noetic-kdl-parser ros-noetic-xacro \
        ros-noetic-robot-state-publisher ros-noetic-visualization-msgs ros-noetic-geometry-msgs \
        ros-noetic-sensor-msgs ros-noetic-interactive-markers ros-noetic-actionlib \
        ros-noetic-controller-manager-msgs ros-noetic-control-msgs ros-noetic-trajectory-msgs \
    && rm -rf /var/lib/apt/lists/*

# pyb_utils brings the desktop build of OpenCV, which needs libGL: replaced by the headless one
RUN python3 -m pip install --no-cache-dir "pip==23.1.2" \
    && python3 -m pip install --no-cache-dir \
        "numpy==1.24.3" "scipy==1.10.1" "matplotlib==3.7.1" "pybullet==3.2.5" "spatialmath-python==1.1.5" \
        "ipython==8.12.2" "pytest==7.3.1" \
        "git+https://github.com/adamheins/pyb_utils@0f30b9d#egg=pyb_utils" \
    && python3 -m pip uninstall -y opencv-python \
    && python3 -m pip install --no-cache-dir --no-deps "opencv-python-headless==4.7.0.72"

RUN useradd -m -u 1000 upright && mkdir -p /out && chown upright:upright /out
USER upright
WORKDIR /home/upright/catkin_ws

ARG OCS2_REF=2365c2aa18c31ecf7e7d40f55df6cfd69991cd6a
ARG MMC_REF=978f6e62888e47eedf91d5b4914566dd4242e619
ARG UR_REF=6507bb6756d0065d49b76230ff55f875f099a827
RUN set -e; \
    get() { git init -q "src/$1" && git -C "src/$1" fetch -q --depth 1 "$2" "$3" && git -C "src/$1" checkout -q FETCH_HEAD; }; \
    get ocs2 https://github.com/utiasDSL/ocs2 "$OCS2_REF"; \
    get mobile_manipulation_central https://github.com/utiasDSL/mobile_manipulation_central "$MMC_REF"; \
    get universal_robot https://github.com/ros-industrial/universal_robot "$UR_REF"; \
    rm -rf src/mobile_manipulation_central/docs

# OCS2 packages needed by upright_control only, in two layers; two jobs.
ENV MAKEFLAGS=-j2
RUN . /opt/ros/noetic/setup.sh \
    && catkin config --init --extend /opt/ros/noetic --cmake-args -DCMAKE_BUILD_TYPE=RelWithDebInfo \
        -DPYTHON_EXECUTABLE=/usr/bin/python3 -DBUILD_TESTING=OFF \
    && catkin build --no-status -p1 -j2 ocs2_ddp ocs2_sqp
# Pinocchio 3 of today's apt needs two more includes: the authors' own fix of July 2025 (f9fcba24, branch upright)
RUN d=src/ocs2/ocs2_pinocchio/ocs2_self_collision \
    && sed -i 's|^#include <pinocchio/multibody/fcl.hpp>|&\n#include <pinocchio/multibody/geometry.hpp>|' \
        $d/include/ocs2_self_collision/PinocchioGeometryInterface.h \
    && sed -i 's|^#include <pinocchio/algorithm/geometry.hpp>|&\n#include <pinocchio/collision/distance.hpp>|' \
        $d/src/PinocchioGeometryInterface.cpp
RUN catkin build --no-status -p1 -j2 ocs2_python_interface ocs2_self_collision_visualization \
        mobile_manipulation_central ur_description

ARG UPRIGHT_REF=de9c741a67580e46a1b1a94444d44c3979aa2552
RUN set -e; git init -q src/upright; cd src/upright; \
    git fetch -q --depth 1 https://github.com/utiasDSL/upright "$UPRIGHT_REF"; git checkout -q FETCH_HEAD
RUN catkin build --no-status -p1 -j2 upright_core upright_control upright_sim upright_cmd upright_assets

COPY run_demo.sh run_sim.py evaluate.py paper_fig5_fig6.csv /home/upright/demo/
# mobile_manipulation_central wants this variable at import time; Matplotlib without display
ENV MOBILE_MANIPULATION_CENTRAL_BAG_DIR=/tmp MPLBACKEND=Agg PYTHONUNBUFFERED=1
WORKDIR /home/upright/demo
CMD ["./run_demo.sh"]
