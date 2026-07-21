import pandas as pd
import io
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from typing import Dict, Any, List

def parse_dsd_xml(xml_content: str) -> List[Dict[str, Any]]:
    """
    Parses a DSD XML structure document using BeautifulSoup to capture
    elements, sections, tables and hierarchical mappings.
    """
    try:
        soup = BeautifulSoup(xml_content, 'xml')
    except Exception as e:
        raise Exception(f"XML 구문 분석 실패: {str(e)}")
        
    rows_data = []
    
    # Locate tables or document sections
    tables = soup.find_all(['table', 'Table', 'grid', 'Grid', 'section', 'Section'])
    
    if not tables:
        # Standard generic XML node traversal
        all_nodes = soup.find_all(True)
        nodes_checked = 0
        for node in all_nodes:
            # Skip root elements or standard namespaces helpers
            if node.name in ['document', 'root', 'xbrl', 'schemaRef']:
                continue
            
            rows_data.append({
                "table_name": "기본 구조 섹션",
                "index": len(rows_data) + 1,
                "tag": node.get('tag') or node.get('id') or node.name,
                "name_ko": node.get('name_ko') or node.get('label') or node.get('name') or node.text.strip() or f"Node_{node.name}",
                "level": int(node.get('level') or node.get('depth') or 0),
                "parent": node.get('parent') or ""
            })
            nodes_checked += 1
            if nodes_checked >= 150: # Cap to output limits
                break
    else:
        for t_idx, t in enumerate(tables):
            t_name = t.get('name') or t.get('title') or t.get('label') or f"Section {t_idx+1}"
            
            # Find row definitions inside the table/section
            rows = t.find_all(['row', 'Row', 'tr', 'Tr', 'item', 'Item', 'element', 'Element'])
            for r_idx, r in enumerate(rows):
                # Avoid nesting issues by filtering direct children or tags
                rows_data.append({
                    "table_name": t_name,
                    "index": r_idx + 1,
                    "tag": r.get('tag') or r.get('id') or r.name,
                    "name_ko": r.get('name_ko') or r.get('label') or r.get('name') or r.text.strip() or "Unnamed Item",
                    "level": int(r.get('level') or r.get('depth') or 0),
                    "parent": r.get('parent') or ""
                })
                
    if not rows_data:
        # Default placeholder to prevent empty structures
        rows_data.append({
            "table_name": "공동 템플릿",
            "index": 1,
            "tag": "Assets",
            "name_ko": "구조 정보를 포함하는 빈 DSD 문서 (기본 배치)",
            "level": 0,
            "parent": ""
        })
        
    return rows_data


