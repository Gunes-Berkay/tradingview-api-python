import re
import json
import base64
import zipfile
import io

def parse_ws_packet(str_data):
    """Parse websocket packet"""
    if not str_data:
        return []
    
    # Heartbeat/ping packets are flagged with ~h~. Replacing ~h~ leaves a number
    # which JSON loads parses as an integer (e.g. 1).
    cleaned = str_data.replace('~h~', '')
    parts = re.split(r'~m~\d+~m~', cleaned)
    packets = []
    for p in parts:
        if not p:
            continue
        try:
            packets.append(json.loads(p))
        except json.JSONDecodeError:
            pass
    return packets

def format_ws_packet(packet):
    """Format websocket packet"""
    if isinstance(packet, (dict, list)):
        # separators ensures compact JSON output matching JavaScript's stringify
        msg = json.dumps(packet, separators=(',', ':'))
    else:
        msg = str(packet)
    return f"~m~{len(msg)}~m~{msg}"

def parse_compressed(data_base64):
    """Parse base64 compressed zip data"""
    zip_data = base64.b64decode(data_base64)
    with zipfile.ZipFile(io.BytesIO(zip_data)) as z:
        first_file = z.namelist()[0]
        with z.open(first_file) as f:
            content = f.read().decode('utf-8')
            return json.loads(content)
