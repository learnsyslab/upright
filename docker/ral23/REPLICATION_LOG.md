---
venue: RAL
year: 2023
repo: utiasDSL__upright
url: https://github.com/utiasDSL/upright
commit: d11afc1
paper: "Keep It Upright: Model Predictive Control for Nonprehensile Object Transportation With Obstacle Avoidance on a Mobile Manipulator"
languages: Python, C++
ros: ROS 1 Noetic
upstream_docker: none
replication_files: docker/ral23/Dockerfile, docker/ral23/run_demo.sh, docker/ral23/run_sim.py, docker/ral23/evaluate.py, docker/ral23/paper_fig5_fig6.csv
base_image: ros:noetic-ros-base-focal
gpu_required: "no"
data: "none needed: the authors' simulation configurations in the repository; paper curves read from the vector graphics of Fig. 5 and 6 (arXiv 2305.17484v2)"
demo: "the eight simulations of Sec. VII (box with None/Upward/Full/Robust constraints, with and without fixture; wedge) with the authors' mpc_sim.py in PyBullet, headless, compared with Fig. 5, Fig. 6 and the wedge numbers"
run_command: docker build -t upright-ral23 docker/ral23 && docker run --rm --cpus=2 --memory=24g upright-ral23
result: success
result_detail: "tag heins-ral23-submission (de9c741): all six curves of Fig. 6 reproduced (RMS difference <= 0.007 m in distance and <= 0.031 deg in tilt); box dropped with None and Upward, kept with Full and Robust; maximum contact force and ZMP of Fig. 5 within 0.001 N and 0.006 cm; wedge: mu 0.1317 (paper 0.132), final tilt 7.48 deg (paper 7.5), no convergence with mu 0; 29/29 checks, three identical runs. Real-robot results (Fig. 9-14) not checked"
fixes: "tag of the RA-L 2023 paper instead of main; packages.ros.org instead of snapshots.ros.org (403); mobile_manipulation_central pinned to 978f6e6 (later commits rename the tray transform); two includes for Pinocchio 3 in OCS2 (the authors' own fix f9fcba24); wrapper for headless PyBullet, no IPython shell, writable log directory; authors' option recompile_libraries set to true; headless OpenCV; Pinocchio Python path"
image_size: 6.23 GB
build_minutes: 13
work_minutes: 110
date: "2026-12-30"
---

## Summary

The simulation section of the paper (Sec. VII) is reproduced with the authors' code and configurations. The repository
serves two papers; the tag `heins-ral23-submission` (de9c741, 7 June 2023) belongs to this one and is what the image
tests. All six curves of Fig. 6 come out with an RMS difference of at most 7 mm (of 2.24 m) and 0.031 deg (of up to
29 deg). The box is dropped with the None and Upward constraints and stays on the tray with Full and Robust, as in the
paper. The extremes of contact force and zero-moment point (ZMP) in Fig. 5, and the wedge numbers of Sec. VII-B, agree
to the digits given. The pass criterion was written before the first judged run and was not changed: 29 of 29 checks.

The larger part of the paper's experiments is on the real robot (Fig. 9 to 14) and cannot be checked. As an extra, not
part of the verdict, the authors' configurations of Fig. 9 and 10 were run in the simulator.

## Repository

- `upright_core` (contacts, friction cones, C++ and Python), `upright_control` (MPC on OCS2 with HPIPM and CppAD),
  `upright_sim` (PyBullet), `upright_cmd` (configurations and scripts), `upright_ros_interface` (real robot, not built).
- `main` (d11afc1) also holds the code of the second paper (arXiv 2411.07079, tag `heins-ral24-submission`): not the target.
- Commits tested:

| repository | commit | why |
|---|---|---|
| utiasDSL/upright | de9c741 | tag `heins-ral23-submission` |
| utiasDSL/ocs2, branch `upright` | 2365c2aa (4 Feb 2023) | last commit before the date of the tag |
| utiasDSL/mobile_manipulation_central | 978f6e6 (5 May 2023) | last commit that fits the tag, see step 4 |
| ros-industrial/universal_robot | 6507bb67 | last `melodic-devel` commit listed before the tag |
| adamheins/pyb_utils | 0f30b9d | same |

