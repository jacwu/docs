# 《柠檬庭院》构建和测试记录

[返回文章](../blender-threejs-interactive-courtyard.md) · [运行工程](../project/README.md)

浏览器测试使用配备 Apple M5 和 32 GB 统一内存的 Mac。画面比较固定为 1920×1080、高清档，场景从本地离线 HTML 读取。下列命令在 [project](../project/) 目录执行。

| 记录 | 如何得到 | 怎样读 |
|---|---|---|
| [pipeline.txt](pipeline.txt) | 从上一篇文章的 Blender 工程执行 [rebuild.sh](../project/pipeline/rebuild.sh)，摘录主要阶段的输出 | 前两次三角形计数包括重复放置的实例，最后一次包含补建和裁切后的网格 |
| [camera-stats.json](camera-stats.json) | `NO_COMPOSE=1 node qa/compare.cjs` | `i` 是从 1 开始的帧号，`ev` 是曝光参数，`tri` 和 `calls` 是主场景绘制时提交的三角形数与绘制调用次数 |
| [culling.json](culling.json) | `node qa/culling.cjs` | `culled` 和 `all` 分别表示启用裁剪和提交全部静态网格，`changedPixels` 是两张画面的差异像素数 |
| [tour-original.json](tour-original.json) 和 [tour-rebuilt.json](tour-rebuilt.json) | 分别在原工程和随文工程执行 `npm run test:tour` | 两次测试使用相同的已烘焙资源。帧间隔取自浏览器的动画回调，单位为毫秒。它反映页面播放节奏，不能直接当作 GPU 耗时 |
| [walk.txt](walk.txt) | `npm run test:walk` | 单位为米。先对相机轨迹插值采样，再用固定随机种子模拟行走。最小净距从人物中心量到障碍物，最大步长是一整帧内的位移 |
| [lighting.json](lighting.json) | 保留原网页，在工程副本重新烘焙后执行 `node qa/lighting.cjs ../before.html Limonaia.html` | 分别读取两份网页在相同机位的画面，比较每个像素的 RGB 值，不经过截图压缩 |

## 两种构建方式的区别

直接执行 `npm run build` 会把随文资源打包进网页。本次生成的文件与原工程的离线 HTML 逐字节一致。随文资源可用 [SHA256SUMS.txt](../project/SHA256SUMS.txt) 校验。

从 Blender 工程重新生成资源时，顶点间接光和光照贴图会重新计算。本次重建的 GLB 为 69,415,156 字节，随文版为 69,415,236 字节。两者的顶点位置、索引和三角形数量相同。十个机位的绘制统计也一致。

[光照对照记录](lighting.json)里的颜色值范围是 0 到 255。`meanAbsoluteErrorRGB` 是所有像素三个颜色通道的平均绝对差，`maxAbsoluteErrorRGB` 是单个通道的最大绝对差，`pixelsWithAnyChannelDifferenceAbove5` 是任一通道相差超过 5 的像素数。十个机位合计的平均绝对差约为 0.20，室内局部的差异较大。这个数字只描述两次构建在这些机位上的差异。
