import os
import shutil
import tempfile
import zipfile
import io
import json
import urllib.request
from dotenv import load_dotenv

# .env 파일 로드 (DART_API_KEY 등 민감 환경변수)
load_dotenv()
from fastapi import FastAPI, UploadFile, File, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import Dict, Any, List

from parser import parse_xbrl_file, construct_2d_pivot, parse_label_linkbase
from validator import run_qa_validation
from exporter import export_to_excel
from diff_engine import diff_financial_data
from dsd_converter import parse_dsd_xml, excel_to_xbrl_xml, xbrl_to_dsd_xml, xbrl_to_ixd_html, pivot_to_ixd_xml, generate_disclosure_package_zip
from corp_searcher import get_corp_code

app = FastAPI(title="XBRL & DSD QA Automation Platform", version="1.0.0")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo File Path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO_FILE_PATH = os.path.join(BASE_DIR, "mock_dart_disclosure.xbrl")

@app.post("/api/xbrl/parse")
async def api_parse_xbrl(file: UploadFile = File(...)):
    """Receives an XBRL file, parses XML, pivots 2D data and validates financial rules."""
    if not (file.filename.endswith(".xbrl") or file.filename.endswith(".xml") or file.filename.endswith(".ixd")):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload .xbrl, .xml, or .ixd files.")
        
    try:
        # Save temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as temp:
            shutil.copyfileobj(file.file, temp)
            temp_path = temp.name
            
        # Parse data
        parsed_data = parse_xbrl_file(temp_path)
        facts = parsed_data['facts']
        contexts = parsed_data['contexts']
        
        # Build 2D Pivot
        pivot_table = construct_2d_pivot(facts)
        
        # Validate
        qa_alerts = run_qa_validation(facts)
        
        # Clean up temp file
        os.unlink(temp_path)
        
        # Count severity
        error_count = sum(1 for a in qa_alerts if a['severity'] == 'error' and a['status'] == 'FAIL')
        warning_count = sum(1 for a in qa_alerts if a['severity'] == 'warning' and a['status'] == 'FAIL')
        pass_count = sum(1 for a in qa_alerts if a['status'] == 'PASS')
        
        return {
            "success": True,
            "filename": file.filename,
            "summary": {
                "contexts_count": len(contexts),
                "facts_count": len(facts),
                "error_count": error_count,
                "warning_count": warning_count,
                "pass_count": pass_count
            },
            "pivot_table": pivot_table,
            "qa_alerts": qa_alerts
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Parsing error: {str(e)}")

@app.get("/api/xbrl/load-demo")
async def api_load_demo():
    """Loads the pre-configured local mock XBRL file directly into the dashboard."""
    if not os.path.exists(DEMO_FILE_PATH):
        raise HTTPException(status_code=404, detail="Demo file not configured in workspace directory.")
        
    try:
        parsed_data = parse_xbrl_file(DEMO_FILE_PATH)
        facts = parsed_data['facts']
        contexts = parsed_data['contexts']
        
        pivot_table = construct_2d_pivot(facts)
        qa_alerts = run_qa_validation(facts)
        
        error_count = sum(1 for a in qa_alerts if a['severity'] == 'error' and a['status'] == 'FAIL')
        warning_count = sum(1 for a in qa_alerts if a['severity'] == 'warning' and a['status'] == 'FAIL')
        pass_count = sum(1 for a in qa_alerts if a['status'] == 'PASS')
        
        return {
            "success": True,
            "filename": "mock_dart_disclosure.xbrl (통합 데모 데이터)",
            "summary": {
                "contexts_count": len(contexts),
                "facts_count": len(facts),
                "error_count": error_count,
                "warning_count": warning_count,
                "pass_count": pass_count
            },
            "pivot_table": pivot_table,
            "qa_alerts": qa_alerts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Demo load error: {str(e)}")

@app.post("/api/xbrl/fetch-dart")
async def api_fetch_dart(payload: Dict[str, Any] = Body(...)):
    """Downloads XBRL ZIP from OpenDART API for a given receipt number (rcept_no) or company name and parses it."""
    rcept_no = payload.get("rcept_no")
    corp_name = payload.get("corp_name")
    api_key = payload.get("api_key") or os.getenv("DART_API_KEY", "")
    resolved_report_nm = ""
    
    # Check if we should search by company name
    if corp_name and not rcept_no:
        try:
            # 1. Resolve corp code
            corp_code = get_corp_code(corp_name, api_key)
            
            # 2. Get list of disclosures (정기공시 - A)
            list_url = f"https://opendart.fss.or.kr/api/list.json?crtfc_key={api_key}&corp_code={corp_code}&bgn_de=20230101&pblntf_ty=A&page_count=30"
            list_req = urllib.request.Request(list_url, headers={'User-Agent': 'Mozilla/5.0'})
            
            with urllib.request.urlopen(list_req, timeout=15) as list_resp:
                import json
                list_data = json.loads(list_resp.read().decode('utf-8'))
                
            if list_data.get('status') != '000':
                raise HTTPException(status_code=400, detail=f"DART 공시목록 조회 실패: {list_data.get('message')}")
                
            reports = list_data.get('list', [])
            if not reports:
                raise HTTPException(status_code=404, detail=f"'{corp_name}'에 대한 정기공시 보고서를 찾을 수 없습니다.")
                
            # 3. Search chronologically for a report containing active XBRL
            for r in reports:
                test_rcp = r.get('rcept_no')
                test_url = f"https://opendart.fss.or.kr/api/fnlttXbrl.xml?crtfc_key={api_key}&rcept_no={test_rcp}"
                test_req = urllib.request.Request(test_url, headers={'User-Agent': 'Mozilla/5.0'})
                
                try:
                    with urllib.request.urlopen(test_req, timeout=15) as test_resp:
                        head = test_resp.read(4)
                        if head == b'PK\x03\x04':
                            rcept_no = test_rcp
                            resolved_report_nm = r.get('report_nm')
                            break
                except Exception:
                    continue
                    
            if not rcept_no:
                raise HTTPException(status_code=422, detail=f"'{corp_name}'의 최근 공시 목록 중 활성화된 XBRL 파일이 있는 보고서를 찾지 못했습니다.")
                
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"기업명 조회 중 오류: {str(e)}")

    if not rcept_no or not rcept_no.isdigit() or len(rcept_no) != 14:
        raise HTTPException(status_code=400, detail="접수번호(rcept_no)는 14자리 숫자 형식이어야 하거나 올바른 기업명 입력이어야 합니다.")
        
    try:
        # Download ZIP from OpenDART
        url = f"https://opendart.fss.or.kr/api/fnlttXbrl.xml?crtfc_key={api_key}&rcept_no={rcept_no}"
        
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                zip_content = response.read()
        except Exception as conn_err:
            raise HTTPException(status_code=502, detail=f"DART Open API 연결 실패: {str(conn_err)}")

        # Check if the response is actually a zip file, or if it returned an XML/JSON error
        if not zip_content.startswith(b'PK\x03\x04'):
            try:
                error_data = json.loads(zip_content.decode('utf-8'))
                msg = error_data.get('message', '알 수 없는 DART API 오류')
                raise HTTPException(status_code=400, detail=f"DART API 오류: {msg}")
            except Exception:
                err_text = zip_content.decode('utf-8', errors='ignore')
                if "<message>" in err_text:
                    import xml.etree.ElementTree as ET
                    try:
                        error_root = ET.fromstring(err_text)
                        msg = error_root.find('.//message').text
                        raise HTTPException(status_code=400, detail=f"DART API 오류: {msg}")
                    except Exception:
                        pass
                raise HTTPException(status_code=400, detail=f"DART API 오류 응답: {err_text[:200]}")

        # Extract zip file
        label_map = {}
        en_label_map = {}
        with zipfile.ZipFile(io.BytesIO(zip_content)) as zf:
            # Parse Korean label linkbases for primary Korean translations
            lab_files = [name for name in zf.namelist() if '_lab' in name.lower() and '-en' not in name.lower() and name.endswith('.xml')]
            for lab_f in lab_files:
                try:
                    lab_content = zf.read(lab_f)
                    parsed_labels = parse_label_linkbase(lab_content)
                    label_map.update(parsed_labels)
                except Exception as e:
                    print(f"Failed to parse label linkbase {lab_f}: {str(e)}")

            # Parse English label linkbases for Disclosure-Table label fallback
            en_lab_files = [name for name in zf.namelist() if '_lab' in name.lower() and '-en' in name.lower() and name.endswith('.xml')]
            for lab_f in en_lab_files:
                try:
                    lab_content = zf.read(lab_f)
                    parsed_en = parse_label_linkbase(lab_content)
                    en_label_map.update(parsed_en)
                except Exception as e:
                    print(f"Failed to parse EN label linkbase {lab_f}: {str(e)}")

            # Find the main instance document (ends with .xml or .xbrl, but not containing linkbases)
            xml_files = [name for name in zf.namelist() if (name.endswith('.xml') or name.endswith('.xbrl'))
                         and not any(link in name.lower() for link in ['_cal', '_def', '_lab', '_pre', '_dom'])]
            
            if not xml_files:
                xml_files = [name for name in zf.namelist() if name.endswith('.xml') or name.endswith('.xbrl')]
                
            if not xml_files:
                raise HTTPException(status_code=422, detail="다운로드한 ZIP 파일 내에 적절한 XBRL 인스턴스(.xml)가 포함되어 있지 않습니다.")
                
            main_xml_filename = xml_files[0]
            xbrl_xml_content = zf.read(main_xml_filename)
        
        # Save to local cache directory for user download
        cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
        os.makedirs(cache_dir, exist_ok=True)
        xml_cache_path = os.path.join(cache_dir, f"DART_Live_{rcept_no}.xml")
        with open(xml_cache_path, "wb") as cache_f:
            cache_f.write(xbrl_xml_content)

        # Save to a temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as temp:
            temp.write(xbrl_xml_content)
            temp_path = temp.name
            
        # Parse data
        parsed_data = parse_xbrl_file(temp_path, label_map=label_map, en_label_map=en_label_map)
        facts = parsed_data['facts']
        contexts = parsed_data['contexts']
        
        # Build 2D Pivot
        pivot_table = construct_2d_pivot(facts)
        
        # Validate
        qa_alerts = run_qa_validation(facts)
        
        # Clean up
        os.unlink(temp_path)
        
        # Count stats
        error_count = sum(1 for a in qa_alerts if a['severity'] == 'error' and a['status'] == 'FAIL')
        warning_count = sum(1 for a in qa_alerts if a['severity'] == 'warning' and a['status'] == 'FAIL')
        pass_count = sum(1 for a in qa_alerts if a['status'] == 'PASS')
        
        return {
            "success": True,
            "filename": f"DART_Live_{rcept_no}.xbrl" if not resolved_report_nm else f"{resolved_report_nm} (실시간 DART)",
            "xml_cache_filename": f"DART_Live_{rcept_no}.xml",
            "summary": {
                "contexts_count": len(contexts),
                "facts_count": len(facts),
                "error_count": error_count,
                "warning_count": warning_count,
                "pass_count": pass_count
            },
            "pivot_table": pivot_table,
            "qa_alerts": qa_alerts
        }

    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"DART 연동 처리 중 에러 발생: {str(e)}")