- Simulation time waits for the controller: `mpc_sim.py` steps PyBullet by 1 ms and calls the MPC in the same loop when
  10 ms of simulated time have passed. The paper says the same (Appendix E). In practice 573 policies are computed in
  6 s, 95 per simulated second instead of 100, because the time comparison with floating-point numbers sometimes
  waits one more step.

## Steps

1. Read the paper from its text and from the image of page 5. Fig. 5, 6, 9 and 10 are vector graphics in the PDF, so
   their curves and bars were read from the paths, with the axis ticks as scale.
2. **Pass criterion, written before the first judged run** (in a file that was not changed afterwards): C1, RMS difference to every curve
   of Fig. 6 at most 0.05 m and 1.0 deg; C2, the box is dropped (moves more than 100 mm on the tray) with None and
   Upward only; C3, force and ZMP leave the friction cone and support area with None and Upward only, and their maxima
   are within 0.2 N and 0.3 cm of Fig. 5; C4, (6) gives 0.132 +-0.001, the wedge ends at 7.5 +-0.5 deg within 0.05 m of
   the goal without drop, and the controller with mu = 0 does not converge.
3. Build problems. OCS2 does not configure with `CATKIN_ENABLE_TESTING=OFF` (it calls `catkin_add_gtest`): option
   removed. `ocs2_self_collision`: `error: 'GeometryObject' is not a member of 'pinocchio'` with the Pinocchio 3.3.0 of
   today's apt. The authors fixed it in July 2025 with two includes (f9fcba24); the Dockerfile applies the same two lines.
4. Start problems. `ModuleNotFoundError: pinocchio` (path described in the README of `mobile_manipulation_central`);
   `libGL.so.1` missing (headless OpenCV instead); `The yaml dictionary has no key 'gripped_object_transform'`:
   `mobile_manipulation_central` d1f6852 (7 May 2023) already uses the new name, the tag still has
   `ee_to_tray_transform`. The commit before it works.
5. `docker/ral23/run_sim.py` starts the unchanged `mpc_sim.py`: PyBullet with `DIRECT` instead of `GUI`, no IPython shell at
   the start, log directory instead of the absolute path in the configurations. It ends the process at the last statement (`plt.show()`):
   when `main()` returns, the process ends in a segmentation fault, after all results are saved. Is this also due to
   Pinocchio 3? Not examined.
6. First judged attempt: None and Upward passed, all other runs died with a CppAD assertion (`x.size() == _n`) and a
   segmentation fault. Cause: the configurations have `recompile_libraries: false`, and the libraries in `/tmp/ocs2`
   were those of the previous configuration, with another number of contacts. The option exists to rebuild them at every start; the
   wrapper sets it to `true`. In the same step the evaluation was made stricter: a crash no longer counts as "does not
   converge" for the wedge with mu = 0, only a stop by the solver. The limits of the criterion were not touched.
7. Runs 1 and 2 and a third with the default command: PASS, with
   identical states, inputs and object poses in runs 1 and 2 (the simulation has no noise).
8. The authors' unit tests of `upright_core`: 36 passed.

## Result

```
none: policy update mean 2.29 ms, max 3.96 ms (573 updates)
    ok   C1 distance [m]: RMS difference to Fig. 6 0.0065 (limit 0.05), max 0.0100
    ok   C1 tilt [deg]: RMS difference to Fig. 6 0.0303 (limit 1.0), max 0.0870
    ok   C2 box displacement 2215.0 mm, dropped: True (paper: True)
    ok   C3 inside friction cone: False, inside support area: False (paper: False both)
    ok   C3 max tangential force [N], max |ZMP x|, |y| [cm]: 3.448 (paper 3.447), 5.466 (paper 5.466), 5.949 (paper 5.943)
...
wedge (Sec. VII-B):
    ok   C4 minimum friction coefficients (6): [0.13165177, 0.13165278] (paper 0.132, 0.132)
    ok   C4 mu 0.132: final tilt 7.48 deg (paper 7.5), distance 0.0108 m, object displacements [1.1 1.3] mm
    ok   C4 mu 0: no log, stopped by a solver error or NaN (paper: fails to converge)
[demo] 29 of 29 checks ok
[demo] RESULT: PASS
```

