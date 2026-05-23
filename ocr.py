import os
import tkinter as tk
from tkinter import filedialog
import pytesseract
from pdf2image import convert_from_path
from PIL import Image
from docx import Document
from openpyxl import load_workbook

def ocr_image(image_path):
    """识别图片中的文字"""
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img, lang='chi_sim+eng')
        return text
    except Exception as e:
        return f"错误: {str(e)}"

def ocr_pdf(pdf_path):
    """识别PDF文档中的文字"""
    try:
        images = convert_from_path(pdf_path)
        text = ""

        for i, img in enumerate(images):
            page_text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            text += f"=== 第{i+1}页 ===\n{page_text}\n\n"

        return text
    except Exception as e:
        return f"错误: {str(e)}"

def read_word(word_path):
    """读取Word文档中的文字"""
    try:
        doc = Document(word_path)
        text = ""
        for para in doc.paragraphs:
            text += para.text + "\n"
        return text
    except Exception as e:
        return f"错误: {str(e)}"

def read_excel(excel_path):
    """读取Excel文档中的文字"""
    try:
        wb = load_workbook(excel_path)
        text = ""
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            text += f"=== {sheet} ===\n"
            for row in ws.iter_rows(values_only=True):
                row_text = "\t".join(str(cell) if cell else "" for cell in row)
                text += row_text + "\n"
            text += "\n"
        return text
    except Exception as e:
        return f"错误: {str(e)}"

def main():
    """主函数"""
    root = tk.Tk()
    root.withdraw()

    import_path = filedialog.askopenfilename(
        title="选择文件",
        filetypes=[
            ("图片文件", "*.jpg *.jpeg *.png"),
            ("PDF文档", "*.pdf"),
            ("Word文档", "*.docx"),
            ("Excel文档", "*.xlsx"),
            ("所有文件", "*.*")
        ]
    )

    if not import_path:
        print("未选择文件")
        return

    if not os.path.exists(import_path):
        print(f"错误: 文件 '{import_path}' 不存在")
        return

    ext = os.path.splitext(import_path)[1].lower()

    if ext in ['.jpg', '.jpeg', '.png']:
        print("正在识别图片...")
        result = ocr_image(import_path)
    elif ext == '.pdf':
        print("正在识别PDF文档...")
        result = ocr_pdf(import_path)
    elif ext == '.docx':
        print("正在读取Word文档...")
        result = read_word(import_path)
    elif ext == '.xlsx':
        print("正在读取Excel文档...")
        result = read_excel(import_path)
    else:
        print(f"错误: 不支持的文件格式 '{ext}'")
        return

    outport_path = filedialog.asksaveasfilename(
        title="保存结果",
        defaultextension=".md",
        filetypes=[("Markdown文件", "*.md"), ("所有文件", "*.*")]
    )

    if outport_path:
        with open(outport_path, 'w', encoding='utf-8') as f:
            f.write(result)
        print(f"识别结果已保存到: {outport_path}")
    else:
        print("识别结果:")
        print("=" * 50)
        print(result)
        print("=" * 50)

if __name__ == "__main__":
    main()
