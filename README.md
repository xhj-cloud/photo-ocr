# 格式转换工具集

多功能格式转换工具，支持视频格式转换和 OCR 文字识别。

---

## 一、视频格式转换

### 功能介绍

支持将 QSV（爱奇艺）、QLV（腾讯视频）及其他常见视频格式转换为 MP4。采用图形界面操作，内置多种解密算法处理加密视频格式。

### 支持的文件格式

| 输入格式 | 说明 |
|---------|------|
| `.qsv` | 爱奇艺加密缓存格式 |
| `.qlv` | 腾讯视频加密缓存格式 |
| `.flv` | Flash Video |
| `.avi` | Audio Video Interleave |
| `.mov` | QuickTime |
| `.mkv` | Matroska |
| `.wmv` | Windows Media Video |
| `.webm` | WebM |
| `.ts` | MPEG Transport Stream |
| `.m4v` | iTunes Video |
| `.3gp` | 3GPP Mobile Video |

输出格式：`.mp4`（H.264 + AAC）

### 环境要求

#### 系统依赖

- **FFmpeg**：视频编解码引擎（必需）
  - macOS：`brew install ffmpeg`
  - Ubuntu/Debian：`sudo apt install ffmpeg`
  - Windows：从 [ffmpeg.org](https://ffmpeg.org/download.html) 下载

#### Python 依赖

- Python 3.7+
- tkinter（Python 内置，通常已自带）

### 使用方法

```bash
python video_converter.py
```

1. **选择输入文件**：点击"选择文件"按钮，选择视频文件
2. **确认输出位置**：自动生成同名 .mp4 文件路径，也可手动更改
3. **开始转换**：点击"开始转换"按钮

### QSV/QLV 解密原理

- **QSV**：尝试查找内嵌 FLV 流、XOR 解密（多种密钥）、ffmpeg 直接转码
- **QLV**：尝试查找内嵌 MP4/TS 流、ffmpeg 直接转码

> 注意：部分新版加密的 QSV/QLV 文件可能无法自动解密，这取决于文件的具体加密方式。

---

## 二、OCR 文字识别

### 功能介绍

这是一个支持图片和PDF文档文字识别的OCR工具，使用Python编写，支持中英文混合识别。采用图形界面操作，通过文件对话框选择输入文件和保存位置。

### 支持的文件格式

- 图片：`.jpg`, `.jpeg`, `.png`
- PDF文档：`.pdf`

### 环境要求

#### 系统依赖

- **Tesseract OCR引擎**：用于文字识别
  - macOS：`brew install tesseract tesseract-lang`
  - Ubuntu/Debian：`sudo apt install tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-eng`
  - Windows：下载并安装[Tesseract OCR](https://github.com/tesseract-ocr/tesseract)
- **Poppler**：用于PDF处理（pdf2image依赖）
  - macOS：`brew install poppler`
  - Ubuntu/Debian：`sudo apt install poppler-utils`
  - Windows：随poppler一起安装或使用[poppler for Windows](https://github.com/oschwartz10612/poppler-windows)

#### Python依赖

- Python 3.7+
- 虚拟环境
- tkinter（Python内置，通常已自带）

### 安装步骤

#### 1. 创建虚拟环境

```bash
python3 -m venv venv
```

#### 2. 激活虚拟环境

```bash
# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

#### 3. 安装Python依赖

```bash
pip install pytesseract pdf2image Pillow
```

#### 4. 安装Tesseract OCR引擎

##### macOS

```bash
brew install tesseract tesseract-lang
```

##### Ubuntu/Debian

```bash
sudo apt update
sudo apt install tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-eng
```

##### Windows

1. 下载[Tesseract OCR安装包](https://github.com/tesseract-ocr/tesseract)
2. 运行安装程序，确保勾选中文语言包
3. 将Tesseract安装路径添加到系统环境变量

### 使用方法

#### 基本用法

```bash
python ocr.py
```

运行程序后会弹出图形界面：

1. **选择输入文件**：点击"选择文件"按钮，从文件对话框中选择图片或PDF文件
2. **保存输出文件**：识别完成后，选择保存位置（可选，如果不保存则直接显示结果）

#### 支持的文件类型

在文件选择对话框中可以选择的文件类型：

- 图片文件（.jpg, .jpeg, .png）
- PDF文档（.pdf）
- 所有文件

### 输出结果

#### 保存到文件

如果选择了保存路径，识别结果将保存到指定的文本文件中。

#### 直接显示

如果取消保存操作，识别结果将直接在终端输出：

```
正在识别图片...
识别结果:
==================================================
这里是识别出的文字内容
包括中英文混合文本
==================================================
```

对于PDF文档，会按页码分开显示：

```
正在识别PDF文档...
识别结果:
==================================================
=== 第1页 ===
第一页的内容

=== 第2页 ===
第二页的内容

==================================================
```

### 常见问题

#### 1. 错误：tesseract not found

这表示系统中未安装Tesseract OCR引擎，请按照安装步骤安装。

#### 2. 错误：Unable to get page count. Is poppler installed and in PATH?

这表示系统缺少poppler工具，这是处理PDF文档所必需的。请安装poppler：
- macOS：`brew install poppler`
- Ubuntu/Debian：`sudo apt install poppler-utils`

#### 3. 文件选择对话框未弹出

确保在图形界面环境下运行程序，远程终端可能需要配置X11转发。

#### 4. 识别效果不佳

- 确保图片清晰，文字分辨率足够
- 对于PDF文档，确保文档不是扫描版或加密版
- 可以尝试调整图片预处理步骤（如灰度化、二值化等）

---

## 代码结构

```
.
├── video_converter.py   # 视频格式转换工具
├── ocr.py               # OCR 文字识别工具
├── venv/                # 虚拟环境
├── import/              # 导入文件目录
├── outport/             # 输出文件目录
└── README.md            # 说明文档
```

## 技术原理

### 视频转换

1. **文件解析**：识别 QSV/QLV 加密格式，查找内嵌视频流
2. **解密处理**：XOR 解密、流提取等多种方式处理加密文件
3. **FFmpeg 转码**：使用 H.264 + AAC 编码输出标准 MP4

### OCR 文字识别

1. **导入文件（import）**：使用tkinter的文件对话框选择输入文件
2. **图片识别**：使用Pillow打开图片，然后通过pytesseract进行OCR识别
3. **PDF识别**：使用pdf2image将PDF转换为图片，然后对每一页进行OCR识别
4. **导出文件（outport）**：使用tkinter的文件保存对话框选择输出位置
5. **语言支持**：默认使用中英文混合识别（`chi_sim+eng`）

## 注意事项

- 视频转换依赖 FFmpeg，请确保已正确安装
- 部分新版加密的 QSV/QLV 文件可能无法自动解密
- 对于大文件或多页PDF，OCR识别时间可能较长
- 识别效果取决于图片质量和文字清晰度
