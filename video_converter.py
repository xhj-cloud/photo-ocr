#!/usr/bin/env python3
"""
视频格式转换工具
支持将 QSV、QLV 及其他常见视频格式转换为 MP4
"""

import os
import sys

# 屏蔽 macOS IMK 相关的无害系统日志
if sys.platform == "darwin":
    import threading

    _orig_stderr_fd = os.dup(2)
    _pipe_r, _pipe_w = os.pipe()
    os.dup2(_pipe_w, 2)
    os.close(_pipe_w)

    def _filter_stderr():
        while True:
            data = os.read(_pipe_r, 4096)
            if not data:
                break
            decoded = data.decode("utf-8", errors="replace")
            for line in decoded.splitlines(keepends=True):
                if "IMKCFRunLoopWakeUpReliable" not in line:
                    os.write(_orig_stderr_fd, line.encode("utf-8", errors="replace"))

    _t = threading.Thread(target=_filter_stderr, daemon=True)
    _t.start()
import subprocess
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


# ------------------------------------------------------------
# 格式支持配置
# ------------------------------------------------------------

SUPPORTED_INPUT = {
    ".qsv": "QSV (爱奇艺加密格式)",
    ".qlv": "QLV (腾讯视频加密格式)",
    ".flv": "FLV",
    ".avi": "AVI",
    ".mov": "MOV",
    ".mkv": "MKV",
    ".wmv": "WMV",
    ".webm": "WebM",
    ".ts":  "TS",
    ".m4v": "M4V",
    ".3gp": "3GP",
}

# QSV XOR 解密密钥（涵盖多个版本）
_QSV_XOR_KEYS = [
    0xA9, 0xB9, 0x6C, 0x7C,   # 旧版常见密钥
    0xCC, 0x55, 0xFF, 0x88,   # 新版本密钥
    0x37, 0x4D, 0xE2, 0x1F,   # 其他已知密钥
]

# QLV 文件头偏移量（字节），直接跳过即可获取原始流
_QLV_HEADER_OFFSETS = [0, 8, 9, 10, 11, 12, 16, 32, 64, 128, 256, 512, 1024]


# ------------------------------------------------------------
# 核心转换逻辑
# ------------------------------------------------------------

def find_ffmpeg():
    """查找系统中的 ffmpeg"""
    return shutil.which("ffmpeg")


def _run_ffmpeg(input_path, output_path, extra_args=None):
    """
    调用 ffmpeg 进行视频转换。
    返回 (success: bool, message: str)
    """
    cmd = [
        "ffmpeg", "-i", input_path,
        "-c:v", "libx264", "-preset", "medium",
        "-c:a", "aac", "-y",
    ]
    if extra_args:
        cmd.extend(extra_args)
    cmd.append(output_path)

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=3600,  # 1 小时超时
        )
        if result.returncode == 0:
            return True, "转换成功"
        else:
            # 提取关键错误信息
            stderr = result.stderr
            lines = stderr.strip().split("\n")
            error_lines = [l for l in lines if "error" in l.lower() or "invalid" in l.lower()]
            detail = error_lines[-1] if error_lines else (lines[-1] if lines else stderr[-300:])
            return False, f"ffmpeg 转换失败: {detail}"
    except subprocess.TimeoutExpired:
        return False, "转换超时（超过 1 小时），请检查文件大小"
    except FileNotFoundError:
        return False, "未找到 ffmpeg，请先执行: brew install ffmpeg"


def _find_flv_header(data):
    """在二进制数据中查找 FLV 文件头 (46 4C 56)"""
    return data.find(b"FLV")


def _is_flv(data):
    """检查数据是否为有效 FLV 流"""
    return len(data) > 13 and data[0:3] == b"FLV"


# ---- QSV 转换 ----

