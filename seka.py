# -*- coding: utf-8 -*-
"""
拼豆设计图生成器（完整可用版）
- 图像分析：透明背景处理、居中裁剪（可选）、缩放到网格
- 色析：RGB -> Lab（D65）感知距离，最近邻色卡匹配
- 抖动：Floyd–Steinberg（可选）
- 输出：
  1) 彩色网格图 bead_preview.png
  2) 符号版网格图 bead_symbols.png（黑白打印友好）
  3) 用料清单 materials.json + materials.csv
  4) 网格数据 grid.json（每格颜色索引）
"""

import argparse
import json
import csv
import math
from pathlib import Path
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ---------------------------
# 默认拼豆色卡（示例）
# 你可以替换成真实 Perler/Hama 色号
# ---------------------------
DEFAULT_PALETTE = [
    {"name": "黑色", "code": "black", "rgb": (0, 0, 0)},
    {"name": "白色", "code": "white", "rgb": (255, 255, 255)},
    {"name": "红色", "code": "red", "rgb": (255, 0, 0)},
    {"name": "酸橙", "code": "lime", "rgb": (0, 255, 0)},
    {"name": "蓝色", "code": "blue", "rgb": (0, 0, 255)},
    {"name": "黄色", "code": "yellow", "rgb": (255, 255, 0)},
    {"name": "青色", "code": "cyan", "rgb": (0, 255, 255)},
    {"name": "洋红", "code": "magenta", "rgb": (255, 0, 255)},
    {"name": "银", "code": "silver", "rgb": (192, 192, 192)},
    {"name": "灰色", "code": "gray", "rgb": (128, 128, 128)},
    {"name": "栗色", "code": "maroon", "rgb": (128, 0, 0)},
    {"name": "橄榄", "code": "olive", "rgb": (128, 128, 0)},
    {"name": "绿色", "code": "green", "rgb": (0, 128, 0)},
    {"name": "紫色", "code": "purple", "rgb": (128, 0, 128)},
    {"name": "蓝绿色", "code": "teal", "rgb": (0, 128, 128)},
    {"name": "海军", "code": "navy", "rgb": (0, 0, 128)},
    {"name": "深红", "code": "darkred", "rgb": (139, 0, 0)},
    {"name": "棕色", "code": "brown", "rgb": (165, 42, 42)},
    {"name": "耐火砖", "code": "firebrick", "rgb": (178, 34, 34)},
    {"name": "赤红", "code": "crimson", "rgb": (220, 20, 60)},
    {"name": "番茄", "code": "tomato", "rgb": (255, 99, 71)},
    {"name": "珊瑚", "code": "coral", "rgb": (255, 127, 80)},
    {"name": "印度红", "code": "indianred", "rgb": (205, 92, 92)},
    {"name": "浅珊瑚", "code": "lightcoral", "rgb": (240, 128, 128)},
    {"name": "三文鱼", "code": "salmon", "rgb": (250, 128, 114)},
    {"name": "橙红色", "code": "orangered", "rgb": (255, 69, 0)},
    {"name": "深橙色", "code": "darkorange", "rgb": (255, 140, 0)},
    {"name": "橙子", "code": "orange", "rgb": (255, 165, 0)},
    {"name": "金", "code": "gold", "rgb": (255, 215, 0)},
    {"name": "黄褐色", "code": "khaki", "rgb": (240, 230, 140)},
    {"name": "黄绿色", "code": "yellowgreen", "rgb": (154, 205, 50)},
    {"name": "深绿色", "code": "darkgreen", "rgb": (0, 100, 0)},
    {"name": "森林绿", "code": "forestgreen", "rgb": (34, 139, 34)},
    {"name": "柠檬绿", "code": "limegreen", "rgb": (50, 205, 50)},
    {"name": "浅绿色", "code": "lightgreen", "rgb": (144, 238, 144)},
    {"name": "春天绿色", "code": "springgreen", "rgb": (0, 255, 127)},
    {"name": "海绿色", "code": "seagreen", "rgb": (46, 139, 87)},
    {"name": "绿松石", "code": "turquoise", "rgb": (64, 224, 208)},
    {"name": "粉蓝色", "code": "powderblue", "rgb": (176, 224, 230)},
    {"name": "钢蓝", "code": "steelblue", "rgb": (70, 130, 180)},
    {"name": "天蓝色", "code": "skyblue", "rgb": (135, 206, 235)},
    {"name": "道奇蓝", "code": "dodgerblue", "rgb": (30, 144, 255)},
    {"name": "午夜蓝", "code": "midnightblue", "rgb": (25, 25, 112)},
    {"name": "宝蓝色", "code": "royalblue", "rgb": (65, 105, 225)},
    {"name": "靛青", "code": "indigo", "rgb": (75, 0, 130)},
    {"name": "紫罗兰", "code": "violet", "rgb": (238, 130, 238)},
    {"name": "兰花", "code": "orchid", "rgb": (218, 112, 214)},
    {"name": "深粉红色", "code": "deeppink", "rgb": (255, 20, 147)},
    {"name": "亮粉色", "code": "hotpink", "rgb": (255, 105, 180)},
    {"name": "粉色", "code": "pink", "rgb": (255, 192, 203)},
    {"name": "米色", "code": "beige", "rgb": (245, 245, 220)},
    {"name": "小麦", "code": "wheat", "rgb": (245, 222, 179)},
    {"name": "浅黄色", "code": "lightyellow", "rgb": (255, 255, 224)},
    {"name": "巧克力", "code": "chocolate", "rgb": (210, 105, 30)},
    {"name": "秘鲁", "code": "peru", "rgb": (205, 133, 63)},
    {"name": "沙棕色", "code": "sandybrown", "rgb": (244, 164, 96)},
    {"name": "玫瑰红", "code": "rosybrown", "rgb": (188, 143, 143)},
    {"name": "薰衣草", "code": "lavender", "rgb": (230, 230, 250)},
    {"name": "象牙", "code": "ivory", "rgb": (255, 255, 240)},
    {"name": "雪", "code": "snow", "rgb": (255, 250, 250)},
    {"name": "暗灰色", "code": "dimgray", "rgb": (105, 105, 105)},
    {"name": "深灰色", "code": "darkgray", "rgb": (169, 169, 169)},
    {"name": "浅灰色", "code": "lightgray", "rgb": (211, 211, 211)},
    {"name": "白色烟", "code": "whitesmoke", "rgb": (245, 245, 245)},
]

