import urllib.request
import zipfile
import io
import os
import json
import xml.etree.ElementTree as ET
from typing import Dict, Optional

CACHE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(CACHE_DIR, "corp_codes.json")

def update_corp_code_cache(api_key: str) -> Dict[str, str]:
    """
    Downloads CORPCODE.xml zip from DART, parses name-to-code mapping,
    and caches as JSON.
    """
    print("Downloading corpCode mapping from OpenDART...")
    url = f"https://opendart.fss.or.kr/api/corpCode.xml?crtfc_key={api_key}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            zip_bytes = resp.read()
    except Exception as e:
        raise Exception(f"DART 고유번호 다운로드 실패: {str(e)}")

    if not zip_bytes.startswith(b'PK\x03\x04'):
         # DART returned error instead of ZIP
         err_text = zip_bytes.decode('utf-8', errors='ignore')
         raise Exception(f"DART 고유번호 API 오류: {err_text[:200]}")

    mapping = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        # Find CORPCODE.xml
        xml_name = [n for n in zf.namelist() if n.endswith('.xml')][0]
        xml_content = zf.read(xml_name)
        
        # Parse XML
        root = ET.fromstring(xml_content)
        for item in root.findall('.//list'):
            code = item.find('corp_code').text.strip()
            name = item.find('corp_name').text.strip()
            # Also register stock code if available
            stock = item.find('stock_code')
            stock_code = stock.text.strip() if stock is not None and stock.text else ""
            
            mapping[name] = code
            if stock_code:
                # Store by stock code too
                mapping[stock_code] = code

    # Save to local cache
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(mapping, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Cache save warning: {e}")
        
    return mapping

def get_corp_code(corp_name_or_stock: str, api_key: str) -> str:
    """
    Looks up stock code or company name to return 8-digit corp_code.
    Uses local cache, updates if not found or cache is empty.
    """
    target = corp_name_or_stock.strip()
    
    # Load Cache if exists
    mapping = {}
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                mapping = json.load(f)
        except Exception:
            pass

    # If cache not available or company not found, try refreshing cache
    if not mapping or target not in mapping:
        mapping = update_corp_code_cache(api_key)

    # Exact match check
    if target in mapping:
        return mapping[target]

    # Fuzzy/contains check if exactly matching name is not found
    for name, code in mapping.items():
        if target in name or name in target:
            return code

    raise Exception(f"DART 기업목록에서 '{target}'에 일치하는 고유번호를 찾을 수 없습니다. 회사명을 정확하게 적어주세요.")