def convert_qsv(input_path, output_path, progress_callback=None):
    """
    将 QSV 文件转换为 MP4。

    QSV 是爱奇艺的视频缓存格式，底层是加密的 FLV 流。
    尝试多种解密方式。
    """
    temp_dir = os.path.dirname(output_path)

    # 读取源文件
    with open(input_path, "rb") as f:
        raw = f.read()

    if progress_callback:
        progress_callback("读取文件完成，开始解密...")

    # 方法 1：在原始数据中查找 FLV 头
    flv_pos = _find_flv_header(raw)
    if flv_pos == 0:
        # 文件头就是 FLV，直接用 ffmpeg 转换
        return _run_ffmpeg(input_path, output_path)

    if flv_pos > 0:
        if progress_callback:
            progress_callback(f"在偏移 0x{flv_pos:X} 处找到 FLV 头，提取视频流...")
        temp_flv = os.path.join(temp_dir, "_qsv_extracted.flv")
        with open(temp_flv, "wb") as f:
            f.write(raw[flv_pos:])
        ok, msg = _run_ffmpeg(temp_flv, output_path)
        _cleanup(temp_flv)
        if ok:
            return True, msg

    # 方法 2：尝试 XOR 解密
    for key in _QSV_XOR_KEYS:
        if progress_callback:
            progress_callback(f"尝试 XOR 解密 (key=0x{key:02X})...")
        decrypted = bytearray(raw)
        for i in range(len(decrypted)):
            decrypted[i] ^= key

        if _is_flv(decrypted):
            if progress_callback:
                progress_callback("XOR 解密成功，正在转换...")
            temp_flv = os.path.join(temp_dir, "_qsv_decrypted.flv")
            with open(temp_flv, "wb") as f:
                f.write(decrypted)
            ok, msg = _run_ffmpeg(temp_flv, output_path)
            _cleanup(temp_flv)
            if ok:
                return True, msg

        # 解密后也可能 FLV 头不在文件开头
        flv_pos2 = _find_flv_header(bytes(decrypted))
        if flv_pos2 > 0:
            if progress_callback:
                progress_callback(f"XOR 解密后在偏移 0x{flv_pos2:X} 处找到 FLV 头...")
            temp_flv = os.path.join(temp_dir, "_qsv_decrypted.flv")
            with open(temp_flv, "wb") as f:
                f.write(decrypted[flv_pos2:])
            ok, msg = _run_ffmpeg(temp_flv, output_path)
            _cleanup(temp_flv)
            if ok:
                return True, msg

    # 方法 3：多轮 XOR 解密（两两组合）
    if progress_callback:
        progress_callback("尝试多轮 XOR 解密...")
    for k1 in _QSV_XOR_KEYS:
        for k2 in _QSV_XOR_KEYS:
            if k1 == k2:
                continue
            decrypted = _xor_decrypt_multi(raw, [k1, k2])
            if _is_flv(decrypted):
                if progress_callback:
                    progress_callback(f"多轮 XOR ({k1:02X}+{k2:02X}) 解密成功...")
                temp_flv = os.path.join(temp_dir, "_qsv_multi.flv")
                with open(temp_flv, "wb") as f:
                    f.write(decrypted)
                ok, msg = _run_ffmpeg(temp_flv, output_path)
                _cleanup(temp_flv)
                if ok:
                    return True, msg
            # 检查 FLV 头是否在解密后偏移位置
            flv_p = _find_flv_header(bytes(decrypted))
            if flv_p > 0:
                temp_flv = os.path.join(temp_dir, "_qsv_multi.flv")
                with open(temp_flv, "wb") as f:
                    f.write(decrypted[flv_p:])
                ok, msg = _run_ffmpeg(temp_flv, output_path)
                _cleanup(temp_flv)
                if ok:
                    return True, msg

    # 方法 4：位置轮转 XOR 解密
    if progress_callback:
        progress_callback("尝试位置轮转 XOR 解密...")
    # 尝试 2-4 个密钥的轮转组合
    for key_count in [2, 3, 4]:
        for offset in range(len(_QSV_XOR_KEYS) - key_count + 1):
            keys = _QSV_XOR_KEYS[offset:offset + key_count]
            decrypted = _xor_decrypt_position(raw, keys)
            if _is_flv(decrypted):
                if progress_callback:
                    progress_callback(f"轮转 XOR (keys={[f'{k:02X}' for k in keys]}) 解密成功...")
                temp_flv = os.path.join(temp_dir, "_qsv_rot.flv")
                with open(temp_flv, "wb") as f:
                    f.write(decrypted)
                ok, msg = _run_ffmpeg(temp_flv, output_path)
                _cleanup(temp_flv)
                if ok:
                    return True, msg
            flv_p = _find_flv_header(bytes(decrypted))
            if flv_p > 0:
                temp_flv = os.path.join(temp_dir, "_qsv_rot.flv")
                with open(temp_flv, "wb") as f:
                    f.write(decrypted[flv_p:])
                ok, msg = _run_ffmpeg(temp_flv, output_path)
                _cleanup(temp_flv)
                if ok:
                    return True, msg

    # 方法 5：直接尝试 ffmpeg（某些版本 QSV 可直接识别）
    if progress_callback:
        progress_callback("尝试 ffmpeg 直接转换...")
    ok, msg = _run_ffmpeg(input_path, output_path)
    if ok:
        return True, msg

    return False, (
        "QSV 转换失败，已尝试以下方法：\n"
        "  1. 查找内嵌 FLV 流\n"
        f"  2. 单字节 XOR 解密 ({len(_QSV_XOR_KEYS)} 种密钥)\n"
        "  3. 多轮 XOR 解密（两两组合）\n"
        "  4. 位置轮转 XOR 解密\n"
        "  5. ffmpeg 直接转换\n\n"
        "该文件可能使用了较新版本的加密方式，无法自动解密。"
    )


