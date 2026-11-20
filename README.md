# issac-sim

如果本机已经装好 **Isaac Sim 6.2** 和 **Isaac Lab 3.0**，安装 Isaac Sim / Lab 的步骤在 [`env-config`](https://github.com/wenhe-123/issac-sim/tree/env-config) 分支。还没有环境时，先做文末的「安装 Isaac Sim / Isaac Lab」，再回到这里。

## 代码结构

```text
issac-sim/
├── unitree_model/            # 训练用的机器人 USD（与 unitree_rl_lab 同级）
│   ├── G1/29dof/...          # G1 人形
│   └── Go2W/...              # Go2W 四足轮式
└── unitree_rl_lab/           # Unitree 训练与部署代码
    ├── scripts/rsl_rl/       # 训练 / 回放入口
    │   ├── train.py
    │   └── play.py
    ├── source/unitree_rl_lab/
    │   └── unitree_rl_lab/
    │       ├── assets/robots/          # 机器人配置（USD 路径等）
    │       └── tasks/locomotion/       # 速度跟踪等 RL 任务
    │           └── robots/
    │               ├── g1/29dof/       # Unitree-G1-29dof-Velocity
    │               ├── go2/            # Unitree-Go2-Velocity
    │               ├── go2w/           # Unitree-Go2W-Velocity（腿位置 + 轮速）
    │               └── h1/             # Unitree-H1-Velocity
    └── deploy/                 # 真机 / MuJoCo 部署（C++）
```

`UNITREE_MODEL_DIR` 默认指向与 `unitree_rl_lab` 同级的 `unitree_model/`。模型在别处时可用环境变量覆盖：

```bash
export UNITREE_MODEL_DIR=/path/to/unitree_model
```

## 准备环境

1. 本机已有可用的 Isaac Sim / Isaac Lab Python 环境（例如 `env_isaaclab`）。没有的话先看文末。
2. Clone 本仓库：

```bash
git clone https://github.com/wenhe-123/issac-sim.git
cd issac-sim
```

3. 安装 Unitree 训练包（可编辑安装）。先激活装好 Isaac Lab 的 conda 环境，`unitree_rl_lab.sh` 依赖 `CONDA_PREFIX`：

```bash
conda activate env_isaaclab
cd unitree_rl_lab
./unitree_rl_lab.sh -i
# 或：pip install -e source/unitree_rl_lab
```

4. 确认任务已注册：

```bash
./unitree_rl_lab.sh -l
# 应能看到 Unitree-G1-29dof-Velocity、Unitree-Go2-Velocity、
# Unitree-Go2W-Velocity、Unitree-H1-Velocity 等
```

## 训练

在 `unitree_rl_lab/` 目录下，用已激活的 Isaac Lab 环境执行。`--headless` 表示无窗口；按需改 `--task`、`--num_envs`、`--max_iterations`。

```bash
cd unitree_rl_lab

# G1 人形速度跟踪（默认可用 UNITREE_PHYSICS=newton|physx 切换后端）
python scripts/rsl_rl/train.py --headless --task Unitree-G1-29dof-Velocity

# Go2 四足
python scripts/rsl_rl/train.py --headless --task Unitree-Go2-Velocity

# Go2W 四足轮式（腿用位置动作，四个轮用速度动作）
python scripts/rsl_rl/train.py --headless --task Unitree-Go2W-Velocity

# H1
python scripts/rsl_rl/train.py --headless --task Unitree-H1-Velocity
```

也可用脚本封装（支持任务名补全，`-t` 会加上 `--headless`）：

```bash
./unitree_rl_lab.sh -t --task Unitree-Go2W-Velocity
```

日志与 checkpoint 写在：

```text
unitree_rl_lab/logs/rsl_rl/<experiment_name>/
```

例如 Go2W 对应 `logs/rsl_rl/unitree_go2w_velocity/`，与 `deploy/robots/go2w` 里配置的策略目录一致。

## 回放（仿真可视化 / 录视频）

加载最近一次训练的 checkpoint，在仿真里看策略效果：

```bash
cd unitree_rl_lab

# 有显示器时直接开窗回放
python scripts/rsl_rl/play.py --task Unitree-Go2W-Velocity

# 指定某个 checkpoint
python scripts/rsl_rl/play.py --task Unitree-Go2W-Velocity \
  --checkpoint logs/rsl_rl/unitree_go2w_velocity/<run>/model_XXXX.pt

# 无显示器时录视频
python scripts/rsl_rl/play.py --task Unitree-Go2W-Velocity \
  --video --video_length 400 --num_envs 1 \
  --checkpoint logs/rsl_rl/unitree_go2w_velocity/<run>/model_XXXX.pt
```

脚本封装：

```bash
./unitree_rl_lab.sh -p --task Unitree-Go2W-Velocity
```

回放成功后，同一次运行目录下还会导出 `exported/policy.onnx` 和 `params/deploy.yaml`，可供后续部署使用。

## 安装 Isaac Sim / Isaac Lab

二选一。完整的 conda 顺序在 [`env-config`](https://github.com/wenhe-123/issac-sim/tree/env-config) 分支。仓库里的 `isaaclab/` 是 Isaac Lab 3.0.0 源码备份，本机已经装过 Lab 时可以不看。

### 官网下载

Isaac Sim 大约 18GB，下载时间会比较长，中途不要中断。

```bash
conda create -n env_isaaclab python=3.12 -y
conda activate env_isaaclab
python -m pip install -U pip
python -m pip install "isaacsim[all,extscache]==6.2.0.0" \
  --extra-index-url https://pypi.nvidia.com
python -m pip install -U torch==2.11.0 torchvision==0.26.0 \
  --index-url https://download.pytorch.org/whl/cu130
```

Isaac Lab 3.0.0：

```bash
curl -fL --retry 5 -o IsaacLab-3.0.0.tar.gz \
  https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz
tar -xzf IsaacLab-3.0.0.tar.gz
cd IsaacLab-3.0.0
./isaaclab.sh -i core
```

### 公司内网直接传

已经下好的人把 conda 环境和 Isaac Lab 源码传给需要的人，对方不用再走官网。两台机器要能互相 SSH。

```bash
rsync -aH --info=progress2 "$HOME/env_isaaclab/" 用户名@对方机器:~/env_isaaclab/
rsync -aH --info=progress2 "$HOME/IsaacLab/" 用户名@对方机器:~/IsaacLab/
```

对方收到后激活环境，再回到上面的「准备环境」安装 `unitree_rl_lab`：

```bash
conda activate env_isaaclab
cd ~/IsaacLab && ./isaaclab.sh -i core
```