def excel_to_xbrl_xml(excel_bytes: bytes) -> str:
    """
    Converts an uploaded formatted financial statement Excel sheet 
    back into a mock K-IFRS XBRL instance XML document.
    """
    try:
        df = pd.read_excel(io.BytesIO(excel_bytes), engine='openpyxl')
    except Exception as e:
        raise Exception(f"엑셀 파일 읽기 실패 (openpyxl): {str(e)}")

    cols = list(df.columns)
    if len(cols) < 2:
        raise Exception("엑셀 파일에 필요한 열(최소 계정과목 영어, 한글 2개 열)이 부족합니다.")

    # Detect English tag and Korean name headers
    tag_col = next((c for c in cols if '영어' in str(c) or 'tag' in str(c).lower()), cols[0])
    name_col = next((c for c in cols if '한글' in str(c) or 'name' in str(c).lower()), cols[1])
    
    value_cols = [c for c in cols if c not in [tag_col, name_col]]
    if not value_cols:
        raise Exception("엑셀 파일에 수치 정보(연도/컨텍스트)를 포함하는 열이 없습니다.")

    sb = []
    sb.append('<?xml version="1.0" encoding="UTF-8"?>')
    sb.append('<xbrli:xbrl xmlns:ifrs-full="http://xbrl.ifrs.org/taxonomy/2022-03-24/ifrs-full"')
    sb.append('            xmlns:xbrli="http://www.xbrl.org/2003/instance"')
    sb.append('            xmlns:iso4217="http://www.xbrl.org/2003/iso4217"')
    sb.append('            xmlns:link="http://www.xbrl.org/2003/linkbase"')
    sb.append('            xmlns:xlink="http://www.w3.org/1999/xlink">')
    sb.append('  <link:schemaRef xlink:href="http://xbrl.ifrs.org/taxonomy/2022-03-24/ifrs-full/linkbase/ifs-linkbase.xsd" xlink:type="simple"/>')

    # 1. Define Contexts dynamically from columns
    for idx, col in enumerate(value_cols):
        ctx_id = f"ctx_col_{idx}"
        sb.append(f'  <xbrli:context id="{ctx_id}">')
        sb.append('    <xbrli:entity>')
        sb.append('      <xbrli:identifier scheme="http://www.fss.or.kr">00126380</xbrli:identifier>')
        sb.append('    </xbrli:entity>')
        sb.append('    <xbrli:period>')
        
        # Parse Dates from Column String
        col_str = str(col)
        if '~' in col_str:
            dates = col_str.split('~')
            start = dates[0].strip().split(' ')[0]
            end = dates[1].strip().split(' ')[0]
            # Validate format, fallback to defaults if abnormal
            if len(start) != 10 or len(end) != 10:
                start, end = "2025-01-01", "2025-12-31"
            sb.append(f'      <xbrli:startDate>{start}</xbrli:startDate>')
            sb.append(f'      <xbrli:endDate>{end}</xbrli:endDate>')
        else:
            end_date = col_str.strip().split(' ')[0]
            if len(end_date) != 10 or '-' not in end_date:
                end_date = "2025-12-31"
            sb.append(f'      <xbrli:instant>{end_date}</xbrli:instant>')
            
        sb.append('    </xbrli:period>')
        
        # Parse Scenario Member Dimensions if listed inside context headers
        if '(' in col_str and ')' in col_str:
            member = col_str.split('(')[1].split(')')[0].strip()
            sb.append('    <xbrli:scenario>')
            sb.append('      <xbrli:segment>')
            sb.append(f'        <xbrldi:explicitMember dimension="ifrs-full:StatementOfFinancialPositionAbstract">{member}</xbrldi:explicitMember>')
            sb.append('      </xbrli:segment>')
            sb.append('    </xbrli:scenario>')
            
        sb.append('  </xbrli:context>')
        
    # 2. Define standard currency Unit
    sb.append('  <xbrli:unit id="KRW">')
    sb.append('    <xbrli:measure>iso4217:KRW</xbrli:measure>')
    sb.append('  </xbrli:unit>')

    # 3. Build Tagged financial data Facts
    for _, row in df.iterrows():
        tag = row[tag_col]
        name_ko = row[name_col]
        
        if pd.isna(tag) or not str(tag).strip():
            continue
            
        xml_tag = str(tag).strip()
        if ':' not in xml_tag:
            xml_tag = f"ifrs-full:{xml_tag}"
            
        for idx, col in enumerate(value_cols):
            val = row[col]
            if pd.isna(val) or val is None or str(val).strip() == "-":
                continue
                
            ctx_id = f"ctx_col_{idx}"
            
            # Format value
            val_str = str(val).replace(',', '').strip()
            try:
                # Numeric factual data
                num_val = int(float(val_str))
                sb.append(f'  <{xml_tag} contextRef="{ctx_id}" unitRef="KRW" decimals="-6" label-ko="{name_ko}">{num_val}</{xml_tag}>')
            except ValueError:
                # Text/String/Footnote block fact
                sb.append(f'  <{xml_tag} contextRef="{ctx_id}" label-ko="{name_ko}">{val_str}</{xml_tag}>')

    sb.append('</xbrli:xbrl>')
    return '\n'.join(sb)

def xbrl_to_dsd_xml(pivot_data: Dict[str, Any]) -> str:
    """
    Converts structured 2D XBRL pivot table rows back into a standard DSD structure definition XML document.
    """
    rows = pivot_data.get('rows', [])
    
    sb = []
    sb.append('<?xml version="1.0" encoding="UTF-8"?>')
    sb.append('<document>')
    sb.append('  <table name="XBRL_AutoGenerated_DSD_Layout">')
    
    for idx, r in enumerate(rows):
        tag = r.get('tag', '')
        name_ko = r.get('name_ko', '')
        
        # Determine hierarchical indentation level dynamically
        level = 2
        tag_lower = tag.lower()
        if tag_lower in ['assets', 'liabilities', 'equity', 'profitloss']:
            level = 0
        elif any(total in tag_lower for total in ['currentassets', 'noncurrentassets', 'currentliabilities', 'noncurrentliabilities', 'grossprofit', 'operatingactivities']):
            level = 1
            
        sb.append(f'    <row tag="{tag}" name_ko="{name_ko}" level="{level}" parent="" index="{idx+1}"/>')
        
    sb.append('  </table>')
    sb.append('</document>')
    return '\n'.join(sb)

