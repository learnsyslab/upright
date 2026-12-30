#!/usr/bin/env python3
"""Compare simulation logs of mpc_sim.py with Sec. VII of the RA-L 2023 paper.

usage: evaluate.py RESULTS_DIR [--summary-only]

RESULTS_DIR/<config name>/<config name>_<time>/data.npz are the logs written by the authors' DataLogger.
paper_fig5_fig6.csv holds the curves of Fig. 5 and 6, read from the vector graphics of arXiv 2305.17484v2.
Ends with "[demo] RESULT: PASS|FAIL".
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import upright_control as ctrl
import upright_core as core

HERE = Path(__file__).resolve().parent
MU, HALF_SIDE = 0.2, 3.0  # friction coefficient; half side of the base of the box, cm
MASS, SIDES = 0.5, np.array([0.06, 0.06, 0.2])  # box of Sec. VII-A
FIG6 = ["none", "upward", "full", "robust", "full_with_fixture", "robust_with_fixture"]
DROPPED_MM = 100.0


def paper_curves():
    """Read the digitised curves: {(figure, curve): array of (x, y)}."""
    curves = defaultdict(list)
    with open(HERE / "paper_fig5_fig6.csv", newline="") as f:
        for row in csv.DictReader(f):
            curves[row["figure"], row["curve"]].append((float(row["x"]), float(row["y"])))
    return {key: np.array(value) for key, value in curves.items()}


def load(results, name):
    """Return (data, configuration) of the last run of a configuration, or None."""
    logs = sorted((results / name).glob(f"{name}_*/data.npz"))
    if not logs:
        return None
    return dict(np.load(logs[-1])), core.parsing.load_config(logs[-1].parent / "config.yaml")


def motion(data):
    """Distance to the goal [m], tilt [deg], EE speed [m/s], displacement of each object [mm]."""
    rot = np.array([core.math.quat_to_rot(q) for q in data["Q_wes"]])
    dist = np.linalg.norm(data["r_ew_ws"] - data["r_ew_w_ds"], axis=1)
    tilt = np.rad2deg(np.arccos(np.clip(rot[:, 2, 2], -1, 1)))
    speed = np.linalg.norm(data["v_ew_ws"], axis=1)
    rel = np.einsum("tji,toj->toi", rot, data["r_ow_ws"] - data["r_ew_ws"][:, None, :])
    disp = 1000 * np.linalg.norm(rel - rel[0], axis=2)
    return dist, tilt, speed, disp


def contact_wrench(data, config):
    """Contact force (tangential, normal) [N] and ZMP [cm] that the motion needs, Eq. 1 and 2 of the paper."""
    model = ctrl.manager.ControllerModel.from_config(config["controller"])
    com = np.array([0, 0, SIDES[2] / 2])
    inertia = MASS / 12 * np.diag([np.sum(SIDES[[1, 2]] ** 2), np.sum(SIDES[[0, 2]] ** 2), np.sum(SIDES[[0, 1]] ** 2)])
    force, zmp = [], []
    for x, u in zip(data["xs"], data["uds"]):
        model.update(x, u)
        rot = core.math.quat_to_rot(model.robot.link_pose()[1])
        omega = rot.T @ model.robot.link_velocity()[1]
        acc, alpha = (rot.T @ a for a in model.robot.link_classical_acceleration())
        acc_com = acc + np.cross(alpha, com) + np.cross(omega, np.cross(omega, com))
        f = MASS * (acc_com - rot.T @ model.settings.gravity)
        tau = inertia @ alpha + np.cross(omega, inertia @ omega)
        force.append((np.hypot(f[0], f[1]), f[2]))
        zmp.append(((-com[2] * f[0] - tau[1]) / f[2], (tau[0] - com[2] * f[1]) / f[2]))
    return np.array(force), 100 * np.array(zmp)


def rms_max(ts, ys, curve):
    """RMS and maximum difference between a run and a curve of the paper, on the run's time steps."""
    diff = ys - np.interp(ts, curve[:, 0], curve[:, 1])
    return np.sqrt(np.mean(diff**2)), np.max(np.abs(diff))


def timing(data):
    """Mean and maximum time of one policy update [ms], first 6 s, without the first (cold) update."""
    durations = 1000 * np.asarray(data["replanning_durations"])[1:][np.asarray(data["replanning_times"])[1:] <= 6]
    return durations.mean(), durations.max()


def check(checks, label, good):
    """Store and print one check."""
    checks.append(bool(good))
    print(f"    {'ok  ' if good else 'FAIL'} {label}")