| | None | Upward | Full | Robust | Full, fixture | Robust, fixture |
|---|---|---|---|---|---|---|
| Fig. 6 distance, RMS difference [m] | 0.0065 | 0.0066 | 0.0064 | 0.0043 | 0.0064 | 0.0066 |
| Fig. 6 tilt, RMS difference [deg] | 0.030 | 0.006 | 0.013 | 0.026 | 0.017 | 0.023 |
| max tangential force, ours / paper [N] | 3.448 / 3.447 | 3.376 / 3.376 | 0.962 / 0.962 | 0.089 / 0.088 | - | - |
| max ZMP x, ours / paper [cm] | 5.466 / 5.466 | 4.608 / 4.607 | 1.558 / 1.559 | 0.291 / 0.291 | - | - |
| max ZMP y, ours / paper [cm] | 5.949 / 5.943 | 5.625 / 5.621 | 1.784 / 1.781 | 0.260 / 0.258 | - | - |
| box movement on the tray [mm] | 2215 | 2171 | 0.8 | 0.8 | 1.6 | 1.7 |
| box dropped, ours / paper | yes / yes | yes / yes | no / no | no / no | no / no | no / no |
| policy update, mean of run 1 / run 2 [ms] | 2.29 / - | 2.34 / 2.23 | 4.02 / 3.92 | 3.00 / 2.77 | 6.16 / 5.99 | 2.79 / 3.00 |

Policy updates were timed by the authors' code on 2 cores of an i7-11700KF, host load 1.0 to 1.5. The paper gives no times for
the simulations.

Almost all of the distance difference is a constant 10 mm offset in height between the PyBullet and the Pinocchio model
of the arm, which the authors noted and removed later (df30d33, 5c63432). With the end-effector position from Pinocchio
the RMS difference is 0.0013 to 0.0019 m, about what the simplified lines of the PDF allow.

With mu = 0 for the wedge, HPIPM reaches its limit of 30 iterations after 1.1 s and the script stops. This is not only
the limit: with 200 iterations (own configuration) the run goes on, and ends 1.14 m from the goal with the objects dropped.

### Extra, not judged: configurations of the hardware experiments in the simulator

The paper ran these on the robot (Fig. 9 and 10, three runs each, laptop with a 3 GHz Xeon). Here each ran once in the
authors' simulator, so the object errors are not comparable with the measured ones.

| mean over the three goals | ours Full / Robust [ms] | ratio | paper Full / Robust [ms] | ratio |
|---|---|---|---|---|
| Bottle (4 contacts), free space | 3.58 / 2.91 | 1.23 | 10.5 / 8.2 | 1.28 |
| Arch (16), free space | 13.90 / 4.52 | 3.07 | 33.7 / 12.2 | 2.77 |
| Cups (28), free space | 34.19 / 6.62 | 5.17 | 83.7 / 17.6 | 4.76 |
| Bottle, static obstacles | 4.92 / 3.61 | 1.36 | 13.2 / 10.4 | 1.27 |
| Arch, static obstacles | 17.09 / 5.67 | 3.01 | 40.4 / 15.4 | 2.63 |
| Cups, static obstacles | 39.80 / 8.09 | 4.92 | 94.9 / 19.9 | 4.78 |

- The statement that Robust scales much better with the number of contacts holds. For Cups with Full, 34 ms per update
  would be about 29 updates per second in real time; the simulation waits.
- Free space, 36 runs: with Full and Robust the objects move at most 1.4 mm and are never dropped. None and Upward drop them for goals 1 and 3 with every
  arrangement; for goal 2 Upward never drops them, and None keeps only the Arch (paper: goal 2 is "the notable exception").
- Static obstacles, 18 runs with Full and Robust: nothing dropped; largest movement 29.6 mm (Arch, Full, goal 3).
- Unexpected obstacle (Fig. 12), 5 configurations: **not reproduced in this image**, see below.

