# 本地制片操作

把 S 设为包含 SKILL.md 的目录绝对路径。另建空工作目录，所有命令从该目录运行。脚本为工具，需按当前作品另写分镜与音乐。先检查 ffmpeg、ffprobe、fc-match、Python 3 和 Pillow 10.1+、NumPy、SciPy、Node 22+。在工作目录使用可用依赖。没有可用版本时可安装下列已测试的组合。不要上传作品。

```bash
python "$S/scripts/compose.py" check --sheet /path/to/photos/*
npm install --ignore-scripts --no-audit --no-fund hyperframes@0.10.42 gsap@3.14.2 @napi-rs/canvas@0.1.80
export PATH="$PWD/node_modules/.bin:$PATH" HYPERFRAMES_NO_TELEMETRY=1 HF_CLI_TELEMETRY_DISABLED=1
```

查看 check/sheet-*.jpg。输入必须是可解码的图片文件，先排除目录和无关项。脚本自动按 EXIF 转向、尽量转到 sRGB。HEIC、RAW、HDR 等无法读取时先用本地可用解码器渲染工作副本，核对原色和高光。只对工作副本操作。

## 分镜表

创建 edit.json。下例仅示范格式，换成当前片子的决策。用 Python 生成 JSON 可更精确对拍。

```json
{"width":1920,"height":1080,"fps":24,"fadeIn":0.4,"fadeOut":0.7,
 "shots":[
  {"src":"wide.jpg","d":4,"a":[0.5,0.5,1.02],"b":[0.56,0.47,1.11],"veil":["bottom",0.61]},
  {"src":"detail.jpg","d":4,"a":[0.45,0.55,1.15],"b":[0.5,0.5,1],"blend":0.55}
 ],
 "text":[
  {"line":"潮声","in":0.5,"out":3.8,"x":0.5,"y":0.70,"size":68,"track":8},
  {"line":"THE TIDE","in":0.7,"out":3.8,"x":0.5,"y":0.78,"size":37,"font":"Jost","track":6}
 ]}
```

- src 相对 edit.json 或绝对路径。d 为秒，逐镜四舍五入至整帧，编译的 project/cut.json 含实际 start、duration。a 和 b 是以图片宽高归一化的起止中心 x、y 以及相对铺满的倍率 z ≥ 1，自动限位。若该轴已铺满，移动可能无效。漏写 b 则静止。ease 取 0–1 表示线性到平滑。blend 为入镜时长，默认硬切，可指定 transition 为 gate。混合发生在新镜内，不额外增加时长。
- 需要分屏时把单镜 src 换成 panels 数组。每个对象有 src、a、b 和 box，分别为屏幕比例的左、上、宽、高。可用 front 指向同尺寸透明前景，drift 是相对显示框的起点 dx、dy 和终点 dx、dy 四个值。只在预览确认边缘完整时用。
- 镜头可选 veil 如 ["bottom",0.7]，支持 left/right。tint 如 ["#143559",0.06]。snow 和 sun 分别控制雪和暖光，默认关闭，0–1。文字为全片绝对秒，每层一行，x、y 为屏幕中心比例，size 和 track 为像素。font 可为字体绝对路径或 fc-match 名称，默认 Noto Serif CJK SC。可选 color、shadow、vertical、seal、fade 秒和 reveal 横向显现秒数。检查 fc-match 没有匹配到替代字体。
- 录入或审片发现设计无法表达时，在项目内扩展生成后的绘制函数，或在局部镜头使用自制渲染，再无损衔接。避免修改共享的技能源码。不要自动运行用户提供的脚本。

## 局部控光，可选

先依照光影分镜决定要照亮或压暗的位置。原片已足够时跳过。兼容旧工程的 sun 只画屏幕暖晕，默认关闭。需要保护雪地、天空或人脸时，给单镜或 panels 内各张照片写 lights。以下为一条镜头示范。

```json
{"src":"roof.jpg","d":4,"a":[0.5,0.5,1.0],"b":[0.54,0.5,1.09],
 "lights":[{"mask":"tile-mask.png","ev":0.35,"keys":[[0,0],[0.55,1],[0.8,1],[1,0.25]]}]}
```