def xbrl_to_ixd_html(pivot_data: Dict[str, Any], filename: str) -> str:
    """
    Converts 2D Pivot financial statement data into a beautifully styled,
    interactive Inline XBRL (iXBRL) HTML document.
    """
    columns = pivot_data.get('columns', [])
    rows = pivot_data.get('rows', [])
    
    # Header columns (excluding English tag and Korean name)
    val_cols = [c for c in columns if c not in ['계정과목(영어)', '계정과목(한글)']]
    
    sb = []
    sb.append('<?xml version="1.0" encoding="UTF-8"?>')
    sb.append('<html xmlns:ix="http://www.xbrl.org/2013/inlineXBRL" ')
    sb.append('      xmlns:xbrli="http://www.xbrl.org/2003/instance" ')
    sb.append('      xmlns:link="http://www.xbrl.org/2003/linkbase" ')
    sb.append('      xmlns:xlink="http://www.w3.org/1999/xlink" ')
    sb.append('      xmlns:xbrldi="http://xbrl.org/2006/xbrldi" ')
    sb.append('      xmlns:ifrs-full="http://xbrl.ifrs.org/taxonomy/2022-03-24/ifrs-full">')
    sb.append('<head>')
    sb.append('  <meta charset="UTF-8"/>')
    sb.append(f'  <title>iXBRL Report - {filename}</title>')
    sb.append('  <style>')
    sb.append('    body { font-family: system-ui, -apple-system, sans-serif; background: #0f172a; color: #cbd5e1; margin: 0; padding: 24px; }')
    sb.append('    .container { max-width: 1200px; margin: 0 auto; background: #1e293b; border-radius: 8px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); padding: 24px; border: 1px solid #334155; }')
    sb.append('    h1 { color: #f8fafc; font-size: 24px; margin-top: 0; display: flex; align-items: center; gap: 8px; }')
    sb.append('    p.subtitle { color: #94a3b8; font-size: 14px; margin-bottom: 20px; }')
    sb.append('    table { width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 13px; text-align: left; }')
    sb.append('    th, td { padding: 10px 12px; border-bottom: 1px solid #334155; }')
    sb.append('    th { background: #0f172a; color: #f8fafc; font-weight: 600; text-transform: uppercase; font-size: 11px; letter-spacing: 0.05em; }')
    sb.append('    tr:hover { background: rgba(255,255,255,0.02); }')
    sb.append('    .num-cell { text-align: right; font-variant-numeric: tabular-nums; }')
    sb.append('    .tag-cell { color: #64748b; font-family: monospace; font-size: 11px; }')
    sb.append('    ix\\:nonFraction { border-bottom: 1px dashed #3b82f6; cursor: help; padding: 1px 2px; border-radius: 2px; transition: background 0.2s; }')
    sb.append('    ix\\:nonFraction:hover { background: rgba(59, 130, 246, 0.2); }')
    sb.append('    /* Modal/Tooltip styles */')
    sb.append('    .tooltip-box { display: none; position: absolute; z-index: 100; background: #0b0f19; border: 1px solid #3b82f6; color: #f8fafc; padding: 10px; border-radius: 6px; font-size: 12px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.3); max-width: 320px; pointer-events: none; }')
    sb.append('    .tooltip-box div { margin-bottom: 4px; }')
    sb.append('    .tooltip-box strong { color: #60a5fa; }')
    sb.append('    .badge { display: inline-block; padding: 2px 6px; font-size: 10px; font-weight: 600; border-radius: 4px; background: #3b82f6; color: #fff; margin-bottom: 4px; }')
    sb.append('  </style>')
    sb.append('</head>')
    sb.append('<body>')
    
    # Inline XBRL Header Structure
    sb.append('  <div style="display:none;">')
    sb.append('    <ix:header>')
    sb.append('      <ix:references>')
    sb.append('        <link:schemaRef xlink:type="simple" xlink:href="http://xbrl.ifrs.org/taxonomy/2022-03-24/ifrs-full/linkbase/ifs-linkbase.xsd"/>')
    sb.append('      </ix:references>')
    sb.append('      <ix:resources>')
    sb.append('        <xbrli:unit id="KRW"><xbrli:measure>iso4217:KRW</xbrli:measure></xbrli:unit>')
    for idx, col in enumerate(val_cols):
        sb.append(f'        <xbrli:context id="ctx_col_{idx}">')
        sb.append('          <xbrli:entity><xbrli:identifier scheme="http://www.fss.or.kr">00126380</xbrli:identifier></xbrli:entity>')
        sb.append(f'          <xbrli:period><xbrli:instant>{col}</xbrli:instant></xbrli:period>')
        sb.append('        </xbrli:context>')
    sb.append('      </ix:resources>')
    sb.append('    </ix:header>')
    sb.append('  </div>')
    
    # Visual page layout
    sb.append('  <div class="container">')
    sb.append('    <h1><svg style="width:24px;height:24px;fill:currentColor;vertical-align:middle;margin-right:8px;" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg> 대화형 Inline XBRL (iXBRL) 공시 보고서</h1>')
    sb.append(f'    <p class="subtitle">원본 파일: {filename} &bull; 이 보고서는 영문 XBRL 태그에 한글 레이블 매핑이 내장된 표준 Inline XBRL(iXBRL) 감사 문서입니다.</p>')
    
    sb.append('    <table>')
    sb.append('      <thead>')
    sb.append('        <tr>')
    sb.append('          <th>계정과목 (한글)</th>')
    sb.append('          <th>XBRL 태그 (XML)</th>')
    for col in val_cols:
        sb.append(f'          <th class="num-cell">{col}</th>')
    sb.append('        </tr>')
    sb.append('      </thead>')
    sb.append('      <tbody>')
    
    for row in rows:
        tag = row.get('tag', '')
        name_ko = row.get('name_ko', '')
        
        sb.append('        <tr>')
        sb.append(f'          <td style="font-weight: 500; color: #f1f5f9;">{name_ko}</td>')
        sb.append(f'          <td class="tag-cell">{tag}</td>')
        
        for idx, col in enumerate(val_cols):
            val = row.get(col, None)
            if val is None:
                sb.append('          <td class="num-cell" style="color: #475569;">-</td>')
            else:
                val_formatted = f"{int(val):,}" if isinstance(val, (int, float)) else str(val)
                # Embed Inline XBRL tag
                sb.append('          <td class="num-cell">')
                sb.append(f'            <ix:nonFraction')
                sb.append(f'              name="ifrs-full:{tag}"')
                sb.append(f'              contextRef="ctx_col_{idx}"')
                sb.append(f'              unitRef="KRW"')
                sb.append(f'              decimals="-6"')
                sb.append(f'              data-tag="{tag}"')
                sb.append(f'              data-ko="{name_ko}"')
                sb.append(f'              data-period="{col}">')
                sb.append(f'              {val_formatted}')
                sb.append('            </ix:nonFraction>')
                sb.append('          </td>')
                
        sb.append('        </tr>')
        
    sb.append('      </tbody>')
    sb.append('    </table>')
    sb.append('  </div>')
    
    # Dynamic tooltip popup HTML & script
    sb.append('  <div id="ix-tooltip" class="tooltip-box"></div>')
    sb.append('  <script>')
    sb.append('    const tooltip = document.getElementById("ix-tooltip");')
    sb.append('    document.querySelectorAll("ix\\\\:nonFraction").forEach(elem => {')
    sb.append('      elem.addEventListener("mouseover", (e) => {')
    sb.append('        const tag = elem.getAttribute("data-tag") || elem.getAttribute("name");')
    sb.append('        const ko = elem.getAttribute("data-ko") || "요소명 미지정";')
    sb.append('        const period = elem.getAttribute("data-period") || elem.getAttribute("contextRef");')
    sb.append('        ')
    sb.append('        tooltip.innerHTML = `')
    sb.append('          <div class="badge">Inline XBRL 태그 정보</div>')
    sb.append('          <div><strong>한글 계정과목:</strong> ${ko}</div>')
    sb.append('          <div><strong>시스템 태그:</strong> <code>\${tag}</code></div>')
    sb.append('          <div><strong>보고일자:</strong> \${period}</div>')
    sb.append('          <div><strong>통화/자릿수:</strong> KRW (백만 단위 절사)</div>')
    sb.append('        `;')
    sb.append('        tooltip.style.display = "block";')
    sb.append('      });')
    sb.append('      elem.addEventListener("mousemove", (e) => {')
    sb.append('        tooltip.style.left = (e.pageX + 15) + "px";')
    sb.append('        tooltip.style.top = (e.pageY + 15) + "px";')
    sb.append('      });')
    sb.append('      elem.addEventListener("mouseout", () => {')
    sb.append('        tooltip.style.display = "none";')
    sb.append('      });')
    sb.append('    });')
    sb.append('  </script>')
    
    sb.append('</body>')
    sb.append('</html>')
    return '\n'.join(sb)

