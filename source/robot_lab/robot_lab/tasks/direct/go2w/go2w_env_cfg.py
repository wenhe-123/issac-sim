"""Direct Go2W env cfg: train on generator rough, play on Opportunity mesh."""

from __future__ import annotations

from pathlib import Path

from isaaclab_physx.physics import PhysxCfg

import isaaclab.envs.mdp as mdp
import isaaclab.sim as sim_utils
import isaaclab.terrains as terrain_gen
from isaaclab.assets import AssetBaseCfg
from isaaclab.envs import DirectRLEnvCfg
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.scene import InteractiveSceneCfg
from isaaclab.sensors import ContactSensorCfg
from isaaclab.sim import SimulationCfg
from isaaclab.terrains import TerrainImporterCfg
from isaaclab.utils import configclass, replace
from isaaclab.utils.assets import ISAAC_NUCLEUS_DIR
from isaaclab_visualizers.kit import KitVisualizerCfg

from robot_lab.assets.unitree import UNITREE_GO2W_CFG

from .mesh_terrain import MeshTerrainImporterCfg

# Repo path uses a trailing space in the directory name: ``source/terrian /``.
_OPPORTUNITY_STL = str(
    (Path(__file__).resolve().parents[5] / "terrian " / "opportunity_landing_site.stl").resolve()
)

# Match unitree_rl_lab go2w rough generator (gentle noise + mild slopes + flat tiles).
GO2W_ROUGH_TERRAINS_CFG = terrain_gen.TerrainGeneratorCfg(
    size=(8.0, 8.0),
    border_width=20.0,
    num_rows=10,
    num_cols=20,
    horizontal_scale=0.1,
    vertical_scale=0.005,
    slope_threshold=0.75,
    difficulty_range=(0.0, 1.0),
    use_cache=False,
    curriculum=True,
    color_scheme="height",
    sub_terrains={
        "flat": terrain_gen.MeshPlaneTerrainCfg(proportion=0.15),
        "random_rough": terrain_gen.HfRandomUniformTerrainCfg(
            proportion=0.55, noise_range=(0.02, 0.08), noise_step=0.01, border_width=0.25
        ),
        "hf_pyramid_slope": terrain_gen.HfPyramidSlopedTerrainCfg(
            proportion=0.15, slope_range=(0.0, 0.25), platform_width=2.0, border_width=0.25
        ),
        "hf_pyramid_slope_inv": terrain_gen.HfInvertedPyramidSlopedTerrainCfg(
            proportion=0.15, slope_range=(0.0, 0.25), platform_width=2.0, border_width=0.25
        ),
    },
)


@configclass
class EventCfg:
    """Domain randomization matching the go2_gym friction options."""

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
class Go2WSceneCfg(InteractiveSceneCfg):
    """Generator rough terrain with Go2W and contact sensing (train)."""

    terrain = TerrainImporterCfg(
        prim_path="/World/ground",
        terrain_type="generator",
        terrain_generator=GO2W_ROUGH_TERRAINS_CFG,
        max_init_terrain_level=2,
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
    )
    robot = replace(UNITREE_GO2W_CFG, prim_path="{ENV_REGEX_NS}/Robot")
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
class Go2WOpportunitySceneCfg(InteractiveSceneCfg):
    """Opportunity landing-site mesh for play / transfer eval."""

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
    robot = replace(UNITREE_GO2W_CFG, prim_path="{ENV_REGEX_NS}/Robot")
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
class Go2WEnvCfg(DirectRLEnvCfg):
    """Go2W Direct locomotion on generator rough terrain."""

    episode_length_s = 20.0
    decimation = 4
    # Legs: position residual scale; wheels: velocity command scale (unitree_rl_lab go2w).
    action_scale = 0.25
    wheel_action_scale = 5.0
    # 12 leg joints + 4 wheel joints
    action_space = 16
    # lin(3)+ang(3)+grav(3)+cmd(3)+leg_pos(12)+joint_vel(16)+action(16)
    observation_space = 56
    state_space = 0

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
        visualizer_cfgs=[
            KitVisualizerCfg(
                headless=True,
                eye=(0.15, -2.2, 0.42),
                lookat=(0.0, 0.0, 0.18),
                origin_type="asset",
                origin_track_path="robot",
                origin_env_index=0,
                background_color=(0.45, 0.55, 0.70),
            )
        ],
    )

    scene: Go2WSceneCfg = Go2WSceneCfg(num_envs=2048, env_spacing=2.5, replicate_physics=True)

    events: EventCfg = EventCfg()

    tracking_sigma = 0.25
    lin_vel_reward_scale = 1.0
    yaw_rate_reward_scale = 0.5
    z_vel_reward_scale = -2.0
    ang_vel_reward_scale = -0.05
    joint_torque_reward_scale = -0.0002
    joint_accel_reward_scale = -2.5e-7
    action_rate_reward_scale = -0.01
    # Wheeled feet stay on ground; air-time reward is not meaningful.
    feet_air_time_reward_scale = 0.0
    undesired_contact_reward_scale = -1.0
    dof_pos_limits_reward_scale = -10.0
    only_positive_rewards = False

    vel_xy_success_threshold: float = 0.5
    vel_yaw_success_threshold: float = 0.4


@configclass
class Go2WEnvCfg_PLAY(Go2WEnvCfg):
    """Play on Opportunity DEM (transfer from generator-trained policy)."""

    scene: Go2WOpportunitySceneCfg = Go2WOpportunitySceneCfg(
        num_envs=16, env_spacing=2.0, replicate_physics=True
    )
