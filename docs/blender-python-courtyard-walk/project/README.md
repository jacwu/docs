# 《柠檬庭院》工程与运行方法

[返回制作过程](../blender-python-courtyard-walk.md) · [成片](../media/limonaia.mp4) · [镜头拆解](../walkthrough.html) · [Python 源码](src/) · [素材来源](credits.md)

只想看相机路线和渲染数据，可以直接做第一步。要在 Blender 里打开场景，执行第二、三步。建议先渲染一张图，再决定是否跑全片。

## 1. 查看路线和渲染耗时

从仓库根目录进入工程目录。以下示例在 macOS 使用 Python 3.14 运行，查看路线和统计数据只需要 Python 标准库。

```bash
cd docs/blender-python-courtyard-walk/project
python3.14 render_times.py
python3.14 - <<'PY'
from src.walk import fps, position

for frame in (334, 449, 501, 621, 813, 958):
    t = (frame - 1) / fps
    (x, y, z), (yaw, pitch, roll), focus, ev = position(t)
    print(f"{frame:4}  {t:5.2f}s  x={x:5.2f}  y={y:5.2f}  "
          f"pitch={pitch:6.2f}°  focus={focus:.2f}m")
PY
```

数据来自 [walk.py](src/walk.py) 和 [render-times.csv](../render-times.csv)。`pitch` 为负时表示低头，为正时表示抬头。坐标和对焦距离都以米为单位。

## 2. 准备环境和素材

需要 Blender 5.2.1 LTS，并确保命令行能调用 `curl`、`ffmpeg` 和 `ffprobe`。外部 Python 的依赖版本见 [requirements.txt](requirements.txt)。`bpy` 由 Blender 提供。

在上一步的 `project` 目录中执行以下命令。

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python render.py checksum
python render.py mix
python prepare_assets.py
python prepare_assets.py --check
```

[prepare_assets.py](prepare_assets.py) 按 [assets.json](assets.json) 下载 273 个 Poly Haven 文件，共约 352.50 MB。脚本检查文件大小和 SHA-256。下载中断后可重新执行，已经通过校验的文件会跳过。

如果本地已有完整工程的素材，可用 `python prepare_assets.py --from-dir /path/to/assets` 代替下载命令。脚本需要的是包含 `qwantani`、`stone_pathway` 等子目录的 `assets` 目录。

## 3. 重建场景，检查一张图

```bash
python render.py rebuild --preset master
python render.py verify
python render.py frame --frame 958 --preset study
```

[render.py](render.py) 启动 Blender 执行 [run.py](src/run.py)，在当前工程目录生成 `Limonaia_rebuilt_master.blend`。保存后重新打开，时间轴停在第 958 帧。修改模型前可以另存为新文件，用 `--scene my_version.blend` 指定它。场景文件和素材采用相对路径，另存时请保留目录结构。

脚本在 macOS 上会查找标准应用目录。通过环境变量 `BLENDER` 可以指定其他可执行文件路径。选择设备时，默认自动检测 GPU，也可以用 `--device CPU` 指定处理器。

`verify` 核对外部文件、相机、动画和时间轴。单帧命令将调色后的 PNG 写入 `preview`，终端最后一行会打印路径。单帧预览不使用相邻画面降噪。建议对照以下几个画面检查构图。

| 第 449 帧，喷泉 | 第 621 帧，树冠 | 第 958 帧，回望别墅 |
|---|---|---|
| ![喷泉](../images/frame06.jpg) | ![逆光](../images/frame08.jpg) | ![别墅](../images/frame10.jpg) |

## 4. 渲染全片

| 档位 | Cycles 原始尺寸 | 输出尺寸 | 每像素最高采样 |
|---|---|---|---:|
| `quick` | 896×504 | 1280×720 | 5 |
| `study` | 1280×720 | 1280×720 | 15 |
| `master` | 1920×1080 | 1920×1080 | 48 |

建议预留约 25 GB 可用空间。使用默认工程和正式档位时，以下命令会输出 `Limonaia_master_048_share.mp4`。

```bash
python render.py movie --preset master --share
```

中断后重新执行同一条命令，可以复用已完成的帧。去掉 `--share` 可以用同一组 PNG 输出 CRF 15 的高质量版。若要检查随文提供的 MP4，可在准备好 FFmpeg 和 FFprobe 后单独运行以下命令。

```bash
python src/encode.py check ../media/limonaia.mp4 --check
```

## 5. 只重做后期

完整渲染结束后，`render` 下的任务子目录里应有 `0001.exr` 到 `1380.exr`。例如调整了 [grade.py](src/grade.py) 中的曝光曲线，可以在 `project` 目录执行下面的命令。将 `JOB` 改成实际子目录名。

```bash
JOB=替换为实际的子目录名
python src/finish.py "$JOB" graded_v2 --w 1920
python src/encode.py graded_v2 graded_v2.mp4 --share
python render_times.py --exr "render/$JOB" > timings.csv
```

默认降噪使用前后各两帧。例如处理第 424～453 帧，至少要有第 422～455 帧。只有一张 EXR 时，可给 `finish.py` 加上 `--start 449 --last 449 --window 0` 单独检查第 449 帧。
