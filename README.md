# seka-image（拼豆/像素网格设计图生成器）

把一张图片转换成可用于拼豆（Perler/Hama 等）或像素画的「网格设计图」：

- **彩色预览图**：每格对应一个豆子/像素颜色
- **符号图（黑白打印友好）**：每种颜色映射到一个符号，并附带 Legend
- **材料清单**：统计每种颜色需要多少颗
- **网格数据**：保存每格的颜色索引，方便二次开发

本项目使用 **Lab 感知色差**进行最近邻色卡匹配，并支持可选的 **Floyd–Steinberg 抖动**，让小尺寸网格下的效果更接近原图。
![img.png](image/img.png)![img.png](img.png)
---

## 功能特性

- 输入：任意图片（支持带透明通道的 PNG；透明区域会当作白底处理）
- 可选：居中裁剪为正方形（适合做头像/徽章）
- 缩放到指定网格尺寸（`grid_w × grid_h`）
- 颜色量化：RGB → Lab（D65），按色卡做最近邻匹配
- 可选：Floyd–Steinberg 抖动（提升渐变表现）
- 可选：轻度高斯模糊、锐化（对去噪/突出主体有帮助）
- 输出：`bead_preview.png`、`bead_symbols.png`、`materials.json/csv`、`grid.json`

---

## 目录结构（项目默认约定）

```
seka-image/
  main.py                # 示例入口（直接运行）
  seka.py                # 核心库：generate_bead_design()
  requirements.txt       # 依赖
  image/
    test.jpg             # 示例输入
  output/
    out_project_001/     # 示例输出
      bead_preview.png
      bead_symbols.png
      grid.json
      materials.json
      materials.csv
```

---

## 环境配置（Windows / cmd.exe）

> 下面命令都以 Windows 的 `cmd.exe` 为准。

### 1) 安装 Python

建议 Python **3.10+**（你当前目录里有 `cpython-312` 的缓存，说明用 3.12 也可以）。

验证：

```bat
python --version
```

### 2) 创建并启用虚拟环境（推荐）

在项目根目录执行：

```bat
python -m venv .venv
.venv\Scripts\activate
```

### 3) 安装依赖

```bat
pip install -r requirements.txt
```

---

## 快速开始（直接运行示例）

```bat
python main.py
```

---

## 使用教程（推荐工作流）

### Step 1：准备图片

把图片放进 `image/`（或任意路径）。透明 PNG 会以白色填充透明区域。

### Step 2：确定网格大小

`grid_w × grid_h` 代表最终拼豆板/像素画的尺寸。

### Step 3：修改 `main.py` 参数并运行

把 `image_path` 和 `out_dir` 换成你的路径，然后执行：

```bat
python main.py
```

### Step 4：查看输出并微调

- 噪点多：增大 `gaussian_radius`
- 渐变差：开启 `dithering=True`

---

## 作为库调用（代码里集成）

核心 API：`seka.generate_bead_design()`，会返回输出路径和材料统计。

---

## 输出文件说明

- `bead_preview.png`：彩色预览
- `bead_symbols.png`：符号图 + legend
- `materials.json/csv`：材料统计
- `grid.json`：网格与色卡数据

---

## 自定义色卡（palette.json）

传入 `palette_path` 指向 JSON 色卡。支持 `[{...}]` 或 `{ "colors": [...] }` 两种结构；每项需包含 `name`/`code`/`rgb`。

---

## 常见问题（FAQ）

- 字体：优先 `arial.ttf`，没有则回退默认字体
- 颜色太多：使用更小的色卡或降低网格尺寸