## How to reproduce

This branch, from the root of the repository:
```
docker build -t upright-ral23 docker/ral23
docker run --rm --cpus=2 --memory=24g upright-ral23          # about 2 minutes
# keep logs and pictures: mkdir <out> && chmod 777 <out>; add -v <out>:/out -e UPRIGHT_OUT=/out
# other configurations (table, no verdict):
docker run --rm --cpus=2 -e UPRIGHT_CONFIGS="ral23/experiments/freespace/full/full_cups_point1" upright-ral23
```
The setup of the replication, with the same files at the root of the repository and in `docker/`:
```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/utiasDSL__upright.git
cd utiasDSL__upright
docker build --progress=plain -t osrr/utiasdsl__upright:demo .
docker run --rm --cpus=2 --memory=24g osrr/utiasdsl__upright:demo
```
If the host needs it, add `--network=host` to the build and, with an NVIDIA default runtime, `-e NVIDIA_VISIBLE_DEVICES=void` to the run.

## Limitations / notes

- Real-robot results (Fig. 9 to 14) cannot be checked; the projectile configurations were not run.
- **Dynamic obstacles do not work with the Pinocchio of today's apt.** All five `sudden_obstacle` configurations stop at
  0.51 s (30 iterations reached), also the nominal one without a sudden obstacle, and with 200 iterations the arm moves
  to the floor. The cause is the environment, not the authors' code: `appendModel()` of Pinocchio 3.3.0 puts the obstacle joint after the
  robot joints, 2.6.20 puts it before them (both tested with a small model), and the code expects the obstacle first.
  (`system_pinocchio_mapping.h`: "we assume all obstacles go first"). So the controller takes the obstacle position as the base position. See "Test of this branch" for the test with the order corrected. The judged simulations have no dynamic obstacles.
- Force and ZMP of Fig. 5 are not logged by the code and no script for the figure is in the repository.
  `docker/ral23/evaluate.py` computes them from the logged motion with Eq. 1 and 2 of the paper.
- Differences between paper and tag: the wedge configuration has friction 0.3 in the simulator, the paper says 0.2
  (own configuration with 0.2: the same tilt of 7.48 deg, nothing dropped); goal 3 is `[0, -2, 0.25]` in the
  configurations and `[0, 2, 0.25]` in the paper (hardware experiments only).
- Three runs of a deterministic simulation do not add statistical weight. The paper also shows one trajectory per case.
- Builds with 2 jobs, runs with `--cpus=2 --memory=24g`, CPU only, one simulation container at a time (short analysis containers of one core ran beside it).

## Reviewer note (2026-12-30)

- Fig. 6 computed again from the raw logs with separate code: RMS differences 0.0043 to 0.0066 m and 0.006 to 0.030 deg, as above. Runs 1 and 2 have identical states, orientations and object poses.
- **Fig. 5 checked in an independent way.** The evaluator takes the acceleration from the planned states and the arm model. I took it from the measured motion of the end effector in the
  simulator (local polynomial at the true time stamps) with the mass and size of the box. Maximum force and ZMP: None 3.448 N, 5.466 and 5.948 cm; Upward 3.376, 4.609, 5.625; Full 0.963, 1.560, 1.785;
  Robust 0.089, 0.292, 0.261. The largest ratio of tangential to normal force is 0.740, 0.687, 0.179 and 0.021 (friction 0.2; Full uses 90 % of it, 0.18). All agree with the paper.
- The box moves 2.2 m from the tray with None and Upward and at most 1.7 mm in the other cases; the wedge ends at 7.48 deg. The run with zero friction has no log, because the solver stops: this was read in the run log only.
- Page 5 of the paper was read as an image: setting, curves and statements are as described. The tag points to de9c741.
- `success` stands for the simulation section (Sec. VII), which is reproduced completely. The experiments on the real robot are the larger part of the paper and were not checked.

## Test of this branch (2026-12-30)

The files are the same as in the tested branch `osrr-replication`, but in the folder `docker/ral23`, because the
repository serves two papers and the image holds the tag of one of them. The changes are the COPY paths and comments.
All tests: CPU only, 2 cores, one container at a time.

