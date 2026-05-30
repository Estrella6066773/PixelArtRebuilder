# Pixel Art Rebuilder

受损放大版像素画的桌面还原工具：屏幕取色建色卡、多种像素化与颜色匹配算法、实时预览、工作区持久化，导出 Aseprite / PNG 等格式。

## 功能

- **Alt 取色**：前台按住 Alt，单击取像素或拖动框选区域纯色，自动去重加入色卡
- **打开 / 拖入图片**：支持 PNG、JPEG、WebP、BMP、GIF
- **实时复原预览**：改色卡、算法或块边长后自动刷新；预览缩放平移在刷新后保持不变
- **像素化算法**：块边长自动检测（边界对齐 / 方差比 / 间距峰值），块内聚合（平均、中位数、众数、中心、加权等）
- **颜色模式**：RGB、LAB、OKLab、色相分桶、灰度优先等，可选 Floyd-Steinberg / Bayer 抖动
- **工作区**：自动保存设置、色卡与图片到本地工作区，支持新建 / 打开 / 另存
- **导出**：默认 Aseprite（`.ase` / `.aseprite`），另支持 PNG、WebP、BMP、GIF、JPEG

## 环境

- Python 3.11+
- Windows（取色与多显示器截屏针对 Windows 优化；其他平台可运行但取色可能受限）

## 安装

```bash
git clone https://github.com/Estrella6066773/pixel-art-rebuilder.git
cd pixel-art-rebuilder
pip install -e ".[dev]"
```

## 运行

```bash
python -m pixel_art_rebuilder
```

或安装后：

```bash
pixel-art-rebuilder
```

## 使用流程

1. 在前台参考图上按住 **Alt** 取色，建立色卡（可保存 / 加载 JSON）。
2. 打开或拖入待复原的放大像素图。
3. 在左侧调整 **像素化算法** 与 **颜色模式**；块边长留 **0** 为自动检测。
4. 预览满意后点击 **导出**。

## 工作区与配置

默认数据目录：

| 平台 | 路径 |
|------|------|
| Windows | `%APPDATA%\PixelArtRebuilder\` |
| Linux / macOS | `~/.pixel-art-rebuilder/` |

内含 `app.json`（上次工作区路径）与 `default-workspace/`（`workspace.json` + `images/`）。

## 开发

```bash
pip install -e ".[dev]"
pytest
```

## 项目结构

```
src/pixel_art_rebuilder/
  ui/           PyQt6 界面
  glue/         流程粘合
  modules/      检测、量化、导出、工作区、取色
  interfaces/   类型与协议
tests/
```

## 许可证

MIT
