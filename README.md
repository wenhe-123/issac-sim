# issac-sim

本分支 `robot_lab` 是 Isaac Lab 3.0 的外部 RL 扩展，上游为 [fan-ziqi/robot_lab](https://github.com/fan-ziqi/robot_lab)。速度跟踪任务默认用 Newton MJWarp；BeyondMimic 和 G1 AMP 使用 PhysX。

## 代码结构

```text
robot_lab/
├── source/robot_lab/robot_lab/
│   ├── assets/                         # 各厂商 URDF / mesh 与 ArticulationCfg
│   │   └── data/Robots/                # unitree、deeprobotics、fftai 等
│   └── tasks/
│       ├── manager_based/
│       │   ├── locomotion/velocity/    # 速度跟踪 Flat / Rough
│       │   │   └── config/
│       │   │       ├── quadruped/      # Go2、B2、A1、Lite3 等
│       │   │       ├── wheeled/        # Go2W、B2W、M20、Tita 等
│       │   │       └── humanoid/       # G1、H1、GR1、T1 等
│       │   └── beyondmimic/            # G1 动作跟踪
│       └── direct/
│           ├── g1_amp/                 # G1 AMP 跳舞（Direct）
│           └── go2_gym/                # unitree_rl_gym Go2 平地速度跟踪（Direct）
├── scripts/reinforcement_learning/     # train.py / play.py，转发到 isaaclab CLI
└── logs/                               # 训练日志与 checkpoint（运行后生成）
```

任务通过 `pyproject.toml` 的入口 `isaaclab.tasks` → `robot_lab.tasks` 注册。常用 ID：

- `RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0`
- `RobotLab-Isaac-Velocity-Rough-Unitree-Go2-v0`
- `RobotLab-Isaac-Velocity-Rough-Unitree-Go2W-v0`
- `RobotLab-UnitreeGym-Velocity-Flat-Go2-Direct-v0`（unitree_rl_gym Go2，Direct）
- `RobotLab-Isaac-Velocity-Rough-Unitree-G1-v0`
- `RobotLab-Isaac-BeyondMimic-Flat-Unitree-G1-v0`
- `RobotLab-Isaac-G1-AMP-Dance-Direct-v0`

完整列表用 `isaaclab list_envs`。

## 准备环境

1. 按 [`env-config`](https://github.com/wenhe-123/issac-sim/tree/env-config) 配好 Isaac Sim 6.2 与 Isaac Lab 3.0.0，conda 环境名为 `env_isaaclab`。
2. 检出本分支。仓库根目录就是这份 robot_lab 代码：

```bash
git clone -b robot_lab https://github.com/wenhe-123/issac-sim.git robot_lab
cd robot_lab
```

3. `pyproject.toml` 把 Isaac Lab 指到上一级目录 `../IsaacLab`。把 env-config 里的 Isaac Lab 3.0.0 放成这个路径，或把 toml 里的 `../IsaacLab` 改成实际目录（例如 `../isaaclab`）。
4. 安装本扩展。速度任务走 Newton、不需要完整 Isaac Sim 时：

```bash
conda activate env_isaaclab
uv sync --extra importers
uv run --extra importers isaaclab list_envs --show_presets
```

已经装好 Isaac Lab、只装这个扩展时：

```bash
uv pip install --no-deps -e .
uv run --active --no-project isaaclab list_envs
```

要用 Isaac Sim PhysX 时另建环境：

```bash
UV_PROJECT_ENVIRONMENT=.venv-isaacsim uv sync --extra isaacsim
```

## 训练

在本仓库根目录执行。速度任务用 `physics=newton_mjwarp`（默认）或 `physics=isaacsim_physx`。`--viz none` 表示无窗口。按需改 `--task`、`--num_envs`。

```bash
# Go2 平地速度跟踪（Newton）
uv run --extra importers isaaclab train --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0 \
  --viz none physics=newton_mjwarp

# Go2 粗糙地面
uv run --extra importers isaaclab train --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Rough-Unitree-Go2-v0 \
  --viz none physics=newton_mjwarp

# Go2W 轮足
uv run --extra importers isaaclab train --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Rough-Unitree-Go2W-v0 \
  --viz none physics=newton_mjwarp

# G1 人形。PhysX 需要上面的 .venv-isaacsim
UV_PROJECT_ENVIRONMENT=.venv-isaacsim uv run --extra isaacsim isaaclab train \
  --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Rough-Unitree-G1-v0 \
  --viz none physics=isaacsim_physx

# unitree_rl_gym Go2 Direct 平地速度跟踪（环境内写死 PhysX，类似 g1_amp）
python scripts/reinforcement_learning/train.py \
  --task RobotLab-UnitreeGym-Velocity-Flat-Go2-Direct-v0 \
  --rl_library rsl_rl --viz none
```

兼容入口（内部转到同一套 CLI）：

```bash
python scripts/reinforcement_learning/train.py --headless \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0
```

日志与 checkpoint 写在：

```text
logs/rsl_rl/<experiment_name>/
```

BeyondMimic、G1 AMP 的环境配置里写死了 PhysX，训练时加 `--extra isaacsim` 和 `physics=isaacsim_physx`。skrl 任务需要 `uv sync --extra skrl`，再用 `--rl_library skrl`。

## 回放（仿真可视化 / 录视频）

```bash
# unitree_rl_gym Go2 Direct 回放
python scripts/reinforcement_learning/play.py \
  --task RobotLab-UnitreeGym-Velocity-Flat-Go2-Direct-Play-v0 \
  --rl_library rsl_rl --checkpoint latest --num_envs 4 \
  --viz none

# Newton 可视化
uv run --extra importers isaaclab play --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0 \
  --checkpoint latest --num_envs 4 \
  --viz newton_gl physics=newton_mjwarp

# 指定 checkpoint
uv run --extra importers isaaclab play --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0 \
  --checkpoint logs/rsl_rl/unitree_go2_flat/<run>/model_XXXX.pt \
  --viz newton_gl physics=newton_mjwarp

# 录一段视频
uv run --extra importers --extra video isaaclab play --rl_library rsl_rl \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0 \
  --checkpoint latest --video --video_length 200 \
  --viz newton_gl physics=newton_mjwarp
```

PhysX 回放把 `--viz` 换成 `kit`，`physics` 换成 `isaacsim_physx`，并用 `.venv-isaacsim`。

```bash
python scripts/reinforcement_learning/play.py \
  --task RobotLab-Isaac-Velocity-Flat-Unitree-Go2-v0 \
  --checkpoint logs/rsl_rl/unitree_go2_flat/<run>/model_XXXX.pt
```

TensorBoard：

```bash
uv run tensorboard --logdir logs
```
