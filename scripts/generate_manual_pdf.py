from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "IND非临床综述撰写系统V1_使用说明书.pdf"


def register_fonts() -> tuple[str, str]:
    candidates = [
        ("MSYH", "C:/Windows/Fonts/msyh.ttc"),
        ("SIMSUN", "C:/Windows/Fonts/simsun.ttc"),
    ]
    bold_candidates = [
        ("MSYH-Bold", "C:/Windows/Fonts/msyhbd.ttc"),
        ("SIMHEI", "C:/Windows/Fonts/simhei.ttf"),
    ]
    font_name = "Helvetica"
    bold_name = "Helvetica-Bold"
    for name, path in candidates:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont(name, path, subfontIndex=0))
            font_name = name
            break
    for name, path in bold_candidates:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont(name, path, subfontIndex=0))
            bold_name = name
            break
    return font_name, bold_name


FONT, BOLD = register_fonts()


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "TitleCN",
            parent=base["Title"],
            fontName=BOLD,
            fontSize=23,
            leading=32,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#1f3557"),
            wordWrap="CJK",
            spaceAfter=16,
        ),
        "subtitle": ParagraphStyle(
            "SubtitleCN",
            parent=base["Normal"],
            fontName=FONT,
            fontSize=12,
            leading=20,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#526070"),
            wordWrap="CJK",
            spaceAfter=8,
        ),
        "h1": ParagraphStyle(
            "Heading1CN",
            parent=base["Heading1"],
            fontName=BOLD,
            fontSize=17,
            leading=24,
            textColor=colors.HexColor("#1f3557"),
            wordWrap="CJK",
            spaceBefore=10,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "Heading2CN",
            parent=base["Heading2"],
            fontName=BOLD,
            fontSize=13,
            leading=19,
            textColor=colors.HexColor("#28496f"),
            wordWrap="CJK",
            spaceBefore=8,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "BodyCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=10,
            leading=17,
            textColor=colors.HexColor("#25313d"),
            wordWrap="CJK",
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "SmallCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.5,
            leading=13,
            textColor=colors.HexColor("#526070"),
            wordWrap="CJK",
        ),
        "cell": ParagraphStyle(
            "CellCN",
            parent=base["BodyText"],
            fontName=FONT,
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#25313d"),
            wordWrap="CJK",
        ),
        "cell_bold": ParagraphStyle(
            "CellBoldCN",
            parent=base["BodyText"],
            fontName=BOLD,
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#1f3557"),
            wordWrap="CJK",
        ),
    }


S = styles()


def p(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text.replace("\n", "<br/>"), S[style])


def bullets(items: list[str]) -> ListFlowable:
    return ListFlowable(
        [ListItem(p(item), bulletColor=colors.HexColor("#1f3557")) for item in items],
        bulletType="bullet",
        start="circle",
        leftIndent=14,
        bulletFontName=FONT,
    )


def table(rows: list[list[str]], widths: list[float] | None = None) -> Table:
    converted = []
    for row_index, row in enumerate(rows):
        converted.append([p(cell, "cell_bold" if row_index == 0 else "cell") for cell in row])
    tbl = Table(converted, colWidths=widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1f3557")),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#b8c3cf")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 8)
    canvas.setFillColor(colors.HexColor("#6b7785"))
    canvas.drawString(20 * mm, 12 * mm, "IND 非临床综述智能撰写与溯源审阅系统 V1")
    canvas.drawRightString(190 * mm, 12 * mm, f"第 {doc.page} 页")
    canvas.restoreState()