# ---- QLV 转换 ----

def convert_qlv(input_path, output_path, progress_callback=None):
    """
    将 QLV 文件转换为 MP4。

    QLV 是腾讯视频的缓存格式，底层通常是加密的 TS 或 MP4 流。
    """
    temp_dir = os.path.dirname(output_path)

    with open(input_path, "rb") as f:
        raw = f.read()

    if progress_callback:
        progress_callback("读取文件完成，尝试提取视频流...")

    # 方法 1：查找 MP4 头 (ftyp 盒)
    ftyp_pos = raw.find(b"ftyp")
    if ftyp_pos > 0:
        if progress_callback:
            progress_callback(f"在偏移 0x{ftyp_pos - 4:X} 处找到 MP4 头...")
        # MP4 头前面 4 字节是 box size
        mp4_start = ftyp_pos - 4
        temp_mp4 = os.path.join(temp_dir, "_qlv_extracted.mp4")
        with open(temp_mp4, "wb") as f:
            f.write(raw[mp4_start:])
        ok, msg = _run_ffmpeg(temp_mp4, output_path)
        _cleanup(temp_mp4)
        if ok:
            return True, msg

    # 方法 2：查找 TS 流同步字节 (0x47)
    if progress_callback:
        progress_callback("尝试查找 TS 流...")
    ts_positions = _find_ts_sync(raw)
    if ts_positions:
        ts_start = ts_positions[0]
        if progress_callback:
            progress_callback(f"在偏移 0x{ts_start:X} 处找到 TS 同步字节...")
        temp_ts = os.path.join(temp_dir, "_qlv_extracted.ts")
        with open(temp_ts, "wb") as f:
            f.write(raw[ts_start:])
        ok, msg = _run_ffmpeg(temp_ts, output_path)
        _cleanup(temp_ts)
        if ok:
            return True, msg

    # 方法 3：跳过文件头尝试提取（QLV 头可能是固定偏移）
    if progress_callback:
        progress_callback("尝试跳过文件头提取视频流...")
    for offset in _QLV_HEADER_OFFSETS:
        if offset >= len(raw):
            continue
        chunk = raw[offset:]
        # 检查跳过头部后是否直接是视频流
        if chunk[:3] == b"FLV" or chunk[:4] == b"\x00\x00\x00" or chunk[:3] == b"\x00\x00\x01":
            ok, msg = _try_extract_and_convert(raw, offset, temp_dir, "_qlv_hdr", output_path)
            if ok:
                return True, msg

    # 方法 4：对 QLV 文件头尝试 XOR 解密
    if progress_callback:
        progress_callback("尝试 XOR 解密 QLV 文件头...")
    for key in _QSV_XOR_KEYS:
        decrypted = _xor_decrypt(raw[:4096], key)  # 只解密前 4KB 头部
        # 检查解密后的头部是否包含已知的视频流标记
        if decrypted[:4] == b"ftyp" or decrypted[:3] == b"FLV":
            full_decrypted = _xor_decrypt(raw, key)
            if full_decrypted[:4] == b"ftyp":
                temp_mp4 = os.path.join(temp_dir, "_qlv_xor.mp4")
                with open(temp_mp4, "wb") as f:
                    f.write(full_decrypted)
                ok, msg = _run_ffmpeg(temp_mp4, output_path)
                _cleanup(temp_mp4)
                if ok:
                    return True, msg
            elif _is_flv(full_decrypted):
                temp_flv = os.path.join(temp_dir, "_qlv_xor.flv")
                with open(temp_flv, "wb") as f:
                    f.write(full_decrypted)
                ok, msg = _run_ffmpeg(temp_flv, output_path)
                _cleanup(temp_flv)
                if ok:
                    return True, msg

    # 方法 5：查找所有可能的视频流标记
    if progress_callback:
        progress_callback("搜索所有可能的视频流标记...")
    markers = [
        (b"\x00\x00\x00\x1C\x66\x74\x79\x70", "MP4"),   # MP4 ftyp box
        (b"ftyp", "MP4-ftyp"),
        (b"moov", "MP4-moov"),
        (b"mdat", "MP4-mdat"),
        (b"FLV\x01", "FLV"),
        (b"RIFF", "AVI"),
        (b"\x1A\x45\xDF\xA3", "MKV"),
    ]
    for marker, mtype in markers:
        pos = raw.find(marker)
        if pos > 0 and pos < len(raw) - 1024:
            if progress_callback:
                progress_callback(f"找到 {mtype} 标记 (offset=0x{pos:X})，尝试提取...")
            ok, msg = _try_extract_and_convert(raw, pos, temp_dir, f"_qlv_{mtype}", output_path)
            if ok:
                return True, msg

    # 方法 6：直接 ffmpeg
    if progress_callback:
        progress_callback("尝试 ffmpeg 直接转换...")
    ok, msg = _run_ffmpeg(input_path, output_path)
    if ok:
        return True, msg

    return False, (
        "QLV 转换失败，已尝试以下方法：\n"
        "  1. 查找内嵌 MP4 流\n"
        "  2. 查找内嵌 TS 流\n"
        "  3. 跳过文件头提取（多种偏移量）\n"
        "  4. XOR 解密文件头\n"
        "  5. 搜索所有视频流标记\n"
        "  6. ffmpeg 直接转换\n\n"
        "该文件可能使用了较新版本的加密方式，无法自动解密。"
    )


