# issac-sim

系统要求：Ubuntu 22.04 或更新的 x86_64、至少 32GB 内存、16GB 显存、NVIDIA 驱动 `580.65.06` 或更新。

下面的命令都假设你已经在 `issac-sim` 根目录。新开了终端的话，先 `cd` 回到这个目录再继续。

## 1. 安装编译工具

```bash
sudo apt update
sudo apt install -y cmake build-essential
```

## 2. 安装 conda

终端里执行 `conda --version` 能看到版本号，就跳过这一节。

```bash
curl -fL --retry 5 -o "$HOME/Anaconda3.sh" https://repo.anaconda.com/archive/Anaconda3-2026.07-1-Linux-x86_64.sh
bash "$HOME/Anaconda3.sh" -b -p "$HOME/anaconda3"
rm -f "$HOME/Anaconda3.sh"
source "$HOME/anaconda3/etc/profile.d/conda.sh"
conda init bash
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
hash -r
conda --version
```

安装包大约 1.2GB，下载需要一些时间。`-b` 表示不进入交互安装，装到 `$HOME/anaconda3`。`conda init bash` 写入 `~/.bashrc`，之后新开的终端可以直接用 `conda`。当前这个终端靠 `source .../conda.sh` 马上生效。

如果后面提示找不到 `conda`，再执行一次：

```bash
source "$HOME/anaconda3/etc/profile.d/conda.sh"
```

## 3. 创建环境并安装 PyTorch

环境名是 `env_isaaclab`，Python 3.12。PyTorch 用 `2.11.0+cu130`。

```bash
conda create -n env_isaaclab python=3.12 -y
conda activate env_isaaclab
python -m pip install -U pip
python -m pip install -U torch==2.11.0 torchvision==0.26.0 \
  --index-url https://download.pytorch.org/whl/cu130
python -c 'import torch; print(torch.__version__, torch.cuda.is_available())'
```

最后一行应是 `2.11.0+cu130 True`。如果是 `False`，先把驱动或 PyTorch 装好再往下做。

## 4. 取得 Isaac Sim 和 Isaac Lab

### 官网下载

下载量大约 18GB，时间会比较长，中途不要中断。下面两条都在 `issac-sim` 根目录执行。

Isaac Sim 会直接装进已经激活的 `env_isaaclab`：

```bash
conda activate env_isaaclab
python -m pip install "isaacsim[all,extscache]==6.2.0.0" \
  --extra-index-url https://pypi.nvidia.com
```

Isaac Lab 3.0.0 解压后放在当前目录的 `isaaclab/`：

```bash
curl -fL --retry 5 -o IsaacLab-3.0.0.tar.gz \
  https://github.com/isaac-sim/IsaacLab/archive/refs/tags/v3.0.0.tar.gz
tar -xzf IsaacLab-3.0.0.tar.gz
mv IsaacLab-3.0.0 isaaclab
```

走官网下载时，Isaac Sim 已经在 conda 环境里，直接做第 5 步。

### 让 wenhe 用飞书传

也可以联系 wenhe，让他把已经下好的文件用飞书发过来。收到后放进当前这个 `issac-sim` 目录，目录里应有 `vendor/site-packages/isaacsim` 和 `isaaclab/`。

然后仍停在 `issac-sim` 根目录，把 Isaac Sim 接到环境里。这里不需要再 `cd`：

```bash
conda activate env_isaaclab
SITE=$(python -c 'import site; print(site.getsitepackages()[0])')
shopt -s nullglob
for name in isaacsim omni pxr warp usd_exchange.libs usdex \
            isaacsim*.dist-info omniverseclient-*.dist-info \
            usd_exchange-*.dist-info warp_lang-*.dist-info; do
  ln -sfn "$PWD/vendor/site-packages/$name" "$SITE/$name"
done
python -c 'import isaacsim,inspect,os; print(os.path.dirname(inspect.getfile(isaacsim)))'
```

打印出的路径应包含当前目录下的 `vendor/site-packages/isaacsim`。

## 5. 安装 Isaac Lab

环境保持激活。从 `issac-sim` 根目录进入旁边的 `isaaclab`：

```bash
conda activate env_isaaclab
cd isaaclab
./isaaclab.sh -i
```

## 6. 打开仿真窗口

这一步已经在 `isaaclab` 目录里：

```bash
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

出现仿真窗口即安装完成。第一次启动会生成缓存，需要几分钟。

## 以后每次使用

新开终端后，先回到 `issac-sim` 根目录，再进入 `isaaclab`：

```bash
conda activate env_isaaclab
cd isaaclab
export OMNI_KIT_ACCEPT_EULA=yes
./isaaclab.sh -p scripts/tutorials/00_sim/create_empty.py --viz kit
```

如果新终端不在 `issac-sim` 里，把 `cd isaaclab` 换成实际路径，例如 `cd /path/to/issac-sim/isaaclab`。