def pivot_to_ixd_xml(pivot_data: Dict[str, Any], base_name: str = "disclosure", corp_code: str = "00126380") -> str:
    """
    Converts 2D Pivot financial statement rows back into a standard FSS DART-compliant
    XBRL instance XML document (.ixd format).
    """
    columns = pivot_data.get('columns', [])
    rows = pivot_data.get('rows', [])
    
    val_cols = [c for c in columns if c not in ['계정과목(영어)', '계정과목(한글)']]
    
    sb = []
    sb.append('<?xml version="1.0" encoding="UTF-8"?>')
    sb.append('<!--Created by XBRL-QA AutoPro Dashboard-->')
    sb.append(f'<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance"')
    sb.append('            xmlns:ifrs-full="http://xbrl.ifrs.org/taxonomy/2022-03-24/ifrs-full"')
    sb.append('            xmlns:dart-gcd="http://dart.fss.or.kr/taxonomy/2024-06-30/ifrs/dart-gcd"')
    sb.append('            xmlns:dart="http://dart.fss.or.kr/taxonomy/2024-06-30/ifrs/dart"')
    sb.append(f'            xmlns:entity{corp_code}="http://dart.fss.or.kr/taxonomy/2025-12-31/entity{corp_code}"')
    sb.append('            xmlns:iso4217="http://www.xbrl.org/2003/iso4217"')
    sb.append('            xmlns:link="http://www.xbrl.org/2003/linkbase"')
    sb.append('            xmlns:xbrldi="http://xbrl.org/2006/xbrldi"')
    sb.append('            xmlns:xlink="http://www.w3.org/1999/xlink"')
    sb.append('            xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">')
    sb.append(f'  <link:schemaRef xlink:type="simple" xlink:href="{base_name}.xsd"/>')

    # 1. Define Contexts
    for idx, col in enumerate(val_cols):
        ctx_id = f"ctx_col_{idx}"
        sb.append(f'  <xbrli:context id="{ctx_id}">')
        sb.append('    <xbrli:entity>')
        sb.append(f'      <xbrli:identifier scheme="http://dart.fss.or.kr/ifrs/CIK">{corp_code}</xbrli:identifier>')
        
        col_str = str(col)
        scenario_xml = []
        if '(' in col_str and ')' in col_str:
            member_part = col_str.split('(')[1].split(')')[0].strip()
            member_tag = "ConsolidatedMember" if "연결" in member_part else "SeparateMember"
            scenario_xml.append('    <xbrli:scenario>')
            scenario_xml.append('      <xbrli:segment>')
            scenario_xml.append(f'        <xbrldi:explicitMember dimension="ifrs-full:ConsolidatedAndSeparateFinancialStatementsAxis">ifrs-full:{member_tag}</xbrldi:explicitMember>')
            scenario_xml.append('      </xbrli:segment>')
            scenario_xml.append('    </xbrli:scenario>')
            
        sb.append('    </xbrli:entity>')
        sb.append('    <xbrli:period>')
        
        # Check if period is duration
        if '~' in col_str:
            dates = col_str.split('~')
            start = dates[0].strip().split(' ')[0]
            end = dates[1].strip().split(' ')[0]
            if len(start) != 10 or len(end) != 10:
                start, end = "2025-01-01", "2025-12-31"
            sb.append(f'      <xbrli:startDate>{start}</xbrli:startDate>')
            sb.append(f'      <xbrli:endDate>{end}</xbrli:endDate>')
        else:
            date_part = col_str.split('(')[0].strip()
            if len(date_part) != 10 or '-' not in date_part:
                date_part = "2025-12-31"
            sb.append(f'      <xbrli:instant>{date_part}</xbrli:instant>')
            
        sb.append('    </xbrli:period>')
        if scenario_xml:
            sb.extend(scenario_xml)
        sb.append('  </xbrli:context>')

    # 2. Define Unit
    sb.append('  <xbrli:unit id="KRW">')
    sb.append('    <xbrli:measure>iso4217:KRW</xbrli:measure>')
    sb.append('  </xbrli:unit>')

    # 3. Build Facts
    from parser import TAG_MAP
    for r in rows:
        tag = r.get('tag', '')
        name_ko = r.get('name_ko', '')
        if not tag:
            continue
            
        # Determine prefix and clean tag name
        is_custom = tag not in TAG_MAP and not tag.startswith("ifrs-full:") and not tag.startswith("dart:")
        if is_custom:
            clean_tag = tag.split("_")[-1] if "_" in tag else tag
            xml_tag = f"entity{corp_code}:{clean_tag}"
        else:
            if ":" in tag:
                xml_tag = tag
            else:
                xml_tag = f"ifrs-full:{tag}"
        
        for idx, col in enumerate(val_cols):
            val = r.get(col, None)
            if val is None or str(val).strip() == "-":
                continue
                
            ctx_id = f"ctx_col_{idx}"
            try:
                num_val = int(float(str(val).replace(',', '').strip()))
                sb.append(f'  <{xml_tag} contextRef="{ctx_id}" unitRef="KRW" decimals="-6" label-ko="{name_ko}">{num_val}</{xml_tag}>')
            except ValueError:
                sb.append(f'  <{xml_tag} contextRef="{ctx_id}" label-ko="{name_ko}">{str(val)}</{xml_tag}>')

    sb.append('</xbrli:xbrl>')
    return '\n'.join(sb)