def main():
    """Evaluate every configuration found; judge criteria C1-C4."""
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    parser.add_argument("--summary-only", action="store_true", help="table for any configuration, no verdict")
    args = parser.parse_args()

    if args.summary_only:
        print("config,max_object_displacement_mm,dropped,final_distance_m,final_tilt_deg,update_mean_ms,update_max_ms,t_end")
        for name in sorted(p.name for p in args.results.iterdir() if p.is_dir()):
            run = load(args.results, name)
            if run is None:
                print(f"{name},no log")
                continue
            dist, tilt, _, disp = motion(run[0])
            mean, top = timing(run[0])
            print(f"{name},{disp.max():.1f},{int(disp.max() > DROPPED_MM)},{dist[-1]:.3f},{tilt[-1]:.2f},"
                  f"{mean:.2f},{top:.2f},{run[0]['ts'][-1]:.2f}")
        return 0

    paper, checks = paper_curves(), []
    for name in FIG6:
        run = load(args.results, name)
        if run is None:
            check(checks, f"{name}: no log", False)
            continue
        data, config = run
        ts = data["ts"]
        dist, tilt, _, disp = motion(data)
        mean, top = timing(data)
        print(f"{name}: policy update mean {mean:.2f} ms, max {top:.2f} ms ({len(data['replanning_times'])} updates)")
        for label, ys, figure, limit in (("distance [m]", dist, "fig6_dist", 0.05), ("tilt [deg]", tilt, "fig6_tilt", 1.0)):
            rms, top = rms_max(ts, ys, paper[figure, name])
            check(checks, f"C1 {label}: RMS difference to Fig. 6 {rms:.4f} (limit {limit}), max {top:.4f}", rms <= limit and ts[-1] > 5.9)
        dropped = disp.max() > DROPPED_MM
        expected = name in ("none", "upward")
        check(checks, f"C2 box displacement {disp[:, 0].max():.1f} mm, dropped: {dropped} (paper: {expected})", dropped == expected)
        if name not in FIG6[:4]:
            continue
        force, zmp = contact_wrench(data, config)
        inside_cone = bool(np.all(force[:, 0] <= MU * force[:, 1]))
        inside_area = bool(np.all(np.abs(zmp) <= HALF_SIDE))
        check(checks, f"C3 inside friction cone: {inside_cone}, inside support area: {inside_area} (paper: {not expected} both)",
              inside_cone != expected and inside_area != expected)
        p_force, p_zmp = paper["fig5_force", name], paper["fig5_zmp", name]
        ours = [force[:, 0].max(), *np.abs(zmp).max(axis=0)]
        theirs = [p_force[:, 0].max(), *np.abs(p_zmp).max(axis=0)]
        good = all(abs(a - b) <= tol for a, b, tol in zip(ours, theirs, (0.2, 0.3, 0.3)))
        check(checks, "C3 max tangential force [N], max |ZMP x|, |y| [cm]: "
              + ", ".join(f"{a:.3f} (paper {b:.3f})" for a, b in zip(ours, theirs)), good)

    print("wedge (Sec. VII-B):")
    text = (args.results / "minimum_mu.txt").read_text() if (args.results / "minimum_mu.txt").exists() else ""
    found = re.search(r"μ = \[([^\]]*)\]", text)
    mus = [float(v) for v in found.group(1).split()] if found else []
    check(checks, f"C4 minimum friction coefficients (6): {mus} (paper 0.132, 0.132)",
          len(mus) == 2 and all(abs(mu - 0.132) <= 0.001 for mu in mus))
    run = load(args.results, "robust_with_wedge")
    if run is None:
        check(checks, "C4 robust_with_wedge: no log", False)
    else:
        dist, tilt, speed, disp = motion(run[0])
        check(checks, f"C4 mu 0.132: final tilt {tilt[-1]:.2f} deg (paper 7.5), distance {dist[-1]:.4f} m, "
              f"object displacements {disp.max(axis=0).round(1)} mm",
              abs(tilt[-1] - 7.5) <= 0.5 and dist[-1] <= 0.05 and disp.max() <= DROPPED_MM)
    run = load(args.results, "frictionless_with_wedge")
    if run is None:
        log = args.results / "frictionless_with_wedge" / "run.log"
        check(checks, "C4 mu 0: no log, stopped by a solver error or NaN (paper: fails to converge)",
              log.exists() and "stopped with an error shell" in log.read_text(errors="replace"))
    else:
        dist, tilt, speed, disp = motion(run[0])
        check(checks, f"C4 mu 0: at {run[0]['ts'][-1]:.2f} s distance {dist[-1]:.3f} m, speed {speed[-1]:.3f} m/s, "
              f"tilt {tilt[-1]:.1f} deg, displacements {disp.max(axis=0).round(1)} mm (paper: fails to converge)",
              dist[-1] > 0.05 or speed[-1] > 0.05 or not np.isfinite(dist[-1]))
    good = all(checks)
    print(f"[demo] {sum(checks)} of {len(checks)} checks ok")
    print(f"[demo] RESULT: {'PASS' if good else 'FAIL'}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