# ---------------------------
# 颜色空间：sRGB -> XYZ -> Lab (D65)
# 不依赖 skimage，自己实现
# ---------------------------
def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    # c in [0,1]
    a = 0.055
    return np.where(c <= 0.04045, c / 12.92, ((c + a) / (1 + a)) ** 2.4)

def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    a = 0.055
    return np.where(c <= 0.0031308, 12.92 * c, (1 + a) * (c ** (1 / 2.4)) - a)

def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """
    rgb: (...,3) uint8 or float in 0..255
    return Lab: (...,3) float
    """
    rgb = rgb.astype(np.float32)
    rgb01 = np.clip(rgb / 255.0, 0.0, 1.0)
    lin = _srgb_to_linear(rgb01)

    # sRGB D65 matrix to XYZ
    # https://www.color.org/srgb.pdf (standard)
    M = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ], dtype=np.float32)

    xyz = lin @ M.T

    # D65 reference white
    Xn, Yn, Zn = 0.95047, 1.00000, 1.08883
    x = xyz[..., 0] / Xn
    y = xyz[..., 1] / Yn
    z = xyz[..., 2] / Zn

    eps = 216 / 24389  # (6/29)^3
    kappa = 24389 / 27

    def f(t):
        return np.where(t > eps, np.cbrt(t), (kappa * t + 16) / 116)

    fx, fy, fz = f(x), f(y), f(z)
    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b = 200 * (fy - fz)
    return np.stack([L, a, b], axis=-1)


