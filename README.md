# issac-sim

在一台新的 Linux 机器上，从拿到目录到打开 Isaac Sim 窗口，按下面的顺序做。系统要求：Ubuntu 22.04 或更新的 x86_64、至少 32GB 内存、16GB 显存、NVIDIA 驱动 `580.65.06` 或更新。

Isaac Lab 是 `isaaclab/`。Isaac Sim 6.2.0.0 是 `vendor/site-packages/isaacsim`，大约 18GB。`git clone` 只能拿到源码，拿不到 Isaac Sim。Isaac Sim 用第 1 步的内网拷贝。

## 1. 把完整目录拷过来

在已经有 `issac-sim` 的机器上执行。把 `用户名`、`目标机器`、`目标目录` 换成实际值。

```bash
tar -C $HOME -cf issac-sim.tar issac-sim
scp issac-sim.tar 用户名@目标机器:目标目录/
```

在目标机器上解包，并确认 Isaac Sim 在里面：

```bash
cd 目标目录
tar -xf issac-sim.tar
cd issac-sim
test -d vendor/site-packages/isaacsim && echo "Isaac Sim 已就位"
```

同一内网里也可以直接同步，中断后能接着传：

```bash
rsync -aH --info=progress2 $HOME/issac-sim/ 用户名@目标机器:目标目录/issac-sim/
```

下面所有命令都在目标机器上、仓库根目录 `issac-sim/` 里执行。后文用 `仓库根目录` 表示这个路径。

## 2. 检查显卡驱动

```bash
nvidia-smi
```

能看到显卡名称，并且驱动版本不低于 `580.65.06`，再继续。看不到显卡就先安装对应驱动，不要往下装环境。

## 3. 安装编译工具

```bash
sudo apt update
sudo apt install -y cmake build-essential
```

## 4. 安装 Miniconda

已经能运行 `conda` 就跳过这一步。

```bash
curl -fsSL -o "$HOME/Miniconda3.sh" https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash "$HOME/Miniconda3.sh" -b -p "$HOME/miniconda3"
"$HOME/miniconda3/bin/conda" init bash
source "$HOME/.bashrc"
```

确认：

```bash
conda --version
```

## 5. 创建 conda 环境并安装 PyTorch

环境名固定为 `env_isaaclab`，Python 为 3.12。PyTorch 使用本机验证过的 `2.11.0+cu130`。

```bash
conda create -n env_isaaclab python=3.12 -y
conda activate env_isaaclab
python -m pip install -U pip
python -m pip install -U torch==2.11.0 torchvision==0.26.0 \
  --index-url https://download.pytorch.org/whl/cu130
python -c 'import torch; print(torch.__version__, torch.cuda.is_available())'
```

最后一行应是：

```text
2.11.0+cu130 True
```

`False` 表示当前这个环境没有用上 GPU，先解决驱动或 PyTorch 安装，再继续。

## 6. 把 Isaac Sim 接到这个环境

这一步只建立符号链接，不从 NVIDIA 下载。必须先 `conda activate env_isaaclab`，并且当前目录是仓库根目录。

```bash
cd 仓库根目录
SITE=$(python -c 'import site; print(site.getsitepackages()[0])')
shopt -s nullglob
for name in isaacsim omni pxr warp usd_exchange.libs usdex \
            isaacsim*.dist-info omniverseclient-*.dist-info \
            usd_exchange-*.dist-info warp_lang-*.dist-info; do
  ln -sfn "$PWD/vendor/site-packages/$name" "$SITE/$name"
done
python -c 'import isaacsim,inspect,os; print(os.path.dirname(inspect.getfile(isaacsim)))'
```

打印出的路径必须在本仓库的 `vendor/site-packages/isaacsim` 下面。

## 7. 安装 Isaac Lab

环境仍然要处于激活状态。

```bash
cd 仓库根目录/isaaclab
./isaaclab.sh -i
```

这条命令把 Isaac Lab 源码装进 `env_isaaclab`。安装结束后不要关掉这个终端。

## 8. 打开仿真窗口

```bash
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

出现仿真窗口即安装完成。第一次启动会生成 Kit 缓存，需要几分钟。

## 以后每次使用

新开一个终端时执行：

```bash
conda activate env_isaaclab
cd 仓库根目录/isaaclab
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```