def _xor_decrypt(data, key):
    """单字节 XOR 解密"""
    return bytearray(b ^ key for b in data)


def _xor_decrypt_multi(data, keys):
    """多轮 XOR 解密（依次用多个 key）"""
    result = bytearray(data)
    for key in keys:
        result = bytearray(b ^ key for b in result)
    return result


def _xor_decrypt_position(data, keys):
    """
    基于位置的轮转 XOR 解密。
    第 i 个字节用 keys[i % len(keys)] 解密。
    """
    result = bytearray(data)
    klen = len(keys)
    for i in range(len(result)):
        result[i] ^= keys[i % klen]
    return result


def _try_extract_and_convert(data, offset, temp_dir, prefix, output_path):
    """尝试从指定偏移提取视频流并转换为 MP4"""
    if offset >= len(data):
        return False, "偏移超出文件范围"
    temp_file = os.path.join(temp_dir, f"{prefix}_extract_{offset}.tmp")
    with open(temp_file, "wb") as f:
        f.write(data[offset:])
    ok, msg = _run_ffmpeg(temp_file, output_path)
    _cleanup(temp_file)
    return ok, msg


def _find_ts_sync(data, min_matches=5):
    """
    查找 TS 流同步字节 (0x47)。
    TS 包固定 188 字节，每隔 188 字节应有 0x47。
    返回所有可能的起始位置。
    """
    positions = []
    for i in range(min(len(data), 1024)):
        if data[i] == 0x47:
            matches = 0
            for j in range(1, min_matches):
                pos = i + j * 188
                if pos < len(data) and data[pos] == 0x47:
                    matches += 1
                else:
                    break
            if matches >= min_matches - 1:
                positions.append(i)
    return positions


