#!/usr/bin/env python3
"""Run one of the authors' configurations with their mpc_sim.py, without display or questions.

The upstream script and simulator are not changed. Before they start, this wrapper
* opens PyBullet with DIRECT instead of GUI,
* answers the interactive IPython shell ("Ready to start") by continuing; any later shell is an error exit,
* ends the process at the last statement of the script, plt.show(): with the libraries of this image the
  destruction of the controller objects afterwards ends in a segmentation fault, when all results are saved,
* includes the configuration in a small one that sends the log directory (/media/adam/... in the configs) to --out
  and sets the authors' option recompile_libraries: the generated CppAD libraries in /tmp/ocs2 depend on the number
  of contacts, and those of another configuration end in an assertion or a segmentation fault.

usage: run_sim.py CONFIG --out DIR     CONFIG is relative to upright_cmd/config, without .yaml
"""
import argparse
import os
import runpy
import sys
import time
from pathlib import Path

import IPython
import matplotlib.pyplot as plt
import pybullet
import rospkg
import yaml


def main():
    """Prepare the configuration and the patches, then run mpc_sim.py."""
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    package = Path(rospkg.RosPack().get_path("upright_cmd"))
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    name = Path(args.config).name
    config = out / f"{name}.yaml"
    include = {"package": "upright_cmd", "path": f"config/{args.config}.yaml"}
    config.write_text(yaml.safe_dump({"include": [include], "logging": {"log_dir": str(out)},
                                      "controller": {"recompile_libraries": True}}))

    connect = pybullet.connect
    pybullet.connect = lambda *_, **__: connect(pybullet.DIRECT)
    shells = []

    def embed(*_, **__):
        shells.append(time.time())
        if len(shells) > 1:
            sys.exit("[run_sim] mpc_sim.py stopped with an error shell")

    def show(*_, **__):
        wall = time.time() - shells[0]
        print(f"[run_sim] {args.config}: {wall:.1f} s wall time after set-up (includes logging and plots)", flush=True)
        os._exit(0)

    IPython.embed = embed
    plt.show = show
    os.chdir(out)  # the wedge configurations save camera pictures in the working directory
    script = package / "scripts" / "simulations" / "mpc_sim.py"
    sys.argv = [str(script), "--config", str(config), "--log", name]
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
