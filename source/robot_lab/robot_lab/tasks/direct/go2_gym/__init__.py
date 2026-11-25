# Copyright (c) 2024-2026 Ziqi Fan
# SPDX-License-Identifier: Apache-2.0

"""Direct Go2 flat locomotion ported from unitree_rl_gym ``go2``."""

import gymnasium as gym

from . import agents

##
# Register Gym environments.
##

gym.register(
    id="RobotLab-UnitreeGym-Velocity-Flat-Go2-Direct-v0",
    entry_point=f"{__name__}.go2_gym_env:Go2GymEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.go2_gym_env_cfg:Go2GymFlatEnvCfg",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:Go2GymFlatPPORunnerCfg",
    },
)

gym.register(
    id="RobotLab-UnitreeGym-Velocity-Flat-Go2-Direct-Play-v0",
    entry_point=f"{__name__}.go2_gym_env:Go2GymEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.go2_gym_env_cfg:Go2GymFlatEnvCfg_PLAY",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:Go2GymFlatPPORunnerCfg",
    },
)
