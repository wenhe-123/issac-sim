# issac-sim

在一台新的 Linux 机器上，从零装到能打开 Isaac Sim 窗口。系统要求：Ubuntu 22.04 或更新的 x86_64、至少 32GB 内存、16GB 显存、NVIDIA 驱动 `580.65.06` 或更新。

Isaac Lab **3.0.0** 在 `isaaclab/`。Isaac Sim **6.2.0.0** 约 18GB。已有这份安装的人可以通过公司内网直接传给需要的人，不必再走官网。

## 1. 检查显卡驱动

```bash
nvidia-smi
```

能看到显卡名称，并且驱动版本不低于 `580.65.06`，再继续。

## 2. 安装编译工具

```bash
sudo apt update
sudo apt install -y cmake build-essential
```

## 3. 安装 Miniconda

已经能运行 `conda` 就跳过。

```bash
curl -fsSL -o "$HOME/Miniconda3.sh" https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash "$HOME/Miniconda3.sh" -b -p "$HOME/miniconda3"
"$HOME/miniconda3/bin/conda" init bash
source "$HOME/.bashrc"
conda --version
```

## 4. 创建环境并安装 PyTorch

```bash
conda create -n env_isaaclab python=3.12 -y
conda activate env_isaaclab
python -m pip install -U pip
python -m pip install -U torch==2.11.0 torchvision==0.26.0 \
  --index-url https://download.pytorch.org/whl/cu130
python -c 'import torch; print(torch.__version__, torch.cuda.is_available())'
```

最后一行应是 `2.11.0+cu130 True`。

## 5. 取得 Isaac Sim 和 Isaac Lab

二选一。

### 5A. 公司内网拷贝

已经下好的人把整个 `issac-sim` 目录（含 `vendor/site-packages/isaacsim`）传给需要的人。这一份就是官网的 `isaacsim[all,extscache]==6.2.0.0` 和 Isaac Lab 3.0.0，不用再从 NVIDIA 下载。

在已有目录的机器上推给对方：

```bash
rsync -aH --info=progress2 "$HOME/issac-sim/" 用户名@对方机器:目标目录/issac-sim/
```

或由对方从已有目录的机器拉：

```bash
rsync -aH --info=progress2 用户名@已有机器:$HOME/issac-sim/ 目标目录/issac-sim/
```

对方确认：

```bash
test -d 目标目录/issac-sim/vendor/site-packages/isaacsim && echo "Isaac Sim 已就位"
```

然后做第 6 步，把这份 Isaac Sim 链进 conda 环境。不要再执行第 5B 步。

### 5B. 官网下载

下载量大约 18GB，时间会比较长，中途不要中断。

Isaac Sim：

```bash
conda activate env_isaaclab
python -m pip install "isaacsim[all,extscache]==6.2.0.0" \
  --extra-index-url https://pypi.nvidia.com
```

Isaac Lab 3.0.0：

```bash
curl -fL --retry 5 -o IsaacLab-3.0.0.tar.gz \
  https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz
tar -xzf IsaacLab-3.0.0.tar.gz
mv IsaacLab-3.0.0 isaaclab
```

官网安装会把 Isaac Sim 直接装进当前 conda 环境，跳过第 6 步，从第 7 步继续。`isaaclab` 目录要在你执行第 7 步时所在的位置。

## 6. 把内网拷来的 Isaac Sim 接到环境

只在走了第 5A 步时做。必须已经 `conda activate env_isaaclab`，当前目录是拷来的 `issac-sim` 根目录。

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

打印出的路径必须在 `vendor/site-packages/isaacsim` 下面。

## 7. 安装 Isaac Lab

```bash
conda activate env_isaaclab
cd 仓库根目录/isaaclab
./isaaclab.sh -i
```

## 8. 打开仿真窗口

```bash
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

出现仿真窗口即安装完成。第一次启动会生成缓存，需要几分钟。

## 以后每次使用

```bash
conda activate env_isaaclab
cd 仓库根目录/isaaclab
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```