def build_story():
    story = []
    story.append(Spacer(1, 22 * mm))
    story.append(p("IND 非临床综述智能撰写与溯源审阅系统 V1", "title"))
    story.append(p("PDF 使用说明书与功能说明", "subtitle"))
    story.append(p("适用对象：医学写作人员、非临床负责人、药理毒理审阅人员、QA 或资料管理人员", "subtitle"))
    story.append(Spacer(1, 12 * mm))
    story.append(
        table(
            [
                ["文档版本", "V1.0"],
                ["系统范围", "CTD Module 2 非临床部分：2.4 与 2.6.1 至 2.6.7"],
                ["当前实现", "本地文件上传、解析、分类、证据抽取、人工确认、StudyRecord 聚合、章节生成、QA 检查、Word 导出"],
                ["重要说明", "系统生成内容仅作为可审阅初稿，不替代医学写作人员、非临床专家或药政负责人的最终判断。"],
            ],
            [35 * mm, 120 * mm],
        )
    )
    story.append(PageBreak())

    story.append(p("1. 系统定位", "h1"))
    story.append(
        p(
            "本系统用于把上传的非临床研究报告解析为可审阅、可追溯的数据和文档初稿。系统的核心目标不是一键替代申报写作，而是帮助团队把报告内容结构化，形成 CTD Module 2 非临床部分的初稿，并在每个关键字段和关键结论后保留来源证据。"
        )
    )
    story.append(
        bullets(
            [
                "支持从 Word、PDF、Excel 文件中提取文本块和表格。",
                "支持按规则识别研究报告类型，并映射到 CTD 2.4 和 2.6 对应章节。",
                "支持抽取剂量、种属、给药途径、研究周期、NOAEL、Cmax、AUC 等关键字段，并绑定来源。",
                "支持人工确认、修正或拒绝证据字段。",
                "支持生成 StudyRecord、2.6 文字摘要、2.6 表格摘要和 2.4 非临床综述草稿。",
                "支持 QA 检查和 Word 导出。",
            ]
        )
    )

    story.append(p("2. 功能说明", "h1"))
    story.append(
        table(
            [
                ["模块", "功能", "说明"],
                ["项目工作区", "创建和查看项目", "录入项目名称、药物名称、适应症、药物类型、给药途径、剂型、申报区域和语言。"],
                ["资料库", "上传和管理资料", "支持 .docx、.pdf、.xlsx 多文件上传、删除、解析状态展示。"],
                ["文档解析", "生成 chunks 和 tables", "DOCX 提取段落和表格，PDF 提取文本和基础表格，XLSX 提取 sheet 表格。"],
                ["报告分类", "识别报告类型", "基于关键词规则识别药理、PK/TK、毒理等类型，并给出 CTD 映射。"],
                ["Evidence Review", "审阅证据字段", "查看字段值、来源类型、页码、原文、置信度和状态，可确认或拒绝。"],
                ["Study Records", "聚合研究记录", "从 confirmed 或 corrected evidence 生成研究设计和关键结果记录。"],
                ["CTD Editor", "生成和编辑章节", "生成 2.4 与 2.6.1 至 2.6.7 的结构化 JSON blocks，并渲染为可审阅内容。"],
                ["QA Checker", "规则检查", "检查无来源关键数字、未确认 evidence 使用、数值冲突、单位冲突、NOAEL 冲突、高风险表述等。"],
                ["Word Export", "导出文档", "支持 review mode 和 clean mode 两种 Word 导出。"],
            ],
            [28 * mm, 38 * mm, 92 * mm],
        )
    )

    story.append(p("3. 使用流程", "h1"))
    story.append(p("3.1 启动系统", "h2"))
    story.append(p("推荐使用 Docker 启动："))
    story.append(p("copy .env.example .env<br/>docker compose up --build", "small"))
    story.append(p("启动后访问前端页面：http://localhost:3000/projects。若 3000 端口被占用，可使用当前运行中的备用端口，例如 http://127.0.0.1:3004/projects。"))

    story.append(p("3.2 创建项目", "h2"))
    story.append(
        bullets(
            [
                "进入 Projects 页面，点击 Create project。",
                "填写项目名称、药物名称、适应症、药物类型、给药途径、剂型、目标区域和语言。",
                "保存后进入项目详情页。",
            ]
        )
    )

    story.append(p("3.3 上传和解析资料", "h2"))
    story.append(
        bullets(
            [
                "进入 Document Library 页面。",
                "点击 Upload files，选择 .docx、.pdf 或 .xlsx 文件。",
                "上传完成后点击 Parse，系统会把文件解析为 document chunks 和 document tables。",
                "解析成功后，页面会显示 chunk 数量和 table 数量。",
            ]
        )
    )

    story.append(p("3.4 分类、抽取和确认证据", "h2"))
    story.append(
        bullets(
            [
                "在 Document Library 中点击 Classify，系统识别报告类型并显示 CTD 映射状态。",
                "点击 Extract，系统从解析内容中抽取 evidence 字段。",
                "进入 Evidence Review 页面，检查字段值、来源、页码和原文。",
                "确认准确的字段，拒绝错误字段。只有 confirmed 或 corrected 字段应进入后续生成。",
            ]
        )
    )

    story.append(p("3.5 生成 StudyRecord 和 CTD 章节", "h2"))
    story.append(
        bullets(
            [
                "进入 Study Records 页面，点击 Build records，把已确认 evidence 聚合为研究记录。",
                "检查 study title、study type、species、route、dose levels、duration、group size、NOAEL、key findings 等字段。",
                "进入 CTD Editor 页面，点击 Generate sections。",
                "系统生成 2.4、2.6.1、2.6.2、2.6.3、2.6.4、2.6.5、2.6.6、2.6.7。",
                "中间区域显示渲染后的章节，右侧显示结构化 JSON，可人工调整并保存。",
            ]
        )
    )

    story.append(p("3.6 QA 检查和导出", "h2"))
    story.append(
        bullets(
            [
                "进入 QA Checker 页面，点击 Run QA。",
                "逐条查看 severity、issue type、location、description 和 suggestion。",
                "修正文档或证据后重新运行 QA。",
                "进入 Word Export 页面，选择 review mode 或 clean mode。",
                "review mode 包含 evidence 标记和 QA appendix；clean mode 不显示内部 evidence 和 QA 信息。",
            ]
        )
    )

    story.append(PageBreak())
    story.append(p("4. 典型页面说明", "h1"))
    story.append(
        table(
            [
                ["页面", "路径", "主要用途"],
                ["项目列表", "/projects", "查看项目、创建项目、删除项目。"],
                ["项目详情", "/projects/:projectId", "查看项目概览、资料数量和工作流入口。"],
                ["资料库", "/projects/:projectId/documents", "上传、解析、分类、抽取和删除资料。"],
                ["证据审阅", "/projects/:projectId/evidence", "确认、拒绝 evidence，查看来源原文。"],
                ["研究记录", "/projects/:projectId/studies", "生成和审阅 StudyRecord。"],
                ["CTD 编辑器", "/projects/:projectId/sections", "生成并编辑结构化章节。"],
                ["QA 页面", "/projects/:projectId/qa", "运行规则检查并管理问题状态。"],
                ["导出页面", "/projects/:projectId/export", "导出 review mode 或 clean mode Word 文件。"],
            ],
            [35 * mm, 55 * mm, 70 * mm],
        )
    )

    story.append(p("5. 可以做什么", "h1"))
    story.append(
        bullets(
            [
                "整理 5 至 20 份非临床报告的基础结构化信息。",
                "快速形成 CTD 2.4 和 2.6 初稿框架。",
                "把关键数值和结论绑定到 source chunk 或 source table。",
                "帮助医学写作人员定位剂量、动物数、给药周期、NOAEL、Cmax、AUC 等字段。",
                "帮助 QA 或审阅人员发现无来源内容、未确认 evidence 使用、单位不一致和高风险表述。",
                "导出可继续编辑的 Word 文档。",
            ]
        )
    )

    story.append(p("6. 不能做什么", "h1"))
    story.append(p("以下限制非常重要。系统当前是审阅辅助工具，不是自动申报决策工具。"))
    story.append(
        table(
            [
                ["不能做的事", "原因或风险", "正确做法"],
                ["不能替代医学写作人员最终定稿", "系统生成的是初稿，可能缺少上下文判断、研究间解释和申报策略。", "由医学写作人员逐段审阅和修订。"],
                ["不能替代非临床专家判断", "NOAEL、HNSTD、安全窗、毒性相关性等结论需要专业判断。", "由药理毒理负责人进行技术审阅。"],
                ["不能替代药政合规判断", "系统不判断资料是否满足具体监管机构完整要求。", "由注册、法规或申报负责人确认。"],
                ["不能作为临床起始剂量自动决策依据", "系统不进行安全窗、MABEL、HED 或临床剂量推导。", "由非临床、临床药理和医学团队共同评估。"],
                ["不能编造不存在的数据", "剂量、NOAEL、AUC、Cmax 等关键数值必须来自 evidence。", "无来源字段应删除、补充来源或人工标记为不使用。"],
                ["不能自由换算关键申报数值", "单位换算可能影响申报结论。", "换算应由专家确认，并保留换算依据。"],
                ["不能处理扫描 PDF 的复杂 OCR", "V1 未实现 OCR pipeline。", "先使用可复制文本 PDF，或人工转换后上传。"],
                ["不能保证复杂 PDF 表格 100% 准确", "PDF 表格结构差异很大，基础表格抽取可能错列或漏列。", "在 Evidence Review 和原始报告中复核。"],
                ["不能生成正式 eCTD 发布包", "V1 不包含 eCTD 文件夹、校验、生命周期和发布逻辑。", "导出的 Word 仅作为申报资料撰写输入。"],
                ["不能替代权限、审计和合规存储系统", "V1 未实现多人权限、审计追踪、电子签名和完整数据治理。", "涉及真实受控资料时应部署在受控环境并补足权限审计。"],
            ],
            [37 * mm, 58 * mm, 62 * mm],
        )
    )

    story.append(p("7. 质量控制建议", "h1"))
    story.append(
        bullets(
            [
                "不要直接使用 pending evidence 生成最终内容。",
                "导出前至少运行一次 QA Checker，并处理 high severity issue。",
                "对 NOAEL、HNSTD、MTD、剂量、给药途径、动物数、研究周期、Cmax、AUC 进行人工逐项核对。",
                "对 2.4 中的评价性语言保持保守，避免把未见明显异常写成安全性良好。",
                "对所有表格摘要进行列级检查，尤其是 PDF 抽取表格。",
                "导出的 review mode Word 更适合内部审阅；clean mode 仅适合在确认后继续排版或整合。",
            ]
        )
    )

    story.append(p("8. 当前版本技术边界", "h1"))
    story.append(
        bullets(
            [
                "当前分类和抽取为规则版实现，用于本地演示和流程闭环。后续可替换为 LLM structured output。",
                "生成内容为模板化保守草稿，不代表最终医学写作质量。",
                "Evidence 绑定已经具备 source document、source chunk/table、page、raw text、confidence 和 status 字段。",
                "系统保留 Redis/RQ 异步任务结构，本地开发可使用同步模式。",
                "数据库模型已包含 generated_sections、qa_issues、study_records 等后续扩展点。",
            ]
        )
    )

    story.append(p("9. 推荐验收路径", "h1"))
    story.append(
        bullets(
            [
                "创建一个测试项目。",
                "上传一份包含 NOAEL、剂量和动物种属的 DOCX 毒理报告。",
                "依次执行 Parse、Classify、Extract。",
                "进入 Evidence Review，确认所有正确字段。",
                "进入 Study Records，生成并确认研究记录。",
                "进入 CTD Editor，生成 2.4 和 2.6。",
                "进入 QA Checker，运行 QA 并查看问题列表。",
                "进入 Word Export，导出 review mode 文档。",
            ]
        )
    )
    return story


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="IND 非临床综述撰写系统 V1 使用说明书",
        author="Codex",
    )
    doc.build(build_story(), onFirstPage=footer, onLaterPages=footer)
    print(OUTPUT)


if __name__ == "__main__":
    main()

