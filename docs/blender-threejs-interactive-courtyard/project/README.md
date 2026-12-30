# 《柠檬庭院》Three.js 工程与运行方法

[返回技术文章](../blender-threejs-interactive-courtyard.md) · [浏览器源码](src/) · [模型转换脚本](pipeline/) · [测试脚本](qa/) · [素材来源](licenses/assets.md)

工程自带[场景资源](public/assets/)。只想在浏览器里自由行走，完成第一步即可。要修改房屋结构、重新制作模型或重新计算光照，再看第五步。

## 1. 构建网页

在 macOS、Node.js 22 和 npm 10 下测试通过。从仓库根目录进入本工程，首次执行 `npm ci` 会按 [package-lock.json](package-lock.json) 安装依赖。

```bash
cd docs/blender-threejs-interactive-courtyard/project
npm ci
npm run check
npm run build
```

[build.mjs](build.mjs) 用 esbuild 打包 TypeScript，生成两种入口。

| 输出 | 使用方法 |
|---|---|
| `Limonaia.html` | 直接在浏览器中打开。程序、场景和贴图都在一个文件里，打开后可离线运行 |
| `dist/index.html` 和 `dist/assets/` | 在本目录执行 `npm run dev`，打开 [本机预览](http://127.0.0.1:4173/) |

本机预览需要 Python 3，按 `Ctrl+C` 结束。修改源码后重新构建并刷新。源目录里的 [index.html](index.html) 是构建模板，实际体验请打开生成的页面。

后续命令都从含有 [package.json](package.json) 的 `project` 目录执行。只运行网页无需安装 Blender 或下载原始制作素材。

## 2. 验证资源和操作

```bash
node qa/inspect.cjs
npm run test:walk
```

[inspect.cjs](qa/inspect.cjs) 只依赖 Node.js 标准库。它读取 GLB 中的网格、纹理和三角形统计，检查相机轨迹、人物数据、两张行走网格和图片格式。随文版本共有 154 个网格、84 张内嵌贴图、2,449,324 个三角形和 1,380 组相机数据。

如需确认随文的 15 个场景文件是否完整，在 macOS 上执行 `shasum -a 256 -c SHA256SUMS.txt`。校验值对应仓库附带的文件，自行修改模型或重新烘焙后可能不同。

| 操作 | 用途 |
|---|---|
| `W`、`A`、`S`、`D` | 前后左右移动，按住 `Shift` 快走，按住 `C` 下蹲 |
| 鼠标拖动或方向键 | 改变朝向。单击画面可开启鼠标跟随，按 `Esc` 退出 |
| `T`、空格 | 开始或结束 46 秒自动漫游，空格暂停或继续。移动或拖动视角即可接管 |
| `P`、数字键 `1` 到 `7` | 打开地点列表或切换到预设机位 |
| `F`、`H`、`R` | 保存无界面截图、切换界面显示、回到起始机位 |

桌面默认使用高清档，触屏设备默认使用流畅档。触屏操作用左侧摇杆行走、在右侧滑动转向。建议开启浏览器图形加速。低内存设备可能无法一次载入全部资源。

## 3. 从哪里开始读源码

| 想了解或修改的功能 | 入口 |
|---|---|
| 文件读取、离线数据解压 | [data.ts](src/data.ts) 的 `asset()` |
| 按键、触屏、画质设置和每帧更新 | [main.ts](src/main.ts) 的 `start()` 和 `render()` |
| 速度、碰撞、自动漫游与接管 | [player.ts](src/player.ts) 的 `tick()`、`step()`、`travel()` 和 `take()` |
| 人物动作和人物阴影 | [actor.ts](src/actor.ts) 的 `authored()`、`solve()` 和 `render()` |
| 场景加载、可见性判断和相机 | [world.ts](src/world.ts) 的 `load()`、`draw()` 和 `setCamera()` |
| 材质、光照、反射和水面动画 | [shaders.ts](src/shaders.ts)、[water.ts](src/water.ts) |
| 曝光、接触阴影和色调处理 | [world.ts](src/world.ts) 的 `autoExposure()` 和 [grade.ts](src/grade.ts) |

用本机预览打开 [调试入口](http://127.0.0.1:4173/?inspect)，页面就绪后可以在浏览器控制台查看 `walker.pose`、`garden.state` 和 `actor`。例如，按数字键 `1`、`7` 切换视角，分别执行下面这段代码，比较当前帧的三角形数和绘制调用次数。

```javascript
{
  const { x, y, z } = walker.pose
  const { triangles, calls } = garden.state
  console.table([{ x, y, z, triangles, calls }])
}
```

只修改相机速度或视角操作时，编辑 TypeScript 后执行 `npm run check` 和 `npm run build` 即可。

## 4. 运行测试

`npm run test:walk` 在 Node.js 中运行。其他浏览器测试需要先执行 `npm run build` 并安装 Chrome。默认读取 macOS 的 Chrome 应用路径，其他位置可通过环境变量 `CHROME_PATH` 指定可执行文件。

| 命令 | 检查内容 |
|---|---|
| `npm run test:walk` | 检查相机路线的接管位置，模拟 16 万次移动更新 |
| `npm test` | 离线加载、键鼠操作、机位切换、拍照、接管、台阶和障碍物 |
| `npm run test:touch` | 使用 Chrome 模拟触屏，检查摇杆、转向和横竖屏 |
| `npm run test:survey` | 从 24 个位置采样，生成可供人工检查的 `qa/survey/` |
| `npm run test:tour` | 在 1920×1080 视口跑完自动漫游，写出 `build/tour.json` |
| `NO_COMPOSE=1 node qa/compare.cjs` | 读取十个机位的绘制统计，写出 `build/camera-stats.json` |
| `node qa/culling.cjs` | 在相同机位开关静态模型的视锥体裁剪，比较三角形数、绘制调用和画面，写出 `build/culling.json` |

[裁剪对照测试](qa/culling.cjs)在同一帧中渲染两次，冻结人物动作、曝光和场景时间。输出中的 `culled` 是正常绘制，`all` 是跳过静态模型的两层可见性检查。`changedPixels` 记录最终画面中有多少个像素不同。这个测试需要从 GPU 读回整帧画面，测帧率请单独运行 `npm run test:tour`。

要和短片逐个机位对照，可直接使用同一仓库内的[原片](../../blender-python-courtyard-walk/media/limonaia.mp4)。需要本机可以调用 FFmpeg。在 macOS 的终端中运行以下命令。

```bash
FILM="../../blender-python-courtyard-walk/media/limonaia.mp4" node qa/compare.cjs
node qa/compare-review.cjs
```

在浏览器中打开 `build/compare.html`，拖动分隔线查看相同机位。场景的空间关系可以直接核对。玻璃、动态阴影以及细小物体的反光受实时渲染算法影响，会与 Cycles 画面有差异。各项测试的运行条件和数据含义见[测试记录](../measurements/README.md)。

## 5. 可选操作，从 Blender 重新生成场景

此步骤会重新写入 `public/assets/`、`build/` 和生成的网页。请在工程副本中操作，保留仓库里随附的场景。若要比较重建前后的画面，在执行下面的命令之前，将第一步生成的 `Limonaia.html` 复制一份到工程目录外，例如 `cp Limonaia.html ../before.html`。

先按[上一篇文章的工程说明](../../blender-python-courtyard-walk/project/README.md)完成素材准备和 `master` 档场景重建。只需要生成 Blender 工程，无需渲染完整短片。按仓库现有的目录结构，[rebuild.sh](pipeline/rebuild.sh) 会读取以下三个位置。

```text
../../blender-python-courtyard-walk/project/Limonaia_rebuilt_master.blend
../../blender-python-courtyard-walk/project/assets/
../../blender-python-courtyard-walk/project/src/walk.py
```

在当前 Three.js 工程中完成第一步的 `npm ci` 后，准备外部 Python 环境。下列命令适用于 macOS，使用 Blender 5.2.1 LTS、Blender 自带的 Embree 4、Clang 和 Python 3.14。

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r pipeline/requirements.txt
PY=".venv/bin/python" bash pipeline/rebuild.sh
node qa/inspect.cjs
npm run test:walk
```

完成重建后，可以用 [lighting.cjs](qa/lighting.cjs) 比较两个版本的离线网页。这个测试在同一个 Chrome 实例中打开两个文件，逐帧读取 WebGL 输出的 RGB 通道，结果写入 `build/lighting.json`。

```bash
node qa/lighting.cjs ../before.html Limonaia.html
```

如果使用原始制作包，可以将 `MASTER` 指向包含 `Limonaia.blend`、`assets/` 和 `src/walk.py` 的目录。两种文件名同时存在时，优先读取 `Limonaia_rebuilt_master.blend`。可通过 `BLENDER`、`EMBREE_LIB` 和 `CXX` 指定 Blender 程序、Embree 库目录和编译器。

| 步骤 | 代码和输出 |
|---|---|
| 从 Blender 提取数据 | [export.py](pipeline/export.py) 提取网格、材质和相机轨迹，[actor.py](pipeline/actor.py) 导出人物模型和动作 |
| 整理网格和贴图 | [optimize.mjs](pipeline/optimize.mjs) 简化网格，[textures.py](pipeline/textures.py) 生成纹理和光照计算所需数据 |
| 生成世界坐标和行走数据 | [world.py](pipeline/world.py) 展开实例并生成第二套 UV，[navigation.py](pipeline/navigation.py) 输出距离场、高度图和 `build/nav.png` |
| 烘焙间接光 | [light.cpp](pipeline/light.cpp) 计算顶点和光照贴图数据，默认 `SPP=196`、`VERTEX_SPP=158`、`BOUNCES=5` |
| 合并和写出场景 | [prepare.py](pipeline/prepare.py) 处理光照并分区，[extension.py](pipeline/extension.py) 补充地形，[glb.mjs](pipeline/glb.mjs) 写出 GLB，[site-assets.py](pipeline/site-assets.py) 整理运行资源 |

这些脚本依赖当前工程的集合编号、材质名称、地面高差和房间边界。修改布局时，需要同步核对 [palette.json](pipeline/palette.json)、行走区域和预设机位。如果增减了相机帧数，还要相应修改 [trim.json](pipeline/trim.json)、控制器和动作插值的时间范围。

[素材记录](licenses/assets.md) · [Three.js 许可](licenses/three.txt) · [meshoptimizer 许可](licenses/meshoptimizer.md)