1. **Fresh clone of this branch**, built again (13 minutes, not from the cache) and run with the default command: 29 of 29 checks, PASS, with
   the same values as in "Result" (policy update times differ).
2. **Order of the joints in Pinocchio.** `appendModel()` tested with a small model (robot joints `base`, `arm`; obstacle
   joint `chair`): 2.6.20, 2.6.21 and 2.7.0 give `chair, base, arm`; 3.3.0 (apt) and 3.3.1 give `base, arm, chair`.
   The versions between 2.7.0 and 3.3.0 were not tested. `system_pinocchio_mapping.h` needs the obstacles first; the
   file is the same in the tag and in the current `main`, and the OCS2 fork has no change for this.

   The five `sudden_obstacle` configurations (Bottle, Robust constraints), one run each, in the simulator:

   | code | Pinocchio | result |
   |---|---|---|
   | tag | 3.3.0 (apt) | all five stop with a solver error, also the nominal one without a sudden obstacle |
   | tag, the two models exchanged in `appendModel()` | 3.3.0 (apt) | all five reach the goal; bottle moves 0.3 to 0.7 mm |
   | tag, unchanged | 2.6.20, built from source | all five reach the goal, with exactly the same states as in the row above |

   The two models are exchanged in `controller_interface.cpp` (one call) and in `_append_model` of `robot.py` (two
   calls). With Pinocchio 2.x the original order is the right one. For the test with 2.6.20 the apt package was
   removed, because its headers are found first. When the obstacle appears at 0.5, 1.0, 1.5 and 2.0 s, the bottle is balanced in
   all runs, and the distance constraint is violated for a moment (by 0.03, 0.31, 0.05 and 0.17 m), as the paper also
   says for the robot. These are simulations, not the experiments of Fig. 12, and were not part of the criterion.
   The image of this branch does not contain this change.
3. **Current `main`** (d11afc1, with the current OCS2 fork eeb70c24 and `mobile_manipulation_central` f3cf470), built
   in a separate test image with Pinocchio 3.3.0 of apt:
   - It builds without any change in 10 minutes (without `upright_robust`, whose Python requirement `rigeo` was not installed).
   - `import upright_core` fails with today's `xacrodoc` 2.0.2: it imports `xacro.substitution_args`, and in a sourced
     ROS Noetic workspace the `xacro` 1.14.20 of ROS is found first, which does not have it. The import works with
     all versions from 0.1.0 to 2.0.0. The tests below use 1.3.1. The `jaxlib` in the requirements of `mobile_manipulation_central` was
     not found by pip for Python 3.8; only a calibration script needs it.
   - `demos/thing_demo.yaml`, the example of the README, runs and reaches its goal.
   - Configurations of this paper: only None ran. Upward, Full, Robust and the two with fixture stop with "Failed to solve QP".
     `controller.yaml` has `slacks: enabled: false` since d828d7d (31 July 2024); `thing_demo.yaml` and the demos of
     `upright_robust` set it to `true`, the `ral23` configurations do not. With `true` in our wrapper all six
     box simulations run, and the box is dropped with None and Upward only, as in the paper. The distances agree with Fig. 6 (at most
     0.041 m RMS), but the tilt differs more than with the tag for Full, Robust and the two with fixture (1.9, 1.2, 5.3 and 8.4 deg RMS; the
     limit of the criterion is 1.0 deg). The reason was not examined.
   - The two wedge configurations include `cartesian_base_joints.urdf.xacro`, which is no longer in the repository,
     and `compute_minimum_mu.py` uses a setting that no longer exists. Not examined further.
   - Configurations with obstacles stop in `mpc_sim.py`: `'ObstacleSettings' object has no attribute 'constraint_type'`.
     With slacks and only the branch for hard constraints in this place, `static_obstacles/robust/robust_bottle_point1`
     runs. The five `sudden_obstacle` configurations also need the exchange of point 2: without it all five fail, with it
     all five reach the goal and the bottle moves 0.3 to 0.7 mm.
4. pyflakes and bandit on the Python files: no findings.
