import io
import re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from typing import Dict, Any, List

def export_to_excel(pivot_data: Dict[str, Any]) -> io.BytesIO:
    """Exports structured 2D XBRL pivot table data to a beautifully formatted Excel sheet."""
    columns = pivot_data.get('columns', [])
    rows = pivot_data.get('rows', [])
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Financial Statements"
    
    # Enable grid lines
    ws.views.sheetView[0].showGridLines = True
    
    # Styles definition
    # Curated Premium Color Palette: Sleek Navy & Muted Grays
    navy_fill = PatternFill(start_color="1A365D", end_color="1A365D", fill_type="solid")
    zebra_fill = PatternFill(start_color="F7FAFC", end_color="F7FAFC", fill_type="solid")
    total_fill = PatternFill(start_color="EDF2F7", end_color="EDF2F7", fill_type="solid")
    
    header_font = Font(name="Malgun Gothic", size=11, bold=True, color="FFFFFF")
    text_font = Font(name="Malgun Gothic", size=10, bold=False, color="2D3748")
    bold_font = Font(name="Malgun Gothic", size=10, bold=True, color="1A202C")
    
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")
    align_center = Alignment(horizontal="center", vertical="center")
    
    thin_border_side = Side(border_style="thin", color="CBD5E0")
    double_border_side = Side(border_style="double", color="4A5568")
    
    cell_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
    header_border = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=Side(border_style="medium", color="1A365D"))
    total_border = Border(top=thin_border_side, bottom=double_border_side)
    
    # 1. Write headers
    ws.append(columns)
    ws.row_dimensions[1].height = 28
    
    for col_idx in range(1, len(columns) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.font = header_font
        cell.fill = navy_fill
        cell.alignment = align_center if col_idx > 2 else align_left
        cell.border = header_border
        
    # Tags that should be structured as main totals (Bold, Highlighted)
    total_tags = ['Assets', 'Liabilities', 'Equity', 'GrossProfit', 'ProfitLossFromOperatingActivities', 'ProfitLoss']
    
    # 2. Write rows
    for r_idx, row_data in enumerate(rows, start=2):
        ws.row_dimensions[r_idx].height = 20
        tag = row_data.get('tag', '')
        
        # Check if the row belongs to a main total
        is_total = tag in total_tags
        row_fill = total_fill if is_total else (zebra_fill if r_idx % 2 == 0 else None)
        row_font = bold_font if is_total else text_font
        
        # Append row elements in correct column order
        # Pivot columns are [English tag, Korean name, Col1, Col2...]
        col_keys = []
        # Index in columns list
        for col_name in columns:
            if col_name == '계정과목(영어)':
                val = row_data.get('tag', '')
            elif col_name == '계정과목(한글)':
                val = row_data.get('name_ko', '')
            else:
                val = row_data.get(col_name, None)
            col_keys.append(val)
            
        ws.append(col_keys)
        
        # Style individual cells in the row
        for c_idx in range(1, len(columns) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.font = row_font
            if row_fill:
                cell.fill = row_fill
                
            cell.border = total_border if is_total else cell_border
            
            # Formats
            if c_idx <= 2:
                cell.alignment = align_left
            else:
                cell.alignment = align_right
                if isinstance(cell.value, (int, float)):
                    # Format as standard currency/accounting style
                    cell.number_format = '#,##0'
                elif cell.value is None:
                    cell.value = "-"
                    cell.alignment = align_center
                    
    # 3. Autofit columns
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or '')
            # Korean takes extra room, approximate width properly
            korean_chars = len(re.findall(r'[ㄱ-ㅎ|ㅏ-ㅣ|가-힣]', val_str))
            cell_len = len(val_str) + (korean_chars * 1.2) # Pad korean chars
            if cell_len > max_len:
                max_len = cell_len
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)
        
    # Write to memory stream
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    return output
