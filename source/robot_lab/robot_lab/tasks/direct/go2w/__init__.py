"""Direct Go2W locomotion: train on generator rough, play on Opportunity."""

import gymnasium as gym

from . import agents

gym.register(
    id="RobotLab-UnitreeGym-Velocity-Flat-Go2W-Direct-v0",
    entry_point=f"{__name__}.go2w_env:Go2WEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.go2w_env_cfg:Go2WEnvCfg",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:Go2WPPORunnerCfg",
    },
)

gym.register(
    id="RobotLab-UnitreeGym-Velocity-Flat-Go2W-Direct-Play-v0",
    entry_point=f"{__name__}.go2w_env:Go2WEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.go2w_env_cfg:Go2WEnvCfg_PLAY",
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:Go2WPPORunnerCfg",
    },
)
