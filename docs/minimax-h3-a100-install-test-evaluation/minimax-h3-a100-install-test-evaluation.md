# 在 A100 上安装 MiniMax H3：部署、视频评估与性能实测

本文记录在一台 NVIDIA A100 40GB Linux 机器上安装 MiniMax H3、运行 ComfyUI 工作流、生成多场景视频，并评估画面、语音与运行性能的过程。测试使用量化权重，覆盖人物、物体、动物、液体、机械和简单物理交互。

## 目录

- 一、确定任务和测试范围
- 二、准备环境与量化模型
- 三、安装、校验与运行工作流
- 四、20 个场景批量测试
- 五、设计视频评估方法
- 六、逐场景评估结果与典型证据
- 七、不同分辨率下的速度与资源变化

---

## 一、确定任务和测试范围

### 1.1 本次要回答的问题

本次实验关注三个问题：单张 A100 能否运行选定的 H3 量化工作流；生成结果能否完成具体的视觉和语音任务；分辨率变化后，单条视频的生成速度、显存、CPU 和内存如何变化。

采用 ComfyUI 的原因是本次模型打包、加载节点和音视频输出可以在同一张工作流中连接，便于保存参数、提交 API 请求和记录节点事件。这是本次选择的运行方式，实验没有比较其他推理框架。

### 1.2 测试范围

| 阶段 | 数量 | 用途 | 评估范围 |
|---|---:|---|---|
| 初始基准 | 1 条 | 倒茶场景，确认模型与音视频输出链路 | 文件、画面抽样、音频信号 |
| 多场景批量 | 20 条 | 验证人物、物体与交互任务 | 文件、视觉任务核对、音频信号；其中一条做 ASR |
| 分辨率性能 | 4 条 | 4 档分辨率，每档取一条独立生成记录 | 完整解码、执行时间与资源使用 |

---

## 二、准备环境与量化模型

### 2.1 实际运行环境

| 项目 | 配置 |
|---|---|
| 操作系统 | Ubuntu 24.04.4 LTS |
| GPU | NVIDIA A100-SXM4-40GB，标称 40960 MiB 显存 |
| 驱动 | 580.82.07 |
| CPU | Intel Xeon @ 2.20GHz；虚拟机可见 6 个物理核、12 个逻辑 CPU |
| 系统内存 | 83.47 GiB |
| 磁盘 | 约 235.68 GiB，总量；环境快照时可用约 191 GiB |
| Python | 3.13.16 |
| PyTorch / CUDA 构建 | 2.14.1+cu130 / 13.0 |
| ComfyUI | 0.43.0 |
| comfy-kitchen | 0.2.40 |
| Transformers | 5.21.0 |
| ComfyUI 前端 | 1.57.6 |
| 加载与注意力路径 | PyTorch attention、cudaMallocAsync、DynamicVRAM |

### 2.2 为什么选择这组量化文件