def generate_disclosure_package_zip(pivot_data: Dict[str, Any], filename_hint: str) -> bytes:
    """
    Creates a ZIP archive containing 5 fundamental disclosure files plus required linkbases:
    1. .xbrl - XBRL Instance XML data
    2. .xsd  - Taxonomy XML schema layout
    3. .dsd  - Table structure layout XML
    4. .xml  - Standard target XML
    5. .ixd  - FSS DART-compliant XBRL editor instance XML
    - And supporting linkbases: _pre.xml, _def.xml, _cal.xml, _lab-ko.xml, _lab-en.xml
    """
    import zipfile
    import io
    import re
    from parser import TAG_MAP
    
    # Try to extract 8-digit CIK / corp_code from filename_hint or default
    corp_code = "00126380"
    match = re.search(r'(?:entity|Live_)?(\d{8})', filename_hint)
    if match:
        corp_code = match.group(1)
        
    base_name = filename_hint.rsplit('.', 1)[0] if '.' in filename_hint else filename_hint
    
    # 1. Generate core instance XML content (.xbrl)
    xbrl_content = pivot_to_ixd_xml(pivot_data, base_name, corp_code)
    dsd_content = xbrl_to_dsd_xml(pivot_data)
    
    rows = pivot_data.get('rows', [])
    
    # Build custom schema (.xsd) content
    xsd_lines = []
    xsd_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    xsd_lines.append('<xsd:schema xmlns:xsd="http://www.w3.org/2001/XMLSchema"')
    xsd_lines.append('            xmlns:xbrli="http://www.xbrl.org/2003/instance"')
    xsd_lines.append('            xmlns:link="http://www.xbrl.org/2003/linkbase"')
    xsd_lines.append('            xmlns:xlink="http://www.w3.org/1999/xlink"')
    xsd_lines.append('            xmlns:ifrs-full="http://xbrl.ifrs.org/taxonomy/2021-03-24/ifrs-full"')
    xsd_lines.append(f'            xmlns:entity{corp_code}="http://dart.fss.or.kr/taxonomy/2025-12-31/entity{corp_code}"')
    xsd_lines.append(f'            targetNamespace="http://dart.fss.or.kr/taxonomy/2025-12-31/entity{corp_code}"')
    xsd_lines.append('            elementFormDefault="qualified">')
    
    # Add appinfo segment linking local linkbases
    xsd_lines.append('  <xsd:annotation>')
    xsd_lines.append('    <xsd:appinfo>')
    xsd_lines.append(f'      <link:linkbaseRef xlink:type="simple" xlink:href="{base_name}_pre.xml" xlink:role="http://www.xbrl.org/2003/role/presentationLinkbaseRef" xlink:arcrole="http://www.w3.org/1999/xlink/properties/linkbase" />')
    xsd_lines.append(f'      <link:linkbaseRef xlink:type="simple" xlink:href="{base_name}_def.xml" xlink:role="http://www.xbrl.org/2003/role/definitionLinkbaseRef" xlink:arcrole="http://www.w3.org/1999/xlink/properties/linkbase" />')
    xsd_lines.append(f'      <link:linkbaseRef xlink:type="simple" xlink:href="{base_name}_cal.xml" xlink:role="http://www.xbrl.org/2003/role/calculationLinkbaseRef" xlink:arcrole="http://www.w3.org/1999/xlink/properties/linkbase" />')
    xsd_lines.append(f'      <link:linkbaseRef xlink:type="simple" xlink:href="{base_name}_lab-ko.xml" xlink:role="http://www.xbrl.org/2003/role/labelLinkbaseRef" xlink:arcrole="http://www.w3.org/1999/xlink/properties/linkbase" />')
    xsd_lines.append(f'      <link:roleType id="dart_role-D210000" roleURI="http://dart.fss.or.kr/role/ifrs/dart_role-D210000">')
    xsd_lines.append('        <link:definition>[D210000] Statement of financial position</link:definition>')
    xsd_lines.append('        <link:usedOn>link:presentationLink</link:usedOn>')
    xsd_lines.append('        <link:usedOn>link:definitionLink</link:usedOn>')
    xsd_lines.append('      </link:roleType>')
    xsd_lines.append('    </xsd:appinfo>')
    xsd_lines.append('  </xsd:annotation>')
    
    # Imports
    xsd_lines.append('  <xsd:import namespace="http://www.xbrl.org/2003/instance" schemaLocation="http://www.xbrl.org/2003/xbrl-instance-2003-12-31.xsd"/>')
    xsd_lines.append('  <xsd:import namespace="http://www.xbrl.org/2003/linkbase" schemaLocation="http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd"/>')
    xsd_lines.append('  <xsd:import namespace="http://xbrl.ifrs.org/taxonomy/2021-03-24/ifrs-full" schemaLocation="http://xbrl.ifrs.org/taxonomy/2021-03-24/full_ifrs/full_ifrs-cor_2021-03-24.xsd"/>')
    
    # Declare Custom elements (UDFs) dynamically
    seen_tags = set()
    for r in rows:
        tag = r.get('tag', '')
        if not tag or tag in seen_tags:
            continue
        seen_tags.add(tag)
        
        is_custom = tag not in TAG_MAP and not tag.startswith("ifrs-full:") and not tag.startswith("dart:")
        if is_custom:
            clean_tag = tag.split("_")[-1] if "_" in tag else tag
            p_type = "instant"
            if any(term in clean_tag.lower() for term in ["revenue", "expense", "profit", "loss", "cost", "cashflow", "flow", "income"]):
                p_type = "duration"
                
            el_id = f"entity{corp_code}_{clean_tag}"
            xsd_lines.append(
                f'  <xsd:element xbrli:periodType="{p_type}" name="{clean_tag}" type="xbrli:monetaryItemType" id="{el_id}" substitutionGroup="xbrli:item" nillable="true" />'
            )
            
    xsd_lines.append('</xsd:schema>')
    xsd_content = '\n'.join(xsd_lines)
    
    # helper to resolve concept taxonomy URLs
    def get_concept_href(tag: str) -> str:
        if tag in TAG_MAP or tag.startswith("ifrs-full:"):
            clean_tag = tag.replace("ifrs-full:", "")
            return f"http://dart.fss.or.kr/Resource/Taxonomy/ifrs/2024-06-30/full_ifrs/full_ifrs-cor_2021-03-24.xsd#ifrs-full_{clean_tag}"
        elif tag.startswith("dart:"):
            clean_tag = tag.replace("dart:", "")
            return f"http://dart.fss.or.kr/Resource/Taxonomy/ifrs/2024-06-30/dart_2024-06-30.xsd#dart_{clean_tag}"
        else:
            clean_tag = tag.split("_")[-1] if "_" in tag else tag
            return f"{base_name}.xsd#entity{corp_code}_{clean_tag}"
            
    # A. Presentation linkbase (_pre.xml)
    pre_lines = []
    pre_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    pre_lines.append('<link:linkbase xmlns:xlink="http://www.w3.org/1999/xlink"')
    pre_lines.append('               xmlns:link="http://www.xbrl.org/2003/linkbase"')
    pre_lines.append('               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    pre_lines.append('               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd">')
    pre_lines.append(f'  <link:roleRef xlink:type="simple" xlink:href="{base_name}.xsd#dart_role-D210000" roleURI="http://dart.fss.or.kr/role/ifrs/dart_role-D210000" />')
    pre_lines.append(f'  <link:presentationLink xlink:type="extended" xlink:role="http://dart.fss.or.kr/role/ifrs/dart_role-D210000">')
    
    # Register locators
    registered_locs = set()
    def add_loc_xml(tag_name: str) -> str:
        loc_label = f"Loc_{tag_name.replace(':', '_')}"
        if loc_label in registered_locs:
            return ""
        registered_locs.add(loc_label)
        href = get_concept_href(tag_name)
        return f'    <link:loc xlink:type="locator" xlink:href="{href}" xlink:label="{loc_label}" />'

    for r in rows:
        tag = r.get('tag', '')
        if tag:
            loc_str = add_loc_xml(tag)
            if loc_str:
                pre_lines.append(loc_str)
                
    # Build hierarchy tree
    parent_stack = []
    for i, r in enumerate(rows):
        tag = r.get('tag', '')
        if not tag:
            continue
            
        # Determine hierarchical indentation level dynamically
        level = 2
        tag_lower = tag.lower()
        if tag_lower in ['assets', 'liabilities', 'equity', 'profitloss']:
            level = 0
        elif any(total in tag_lower for total in ['currentassets', 'noncurrentassets', 'currentliabilities', 'noncurrentliabilities', 'grossprofit', 'operatingactivities', 'revenue', 'costofsales', 'sellinggeneraladministrativeexpenses']):
            level = 1
            
        while parent_stack and parent_stack[-1][0] >= level:
            parent_stack.pop()
            
        if parent_stack:
            parent_tag = parent_stack[-1][1]
            p_label = f"Loc_{parent_tag.replace(':', '_')}"
            c_label = f"Loc_{tag.replace(':', '_')}"
            pre_lines.append(f'    <link:presentationArc xlink:type="arc" xlink:arcrole="http://www.xbrl.org/2003/arcrole/parent-child" xlink:from="{p_label}" xlink:to="{c_label}" order="{i+1}" />')
            
        parent_stack.append((level, tag))
        
    pre_lines.append('  </link:presentationLink>')
    pre_lines.append('</link:linkbase>')
    pre_content = '\n'.join(pre_lines)
    
    # B. Definition Linkbase (_def.xml)
    def_lines = []
    def_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    def_lines.append('<link:linkbase xmlns:xlink="http://www.w3.org/1999/xlink"')
    def_lines.append('               xmlns:link="http://www.xbrl.org/2003/linkbase"')
    def_lines.append('               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    def_lines.append('               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd">')
    def_lines.append(f'  <link:roleRef xlink:type="simple" xlink:href="{base_name}.xsd#dart_role-D210000" roleURI="http://dart.fss.or.kr/role/ifrs/dart_role-D210000" />')
    def_lines.append(f'  <link:definitionLink xlink:type="extended" xlink:role="http://dart.fss.or.kr/role/ifrs/dart_role-D210000" />')
    def_lines.append('</link:linkbase>')
    def_content = '\n'.join(def_lines)
    
    # C. Calculation Linkbase (_cal.xml)
    cal_lines = []
    cal_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    cal_lines.append('<link:linkbase xmlns:xlink="http://www.w3.org/1999/xlink"')
    cal_lines.append('               xmlns:link="http://www.xbrl.org/2003/linkbase"')
    cal_lines.append('               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    cal_lines.append('               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd">')
    cal_lines.append(f'  <link:roleRef xlink:type="simple" xlink:href="{base_name}.xsd#dart_role-D210000" roleURI="http://dart.fss.or.kr/role/ifrs/dart_role-D210000" />')
    cal_lines.append(f'  <link:calculationLink xlink:type="extended" xlink:role="http://dart.fss.or.kr/role/ifrs/dart_role-D210000" />')
    cal_lines.append('</link:linkbase>')
    cal_content = '\n'.join(cal_lines)
    
    # D. Korean Label Linkbase (_lab-ko.xml)
    lab_ko_lines = []
    lab_ko_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lab_ko_lines.append('<link:linkbase xmlns:xlink="http://www.w3.org/1999/xlink"')
    lab_ko_lines.append('               xmlns:link="http://www.xbrl.org/2003/linkbase"')
    lab_ko_lines.append('               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    lab_ko_lines.append('               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd">')
    lab_ko_lines.append('  <link:labelLink xlink:type="extended" xlink:role="http://www.xbrl.org/2003/role/link">')
    
    unique_rows = {}
    for r in rows:
        tag = r.get('tag', '')
        if tag:
            unique_rows[tag] = r.get('name_ko', tag)
            
    for t_tag, name_ko in unique_rows.items():
        t_id = t_tag.replace(':', '_')
        c_href = get_concept_href(t_tag)
        lab_ko_lines.append(f'    <link:loc xlink:type="locator" xlink:href="{c_href}" xlink:label="Loc_{t_id}" />')
        lab_ko_lines.append(f'    <link:label xlink:type="resource" xlink:role="http://www.xbrl.org/2003/role/label" xml:lang="ko" xlink:label="Label_{t_id}">{name_ko}</link:label>')
        lab_ko_lines.append(f'    <link:labelArc xlink:type="arc" xlink:arcrole="http://www.xbrl.org/2003/arcrole/concept-label" xlink:from="Loc_{t_id}" xlink:to="Label_{t_id}" />')
        
    lab_ko_lines.append('  </link:labelLink>')
    lab_ko_lines.append('</link:linkbase>')
    lab_ko_content = '\n'.join(lab_ko_lines)
    
    # E. English Label Linkbase (_lab-en.xml)
    lab_en_lines = []
    lab_en_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    lab_en_lines.append('<link:linkbase xmlns:xlink="http://www.w3.org/1999/xlink"')
    lab_en_lines.append('               xmlns:link="http://www.xbrl.org/2003/linkbase"')
    lab_en_lines.append('               xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"')
    lab_en_lines.append('               xsi:schemaLocation="http://www.xbrl.org/2003/linkbase http://www.xbrl.org/2003/xbrl-linkbase-2003-12-31.xsd">')
    lab_en_lines.append('  <link:labelLink xlink:type="extended" xlink:role="http://www.xbrl.org/2003/role/link">')
    
    for t_tag, name_ko in unique_rows.items():
        t_id = t_tag.replace(':', '_')
        c_href = get_concept_href(t_tag)
        lab_en_lines.append(f'    <link:loc xlink:type="locator" xlink:href="{c_href}" xlink:label="Loc_{t_id}" />')
        lab_en_lines.append(f'    <link:label xlink:type="resource" xlink:role="http://www.xbrl.org/2003/role/label" xml:lang="en" xlink:label="Label_{t_id}">{t_tag}</link:label>')
        lab_en_lines.append(f'    <link:labelArc xlink:type="arc" xlink:arcrole="http://www.xbrl.org/2003/arcrole/concept-label" xlink:from="Loc_{t_id}" xlink:to="Label_{t_id}" />')
        
    lab_en_lines.append('  </link:labelLink>')
    lab_en_lines.append('</link:linkbase>')
    lab_en_content = '\n'.join(lab_en_lines)

    # 3. Package into ZIP
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{base_name}.xbrl", xbrl_content.encode('utf-8'))
        zf.writestr(f"{base_name}.xsd", xsd_content.encode('utf-8'))
        zf.writestr(f"{base_name}.dsd", dsd_content.encode('utf-8'))
        zf.writestr(f"{base_name}.xml", xbrl_content.encode('utf-8'))
        zf.writestr(f"{base_name}.ixd", xbrl_content.encode('utf-8'))
        
        # Linkbase companion xmls
        zf.writestr(f"{base_name}_pre.xml", pre_content.encode('utf-8'))
        zf.writestr(f"{base_name}_def.xml", def_content.encode('utf-8'))
        zf.writestr(f"{base_name}_cal.xml", cal_content.encode('utf-8'))
        zf.writestr(f"{base_name}_lab-ko.xml", lab_ko_content.encode('utf-8'))
        zf.writestr(f"{base_name}_lab-en.xml", lab_en_content.encode('utf-8'))
        
    return zip_buffer.getvalue()
