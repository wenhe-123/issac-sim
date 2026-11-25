# Copyright (c) 2024-2026 Ziqi Fan
# SPDX-License-Identifier: Apache-2.0

"""Direct Go2 flat env cfg ported from unitree_rl_gym ``GO2RoughCfg`` (plane terrain)."""

from __future__ import annotations

from isaaclab_physx.physics import PhysxCfg

import isaaclab.envs.mdp as mdp
import isaaclab.sim as sim_utils
from isaaclab.assets import AssetBaseCfg
from isaaclab.envs import DirectRLEnvCfg
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.sim import SimulationCfg
from isaaclab.terrains import TerrainImporterCfg
from isaaclab.utils import configclass, replace

from robot_lab.assets.unitree import UNITREE_GO2_GYM_CFG


@configclass
class EventCfg:
    """Domain randomization matching gym friction / base mass options."""

    physics_material = EventTerm(
        func=mdp.randomize_rigid_body_material,
        mode="startup",
        params={
            "asset_cfg": SceneEntityCfg("robot", body_names=".*"),
            "static_friction_range": (0.5, 1.25),
            "dynamic_friction_range": (0.5, 1.25),
            "restitution_range": (0.0, 0.0),
            "num_buckets": 64,
        },
    )


@configclass
class Go2GymSceneCfg(InteractiveSceneCfg):
    """Flat plane scene with Go2 and contact sensing."""

    terrain = TerrainImporterCfg(
        prim_path="/World/ground",
        terrain_type="plane",
        collision_group=-1,
        physics_material=sim_utils.RigidBodyMaterialCfg(
            friction_combine_mode="multiply",
            restitution_combine_mode="multiply",
            static_friction=1.0,
            dynamic_friction=1.0,
            restitution=0.0,
        ),
        debug_vis=False,
    )
    robot = replace(UNITREE_GO2_GYM_CFG, prim_path="{ENV_REGEX_NS}/Robot")
    contact_sensor = ContactSensorCfg(
        prim_path="{ENV_REGEX_NS}/Robot/.*",
        history_length=3,
        update_period=0.005,
        track_air_time=True,
    )
    light = AssetBaseCfg(
        prim_path="/World/Light", spawn=sim_utils.DomeLightCfg(intensity=2000.0, color=(0.75, 0.75, 0.75))
    )


@configclass
class Go2GymFlatEnvCfg(DirectRLEnvCfg):
    """unitree_rl_gym Go2 locomotion on a plane, as a DirectRLEnv."""

    # env timing — gym: dt=0.005, decimation=4 → 50 Hz policy
    episode_length_s = 20.0
    decimation = 4
    action_scale = 0.25
    action_space = 12
    observation_space = 48
    state_space = 0

    # observation scales (legged_gym LeggedRobotCfg.normalization.obs_scales)
    lin_vel_obs_scale = 2.0
    ang_vel_obs_scale = 0.25
    dof_pos_obs_scale = 1.0
    dof_vel_obs_scale = 0.05

    # simulation
    sim: SimulationCfg = SimulationCfg(
        dt=0.005,
        render_interval=decimation,
        physics=PhysxCfg(
            gpu_found_lost_pairs_capacity=2**23,
            gpu_total_aggregate_pairs_capacity=2**23,
        ),
        physics_material=sim_utils.RigidBodyMaterialCfg(
            friction_combine_mode="multiply",
            restitution_combine_mode="multiply",
            static_friction=1.0,
            dynamic_friction=1.0,
            restitution=0.0,
        ),
    )

    # scene
    scene: Go2GymSceneCfg = Go2GymSceneCfg(num_envs=4096, env_spacing=4.0, replicate_physics=True)

    # events
    events: EventCfg = EventCfg()

    # reward scales — gym GO2RoughCfg.rewards (+ base defaults), applied as scale * dt in env
    tracking_sigma = 0.25
    lin_vel_reward_scale = 1.0
    yaw_rate_reward_scale = 0.5
    z_vel_reward_scale = -2.0
    ang_vel_reward_scale = -0.05
    joint_torque_reward_scale = -0.0002
    joint_accel_reward_scale = -2.5e-7
    action_rate_reward_scale = -0.01
    feet_air_time_reward_scale = 1.0
    undesired_contact_reward_scale = -1.0
    dof_pos_limits_reward_scale = -10.0
    only_positive_rewards = True

    # success thresholds (logging)
    vel_xy_success_threshold: float = 0.5
    vel_yaw_success_threshold: float = 0.4


@configclass
class Go2GymFlatEnvCfg_PLAY(Go2GymFlatEnvCfg):
    """Fewer envs for play / video."""

    scene: Go2GymSceneCfg = Go2GymSceneCfg(num_envs=50, env_spacing=2.5, replicate_physics=True)