本次使用 [Comfy-Org/MiniMax-H3](https://huggingface.co/Comfy-Org/MiniMax-H3) 中面向 ComfyUI 打包的模型文件，包含视频生成主模型、Qwen3-VL 文本编码器，以及视频和音频 VAE。该仓库说明在 PyTorch cu130 可用时优先选择 `int8_convrot` 路径，并说明其 NVFP4 文本编码器不要求 Blackwell GPU。实际 A100 测试验证了下面这组文件可以完成本次工作流。

| 组件 | 文件 | 大小，GB |
|---|---|---:|
| 主模型 | `minimax_h3_fl2va_pruned_int8_convrot.safetensors` | 20.97 |
| 文本编码器 | `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | 15.69 |
| 视频 VAE | `minimax_h3_video_vae_int8_convrot.safetensors` | 2.81 |
| 音频 VAE | `minimax_h3_audio_vae_fp32.safetensors` | 0.61 |
| 合计 | 4 个文件 | **40.07** |

这是不同组件采用不同精度的组合，不能把整个工作流简单称为“全模型 4-bit”。磁盘权重总量也不等于运行显存需求：模型分阶段加载、内存管理、缓存和中间张量都会影响实际占用。

---

## 三、安装、校验与运行工作流

### 3.1 安装过程与版本记录

安装按以下顺序进行：获取 ComfyUI；安装 CUDA 版 PyTorch；安装 ComfyUI 依赖和 `huggingface_hub`；补齐 FFmpeg；确认 CUDA 可用；记录提交与依赖；下载并校验模型；启动服务并检查节点。

当日使用的主要安装命令如下，原始实现见 [安装脚本](installation/h3_setup.py)：

```bash
git clone --depth 1 https://github.com/Comfy-Org/ComfyUI.git /content/ComfyUI

python -m pip install --upgrade torch torchvision torchaudio \
  --index-url https://download.pytorch.org/whl/cu130 \
  --timeout 30 --retries 2

python -m pip install -r /content/ComfyUI/requirements.txt huggingface_hub \
  --timeout 30 --retries 2
```

如果系统缺少 FFmpeg，再通过系统包管理器安装。随后检查 `torch.cuda.is_available()`、GPU 名称及 CUDA 构建版本，并保存 `git rev-parse HEAD` 和 `pip freeze`。

### 3.2 下载文件并核对大小与哈希

模型放入如下目录：

```text
ComfyUI/models/
├── diffusion_models/
│   └── minimax_h3_fl2va_pruned_int8_convrot.safetensors
├── text_encoders/
│   └── qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
└── vae/
    ├── minimax_h3_video_vae_int8_convrot.safetensors
    └── minimax_h3_audio_vae_fp32.safetensors
```

下载脚本先读取仓库元数据，获得实际 revision 和文件清单，再下载对应 revision 的文件，逐个检查文件长度及 SHA-256。原始代码见 [下载与校验脚本](installation/h3_download.py)。

如果要按本文的文件清单重新下载，可以在文章附件目录使用以下逻辑。这里的 revision 来自已保存的清单，不会重新选择当前最新模型：

```python
import hashlib
import json
from pathlib import Path
from huggingface_hub import hf_hub_download

manifest = json.loads(Path("installation/h3_model_manifest.json").read_text())
model_dir = Path("/content/ComfyUI/models")

for item in manifest["files"]:
    path = Path(hf_hub_download(
        repo_id=manifest["repo"],
        revision=manifest["revision"],
        filename=item["file"],
        local_dir=model_dir,
    ))
    assert path.stat().st_size == item["bytes"], path
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    assert digest.hexdigest() == item["sha256"], path
    print("verified:", item["file"])
```

### 3.3 启动服务与工作流

在 ComfyUI 目录中，实际启动参数如下：

```bash
python -u main.py --listen 127.0.0.1 --port 8188 \
  --disable-auto-launch --preview-method none --reserve-vram 4
```

服务启动后，检查 `/system_stats`、节点定义和队列接口，确认模型加载节点与 H3 节点存在，再提交第一条任务。`--reserve-vram 4` 是本次配置的一部分，后文的显存结果也包含该配置的影响。

工作流的主要连接顺序为：

```text
主模型 + 文本编码器 + 视频/音频 VAE
                   ↓
MiniMaxH3ImageToVideo：提示词、尺寸、帧数、可选首帧
                   ↓
RandomNoise + BasicGuider + SamplerCustomAdvanced
                   ↓
视频 VAE 解码 + 音频 VAE 解码
                   ↓
CreateVideo（24 fps）→ SaveVideo（MP4）
```

采样器使用 `res_multistep`，调度器为 `simple`，20 steps，denoise=1。原始 API 图见 [工作流 JSON](installation/h3_workflow_api.json)，提交、轮询和验证过程见 [单条测试脚本](installation/h3_run_test.py)。本次没有叠加 Turbo、LoRA 或自定义注意力扩展进行比较。

### 3.4 怎样确认任务真的完成

客户端通过 `/prompt` 提交图，获得 `prompt_id`；轮询 `/history/{prompt_id}`，确认成功状态并找到输出文件；最后用 FFprobe 检查媒体信息，再用 FFmpeg 完整解码。

本次统一的输出规格为 **124 帧、24 fps、约 5.167 秒**，MP4 中的视频编码为 H.264，音频为 AAC、32kHz 双声道。保存出文件之后，还需要继续检查画面任务、声音内容和音画关系。

---

## 四、20 个场景批量测试

### 4.1 批量场景与人物参考

20 个场景包含参考人物问候、拉花、小提琴、陶艺、舞蹈、打蛋、精密装配、开伞、宇航员、递书、冰块、齿轮、纸鹤、折毛巾、接球、蜂鸟、帆船、模型火车、牛顿摆和雨夜汽车。

参考人物使用已有口播素材 **1 秒处的画面作为首帧**，输出尺寸为 480×864；其余 19 条使用 864×480。输入没有带入原始语音，也没有进行声线克隆。人物案例检验的是参考画面的外观保持和指定台词生成，不能据此声称复现了原人物声音。

每条固定 124 帧、24 fps、20 steps，使用各自保存的种子。完整英文提示词、尺寸与种子见 [20 场景配置](batch20/scenes.json)。配置中的“同步音频”是生成要求，是否实现仍由评估结果决定。

### 4.2 批量执行结果

| 指标 | 实测结果 |
|---|---:|
| 生成成功 | 20 / 20，无重试 |
| 服务端执行时间，平均 | 77.655 秒 / 条 |
| 中位数 / P90 | 77.018 / 77.566 秒 |
| 最短 / 最长 | 76.545 / 88.375 秒 |
| 服务端执行时间合计 | 1553.091 秒 |
| 批量墙钟时间 | 1608.5 秒，约 26 分 49 秒 |
| 逐任务轮询观测显存峰值 | 37490 MiB，约 36.61 GiB |

服务端时间来自 `execution_start → execution_success`，排除安装、下载、排队和客户端验收。批量墙钟包含轮询、复制、验证等额外步骤。最长的 88.375 秒对应竖屏人物参考任务；本组已经热身，不能代表新机器的冷启动速度。

![20 场景服务端执行时间](batch20/performance/latency_chart.png)

连续资源监测从第 6 条任务中途开始，共记录 582 个样本，因此只覆盖部分批次。已采到的区间可以分析，但不能回填前 5 条的 CPU、功耗和内存曲线。详见 [资源时间线](batch20/performance/resource_timelines.png) 和 [完整批量性能记录](batch20/performance/performance_summary.json)。

---

## 五、设计视频评估方法

### 5.1 把“能播放”和“完成任务”分开

评估设计参考 [VBench](https://github.com/Vchitect/VBench) 对主体、背景与时序等维度的拆分，以及 [AVGen-Bench](https://github.com/microsoft/AVGen-Bench) 对音频质量、语义和音画同步的区分。本文没有运行这两个框架的标准基准或评分模型，也没有把自选场景的分数当成官方排名。

具体分为三层：

| 层级 | 实际检查 | 能支持的结论 |
|---|---|---|
| 文件与信号 | 完整解码、尺寸、帧数、帧率、时间戳、黑帧、相邻完全重复帧、音轨 | 文件可用，输出规格符合预期 |
| 视觉与任务 | 按时间抽样，看主体、动作、接触、数量、结束状态与禁止项 | 可见内容是否完成具体要求 |
| 音频与联合验收 | 所有音轨的响度、峰值与安静窗口；参考人物增加 ASR | 音频信号和部分语音文本；同步与听感仍需另验 |

### 5.2 五个视觉维度与核心门槛

| 维度 | 权重 | 关注的问题 |
|---|---:|---|
| Q：单帧观感 | 15% | 构图、材质、曝光、可辨细节 |
| G：主体与几何 | 20% | 主体数量、外观、肢体和工具结构是否保持 |
| T：抽样时序一致性 | 20% | 抽样之间是否漂移、突变，动作是否连贯 |
| F：可见物理可信度 | 20% | 接触、持有、受力与因果顺序 |
| C：视觉提示词遵循 | 25% | 核心动作、顺序、结尾状态与禁止元素 |

每项用 1—5 分描述从严重失败到观察范围内充分达到的程度。五项都有证据时，计算本地视觉指数：

```text
视觉指数 = 100 × Σ [归一化权重 ×（评分 − 1）/ 4]，范围 0—100
归一化权重依次为 0.15、0.20、0.20、0.20、0.25。
```

这个指数只辅助整理本批样本，分项是序数尺度，不应把个位数差异当作精确质量差距。核心项无法判断时记为未知，不补零，也不计算完整指数。

**任务门槛优先于均分。** 牛顿摆即使金属材质很好，只要碰撞传递明显不成立，就不能作为物理演示通过；狗即使成功接球，只要结尾坐下，也没有完成“持续站立”的约束。

### 5.3 四类处置结果

“视觉候选”表示当前抽样中没有未解决的视觉核心失败，仍需相应音频和同步验收；“需要改进”表示存在可见指令偏差；“待复核”表示核心细节证据不足；“核心失败”表示已观察到关键因果或物理任务失败。

完整检查项、证据时间与下一步动作保存在 [逐条评估结果](evaluation/evaluation_results.json) 和 [评估协议](evaluation/protocol.json) 中。

---

## 六、逐场景评估结果与典型证据

### 6.1 20 条视频的最终处置

20 条均通过文件技术检查。内容层面为 **10 条视觉候选、7 条需要改进、2 条待复核、1 条核心失败**。初始倒茶基准另外统计，没有计入这 20 条。

| 编号与场景 | 结论 | 主要观察与证据 |
|---|---|---|
| 01 参考主播 | 视觉候选 | 外观与房间保持，中文 ASR 匹配；口型同步未知。[时序图](evaluation/sheets/01_reference_host.jpg) |
| 02 咖啡师拉花 | 视觉候选 | 末帧可辨心形，杯身有额外标记。[时序图](evaluation/sheets/02_barista_latte.jpg) |
| 03 小提琴手 | 视觉候选 | 人物、琴身与拉弓连续；音符和弓向对应未验。[时序图](evaluation/sheets/03_violinist.jpg) |
| 04 陶艺师 | 需要改进 | 黏土与转盘可信，抬高碗沿的指定动作不充分。[时序图](evaluation/sheets/04_potter.jpg) |
| 05 街舞者 | 需要改进 | 有转身和定格，但更接近整圈，偏离半转要求。[时序图](evaluation/sheets/05_dancer.jpg) |
| 06 厨师打蛋 | 需要改进 | 单个蛋黄可见；准备动作较长，分壳被遮挡。[时序图](evaluation/sheets/06_chef_egg.jpg) |
| 07 钟表匠装配 | 待复核 | 零件靠近表芯，但是否松开并正确落位看不清。[时序图](evaluation/sheets/07_watchmaker.jpg) |
| 08 雨中开伞 | 视觉候选 | 展开、举过头顶、微笑的动作顺序清楚。[时序图](evaluation/sheets/08_rain_umbrella.jpg) |
| 09 宇航员温室 | 视觉候选 | 宇航服、面孔和番茄稳定，服装有额外徽记。[时序图](evaluation/sheets/09_astronaut_greenhouse.jpg) |
| 10 图书管理员递书 | 视觉候选 | 机器人先接住红书，人后松手，交接顺序清楚。[时序图](evaluation/sheets/10_librarian_robot.jpg) |
| 11 橙汁与冰块 | 视觉候选 | 两块冰入杯、飞溅、平息完整；初始液位偏高。[时序图](evaluation/sheets/11_juice_ice.jpg) |
| 12 机械齿轮 | 待复核 | 可见转动；真实啮合与齿数转速比未验证。[时序图](evaluation/sheets/12_mechanical_gears.jpg) |
| 13 折纸鹤 | 视觉候选 | 折痕与身体保持，翅膀抬升和落下可辨。[时序图](evaluation/sheets/13_origami_crane.jpg) |
| 14 机器人折毛巾 | 需要改进 | 有抓取折叠，严格对半和边缘对齐证据不足。[时序图](evaluation/sheets/14_robot_towel.jpg) |
| 15 金毛犬接球 | 需要改进 | 接住并持球，但约 3 秒后坐下，违反站立结尾。[时序图](evaluation/sheets/15_dog_ball.jpg) |
| 16 蜂鸟悬停 | 视觉候选 | 悬停、靠近与退回清楚；高速翼相位未严格验证。[时序图](evaluation/sheets/16_hummingbird.jpg) |
| 17 帆船 | 需要改进 | 两片帆与人物样形体，偏离单帆、无人要求。[时序图](evaluation/sheets/17_sailboat.jpg) |
| 18 雪夜模型火车 | 视觉候选 | 微缩风格、轨道运动、暖窗和蒸汽较完整。[时序图](evaluation/sheets/18_miniature_train.jpg) |
| 19 牛顿摆 | 核心失败 | 左球反复独自摆动后右球才响应，碰撞因果不可信。[时序图](evaluation/sheets/19_newton_cradle.jpg) |
| 20 雨夜汽车 | 需要改进 | 有水花，但约 2 秒后近乎停车，背景有文字样招牌。[时序图](evaluation/sheets/20_rain_car.jpg) |

![本批视觉指数与音频响度；未知项不补分](evaluation/evaluation_overview.png)

左图是本地视觉评审结果，右图是实际音轨综合响度。它们分别描述不同问题，不能把两者合成“总体通过率”。10/20 也只表示本批的视觉候选比例，不是 H3 的总体成功率。

### 6.2 人物参考：外观保持和台词正确仍不足以证明口型合格

参考主播样本在抽样中保持了短发、白色上衣、房间和可见面部特征，能观察到眨眼、嘴形变化和结尾闭口。两个 ASR 的文本结果也符合指定问候句。

不过，静帧中存在嘴形变化，不等于嘴形与音素逐一对应；首帧条件下的短时外观保持，也不能证明长视频、转头或遮挡后的身份一致性。这一条适合进入人物画面候选，下一步应核对逐字语音、声线听感与口型同步。

![参考人物的 32 帧时序评估对照](evaluation/sheets/01_reference_host.jpg)

### 6.3 交互与风格化动作：先看顺序，再看表面质感

图书管理员递书的关键是“机器人接住后，人再松手”。时序对照中能够看到该顺序，书本末段有倾斜，但没有足够证据认定明显穿透。因此把它列为双主体交互的视觉候选，而不是仅凭某一张递书截图作判断。

![递书动作的持有关系与交接顺序](evaluation/sheets/10_librarian_robot.jpg)

纸鹤则按提示词要求的纸偶动画规则判断：身体和折痕保持，翅膀存在可辨的抬升与落下。不能因为纸做的鹤并非真实鸟类，就按真实鸟类的生物力学直接扣分；也不能只看首、中、末三帧便断定没有振翅。[纸鹤时序图](evaluation/sheets/13_origami_crane.jpg)展示了更完整的动作覆盖。

### 6.4 明确约束：结束状态和物体数量容易被忽略

金毛犬样本成功接住球并持续持球，但约 3 秒后坐下，违反“保持站立”的结束状态要求。这个问题不影响“接球动作存在”的事实，却影响完整任务验收。

![接球成功，但后段由站立变为坐下](evaluation/sheets/15_dog_ball.jpg)

帆船样本的海面、船体和尾流较连贯，但出现两片帆，座舱附近还存在人物样小形体。若任务要求单帆和无人，漂亮的海景不能抵消这两个偏差。类似地，雨夜汽车即使水花可信，后半段近乎停车仍没有完成持续驶过的要求。

### 6.5 物理任务：牛顿摆不能按“金属球看起来很真”通过

牛顿摆保留了五个球和较稳定的反射，但时序中左球多次独自往复后，右球才出现摆出。核心问题是碰撞传递的先后与因果关系，不是表面纹理。

因此，这一条被判为核心失败，不能作为牛顿摆物理演示交付。下一轮应限制为一次明确碰撞、固定机位和清楚的左球初始偏转，再检查接触与右球响应。

![牛顿摆的碰撞因果问题](evaluation/sheets/19_newton_cradle.jpg)

---

## 七、不同分辨率下的速度与资源变化

### 7.1 分辨率测试怎样设计

分辨率对比固定纸鹤提示词、124 帧、24 fps、20 steps，从实际记录中选取四档尺寸各一条单独生成的任务。各任务采用不同种子，采样节点均实际执行完 20 steps，没有用缓存结果替代采样。

H3 节点的尺寸约束要求 32 的倍数，因此使用 **1280×736** 和 **1920×1088** 作为 720、1080 级测试，不能把它们写成严格的 1280×720 或 1920×1080。

四条任务均生成成功并通过完整解码，没有记录到 OOM 或任务超时。资源监测目标间隔为 2 秒，本文只统计各任务实际执行区间的样本。单条性能记录见 [JSON](performance/resolution_performance.json) 和 [CSV](performance/resolution_performance.csv)。

### 7.2 单条执行时间随分辨率上升

下表每档对应一条任务，执行时间不是多次重复的平均值。CPU、GPU 利用率和功耗的均值只统计实际执行区间中的资源样本；内存和显存是同一口径下的观测峰值。

| 分辨率 | 执行时间，秒 | CPU 均值 | GPU 均值 | GPU 平均功耗，W | 显存峰值，GiB | 系统内存峰值，GiB |
|---|---:|---:|---:|---:|---:|---:|
| 512×288 | 21.881 | 9.54% | 89.82% | 351.55 | 36.27 | 43.63 |
| 864×480 | 76.693 | 11.13% | 94.74% | 373.88 | 36.39 | 43.64 |
| 1280×736 | 258.399 | 10.70% | 97.62% | 389.26 | 36.11 | 44.50 |
| 1920×1088 | 1013.129 | 10.54% | 98.52% | 391.18 | 36.14 | 46.25 |

![不同分辨率下单条视频的执行时间与资源使用](performance/resolution_performance.png)

本次 1920×1088 任务约 **16 分 53 秒生成 5.17 秒视频**。分辨率提高后，GPU 执行区间的利用率接近饱和，生成时间明显增加；系统内存峰值也上升。

显存没有随像素数同比增加，说明本次内存管理与驻留缓存使观测显存维持在相近区间，不能据此推导高分辨率不增加计算量。不同档位按固定顺序运行，峰值又来自间隔采样；某档显存略低，不代表该档理论上更省显存。

### 7.3 CPU 百分比和 GPU 占用应该怎样读

表中 CPU 是整台虚拟机的 0—100% 口径，不能将 10% 理解为单个核心只用了 10%。进程 CPU 采用 psutil 口径，100% 对应一个逻辑 CPU，多线程时可以超过 100%。两者均保存在原始数据中。

例如，1920×1088 任务的采样阶段，全机 CPU 均值约 10.34%；MP4 输出节点的均值约 31.46%、峰值约 39.8%。这说明 CPU 压力会随处理阶段变化，整条任务的低均值会掩盖编码阶段的短时上升。

显存来自驱动报告，包含驻留权重和缓存，并非单次任务新分配的显存。功耗是整卡遥测，不能直接作为整机能耗；间隔采样也可能漏掉短暂峰值。原始数据保留了驱动报告值，本文不根据这些值推导整机电费。

### 7.4 高分辨率主要慢在哪一步

1920×1088 任务的节点事件计时如下：

| 阶段 | 观测时间 |
|---|---:|
| 条件处理节点 | 1.037 秒 |
| 采样及其节点内准备 | 982.556 秒 |
| 音频 VAE 解码 | 0.272 秒 |
| 视频 VAE 解码 | 19.639 秒 |
| MP4 输出 | 9.614 秒 |

本条服务端执行约 1013.129 秒，采样节点占约 97%。因此，当前配置下要缩短高分辨率延迟，首先需要研究采样计算路径。

![各分辨率单条任务的节点耗时分布](performance/node_phases.png)

节点时间来自事件接收时刻，包含节点内准备和调度开销，不是 CUDA kernel profiler 的纯计算时间。对应记录见 [节点阶段 CSV](performance/node_phases.csv)，图表生成逻辑见 [性能分析代码](performance/build_resolution_figures.py)。