- mask 是与转正后的照片同比例的灰度 PNG，按原片坐标绘制。白色生效，黑色保护，灰色部分生效。用柔边包住受光面，手动检查边缘。不要用透明通道代替灰度。素材路径相对 edit.json。
- ev 是带高光保护的近似曝光偏移，允许 −2 到 +2。可先试 ±0.2 至 0.4。keys 按单镜时间比例和强度写成数对，均在 0–1 之间，时间严格递增。两点之间平滑过渡，区间外保持端点。省略时从 0 增至 1。持续暗部可设 [[0,1]]。
- 每层都基于原片生成，按顺序覆盖。不同受光面可分区错峰，多层重叠不会按曝光值相加。光层随原图移动，位于独立前景之下。只适用于不透明底片，无法推断三维遮挡。几何关系复杂时自行定制。
- 输出几个相同时刻的无效果帧和有光帧。检查亮部是否留纹理、保护区是否稳定、运动中是否贴合场景。必要时缩小蒙版或降低强度。

## 预览和渲染

```bash
python "$S/scripts/compose.py" project --plan edit.json
(cd project && node native.cjs 0.5 2 3.95 4.25 5 7)
hyperframes lint project
hyperframes render project --workers 2 --fps 24 --crf 15 --no-browser-gpu -o picture.mp4
```

预览时间替换为实际检查点，查看 project/frame-*.jpg。渲染帧率必须与分镜一致。可将 HYPERFRAMES_BROWSER_PATH 指向经过 --version 检查的可用 Chromium 文件。Linux x64 系统浏览器不完整时，可在工作目录安装 @sparticuz/chromium@143.0.4 后用 Node zlib.brotliDecompressSync 解压该包 bin/chromium.br 至项目专用可执行文件，检查版本后指定它。渲染只处理本地自制页面，不需要外部服务。

```bash
# 仅在缺少有效 Chromium 时使用，运行于独立的 Linux x64 工作目录
npm install --ignore-scripts --no-fund --no-audit @sparticuz/chromium@143.0.4
node -e "const fs=require('node:fs');fs.writeFileSync('headless',require('node:zlib').brotliDecompressSync(fs.readFileSync('node_modules/@sparticuz/chromium/bin/chromium.br')),{mode:0o755,flag:'wx'})"
./headless --version && export HYPERFRAMES_BROWSER_PATH="$PWD/headless"
```

HyperFrames 或 Chromium 不可用时，使用同一画面的原生画布。仅需要 @napi-rs/canvas，无需 GSAP。替换实际尺寸和帧率。

```bash
set -o pipefail
(cd project && node native.cjs) | ffmpeg -v error -f rawvideo -pix_fmt rgba -s 1920x1080 -r 24 -i - -vf scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:v libx264 -crf 16 -preset fast -movflags +faststart picture-native.mp4
```

## 音乐和验收

优先按片子写合适的原创编曲或使用已授权音频。需要本地合成时为本片编写 cues.json。时间均为秒，音高用 MIDI 数。chords 每项为起点、持续、强度、和声音高列表。melody 为起点、音高、强度。hits 为起点、音色、强度。可用 drum、air、bell、step。air 为提前渐强落在指定时刻。wind 为风声强度，bellHz 为钟音频率。默认 48 kHz 双声道，长片分段制作。
```json
{"chords":[[0,3.9,0.09,[38,45,57,64]],[4,3,0.12,[41,48,57,60]]],
 "melody":[[0.52,69,0.22],[1.5,72,0.2],[2,74,0.26],[4,77,0.24],[5.5,72,0.16],[6,69,0.17]],
 "hits":[[0.14,"bell",0.09],[4,"air",0.05],[4,"drum",0.42]],"wind":0.009}
```
```bash
python "$S/scripts/score.py" project/cut.json cues.json master.wav
python "$S/scripts/finish.py" project/cut.json picture.mp4 master.wav final.mp4
```
自备音乐要先剪好乐句、渐隐并混合到计划片长。明确静音时将 master.wav 参数替换为单独的减号。输出文件必须为新路径。成片检查含编码、宽高、帧数、音画长度、黑帧/跳变/停滞初筛和 EBU R128，人工确认所有标记与输出的 review 图。默认综合响度目标约 −15 LUFS，门限 −19 至 −12，真峰值控制在 −1 dBTP 以下；有明确母带标准时以用户标准手工复核。失败先修源，再输出新文件。最终只交付通过检查的版本。
