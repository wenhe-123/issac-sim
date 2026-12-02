"""Direct Go2 env cfg on Opportunity landing-site mesh (unitree_rl_gym recipe)."""

from __future__ import annotations

from pathlib import Path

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
from isaaclab.utils import configclass, replace
from isaaclab.utils.assets import ISAAC_NUCLEUS_DIR
from isaaclab_visualizers.kit import KitVisualizerCfg

from robot_lab.assets.unitree import UNITREE_GO2_GYM_CFG

from .mesh_terrain import MeshTerrainImporterCfg

# Repo path uses a trailing space in the directory name: ``source/terrian /``.
# go2_gym_env_cfg.py → …/tasks/direct/go2_gym → parents[5] == ``<repo>/source``.
_OPPORTUNITY_STL = str(
    (Path(__file__).resolve().parents[5] / "terrian " / "opportunity_landing_site.stl").resolve()
)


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
    """Opportunity landing-site mesh with Go2 and contact sensing."""

    # STL is rebuilt with height vertex colors (visual_material=None keeps them).
    # The USD import is pure-white OmniPBR and washes the play camera out.
    terrain = MeshTerrainImporterCfg(
        prim_path="/World/ground",
        terrain_type="usd",
        usd_path=_OPPORTUNITY_STL,
        terrain_generator=None,
        collision_group=-1,
        physics_material=sim_utils.RigidBodyMaterialCfg(
            friction_combine_mode="multiply",
            restitution_combine_mode="multiply",
            static_friction=1.0,
            dynamic_friction=1.0,
            restitution=0.0,
        ),
        visual_material=None,
        debug_vis=False,
        mesh_scale=0.2,
        height_exaggerate=1.0,
    )
    robot = replace(UNITREE_GO2_GYM_CFG, prim_path="{ENV_REGEX_NS}/Robot")
    contact_sensor = ContactSensorCfg(
        prim_path="{ENV_REGEX_NS}/Robot/.*",
        history_length=3,
        update_period=0.005,
        track_air_time=True,
    )
    sky_light = AssetBaseCfg(
        prim_path="/World/skyLight",
        spawn=sim_utils.DomeLightCfg(
            intensity=750.0,
            texture_file=f"{ISAAC_NUCLEUS_DIR}/Materials/Textures/Skies/PolyHaven/kloofendal_43d_clear_puresky_4k.hdr",
        ),
    )


@configclass
class Go2GymFlatEnvCfg(DirectRLEnvCfg):
    """unitree_rl_gym Go2 locomotion on the Opportunity landing-site mesh."""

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
        # Must be in visualizer_cfgs (not only default_visualizer_cfg) or --video has no kit stream.
        visualizer_cfgs=[
            KitVisualizerCfg(
                headless=True,
                # Side view, near body height, so the full silhouette stays in frame.
                eye=(0.15, -2.2, 0.42),
                lookat=(0.0, 0.0, 0.18),
                origin_type="asset",
                origin_track_path="robot",
                origin_env_index=0,
                background_color=(0.45, 0.55, 0.70),
            )
        ],
    )

    # 1/5-scale DEM is ~150x110 m. Spacing 2 m keeps the 2048-env grid on the mesh.
    scene: Go2GymSceneCfg = Go2GymSceneCfg(num_envs=2048, env_spacing=2.0, replicate_physics=True)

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

    scene: Go2GymSceneCfg = Go2GymSceneCfg(num_envs=16, env_spacing=2.0, replicate_physics=True)