# ---- 通用转换 ----

def convert_generic(input_path, output_path, progress_callback=None):
    """使用 ffmpeg 转换通用视频格式"""
    return _run_ffmpeg(input_path, output_path)


# ---- 工具函数 ----

def _cleanup(path):
    """安全删除临时文件"""
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def get_output_path(input_path):
    """根据输入文件路径生成默认输出路径"""
    base = os.path.splitext(input_path)[0]
    return base + ".mp4"


# ------------------------------------------------------------
# GUI 界面
# ------------------------------------------------------------

class VideoConverterGUI:
    """视频格式转换器图形界面"""

    def __init__(self):
        self.window = tk.Tk()
        self.window.title("视频格式转换工具")
        self.window.geometry("580x520")
        self.window.resizable(False, True)

        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.status_text = tk.StringVar(value="就绪，请选择要转换的视频文件")
        self.converting = False

        self._build_ui()
        self._center_window()

    def _build_ui(self):
        """构建界面"""
        pad = {"padx": 16, "pady": 8}

        # --- 标题 ---
        title = tk.Label(
            self.window, text="视频格式转换工具",
            font=("", 18, "bold"),
        )
        title.pack(pady=(16, 4))

        subtitle = tk.Label(
            self.window,
            text="支持 QSV、QLV、FLV、AVI、MOV、MKV 等格式转换为 MP4",
            fg="gray",
        )
        subtitle.pack(pady=(0, 12))

        # --- 输入文件 ---
        input_frame = tk.LabelFrame(self.window, text="输入文件", **pad)
        input_frame.pack(fill="x", **pad)

        tk.Entry(input_frame, textvariable=self.input_path, state="readonly").pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        tk.Button(input_frame, text="选择文件", command=self._select_input, width=10).pack(
            side="right", padx=(4, 8), pady=8
        )

        # --- 输出文件 ---
        output_frame = tk.LabelFrame(self.window, text="输出文件", **pad)
        output_frame.pack(fill="x", **pad)

        tk.Entry(output_frame, textvariable=self.output_path, state="readonly").pack(
            side="left", fill="x", expand=True, padx=(8, 4), pady=8
        )
        tk.Button(output_frame, text="选择位置", command=self._select_output, width=10).pack(
            side="right", padx=(4, 8), pady=8
        )

        # --- 格式信息 ---
        fmt_frame = tk.Frame(self.window)
        fmt_frame.pack(fill="x", **pad)

        formats = "\n".join(
            f"  {ext:<8}{desc}" for ext, desc in SUPPORTED_INPUT.items()
        )
        fmt_label = tk.Label(
            fmt_frame,
            text=f"支持的输入格式:\n{formats}\n输出格式: MP4",
            justify="left",
            fg="dimgray",
            font=("", 10),
        )
        fmt_label.pack(anchor="w")

        # --- 进度条 ---
        self.progress = ttk.Progressbar(
            self.window, mode="indeterminate", length=500
        )
        self.progress.pack(fill="x", padx=24, pady=(8, 0))

        # --- 状态 ---
        status_label = tk.Label(
            self.window, textvariable=self.status_text,
            fg="steelblue", font=("", 10),
        )
        status_label.pack(pady=(8, 4))

        # --- 转换按钮 ---
        self.convert_btn = tk.Button(
            self.window, text="开始转换", command=self._start_convert,
            font=("", 13, "bold"), bg="#4A90D9", fg="white",
            activebackground="#357ABD", activeforeground="white",
            width=16, height=2, cursor="hand2",
        )
        self.convert_btn.pack(pady=(8, 12))

    def _center_window(self):
        """使窗口居中显示"""
        self.window.update_idletasks()
        w, h = self.window.winfo_width(), self.window.winfo_height()
        sw = self.window.winfo_screenwidth()
        sh = self.window.winfo_screenheight()
        self.window.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    def _select_input(self):
        """选择输入文件"""
        filetypes = [
            ("所有支持的视频格式", "*.qsv *.qlv *.flv *.avi *.mov *.mkv *.wmv *.webm *.ts *.m4v *.3gp *.mp4"),
            ("QSV 爱奇艺", "*.qsv"),
            ("QLV 腾讯视频", "*.qlv"),
            ("FLV", "*.flv"),
            ("AVI", "*.avi"),
            ("MOV", "*.mov"),
            ("MKV", "*.mkv"),
            ("所有文件", "*.*"),
        ]
        path = filedialog.askopenfilename(
            title="选择视频文件",
            filetypes=filetypes,
        )
        if path:
            self.input_path.set(path)
            self.output_path.set(get_output_path(path))
            ext = os.path.splitext(path)[1].lower()
            name = SUPPORTED_INPUT.get(ext, ext)
            self.status_text.set(f"已选择 {name} 文件")

    def _select_output(self):
        """选择输出位置"""
        path = filedialog.asksaveasfilename(
            title="保存为 MP4",
            defaultextension=".mp4",
            filetypes=[("MP4 视频", "*.mp4"), ("所有文件", "*.*")],
            initialfile=os.path.basename(self.output_path.get() or "output.mp4"),
        )
        if path:
            self.output_path.set(path)

    def _start_convert(self):
        """开始转换"""
        if self.converting:
            return

        input_path = self.input_path.get()
        output_path = self.output_path.get()

        if not input_path:
            messagebox.showwarning("提示", "请先选择输入文件")
            return
        if not os.path.exists(input_path):
            messagebox.showerror("错误", f"文件不存在:\n{input_path}")
            return
        if not output_path:
            messagebox.showwarning("提示", "请先选择输出位置")
            return

        # 检查 ffmpeg
        if not find_ffmpeg():
            messagebox.showerror(
                "缺少依赖",
                "未找到 ffmpeg，请先安装:\n\n"
                "  macOS:  brew install ffmpeg\n"
                "  Ubuntu: sudo apt install ffmpeg\n"
                "  Windows: https://ffmpeg.org/download.html"
            )
            return

        ext = os.path.splitext(input_path)[1].lower()
        if ext not in SUPPORTED_INPUT:
            messagebox.showwarning("提示", f"不支持的格式: {ext}")
            return

        self.converting = True
        self.convert_btn.config(state="disabled", text="转换中...")
        self.progress.start(10)
        self.status_text.set("正在转换，请稍候...")

        thread = threading.Thread(target=self._do_convert, args=(input_path, output_path, ext), daemon=True)
        thread.start()

    def _do_convert(self, input_path, output_path, ext):
        """在后台线程中执行转换"""
        def update_status(msg):
            self.window.after(0, lambda: self.status_text.set(msg))

        try:
            if ext == ".qsv":
                ok, msg = convert_qsv(input_path, output_path, update_status)
            elif ext == ".qlv":
                ok, msg = convert_qlv(input_path, output_path, update_status)
            else:
                ok, msg = convert_generic(input_path, output_path, update_status)

            if ok:
                self.window.after(0, lambda: self._on_success(output_path))
            else:
                self.window.after(0, lambda: self._on_failure(msg))
        except Exception as e:
            self.window.after(0, lambda: self._on_failure(f"转换异常: {e}"))

    def _on_success(self, output_path):
        """转换成功回调"""
        self.converting = False
        self.progress.stop()
        self.convert_btn.config(state="normal", text="开始转换")
        self.status_text.set("转换完成 ✓")
        messagebox.showinfo("完成", f"视频转换成功!\n\n输出文件:\n{output_path}")

    def _on_failure(self, msg):
        """转换失败回调"""
        self.converting = False
        self.progress.stop()
        self.convert_btn.config(state="normal", text="开始转换")
        self.status_text.set("转换失败 ✗")
        messagebox.showerror("转换失败", msg)

    def run(self):
        """启动 GUI"""
        self.window.mainloop()


# ------------------------------------------------------------
# 主入口
# ------------------------------------------------------------

def main():
    app = VideoConverterGUI()
    app.run()


if __name__ == "__main__":
    main()