@app.get("/api/xbrl/download-raw/{filename}")
async def download_raw_xbrl(filename: str):
    """Serves the cached raw XBRL XML file for download."""
    cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
    file_path = os.path.join(cache_dir, filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="요청한 원본 파일을 캐시에서 찾을 수 없습니다.")
    return FileResponse(file_path, filename=filename, media_type="application/xml")

@app.post("/api/xbrl/export")
async def api_export_xbrl(payload: Dict[str, Any] = Body(...)):
    """Receives pivot JSON structure and serves the styled .xlsx binary stream."""
    try:
        excel_stream = export_to_excel(payload)
        headers = {
            'Content-Disposition': 'attachment; filename="XBRL_QA_Export.xlsx"'
        }
        return StreamingResponse(
            excel_stream,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers=headers
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

@app.post("/api/xbrl/diff")
async def api_diff_xbrls(file_a: UploadFile = File(...), file_b: UploadFile = File(...)):
    """Compares key concepts between File A (Draft) and File B (Revised/Audited)."""
    try:
        # Parse A
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as temp_a:
            shutil.copyfileobj(file_a.file, temp_a)
            temp_a_path = temp_a.name
        parsed_a = parse_xbrl_file(temp_a_path)
        os.unlink(temp_a_path)
        
        # Parse B
        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as temp_b:
            shutil.copyfileobj(file_b.file, temp_b)
            temp_b_path = temp_b.name
        parsed_b = parse_xbrl_file(temp_b_path)
        os.unlink(temp_b_path)
        
        res = diff_financial_data(parsed_a['facts'], parsed_b['facts'])
        return {
            "success": True,
            "filename_a": file_a.filename,
            "filename_b": file_b.filename,
            "diff_results": res
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Diff check failed: {str(e)}")

@app.post("/api/xbrl/excel-to-xbrl")
async def api_excel_to_xbrl(file: UploadFile = File(...)):
    """Receives Excel file and outputs reconstructed standard XBRL instance XML document."""
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Only Excel (.xlsx) files are supported for conversion.")
    try:
        content = await file.read()
        xbrl_xml = excel_to_xbrl_xml(content)
        
        headers = {
            'Content-Disposition': f'attachment; filename="converted_{file.filename.replace(".xlsx", ".xml")}"'
        }
        
        return StreamingResponse(
            io.BytesIO(xbrl_xml.encode('utf-8')),
            media_type="application/xml",
            headers=headers
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Excel to XBRL conversion failed: {str(e)}")

@app.post("/api/xbrl/parse-dsd")
async def api_parse_dsd(file: UploadFile = File(...)):
    """Receives a DSD style structure XML document, parses layout hierarchies using BeautifulSoup."""
    if not (file.filename.endswith(".xml") or file.filename.endswith(".dsd")):
        raise HTTPException(status_code=400, detail="Only XML/DSD (.xml, .dsd) files are supported for structure parsing.")
    try:
        content = await file.read()
        xml_str = content.decode('utf-8', errors='ignore')
        dsd_rows = parse_dsd_xml(xml_str)
        return {
            "success": True,
            "filename": file.filename,
            "dsd_rows": dsd_rows
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"DSD parsing failed: {str(e)}")

@app.post("/api/xbrl/export-package")
async def api_export_package(payload: Dict[str, Any] = Body(...)):
    """Generates and downloads a ZIP package containing xbrl, xsd, dsd, xml, and ixd files."""
    try:
        pivot_data = payload.get("pivot_table")
        filename_hint = payload.get("filename", "disclosure_report.xbrl")
        
        zip_bytes = generate_disclosure_package_zip(pivot_data, filename_hint)
        
        base_name = filename_hint.rsplit('.', 1)[0] if '.' in filename_hint else filename_hint
        download_name = f"{base_name}_package.zip"
        
        from urllib.parse import quote
        encoded_filename = quote(download_name)
        
        headers = {
            'Content-Disposition': f"attachment; filename*=UTF-8''{encoded_filename}"
        }
        return StreamingResponse(
            io.BytesIO(zip_bytes),
            media_type="application/zip",
            headers=headers
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate ZIP package: {str(e)}")

# Serve Static Web UI
# Define front-end paths
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
os.makedirs(FRONTEND_DIR, exist_ok=True)

# Mount static folder
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
async def get_index():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h2>Front-end assets index.html not yet ready.</h2>")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
