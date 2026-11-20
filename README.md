# issac-sim

在一台新的 Linux 机器上，从零装到能打开 Isaac Sim 窗口。系统要求：Ubuntu 22.04 或更新的 x86_64、至少 32GB 内存、16GB 显存、NVIDIA 驱动 `580.65.06` 或更新。

Isaac Lab **3.0.0** 在 `isaaclab/`。Isaac Sim **6.2.0.0** 约 18GB。已经装好的人可以通过公司内网把目录传给需要的人，不必再走官网。

下面的命令默认你已经在 `issac-sim` 根目录。新开终端后先执行：

```bash
cd issac-sim
```

如果仓库不在家目录，把路径换成实际位置，例如 `cd /path/to/issac-sim`。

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

终端里已经能运行 `conda --version` 就跳过这一节。

```bash
curl -fsSL -o "$HOME/Miniconda3.sh" https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash "$HOME/Miniconda3.sh" -b -p "$HOME/miniconda3"
rm -f "$HOME/Miniconda3.sh"
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda init bash
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
hash -r
conda --version
```

`-b` 是免交互安装，装到 `$HOME/miniconda3`。`conda init bash` 会写入 `~/.bashrc`，以后新开的终端可以直接用 `conda`。当前这个终端靠上面的 `source .../conda.sh` 立刻生效。

如果接下来提示找不到 `conda`，再执行一次：

```bash
source "$HOME/miniconda3/etc/profile.d/conda.sh"
```

## 4. 创建环境并安装 PyTorch

环境名是 `env_isaaclab`，Python 3.12。PyTorch 用本机验证过的 `2.11.0+cu130`。

```bash
conda create -n env_isaaclab python=3.12 -y
conda activate env_isaaclab
python -m pip install -U pip
python -m pip install -U torch==2.11.0 torchvision==0.26.0 \
  --index-url https://download.pytorch.org/whl/cu130
python -c 'import torch; print(torch.__version__, torch.cuda.is_available())'
```

最后一行应是 `2.11.0+cu130 True`。如果是 `False`，先解决驱动或 PyTorch，再往下做。

## 5. 取得 Isaac Sim 和 Isaac Lab

二选一。仍在 `issac-sim` 根目录。

### 5A. 公司内网拷贝

已经下好的人把整个 `issac-sim` 目录传给需要的人，里面包含 `vendor/site-packages/isaacsim` 和 `isaaclab/`。这就是官网的 `isaacsim[all,extscache]==6.2.0.0` 和 Isaac Lab 3.0.0，不用再从 NVIDIA 下载。

在已有目录的机器上推给对方：

```bash
rsync -aH --info=progress2 "$HOME/issac-sim/" 用户名@对方机器:目标目录/issac-sim/
```

或由对方从已有目录的机器拉：

```bash
rsync -aH --info=progress2 用户名@已有机器:$HOME/issac-sim/ 目标目录/issac-sim/
```

对方解到本地后，进入仓库根目录确认：

```bash
cd issac-sim
test -d vendor/site-packages/isaacsim && echo "Isaac Sim 已就位"
```

然后做第 6 步。不要再执行第 5B 步。

### 5B. 官网下载

下载量大约 18GB，时间会比较长，中途不要中断。当前目录是 `issac-sim` 根目录。

Isaac Sim 会直接装进已经激活的 `env_isaaclab`：

```bash
conda activate env_isaaclab
python -m pip install "isaacsim[all,extscache]==6.2.0.0" \
  --extra-index-url https://pypi.nvidia.com
```

Isaac Lab 3.0.0 解压后放在当前目录的 `isaaclab/`：

```bash
cd issac-sim
curl -fL --retry 5 -o IsaacLab-3.0.0.tar.gz \
  https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz
tar -xzf IsaacLab-3.0.0.tar.gz
mv IsaacLab-3.0.0 isaaclab
```

走官网安装时，Isaac Sim 已经在 conda 环境里，跳过第 6 步，从第 7 步继续。

## 6. 把内网拷来的 Isaac Sim 接到环境

只在走了第 5A 步时做。先激活环境，并留在 `issac-sim` 根目录，不要再 `cd` 到别的地方。

```bash
conda activate env_isaaclab
cd issac-sim
SITE=$(python -c 'import site; print(site.getsitepackages()[0])')
shopt -s nullglob
for name in isaacsim omni pxr warp usd_exchange.libs usdex \
            isaacsim*.dist-info omniverseclient-*.dist-info \
            usd_exchange-*.dist-info warp_lang-*.dist-info; do
  ln -sfn "$PWD/vendor/site-packages/$name" "$SITE/$name"
done
python -c 'import isaacsim,inspect,os; print(os.path.dirname(inspect.getfile(isaacsim)))'
```

打印出的路径必须在当前仓库的 `vendor/site-packages/isaacsim` 下面。

## 7. 安装 Isaac Lab

环境保持激活。从 `issac-sim` 根目录进入 `isaaclab`：

```bash
conda activate env_isaaclab
cd issac-sim/isaaclab
./isaaclab.sh -i
```

如果你已经在 `issac-sim` 根目录，把第二行换成 `cd isaaclab` 即可。

## 8. 打开仿真窗口

这一步仍在 `issac-sim/isaaclab` 目录里执行：

```bash
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

出现仿真窗口即安装完成。第一次启动会生成缓存，需要几分钟。

## 以后每次使用

新开一个终端后：

```bash
conda activate env_isaaclab
cd issac-sim/isaaclab
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

仓库如果不在当前目录下，把 `cd issac-sim/isaaclab` 换成实际路径，例如 `cd /path/to/issac-sim/isaaclab`。
