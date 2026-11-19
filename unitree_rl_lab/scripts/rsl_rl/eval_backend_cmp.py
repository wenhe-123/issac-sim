#!/usr/bin/env python3
"""Headless same/cross-backend evaluation for Newton vs PhysX policies."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
from importlib.metadata import version

sys.path.insert(0, f"{pathlib.Path(__file__).parent.parent}")
from list_envs import import_packages  # noqa: F401

sys.path.pop(0)

import gymnasium as gym
from isaaclab.app import AppLauncher

import cli_args  # isort: skip

parser = argparse.ArgumentParser(description="Evaluate Unitree G1 policies across physics backends.")
parser.add_argument("--task", type=str, required=True)
parser.add_argument("--num_envs", type=int, default=16)
parser.add_argument("--num_steps", type=int, default=1000)
parser.add_argument("--physics", type=str, required=True, choices=["newton", "physx"])
parser.add_argument("--label", type=str, default="eval")
parser.add_argument("--out_json", type=str, required=True)
cli_args.add_rsl_rl_args(parser)
AppLauncher.add_app_launcher_args(parser)
args_cli, _ = parser.parse_known_args()

if not args_cli.checkpoint:
    raise SystemExit("--checkpoint is required")
os.environ["UNITREE_PHYSICS"] = args_cli.physics
if not getattr(args_cli, "visualizer", None):
    args_cli.visualizer = "none"

app_launcher = AppLauncher(args_cli)
simulation_app = app_launcher.app

import torch
from rsl_rl.runners import OnPolicyRunner

import isaaclab_tasks  # noqa: F401
from isaaclab.envs import DirectMARLEnv, multi_agent_to_single_agent
from isaaclab.utils.dict import print_dict
from isaaclab_rl.rsl_rl import RslRlOnPolicyRunnerCfg, RslRlVecEnvWrapper, handle_deprecated_rsl_rl_cfg

import unitree_rl_lab.tasks  # noqa: F401
from unitree_rl_lab.utils.parser_cfg import parse_env_cfg


def main() -> None:
    env_cfg = parse_env_cfg(
        args_cli.task,
        device=args_cli.device,
        num_envs=args_cli.num_envs,
        use_fabric=True,
        entry_point_key="play_env_cfg_entry_point",
    )
    # Keep mild commands for early/mid policies.
    env_cfg.commands.base_velocity.ranges.lin_vel_x = (0.0, 0.3)
    env_cfg.commands.base_velocity.ranges.lin_vel_y = (-0.1, 0.1)
    env_cfg.commands.base_velocity.ranges.ang_vel_z = (-0.1, 0.1)

    agent_cfg: RslRlOnPolicyRunnerCfg = cli_args.parse_rsl_rl_cfg(args_cli.task, args_cli)
    agent_cfg = handle_deprecated_rsl_rl_cfg(agent_cfg, version("rsl-rl-lib"))

    env = gym.make(args_cli.task, cfg=env_cfg, render_mode=None)
    if isinstance(env.unwrapped, DirectMARLEnv):
        env = multi_agent_to_single_agent(env)
    env = RslRlVecEnvWrapper(env, clip_actions=agent_cfg.clip_actions)

    runner = OnPolicyRunner(env, agent_cfg.to_dict(), log_dir=None, device=agent_cfg.device)
    print(f"[INFO] Loading checkpoint: {args_cli.checkpoint}")
    runner.load(args_cli.checkpoint)
    policy = runner.get_inference_policy(device=env.unwrapped.device)

    obs = env.get_observations()
    ep_len = torch.zeros(args_cli.num_envs, device=env.unwrapped.device)
    finished_lengths: list[float] = []
    finished_timeouts = 0
    finished_fails = 0
    track_err_xy: list[float] = []
    track_err_yaw: list[float] = []

    t0 = time.perf_counter()
    for step in range(args_cli.num_steps):
        with torch.inference_mode():
            actions = policy(obs)
            obs, _, dones, extras = env.step(actions)
        ep_len += 1.0
        done_ids = (dones > 0).nonzero(as_tuple=False).squeeze(-1)
        if done_ids.numel() > 0:
            finished_lengths.extend(ep_len[done_ids].detach().cpu().tolist())
            # extras may contain time_outs
            time_outs = extras.get("time_outs", None)
            if time_outs is not None:
                to = time_outs[done_ids]
                finished_timeouts += int(to.sum().item())
                finished_fails += int((~to.bool()).sum().item())
            else:
                finished_fails += int(done_ids.numel())
            ep_len[done_ids] = 0.0
            policy.reset(dones)

        # Command tracking error from metrics if available
        metrics = extras.get("log", extras.get("metrics", {})) if isinstance(extras, dict) else {}
        # RslRl wrapper usually puts episode extras differently; compute from command manager when possible.
        try:
            unwrapped = env.unwrapped
            cmd = unwrapped.command_manager.get_command("base_velocity")
            root_lin_vel_b = unwrapped.scene["robot"].data.root_lin_vel_b.torch
            root_ang_vel_b = unwrapped.scene["robot"].data.root_ang_vel_b.torch
            err_xy = torch.linalg.norm(cmd[:, :2] - root_lin_vel_b[:, :2], dim=1).mean().item()
            err_yaw = torch.abs(cmd[:, 2] - root_ang_vel_b[:, 2]).mean().item()
            track_err_xy.append(err_xy)
            track_err_yaw.append(err_yaw)
        except Exception:
            pass

        if step % 200 == 0:
            print(f"[{args_cli.label}] step={step}/{args_cli.num_steps} finished_eps={len(finished_lengths)}")

    elapsed = time.perf_counter() - t0
    steps_total = args_cli.num_steps * args_cli.num_envs
    result = {
        "label": args_cli.label,
        "physics": args_cli.physics,
        "checkpoint": args_cli.checkpoint,
        "num_envs": args_cli.num_envs,
        "num_steps": args_cli.num_steps,
        "wall_time_s": elapsed,
        "throughput_fps": steps_total / max(elapsed, 1e-6),
        "finished_episodes": len(finished_lengths),
        "mean_episode_length_steps": float(sum(finished_lengths) / len(finished_lengths)) if finished_lengths else None,
        "max_episode_length_steps": float(max(finished_lengths)) if finished_lengths else None,
        "timeout_fraction": finished_timeouts / max(finished_timeouts + finished_fails, 1),
        "fail_fraction": finished_fails / max(finished_timeouts + finished_fails, 1),
        "mean_track_err_xy": float(sum(track_err_xy) / len(track_err_xy)) if track_err_xy else None,
        "mean_track_err_yaw": float(sum(track_err_yaw) / len(track_err_yaw)) if track_err_yaw else None,
    }
    print_dict(result, nesting=2)
    os.makedirs(os.path.dirname(args_cli.out_json) or ".", exist_ok=True)
    with open(args_cli.out_json, "w") as f:
        json.dump(result, f, indent=2)
    print(f"[INFO] wrote {args_cli.out_json}")
    env.close()


if __name__ == "__main__":
    main()
    simulation_app.close()
