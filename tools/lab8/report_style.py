from pathlib import Path
from collections import Counter
import subprocess
import xml.etree.ElementTree as ET
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[2]
URL = 'https://github.com/beka060712/CyberZone-Lab6'
OUT = ROOT / 'docs/CyberZone-Lab8-Report-KK.docx'
commit = 'main'
results = ET.parse(ROOT / 'docs/lab8/verification/all-tests.xml').getroot()
suite = next(results.iter('testsuite'))
assert suite.get('tests') == '113' and suite.get('failures') == '0' and suite.get('errors') == '0'

d = Document()
sec = d.sections[0]
sec.page_width = Inches(8.5)
sec.page_height = Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
sec.header_distance = sec.footer_distance = Inches(.45)
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Caption','Header','Footer','List Bullet','List Number']:
    st = d.styles[name]
    st.font.name = 'Times New Roman'
    st.font.size = Pt(12)
    st.font.color.rgb = RGBColor(0,0,0)
    rp = st.element.get_or_add_rPr()
    rf = rp.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rp.insert(0,rf)
    for attr in list(rf.attrib):
        if 'Theme' in attr: del rf.attrib[attr]
    for attr in ['ascii','hAnsi','eastAsia','cs']: rf.set(qn('w:'+attr),'Times New Roman')
    lang = OxmlElement('w:lang'); lang.set(qn('w:val'),'kk-KZ'); rp.append(lang)
    st.paragraph_format.line_spacing = 1.1
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.space_before = Pt(0)
d.styles['Title'].font.size = Pt(19)
d.styles['Title'].font.bold = True
d.styles['Title'].paragraph_format.space_after = Pt(10)
for border in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'): border.set(qn('w:val'),'nil')
d.styles['Heading 1'].font.size = Pt(15)
d.styles['Heading 1'].font.bold = True
d.styles['Heading 1'].paragraph_format.space_before = Pt(12)
d.styles['Heading 1'].paragraph_format.keep_with_next = True
d.styles['Heading 2'].font.size = Pt(12)
d.styles['Heading 2'].font.bold = True
d.styles['Heading 2'].paragraph_format.space_before = Pt(9)
d.styles['Heading 2'].paragraph_format.keep_with_next = True
d.styles['Caption'].font.size = Pt(10)
d.styles['Caption'].font.italic = True
d.styles['Header'].font.size = d.styles['Footer'].font.size = Pt(10)
sec.header.paragraphs[0].text = 'CyberZone: №8 зертханалық жұмыс'
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement('w:fldSimple'); field.set(qn('w:instr'),'PAGE'); fp._p.append(field)
d.core_properties.title = 'CyberZone жобасы бойынша есеп — №8 зертханалық жұмыс'
d.core_properties.subject = 'Қолданба архитектурасы, тестілеу және GitHub-қа жариялау'
d.core_properties.author = 'Садирбай Нұрдәулет Махсатұлы'
d.core_properties.keywords = 'CyberZone, Flask, зертханалық жұмыс, GitHub'

def p(text='', style=None):
    return d.add_paragraph(text, style)

def link(par, text, url):
    rid = par.part.relate_to(url, RT.HYPERLINK, is_external=True)
    el = OxmlElement('w:hyperlink'); el.set(qn('r:id'),rid)
    r = OxmlElement('w:r'); rp = OxmlElement('w:rPr')
    fonts = OxmlElement('w:rFonts')
    for name in ['ascii','hAnsi','cs']: fonts.set(qn('w:'+name),'Times New Roman')
    rp.append(fonts)
    color = OxmlElement('w:color'); color.set(qn('w:val'),'174A7E'); rp.append(color)
    under = OxmlElement('w:u'); under.set(qn('w:val'),'single'); rp.append(under)
    r.append(rp); tx = OxmlElement('w:t'); tx.text = text; r.append(tx); el.append(r); par._p.append(el)

def source(label,path):
    par = p()
    par.add_run('Дереккөз: ').italic = True
    link(par,label,URL+'/blob/'+commit+'/'+path)
    for r in par.runs: r.font.size = Pt(10)
    return par

def table(headers, rows, widths):
    t = d.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for col,w in zip(t.columns,widths): col.width = Inches(w)
    for i,h in enumerate(headers): t.rows[0].cells[i].text=h
    for row in rows:
        cells=t.add_row().cells
        for i,val in enumerate(row): cells[i].text=str(val)
    for ri,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr(); no=OxmlElement('w:cantSplit'); pr.append(no)
        if ri==0:
            repeat=OxmlElement('w:tblHeader'); pr.append(repeat)
        for ci,cell in enumerate(row.cells):
            cell.width=Inches(widths[ci]); cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=cell._tc.get_or_add_tcPr()
            shade=OxmlElement('w:shd'); shade.set(qn('w:fill'),'E9EDF2' if ri==0 else 'FFFFFF'); cp.append(shade)
            margins=OxmlElement('w:tcMar')
            for side in ['top','left','bottom','right']:
                el=OxmlElement('w:'+side); el.set(qn('w:w'),'80'); el.set(qn('w:type'),'dxa'); margins.append(el)
            cp.append(margins)
            borders=OxmlElement('w:tcBorders')
            for side in ['top','left','bottom','right']:
                el=OxmlElement('w:'+side); el.set(qn('w:val'),'single'); el.set(qn('w:sz'),'4'); el.set(qn('w:color'),'D9D9D9'); borders.append(el)
            cp.append(borders)
            for par in cell.paragraphs:
                par.paragraph_format.space_after=Pt(2); par.paragraph_format.line_spacing=1.0
                if ri==0: par.paragraph_format.keep_with_next=True
                for run in par.runs:
                    run.font.name='Times New Roman'; run.font.size=Pt(11); run.bold=ri==0
    return t

def pic(path, caption, width=6.5):
    par=p(); par.alignment=WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after=Pt(2); par.paragraph_format.keep_with_next=True
    par.add_run().add_picture(str(ROOT/path),width=Inches(width))
    cap=p(caption,'Caption'); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER

def page(title):
    heading = d.add_heading(title,1)
    heading.paragraph_format.page_break_before = True
