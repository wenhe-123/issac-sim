# issac-sim

本机 Isaac Lab / Isaac Sim 官方下载的整理备份。

## 目录

| 路径 | 内容 |
| --- | --- |
| `isaaclab/` | Isaac Lab **3.0.0** 源码 |
| `manifest/isaacsim-6.2.0.0.txt` | Isaac Sim **6.2.0.0** 的版本和安装命令 |

## Isaac Lab

来源：<https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz>

本目录是该压缩包的解压结果，对应本机 `/home/duanwh/IsaacLab-3.0.0.tar.gz`。与正在使用的 `/home/duanwh/IsaacLab` 相比，源码一致。下面这些本机安装产物没有放进来：

- `__pycache__/`、`*.pyc`、`*.egg-info/`
- 本机生成的 `pyrightconfig.json`、`.vscode/`
- 空的 `videos/`

在已有 Isaac Sim 环境里安装这一份源码：

```bash
cd isaaclab
./isaaclab.sh -i core
```


官方压缩包里有 369 个 Git LFS 指针，对应的二进制不在压缩包中，因此没有上传：

- `isaaclab/source/isaaclab_tasks/test/golden_images/` 和 `golden_stages/` 的测试对照图
- 文档里的 4 个任务预览 mp4 和 1 个 webp

## Isaac Sim

6.2.0.0 通过 uv 装在 `/home/duanwh/env_isaaclab`，包本体约 18GB，其中 28 个文件超过 100MB。安装命令和路径见 `manifest/isaacsim-6.2.0.0.txt`。二进制安装包留在虚拟环境里，不进入本仓库。

## Unitree RL Lab

这个分支在 Isaac Lab 3.0.0 旁边放了适配 Isaac Sim 6.2 / Isaac Lab 3 的 Unitree 训练代码，以及训练实际加载的 G1 模型。日志、视频和 checkpoint 没有放进来。

| 路径 | 内容 |
| --- | --- |
| `unitree_rl_lab/` | Unitree 训练与部署代码。G1 速度任务可在 Newton 和 PhysX 之间切换 |
| `unitree_model/` | 代码调用的 G1 29dof USD。Go2、H1、Go2W 的模型不在这份下载里 |

`unitree_model` 和 `unitree_rl_lab` 是同级目录。`UNITREE_MODEL_DIR` 默认指向这个位置，也可以用同名环境变量覆盖。