# ---------------------------
# 图像分析：透明背景、裁剪、缩放到网格
# ---------------------------
def load_image_rgb(image_path: str, transparent_as_white: bool = True) -> Image.Image:
    img = Image.open(image_path).convert("RGBA")
    if transparent_as_white:
        bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
        img = Image.alpha_composite(bg, img)
    return img.convert("RGB")

def center_crop_to_square(img: Image.Image) -> Image.Image:
    w, h = img.size
    s = min(w, h)
    left = (w - s) // 2
    top = (h - s) // 2
    return img.crop((left, top, left + s, top + s))

def resize_to_grid(img: Image.Image, grid_w: int, grid_h: int) -> np.ndarray:
    small = img.resize((grid_w, grid_h), resample=Image.Resampling.LANCZOS)
    return np.array(small, dtype=np.float32)  # (H,W,3)


# ---------------------------
# 色析：最近邻匹配（Lab 距离）
# ---------------------------
def prepare_palette(palette_list):
    pal_rgb = np.array([p["rgb"] for p in palette_list], dtype=np.float32)  # (K,3)
    pal_lab = rgb_to_lab(pal_rgb)  # (K,3)
    return pal_rgb, pal_lab

def simplify_colors_kmeans(arr_rgb: np.ndarray, k: int = 8, iters: int = 10):
    """
    对图像做颜色简化（KMeans）
    arr_rgb: (H,W,3)
    返回: (H,W,3) 简化后的颜色图
    """
    H, W, _ = arr_rgb.shape
    pixels = arr_rgb.reshape(-1, 3).astype(np.float32)

    # 随机初始化 k 个中心
    idx = np.random.choice(len(pixels), k, replace=False)
    centers = pixels[idx]

    for _ in range(iters):
        # 分配
        dist = ((pixels[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        labels = np.argmin(dist, axis=1)

        # 更新
        for i in range(k):
            mask = labels == i
            if mask.any():
                centers[i] = pixels[mask].mean(axis=0)

    simplified = centers[labels].reshape(H, W, 3)
    return simplified

def nearest_palette_index_lab(pixel_rgb: np.ndarray, pal_lab: np.ndarray) -> int:
    # pixel_rgb: (3,)
    lab = rgb_to_lab(pixel_rgb.reshape(1, 3))[0]  # (3,)
    diff = pal_lab - lab
    dist2 = np.sum(diff * diff, axis=1)
    return int(np.argmin(dist2))


# ---------------------------
# 抖动：Floyd–Steinberg
# 实现策略：
# - 误差扩散在 RGB 空间（简单稳定）
# - 匹配使用 Lab 距离（更符合人眼）
# ---------------------------
def quantize_grid(arr_rgb: np.ndarray, palette_list, dithering: bool = False):
    """
    arr_rgb: (H,W,3) float32 0..255
    return:
      idx: (H,W) int palette index
      out_rgb: (H,W,3) uint8 quantized color for each cell
    """
    H, W, _ = arr_rgb.shape
    pal_rgb, pal_lab = prepare_palette(palette_list)

    work = arr_rgb.copy()
    idx = np.zeros((H, W), dtype=np.int32)
    out = np.zeros((H, W, 3), dtype=np.uint8)

    # Floyd-Steinberg weights
    #   x     7/16
    # 3/16 5/16 1/16
    def add_err(y, x, err, w):
        if 0 <= y < H and 0 <= x < W:
            work[y, x] = np.clip(work[y, x] + err * w, 0, 255)

    for y in range(H):
        # 可选：蛇形扫描可减少条纹（这里开个实用优化）
        if dithering and (y % 2 == 1):
            xs = range(W - 1, -1, -1)
            direction = -1
        else:
            xs = range(W)
            direction = 1

        for x in xs:
            pix = work[y, x]
            k = nearest_palette_index_lab(pix, pal_lab)
            q = pal_rgb[k]
            idx[y, x] = k
            out[y, x] = np.clip(np.round(q), 0, 255).astype(np.uint8)

            if dithering:
                err = pix - q
                if direction == 1:
                    add_err(y, x + 1, err, 7 / 16)
                    add_err(y + 1, x - 1, err, 3 / 16)
                    add_err(y + 1, x,     err, 5 / 16)
                    add_err(y + 1, x + 1, err, 1 / 16)
                else:
                    add_err(y, x - 1, err, 7 / 16)
                    add_err(y + 1, x + 1, err, 3 / 16)
                    add_err(y + 1, x,     err, 5 / 16)
                    add_err(y + 1, x - 1, err, 1 / 16)

    return idx, out


# ---------------------------
# 输出：彩色预览图、符号图、清单
# ---------------------------
def render_color_preview(idx: np.ndarray, palette_list, cell: int = 20, grid_line: bool = True) -> Image.Image:
    H, W = idx.shape
    out = Image.new("RGB", (W * cell, H * cell), (255, 255, 255))
    draw = ImageDraw.Draw(out)

    for y in range(H):
        for x in range(W):
            rgb = palette_list[int(idx[y, x])]["rgb"]
            x0, y0 = x * cell, y * cell
            x1, y1 = x0 + cell, y0 + cell
            draw.rectangle([x0, y0, x1, y1], fill=tuple(rgb))
            if grid_line:
                draw.rectangle([x0, y0, x1, y1], outline=(200, 200, 200))
    return out


def render_symbol_map(
    idx: np.ndarray,
    palette_list,
    cell: int = 26,
    grid_line: bool = True,
    legend_mode: str = "used",   # "used" | "all"
    row_per_col: int = 18
):
    """
    符号版（支持：
      - legend_mode: used / all
      - 多列 Legend
    """
    import math
    H, W = idx.shape
    out = Image.new("RGB", (W * cell, H * cell), (255, 255, 255))
    draw = ImageDraw.Draw(out)

    # 符号池
    symbols = list("123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz@#$%&*+=?")

    # 决定 legend 使用哪些颜色
    if legend_mode == "used":
        color_indices = sorted(set(idx.flatten().tolist()))
    elif legend_mode == "all":
        color_indices = list(range(len(palette_list)))
    else:
        raise ValueError("legend_mode 必须是 'used' 或 'all'")

    if len(color_indices) > len(symbols):
        raise ValueError(f"颜色数量 {len(color_indices)} 超过符号数量 {len(symbols)}")

    # 建立：真实颜色index -> 符号
    index_to_symbol = {
        real_idx: symbols[i]
        for i, real_idx in enumerate(color_indices)
    }

    try:
        font = ImageFont.truetype("arial.ttf", int(cell * 0.55))
    except Exception:
        font = ImageFont.load_default()

    # ============ 主符号图 ============
    for y in range(H):
        for x in range(W):
            real_idx = int(idx[y, x])
            sym = index_to_symbol[real_idx]
            x0, y0 = x * cell, y * cell
            x1, y1 = x0 + cell, y0 + cell
            draw.rectangle([x0, y0, x1, y1], fill=(255, 255, 255))
            if grid_line:
                draw.rectangle([x0, y0, x1, y1], outline=(180, 180, 180))

            tw, th = draw.textbbox((0, 0), sym, font=font)[2:]
            tx = x0 + (cell - tw) / 2
            ty = y0 + (cell - th) / 2
            draw.text((tx, ty), sym, fill=(0, 0, 0), font=font)

    # ============ Legend ============
    legend_item_h = 24
    legend_item_w = 220
    total = len(color_indices)
    cols = math.ceil(total / row_per_col)

    legend_w = cols * legend_item_w + 20
    legend_h = max(out.size[1], row_per_col * legend_item_h + 40)

    canvas = Image.new("RGB", (out.size[0] + legend_w, legend_h), (255, 255, 255))
    canvas.paste(out, (0, 0))
    d2 = ImageDraw.Draw(canvas)

    title = "Legend (Used Colors)" if legend_mode == "used" else "Legend (All Colors)"
    d2.text((out.size[0] + 10, 10), f"{title}: {total}", fill=(0, 0, 0), font=font)

    for i, real_idx in enumerate(color_indices):
        col = i // row_per_col
        row = i % row_per_col

        x = out.size[0] + 10 + col * legend_item_w
        y = 40 + row * legend_item_h

        sym = index_to_symbol[real_idx]
        p = palette_list[real_idx]
        rgb = p["rgb"]

        d2.rectangle([x, y, x + 18, y + 18], fill=tuple(rgb), outline=(0, 0, 0))
        d2.text(
            (x + 26, y - 2),
            f"{sym} = {p['name']} ({p['code']})",
            fill=(0, 0, 0),
            font=font
        )

    return canvas



def build_material_list(idx: np.ndarray, palette_list):
    counts = Counter(idx.flatten().tolist())
    rows = []
    for k, c in sorted(counts.items(), key=lambda x: -x[1]):
        p = palette_list[int(k)]
        rows.append({
            "index": int(k),
            "name": p["name"],
            "code": p["code"],
            "rgb": p["rgb"],
            "count": int(c),
        })
    total = int(idx.size)
    return {"total_beads": total, "colors": rows}

def save_materials(materials: dict, out_dir: Path):
    (out_dir / "materials.json").write_text(json.dumps(materials, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(out_dir / "materials.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "name", "code", "rgb", "count"])
        for c in materials["colors"]:
            w.writerow([c["index"], c["name"], c["code"], c["rgb"], c["count"]])

def save_grid(idx: np.ndarray, palette_list, out_dir: Path):
    data = {
        "width": int(idx.shape[1]),
        "height": int(idx.shape[0]),
        "palette": palette_list,
        "grid": idx.astype(int).tolist(),
    }
    (out_dir / "grid.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


# ---------------------------
# palette.json 支持
# ---------------------------
def load_palette(palette_path: str | None):
    if not palette_path:
        return DEFAULT_PALETTE
    p = Path(palette_path)
    palette_list = json.loads(p.read_text(encoding="utf-8"))
    # 允许 {"colors":[...]} 或直接 [...]
    if isinstance(palette_list, dict) and "colors" in palette_list:
        palette_list = palette_list["colors"]
    # 校验
    for item in palette_list:
        if "name" not in item or "code" not in item or "rgb" not in item:
            raise ValueError("palette.json 每个颜色必须包含 name, code, rgb")
        if len(item["rgb"]) != 3:
            raise ValueError("palette.json rgb 必须是长度为3的数组")
    return palette_list
def region_merge_by_color(arr_rgb: np.ndarray, threshold: float = 12.0):
    """
    边界感知区域合并（保边界）
    arr_rgb: (H,W,3)
    threshold: Lab 色差阈值，越小越“硬边界”
    """
    H, W, _ = arr_rgb.shape
    lab = rgb_to_lab(arr_rgb)
    visited = np.zeros((H, W), dtype=bool)
    out = arr_rgb.copy()

    def color_dist(a, b):
        return np.linalg.norm(a - b)

    for y in range(H):
        for x in range(W):
            if visited[y, x]:
                continue

            # BFS 区域生长
            stack = [(y, x)]
            region = [(y, x)]
            visited[y, x] = True
            base = lab[y, x]

            while stack:
                cy, cx = stack.pop()
                for ny, nx in [(cy-1,cx), (cy+1,cx), (cy,cx-1), (cy,cx+1)]:
                    if 0 <= ny < H and 0 <= nx < W and not visited[ny, nx]:
                        if color_dist(lab[ny, nx], base) < threshold:
                            visited[ny, nx] = True
                            stack.append((ny, nx))
                            region.append((ny, nx))

            # 区域取均值色
            ys, xs = zip(*region)
            mean_color = arr_rgb[list(ys), list(xs)].mean(axis=0)

            for ry, rx in region:
                out[ry, rx] = mean_color

    return out

def gaussian_blur_image(arr_rgb: np.ndarray, radius: float = 1.2):
    """
    对图像做高斯模糊（轻度去噪）
    radius 建议 0.8 ~ 2.0
    """
    img = Image.fromarray(arr_rgb.astype(np.uint8))
    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
    return np.array(img, dtype=np.float32)

def sharpen_image(arr_rgb: np.ndarray, radius=1.0, percent=150, threshold=3):
    """
    边缘锐化（Unsharp Mask）
    - radius: 模糊半径（1.0~2.0）
    - percent: 锐化强度（100~200）
    - threshold: 忽略小差异（防噪点）
    """
    img = Image.fromarray(arr_rgb.astype(np.uint8))
    img = img.filter(ImageFilter.UnsharpMask(
        radius=radius,
        percent=percent,
        threshold=threshold
    ))
    return np.array(img, dtype=np.float32)

def generate_bead_design(
    image_path: str,
    out_dir: str,
    grid_w: int = 29,
    grid_h: int = 29,
    palette_path: str | None = None,
    crop_square: bool = False,
    dithering: bool = True,
    cell_size: int = 18,
    symbol_cell_size: int = 26,
    legend_mode: str = "used",          # "used" | "all"
    legend_rows_per_col: int = 18,      # legend 每列最多多少个
    edge_merge_threshold: float = 12.0,
    gaussian_radius = 1.0,
sharpen: bool = True,
sharpen_radius: float = 1.0,
sharpen_percent: int = 150,

):
    """
    生成拼豆设计图（核心API - 产品级）

    参数：
    - image_path: 输入图片路径
    - out_dir: 输出目录
    - grid_w, grid_h: 网格尺寸（豆板大小）
    - palette_path: 自定义色卡 json（可选）
    - crop_square: 是否居中裁剪成正方形
    - dithering: 是否开启抖动
    - cell_size: 彩色预览图每格像素
    - symbol_cell_size: 符号图每格像素
    - legend_mode:
        "used" -> 只显示实际用到的颜色（强烈推荐）
        "all"  -> 显示全色卡
    - legend_rows_per_col: legend 每列显示多少个

    返回：
    {
        "preview_path": ".../bead_preview.png",
        "symbol_path": ".../bead_symbols.png",
        "materials": {...},
        "grid_path": ".../grid.json"
    }
    """

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. 色卡
    palette_list = load_palette(palette_path)

    # 2. 图像分析
    img = load_image_rgb(image_path, transparent_as_white=True)
    if crop_square:
        img = center_crop_to_square(img)

    arr = resize_to_grid(img, grid_w, grid_h)

    if gaussian_radius and gaussian_radius > 0:
        arr = gaussian_blur_image(arr, radius=gaussian_radius)
    # 3. 色析 + 抖动
    # if edge_merge_threshold:
    #     arr = region_merge_by_color(arr, threshold=edge_merge_threshold)
    # 3. 边缘锐化（突出主体）
    if sharpen:
        arr = sharpen_image(
            arr,
            radius=sharpen_radius,
            percent=sharpen_percent,
            threshold=3
        )
    idx, _ = quantize_grid(arr, palette_list, dithering=dithering)

    # 4. 输出彩色预览图
    preview = render_color_preview(idx, palette_list, cell=cell_size, grid_line=True)
    preview_path = out_dir / "bead_preview.png"
    preview.save(preview_path)

    # 5. 输出符号图（带 legend 控制）
    symbols = render_symbol_map(
        idx,
        palette_list,
        cell=symbol_cell_size,
        grid_line=True,
        legend_mode=legend_mode,
        row_per_col=legend_rows_per_col
    )
    symbol_path = out_dir / "bead_symbols.png"
    symbols.save(symbol_path)

    # 6. 输出数据
    materials = build_material_list(idx, palette_list)
    save_materials(materials, out_dir)
    save_grid(idx, palette_list, out_dir)
    grid_path = out_dir / "grid.json"

    return {
        "preview_path": str(preview_path),
        "symbol_path": str(symbol_path),
        "materials": materials,
        "grid_path": str(grid_path),
        "used_color_count": len(materials["colors"]),
    }