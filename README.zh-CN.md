# Specsheet Cells

[English](README.md) · **简体中文**

Specsheet Cells 帮助硬件工程师把带格线的 PDF 规格表转成可编辑的 Excel 工作簿。你可以对照原页核查有疑问的数值，也可以从 Excel 单元格跳回对应的原文截图。

## 快速上手

准备好 Python 3.13，在刚克隆的仓库目录下创建虚拟环境。

```sh
python -m venv .venv
```

在 Windows 命令提示符中运行 `.venv\Scripts\Activate.bat`，或在 POSIX 兼容的终端中运行 `. .venv/bin/activate` 激活环境。然后安装依赖，生成并转换示例文件。

```sh
python -m pip install -r requirements.txt reportlab==5.2.0
python sample.py
python specsheet.py example.pdf --pages 1 -o example.xlsx
```

```text
Tables: 1 | Cells to review: 9
```

打开工作簿。Offset 行的最小值（MIN）应为空，典型值（TYP）为 3，最大值（MAX）为 7。Gain 行缺少最后一个值，Supply 行缺少中间值。示例 PDF 的表头下方没有竖线分隔这三列。

## 导出前复核

安装 Tk 后，运行 `python specsheet.py example.pdf` 打开复核窗口。Windows 用户如果已将依赖安装到仓库的 `.venv` 中，也可以双击 **Open.cmd**。生成示例和运行测试需要 ReportLab，日常转换只需安装 `requirements.txt` 中的依赖。

1. 打开文件前，输入要处理的页码，例如 `7,10-12`。每个含表格的选中页面都需要在内存中渲染，大文件建议分批处理。
2. 选择表格。`P10_T1` 表示从 PDF 文件开头数起，第 10 页检测到的第一张表。在单元格列表中选择一行，或点击原页图像中的单元格，红框会标出原文位置。
3. 勾选 **Only flagged cells**（仅显示标记项），集中复核推断出的数值列。琥珀色单元格即使为空也需要检查。在列表下方编辑文字，修改后的单元格会变绿。点击 **Restore original**（恢复原值）可撤销当前单元格的修改。
4. 点击 **Export Excel**（导出 Excel）。工具只保存工作簿，重新打开 PDF 将开始新一轮复核。

无需图形界面时，运行 `python specsheet.py input.pdf --pages 7,10-12 -o result.xlsx`。命令行模式保留复核标记，遇到同名输出文件时会停止，避免覆盖。

## 在工作簿中追溯原文

每张表格对应一个工作表。点击非空单元格可跳到 **Sources**（来源）工作表。空单元格的批注会注明对应的来源行号。点击来源表中的单元格地址即可返回。

来源表记录原文截图、提取的文字、修改内容和边界框坐标。坐标以页面左上角为原点，单位为 PDF 点。单元格的值按纯文本保存，以保留符号、前导零和看起来像公式的字符串。工作簿包含原文截图，请按原 PDF 的保密要求处理。

## 如何保留空值的位置

工具先用 [pdfplumber](https://github.com/jsvine/pdfplumber) 识别表格网格。当正文的一个大格恰好横跨 MIN、TYP 和 MAX 三列表头时，工具根据每个字符的水平中心位置将其分配到对应的列。空位会保留，所有通过这种方式推断的单元格都会标记为待复核。字符跨越边界或文本不一致时，工具会给出更醒目的警告。

如果表格内边距产生了多条狭窄的伪列，工具会尝试重新识别网格，并检查表格边界、行数和数值列表头。其他检测到的矩形合并区域会保持合并。

工具在本地按版面几何信息提取，不使用 OCR 或云端推理，也无需下载模型。扫描页、无框表格、旋转文字、其他数值列标签、残缺格线、复杂下标和图示都可能造成漏检、误读或误检。未标记的值也可能有误，关键参数请对照原件核实。复核窗口仅支持编辑文字，调整表格结构请使用电子表格软件。

## 测试与来源

```sh
python -m unittest -v
```

测试使用生成的样例对比常规提取和按表头分列的结果，并检查合并区域、修改记录、双向链接、页码选择和导出失败时的行为。[MinerU 的问题报告](https://github.com/opendatalab/MinerU/issues/5952) 描述了促成本项目的错列案例。仓库中未包含厂商 PDF。

项目采用 [MIT 许可证](LICENSE)。依赖单独安装，并各自遵循其许可证。[openpyxl](https://openpyxl.readthedocs.io/) 负责写入 Excel 文件，[Pillow](https://python-pillow.org/) 和 pdfplumber 的 PDFium 后端负责生成原文截图。
