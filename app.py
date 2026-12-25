import streamlit as st
import pandas as pd
import numpy as np
import io
import re
import json
import time
import base64
import os
import streamlit.components.v1 as components

# ============================================
# IMPORT AI LIBRARIES
# ============================================
try:
    from google import genai as google_genai
    from google.genai import types as genai_types
    GENAI_NEW_AVAILABLE = True
except ImportError:
    GENAI_NEW_AVAILABLE = False

try:
    import google.generativeai as genai_old
    GENAI_OLD_AVAILABLE = True
except ImportError:
    GENAI_OLD_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# Konfigurasi
pd.options.mode.string_storage = 'python'
st.set_page_config(page_title="DataCheck AI - Universal Analyzer", page_icon="🤖", layout="wide")

# ============================================
# 🆕 KONSTANTA ANTI-CORRUPTION
# ============================================
_FENCE = chr(96) * 3

# ============================================
# CSS STYLING
# ============================================
st.markdown("""
<style>
.ag-header-cell { background-color: #1565C0 !important; color: #ffffff !important; font-weight: bold !important; text-align: center !important; }
.ag-header-cell-text { color: #ffffff !important; font-weight: bold !important; font-size: 13px !important; }
.ag-row-hover { background-color: #BBDEFB !important; }
.ag-row-even { background-color: #F5F5F5 !important; }
.ag-row-odd { background-color: #FFFFFF !important; }
.stTextArea textarea { font-size: 14px; }
.profile-card { padding: 10px; border: 1px solid #e0e0e0; border-radius: 8px; margin-bottom: 8px; background: #fafafa; }
.profile-card-default { border-color: #1565C0; background: #e3f2fd; }
</style>
""", unsafe_allow_html=True)

# ============================================
# 🆕 HELPER: DETEKSI & RENDER MERMAID (VERSI AMAN - TANPA st.mermaid)
# ============================================
def detect_mermaid_blocks(text):
    """Deteksi semua blok kode Mermaid dalam teks."""
    if not text:
        return []
    pattern = _FENCE + r'\s*mermaid\s*\n(.*?)\n\s*' + _FENCE
    matches = re.findall(pattern, text, re.DOTALL)
    cleaned = [m.strip() for m in matches if m.strip()]
    return cleaned

def render_mermaid_safe(mermaid_code, diagram_id="mermaid_diagram"):
    """
    Render diagram Mermaid menggunakan components.html + Mermaid.js CDN.
    Pengganti st.mermaid() untuk Streamlit versi < 1.33.0.
    """
    # Escape karakter khusus untuk JavaScript string
    escaped_code = (
        mermaid_code
        .replace('\\', '\\\\')
        .replace('`', '\\`')
        .replace('${', '\\${')
        .replace('\n', '\\n')
        .replace('\r', '\\r')
    )
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            padding: 10px;
            background: transparent;
            margin: 0;
        }}
        .mermaid-container {{
            background: #ffffff;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            padding: 15px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }}
        .mermaid {{
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100px;
        }}
        .mermaid svg {{
            max-width: 100%;
            height: auto;
        }}
        .mermaid-error {{
            color: #c62828;
            background: #ffebee;
            padding: 10px;
            border-radius: 4px;
            border-left: 4px solid #c62828;
            font-family: monospace;
            font-size: 12px;
        }}
    </style>
    </head>
    <body>
    <div class="mermaid-container">
        <div id="{diagram_id}" class="mermaid">{escaped_code}</div>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
    <script>
    (function() {{
        try {{
            mermaid.initialize({{
                startOnLoad: true,
                theme: 'default',
                securityLevel: 'loose',
                fontFamily: '-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif',
                flowchart: {{ useMaxWidth: true, htmlLabels: true }},
                sequence: {{ useMaxWidth: true }},
                gantt: {{ useMaxWidth: true }}
            }});
            mermaid.run({{
                querySelector: '#{diagram_id}',
                suppressErrors: true
            }}).catch(function(err) {{
                var el = document.getElementById('{diagram_id}');
                if (el) {{
                    el.innerHTML = '<div class="mermaid-error">⚠️ Gagal merender diagram: ' + (err.message || err).substring(0, 200) + '</div>';
                }}
            }});
        }} catch(e) {{
            var el = document.getElementById('{diagram_id}');
            if (el) {{
                el.innerHTML = '<div class="mermaid-error">⚠️ Error: ' + e.message.substring(0, 200) + '</div>';
            }}
        }}
    }})();
    </script>
    </body>
    </html>
    """
    components.html(html_content, height=450, scrolling=True)

def render_mermaid_diagrams(text, container_label="Diagram"):
    """Deteksi dan render semua diagram Mermaid dalam teks."""
    mermaid_blocks = detect_mermaid_blocks(text)
    if not mermaid_blocks:
        return 0
    st.markdown(f"### 🎨 {container_label} (Mermaid.js)")
    st.caption(f"Ditemukan **{len(mermaid_blocks)}** diagram.")
    rendered_count = 0
    for idx, mermaid_code in enumerate(mermaid_blocks, 1):
        with st.container():
            st.markdown(f"**Diagram {idx}:**")
            try:
                render_mermaid_safe(mermaid_code, diagram_id=f"mermaid_diagram_{idx}")
                rendered_count += 1
                with st.expander(f"📥 Opsi Diagram {idx}"):
                    st.markdown("**Kode Mermaid Mentah:**")
                    st.code(mermaid_code, language='mermaid')
                    st.caption("💡 Klik kanan pada diagram → 'Save Image As' untuk simpan sebagai PNG/SVG")
            except Exception as e:
                st.warning(f"⚠️ Gagal merender diagram {idx}: {str(e)[:200]}")
                with st.expander(f"Lihat kode Mermaid mentah (Diagram {idx})"):
                    st.code(mermaid_code, language='mermaid')
    return rendered_count

def build_mermaid_instruction():
    """Instruksi tambahan untuk meminta AI menghasilkan diagram Mermaid."""
    f = _FENCE
    return (
        "\n\n🎨 INSTRUKSI VISUALISASI MERMAID (WAJIB):\n"
        "Selain narasi teks, WAJIB sertakan minimal 1-2 diagram menggunakan sintaks Mermaid.js.\n"
        "Setiap diagram HARUS ditulis di dalam blok kode yang dibuka dengan " + f + "mermaid "
        "dan ditutup dengan " + f + "\n\n"
        "PILIH TIPE DIAGRAM YANG SESUAI:\n"
        "- pie: untuk distribusi persentase/komposisi\n"
        "- xychart-beta: untuk grafik batang/garis data numerik\n"
        "- graph TD atau graph LR: untuk flowchart/alur proses\n"
        "- sequenceDiagram: untuk alur waktu/sequence\n"
        "- gantt: untuk timeline/proyek\n\n"
        "CONTOH FORMAT DIAGRAM:\n"
        + f + "mermaid\n"
        "pie title Distribusi Anggaran\n"
        '    "Pendidikan" : 35\n'
        '    "Kesehatan" : 25\n'
        '    "Infrastruktur" : 40\n'
        + f + "\n\n"
        "ATURAN PENTING:\n"
        "1. Gunakan bahasa Indonesia untuk label dan judul\n"
        "2. Pastikan sintaks Mermaid valid\n"
        "3. Berikan judul deskriptif untuk setiap diagram\n"
        "4. Jangan campur narasi teks ke dalam blok diagram\n"
    )

# ============================================
# FUNGSI HELPER: MANAJEMEN PROFIL KONFIGURASI
# ============================================
PROFILES_FILE = "datacheck_ai_profiles.json"

def _obfuscate_key(key_str):
    if not key_str: return ""
    try:
        return base64.b64encode(key_str.encode('utf-8')).decode('utf-8')
    except Exception:
        return key_str

def _deobfuscate_key(encoded_str):
    if not encoded_str: return ""
    try:
        return base64.b64decode(encoded_str.encode('utf-8')).decode('utf-8')
    except Exception:
        return encoded_str

def _get_profiles_path():
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        script_dir = os.getcwd()
    return os.path.join(script_dir, PROFILES_FILE)

def load_profiles_from_disk():
    path = _get_profiles_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception as e:
        st.error(f"❌ Gagal membaca file profil: {e}")
        return {}

def save_profiles_to_disk(profiles_dict):
    path = _get_profiles_path()
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(profiles_dict, f, indent=2, ensure_ascii=False)
        return True, path
    except Exception as e:
        st.error(f"❌ Gagal menyimpan file profil: {e}")
        return False, path

def build_profile_from_current_state(profile_name):
    profile = {
        "profile_name": profile_name,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "provider": st.session_state.get('provider_radio', "🔵 Google Gemini (Gratis - Rekomendasi)"),
        "use_cache": st.session_state.get('use_cache', True),
        "delay": st.session_state.get('delay', 0.5),
        "providers_config": {}
    }
    if st.session_state.get('gemini_ready', False):
        profile["providers_config"]["gemini"] = {
            "api_key_obf": _obfuscate_key(st.session_state.get('gemini_key', '')),
            "model_name": st.session_state.get('gemini_model_name', ''),
            "manual_model": st.session_state.get('gemini_manual_model', None),
            "ready": True
        }
    if st.session_state.get('openai_ready', False):
        profile["providers_config"]["openai"] = {
            "api_key_obf": _obfuscate_key(st.session_state.get('openai_key', '')),
            "model_name": st.session_state.get('openai_model_name', 'gpt-4.1-mini'),
            "ready": True
        }
    if st.session_state.get('grok_ready', False):
        profile["providers_config"]["grok"] = {
            "api_key_obf": _obfuscate_key(st.session_state.get('grok_key', '')),
            "model_name": st.session_state.get('grok_model_name', 'grok-3-mini'),
            "ready": True
        }
    if st.session_state.get('hf_ready', False):
        profile["providers_config"]["huggingface"] = {
            "api_key_obf": _obfuscate_key(st.session_state.get('hf_key', '')),
            "model_name": st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3'),
            "ready": True
        }
    if st.session_state.get('or_ready', False):
        profile["providers_config"]["openrouter"] = {
            "api_key_obf": _obfuscate_key(st.session_state.get('or_key', '')),
            "model_name": st.session_state.get('or_model_name', 'meta-llama/llama-3.2-3b-instruct:free'),
            "ready": True
        }
    return profile

def apply_profile_to_session(profile):
    provider_label = profile.get("provider", "")
    providers_cfg = profile.get("providers_config", {})
    st.session_state['use_cache'] = profile.get("use_cache", True)
    st.session_state['delay'] = profile.get("delay", 0.5)
    if "gemini" in providers_cfg and providers_cfg["gemini"].get("ready"):
        cfg = providers_cfg["gemini"]
        api_key = _deobfuscate_key(cfg.get("api_key_obf", ""))
        model_name = cfg.get("model_name", "")
        if api_key and GENAI_NEW_AVAILABLE:
            try:
                client = google_genai.Client(api_key=api_key)
                st.session_state.update({
                    'gemini_key': api_key,
                    'gemini_client': client,
                    'gemini_model_name': model_name,
                    'gemini_ready': True,
                    'gemini_use_new': True,
                    'gemini_manual_model': cfg.get("manual_model")
                })
            except Exception as e:
                st.warning(f"⚠️ Gagal rebuild client Gemini: {e}")
    if "openai" in providers_cfg and providers_cfg["openai"].get("ready"):
        cfg = providers_cfg["openai"]
        api_key = _deobfuscate_key(cfg.get("api_key_obf", ""))
        model_name = cfg.get("model_name", "gpt-4.1-mini")
        if api_key:
            st.session_state.update({
                'openai_key': api_key,
                'openai_model_name': model_name,
                'openai_ready': True,
                'openai_tested_key': api_key,
                'openai_tested_model': model_name
            })
    if "grok" in providers_cfg and providers_cfg["grok"].get("ready"):
        cfg = providers_cfg["grok"]
        api_key = _deobfuscate_key(cfg.get("api_key_obf", ""))
        model_name = cfg.get("model_name", "grok-3-mini")
        if api_key:
            st.session_state.update({
                'grok_key': api_key,
                'grok_model_name': model_name,
                'grok_ready': True
            })
    if "huggingface" in providers_cfg and providers_cfg["huggingface"].get("ready"):
        cfg = providers_cfg["huggingface"]
        api_key = _deobfuscate_key(cfg.get("api_key_obf", ""))
        model_name = cfg.get("model_name", "mistralai/Mistral-7B-Instruct-v0.3")
        if api_key:
            st.session_state.update({
                'hf_key': api_key,
                'hf_model_name': model_name,
                'hf_ready': True
            })
    if "openrouter" in providers_cfg and providers_cfg["openrouter"].get("ready"):
        cfg = providers_cfg["openrouter"]
        api_key = _deobfuscate_key(cfg.get("api_key_obf", ""))
        model_name = cfg.get("model_name", "meta-llama/llama-3.2-3b-instruct:free")
        if api_key:
            st.session_state.update({
                'or_key': api_key,
                'or_model_name': model_name,
                'or_ready': True
            })
    st.session_state['provider_radio'] = provider_label
    return True

def auto_load_default_profile():
    if st.session_state.get('_profiles_initialized', False):
        return
    st.session_state['_profiles_initialized'] = True
    profiles = load_profiles_from_disk()
    default_name = None
    for pname, pdata in profiles.items():
        if pdata.get("is_default", False):
            default_name = pname
            break
    if default_name and default_name in profiles:
        apply_profile_to_session(profiles[default_name])
        st.session_state['_auto_loaded_profile'] = default_name

auto_load_default_profile()

# ============================================
# FUNGSI HELPER UMUM
# ============================================
def safe_str(value, default=''):
    if value is None: return default
    try:
        if pd.isna(value): return default
    except: pass
    val_str = str(value).strip()
    if val_str.lower() in ['(blank)', 'nan', 'none', 'null', 'na', 'n/a', '<na>']: return default
    return val_str

def extract_json_from_text(text):
    if not text: return None
    text = text.strip()
    if text.startswith(chr(96)):
        lines = text.split('\n')
        lines = [l for l in lines if not l.startswith(chr(96))]
        text = '\n'.join(lines).strip()
    json_match = re.search(r'{.*}', text, re.DOTALL)
    if json_match:
        try: return json.loads(json_match.group())
        except: pass
    try: return json.loads(text)
    except: return None

def build_universal_prompt(row_data, main_instruction):
    data_context = ""
    for key, val in row_data.items():
        data_context += f"- {key}: {safe_str(val)}\n"
    prompt = f"""Anda adalah asisten analisis data cerdas dan serbaguna.
INSTRUKSI UTAMA (WAJIB DILAKSANAKAN SECARA KETAT):
{main_instruction}
DATA YANG SEDANG DIPROSES (BARIS SAAT INI):
{data_context}
FORMAT OUTPUT:
Harap berikan output dalam format JSON yang valid sesuai dengan permintaan dalam instruksi di atas.
"""
    return prompt

def create_safe_results_df(results_list, original_columns):
    if not results_list:
        return pd.DataFrame()
    final_results = []
    for result_dict in results_list:
        safe_dict = {}
        for col in original_columns:
            if col in result_dict:
                val = result_dict[col]
                if val is None: safe_dict[col] = ''
                elif isinstance(val, (np.integer,)): safe_dict[col] = int(val)
                elif isinstance(val, (np.floating,)): safe_dict[col] = float(val)
                elif hasattr(val, 'item'):
                    try: safe_dict[col] = val.item()
                    except: safe_dict[col] = str(val)
                else: safe_dict[col] = val
            else:
                safe_dict[col] = ''
        ai_keys = set(result_dict.keys()) - set(original_columns)
        for k in ai_keys:
            safe_dict[k] = str(result_dict.get(k, ''))
        final_results.append(safe_dict)
    df = pd.DataFrame(final_results)
    if df.columns.duplicated().any():
        df = df.loc[:, ~df.columns.duplicated()]
    for col in df.columns:
        if df[col].dtype == 'object':
            df[col] = df[col].fillna('').astype(str)
    return df

def safe_excel_sheet_name(name, max_len=31):
    name = str(name)
    for ch in ['\\', '/', '*', '?', ':', '[', ']']:
        name = name.replace(ch, '_')
    if len(name) > max_len:
        name = name[:max_len]
    if not name:
        name = "Sheet"
    return name

# ============================================
# AI PROVIDER: GOOGLE GEMINI
# ============================================
def get_available_models(api_key):
    if not GENAI_NEW_AVAILABLE: return []
    try:
        client = google_genai.Client(api_key=api_key)
        available_models = []
        for model in client.models.list():
            if hasattr(model, 'name'):
                model_name = model.name
                if model_name.startswith('models/'): model_name = model_name[7:]
                if 'gemini' in model_name.lower() and 'tuning' not in model_name.lower():
                    available_models.append(model_name)
        return sorted(available_models)
    except Exception as e:
        st.error(f"❌ Gagal mengambil daftar model: {e}")
        return []

def setup_gemini_new(api_key, selected_model=None):
    try:
        client = google_genai.Client(api_key=api_key)
    except Exception as e:
        st.error(f"❌ Gagal membuat client Gemini: {e}")
        return None, None
    available_models = get_available_models(api_key)
    if not available_models:
        available_models = ['gemini-2.0-flash', 'gemini-2.0-flash-lite', 'gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-pro', 'gemini-1.0-pro']
        st.warning("⚠️ Tidak dapat mengambil daftar model. Menggunakan daftar fallback.")
    if selected_model:
        st.info(f"🔄 Menguji model pilihan: {selected_model}...")
        try:
            response = client.models.generate_content(
                model=selected_model,
                contents="Halo, katakan 'OK' dalam 1 kata.",
                config=genai_types.GenerateContentConfig(temperature=0.1, max_output_tokens=5)
            )
            if response and response.text:
                st.success(f"✅ Model {selected_model} berhasil terhubung!")
                return client, selected_model
            else:
                st.error(f"❌ Model {selected_model} tidak merespons.")
                return None, None
        except Exception as e:
            error_msg = str(e)
            if '404' in error_msg or 'NOT_FOUND' in error_msg: st.error(f"❌ Model '{selected_model}' tidak tersedia.")
            elif '403' in error_msg or 'PERMISSION_DENIED' in error_msg: st.error(f"❌ Model '{selected_model}' tidak diizinkan.")
            else: st.error(f"❌ Error pada model '{selected_model}': {error_msg[:200]}")
            return None, None
    st.info(f"📋 Ditemukan {len(available_models)} model tersedia. Mencoba secara otomatis...")
    progress_bar = st.progress(0)
    status_text = st.empty()
    for idx, model_name in enumerate(available_models[:10]):
        progress = (idx + 1) / min(10, len(available_models))
        progress_bar.progress(progress)
        status_text.text(f"🔄 Mencoba model {idx+1}: {model_name}...")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents="Halo, katakan 'OK' dalam 1 kata.",
                config=genai_types.GenerateContentConfig(temperature=0.1, max_output_tokens=5)
            )
            if response and response.text:
                progress_bar.progress(1.0)
                status_text.text("✅ Berhasil!")
                st.success(f"✅ Model {model_name} berhasil terhubung!")
                return client, model_name
        except Exception as e:
            error_msg = str(e)
            if '404' in error_msg or 'NOT_FOUND' in error_msg: status_text.text(f"⏭️ {model_name} tidak tersedia, lanjut...")
            elif '403' in error_msg or 'PERMISSION_DENIED' in error_msg: status_text.text(f"⏭️ {model_name} tidak diizinkan, lanjut...")
            else: status_text.text(f"⏭️ {model_name} error, lanjut...")
            continue
    progress_bar.progress(1.0)
    status_text.text("❌ Semua model gagal")
    st.error("❌ Semua model Gemini gagal. Pastikan API Key aktif.")
    return None, None

def analyze_with_gemini_new(client, model_name, prompt):
    try:
        config = genai_types.GenerateContentConfig(
            temperature=0.3, max_output_tokens=8192, response_mime_type="application/json"
        )
        response = client.models.generate_content(model=model_name, contents=prompt, config=config)
        raw = response.text or ""
        parsed = extract_json_from_text(raw)
        if parsed: return parsed
        return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
    except Exception as e:
        error_msg = str(e)
        if '404' in error_msg or 'NOT_FOUND' in error_msg:
            return {"status": "ERROR", "alasan": f"❌ Model '{model_name}' tidak tersedia."}
        return {"status": "ERROR", "alasan": f"Error Gemini: {error_msg[:200]}"}

def analyze_file_with_gemini_new(client, model_name, prompt, file_bytes, mime_type):
    try:
        part = genai_types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
        config = genai_types.GenerateContentConfig(
            temperature=0.3, max_output_tokens=8192, response_mime_type="application/json"
        )
        response = client.models.generate_content(
            model=model_name,
            contents=[prompt, part],
            config=config
        )
        raw = response.text or ""
        parsed = extract_json_from_text(raw)
        if parsed: return parsed
        return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error Gemini File: {str(e)[:200]}"}

def list_available_gemini_models_new(api_key):
    try:
        client = google_genai.Client(api_key=api_key)
        models = []
        for model in client.models.list():
            if hasattr(model, 'name'):
                model_name = model.name
                if model_name.startswith('models/'): model_name = model_name[7:]
                if 'gemini' in model_name.lower(): models.append(model_name)
        return sorted(models)[:30]
    except Exception as e:
        return [f"Error: {str(e)}"]

# ============================================
# AI PROVIDER: OPENAI
# ============================================
def analyze_with_openai(api_key, prompt, model_name=None):
    if not REQUESTS_AVAILABLE:
        return {"status": "ERROR", "alasan": "Library requests belum terpasang. Jalankan: pip install requests"}
    try:
        model_name = model_name or st.session_state.get('openai_model_name', 'gpt-4.1-mini')
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": "Jawab dalam format JSON valid saja. Jangan gunakan markdown fence."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "response_format": {"type": "json_object"}
        }
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers, json=data, timeout=120
        )
        if response.status_code == 200:
            content = response.json()['choices'][0]['message'].get('content', '')
            parsed = extract_json_from_text(content)
            return parsed if parsed is not None else {"status": "ERROR", "alasan": "Respons OpenAI bukan JSON valid."}
        try:
            detail = response.json().get('error', {}).get('message', response.text[:300])
        except Exception:
            detail = response.text[:300]
        return {"status": "ERROR", "alasan": f"OpenAI API ({response.status_code}): {detail}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error OpenAI: {str(e)[:250]}"}

def analyze_file_with_openai(api_key, prompt, file_bytes, mime_type, model_name=None):
    if 'pdf' in (mime_type or '').lower():
        return {"status": "ERROR", "alasan": "Analisis PDF langsung belum diaktifkan untuk provider OpenAI pada versi ini."}
    if not (mime_type or '').startswith('image/'):
        return {"status": "ERROR", "alasan": f"Tipe file tidak didukung untuk analisis gambar: {mime_type}"}
    try:
        model_name = model_name or st.session_state.get('openai_model_name', 'gpt-4.1-mini')
        encoded = base64.b64encode(file_bytes).decode('utf-8')
        data_url = f"data:{mime_type};base64,{encoded}"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": "Jawab dalam format JSON valid saja."},
                {"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_url}}
                ]}
            ],
            "temperature": 0.3,
            "response_format": {"type": "json_object"}
        }
        response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=data, timeout=180)
        if response.status_code == 200:
            content = response.json()['choices'][0]['message'].get('content', '')
            parsed = extract_json_from_text(content)
            return parsed if parsed is not None else {"status": "ERROR", "alasan": "Respons OpenAI bukan JSON valid."}
        try:
            detail = response.json().get('error', {}).get('message', response.text[:300])
        except Exception:
            detail = response.text[:300]
        return {"status": "ERROR", "alasan": f"OpenAI API ({response.status_code}): {detail}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error OpenAI untuk gambar: {str(e)[:250]}"}

# ============================================
# AI PROVIDER: GROK (xAI)
# ============================================
def analyze_with_grok(api_key, prompt):
    try:
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": "grok-3-mini",
            "messages": [{"role": "system", "content": "Jawab HANYA dalam format JSON."}, {"role": "user", "content": prompt}],
            "temperature": 0.3, "max_tokens": 1000, "response_format": {"type": "json_object"}
        }
        response = requests.post("https://api.x.ai/v1/chat/completions", headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            parsed = extract_json_from_text(content)
            if parsed: return parsed
            return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
        else:
            return {"status": "ERROR", "alasan": f"Error Grok API: {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error Grok: {str(e)[:150]}"}

def analyze_file_with_grok(api_key, prompt, file_bytes, mime_type):
    if 'pdf' in mime_type:
        return {"status": "ERROR", "alasan": "Grok API saat ini hanya mendukung gambar, bukan PDF."}
    try:
        b64 = base64.b64encode(file_bytes).decode('utf-8')
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": "grok-3-mini",
            "messages": [
                {"role": "system", "content": "Jawab HANYA dalam format JSON."},
                {"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}}
                ]}
            ],
            "temperature": 0.3, "max_tokens": 1000, "response_format": {"type": "json_object"}
        }
        response = requests.post("https://api.x.ai/v1/chat/completions", headers=headers, json=data, timeout=120)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            parsed = extract_json_from_text(content)
            if parsed: return parsed
            return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
        else:
            return {"status": "ERROR", "alasan": f"Error Grok API: {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error Grok File: {str(e)[:150]}"}

# ============================================
# AI PROVIDER: HUGGINGFACE
# ============================================
def analyze_with_huggingface(api_key, prompt, model_name=None):
    try:
        model_name = model_name or st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": "Jawab HANYA dalam format JSON yang valid."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        api_url = "https://router.huggingface.co/v1/chat/completions"
        response = requests.post(api_url, headers=headers, json=data, timeout=120)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            parsed = extract_json_from_text(content)
            if parsed: return parsed
            return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
        elif response.status_code == 400:
            error_detail = response.json().get('error', {}).get('message', 'Bad Request')
            return {"status": "ERROR", "alasan": f"Model tidak didukung: {error_detail}"}
        elif response.status_code == 503:
            return {"status": "ERROR", "alasan": "Model sedang dimuat (cold start). Coba lagi dalam 30-60 detik."}
        else:
            return {"status": "ERROR", "alasan": f"Error HuggingFace: {response.status_code} - {response.text[:150]}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error HuggingFace: {str(e)[:150]}"}

# ============================================
# AI PROVIDER: OPENROUTER
# ============================================
def analyze_with_openrouter(api_key, prompt):
    try:
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": "meta-llama/llama-3.2-3b-instruct:free",
            "messages": [{"role": "system", "content": "Jawab HANYA dalam format JSON."}, {"role": "user", "content": prompt}],
            "temperature": 0.3, "max_tokens": 1000
        }
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=60)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            parsed = extract_json_from_text(content)
            if parsed: return parsed
            return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
        else:
            return {"status": "ERROR", "alasan": f"Error OpenRouter: {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error OpenRouter: {str(e)[:150]}"}

def analyze_file_with_openrouter(api_key, prompt, file_bytes, mime_type):
    if 'pdf' in mime_type:
        return {"status": "ERROR", "alasan": "OpenRouter model gratis saat ini mungkin tidak mendukung PDF langsung. Gunakan gambar."}
    try:
        b64 = base64.b64encode(file_bytes).decode('utf-8')
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        data = {
            "model": "meta-llama/llama-3.2-11b-vision-instruct:free",
            "messages": [
                {"role": "system", "content": "Jawab HANYA dalam format JSON."},
                {"role": "user", "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}}
                ]}
            ],
            "temperature": 0.3, "max_tokens": 1000
        }
        response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=120)
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content']
            parsed = extract_json_from_text(content)
            if parsed: return parsed
            return {"status": "ERROR", "alasan": "Response tidak valid JSON"}
        else:
            return {"status": "ERROR", "alasan": f"Error OpenRouter: {response.status_code}"}
    except Exception as e:
        return {"status": "ERROR", "alasan": f"Error OpenRouter File: {str(e)[:150]}"}

# ============================================
# HEADER APLIKASI
# ============================================
st.title("🤖 DataCheck AI - Universal Analyzer")
st.markdown("Aplikasi analisis data serbaguna dengan 5 AI Provider: Google Gemini, OpenAI, Grok (xAI), HuggingFace, dan OpenRouter. Mendukung Tabular, PDF, dan Gambar.")
st.markdown("---")

# ============================================
# TAB NAVIGATION
# ============================================
tab1, tab2, tab3, tab4 = st.tabs(["⚙️ Konfigurasi AI", "📁 Upload Data", "🤖 Analisis AI", "📥 Download Hasil"])

# ============================================
# TAB 1: KONFIGURASI AI (TIDAK DIUBAH)
# ============================================
with tab1:
    st.subheader("💾 Manajemen Profil Konfigurasi")
    st.caption("Simpan settingan AI yang sudah berhasil koneksi agar bisa digunakan kembali tanpa setup dari awal.")
    profiles = load_profiles_from_disk()
    profile_names = list(profiles.keys())
    col_manage1, col_manage2, col_manage3 = st.columns([2, 1, 1])
    with col_manage1:
        new_profile_name = st.text_input(
            "📝 Nama Profil Baru (untuk menyimpan konfigurasi saat ini):",
            key="new_profile_name_input",
            placeholder="Contoh: Gemini Produksi, OpenAI Testing, Grok Cepat"
        )
    with col_manage2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("💾 SIMPAN Konfigurasi Saat Ini", type="primary", use_container_width=True):
            if not new_profile_name or not new_profile_name.strip():
                st.error("⚠️ Masukkan nama profil terlebih dahulu!")
            else:
                profile_name_clean = new_profile_name.strip()
                provider_label = st.session_state.get('provider_radio', '')
                any_ready = False
                if "Gemini" in provider_label and st.session_state.get('gemini_ready', False): any_ready = True
                elif "OpenAI" in provider_label and st.session_state.get('openai_ready', False): any_ready = True
                elif "Grok" in provider_label and st.session_state.get('grok_ready', False): any_ready = True
                elif "HuggingFace" in provider_label and st.session_state.get('hf_ready', False): any_ready = True
                elif "OpenRouter" in provider_label and st.session_state.get('or_ready', False): any_ready = True
                if not any_ready:
                    st.error("❌ Tidak ada provider yang siap! Lakukan Test Koneksi terlebih dahulu di bawah sebelum menyimpan.")
                else:
                    profile = build_profile_from_current_state(profile_name_clean)
                    profiles[profile_name_clean] = profile
                    success, path = save_profiles_to_disk(profiles)
                    if success:
                        st.success(f"✅ Profil '**{profile_name_clean}**' berhasil disimpan! ({len(profile['providers_config'])} provider dikonfigurasi)")
                        st.caption(f"📂 Lokasi file: `{path}`")
                        st.balloons()
                        st.rerun()
    with col_manage3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔄 Refresh Daftar", use_container_width=True):
            st.rerun()
    st.markdown("---")
    if profiles:
        st.markdown(f"### 📚 Profil Tersimpan ({len(profiles)} profil)")
        for pname, pdata in profiles.items():
            is_default = pdata.get("is_default", False)
            provider_label = pdata.get("provider", "Unknown")
            created_at = pdata.get("created_at", "-")
            providers_cfg = pdata.get("providers_config", {})
            provider_count = len(providers_cfg)
            icon = "🔵"
            if "OpenAI" in provider_label: icon = "🟢"
            elif "Grok" in provider_label: icon = "⚫"
            elif "HuggingFace" in provider_label: icon = "🟠"
            elif "OpenRouter" in provider_label: icon = "🟣"
            with st.container():
                col_info, col_actions = st.columns([3, 2])
                with col_info:
                    default_badge = "⭐ **DEFAULT** | " if is_default else ""
                    st.markdown(f"**{icon} {pname}**")
                    st.caption(f"{default_badge}Provider: {provider_label} | Disimpan: {created_at} | {provider_count} provider dikonfigurasi")
                    detail_parts = []
                    for pkey, pcfg in providers_cfg.items():
                        model = pcfg.get("model_name", "?")
                        detail_parts.append(f"`{pkey}: {model}`")
                    if detail_parts:
                        st.caption(" • ".join(detail_parts))
                with col_actions:
                    ac1, ac2, ac3, ac4 = st.columns(4)
                    with ac1:
                        if st.button("📂 Muat", key=f"load_{pname}", use_container_width=True):
                            apply_profile_to_session(pdata)
                            st.success(f"✅ Profil '**{pname}**' berhasil dimuat!")
                            st.rerun()
                    with ac2:
                        if is_default:
                            st.button("⭐ Default", key=f"def_active_{pname}", disabled=True, use_container_width=True)
                        else:
                            if st.button("⭐ Set Default", key=f"def_{pname}", use_container_width=True):
                                for other_name in profiles:
                                    profiles[other_name]["is_default"] = (other_name == pname)
                                save_profiles_to_disk(profiles)
                                st.success(f"✅ '{pname}' dijadikan default!")
                                st.rerun()
                    with ac3:
                        if st.button("📤 Export", key=f"exp_{pname}", use_container_width=True, help="Download profil sebagai file JSON"):
                            export_data = json.dumps({pname: pdata}, indent=2, ensure_ascii=False)
                            st.download_button(
                                label="⬇️ Download",
                                data=export_data.encode('utf-8'),
                                file_name=f"profile_{pname.replace(' ', '_')}.json",
                                mime='application/json',
                                key=f"dl_{pname}",
                                use_container_width=True
                            )
                    with ac4:
                        if st.button("🗑️ Hapus", key=f"del_{pname}", use_container_width=True):
                            st.session_state[f"_confirm_del_{pname}"] = True
                            st.rerun()
                    if st.session_state.get(f"_confirm_del_{pname}", False):
                        st.warning(f"⚠️ Yakin hapus profil '**{pname}**'?")
                        c1, c2, _ = st.columns([1, 1, 4])
                        with c1:
                            if st.button("✅ Ya, Hapus", key=f"yes_del_{pname}", type="primary", use_container_width=True):
                                del profiles[pname]
                                save_profiles_to_disk(profiles)
                                st.session_state.pop(f"_confirm_del_{pname}", None)
                                st.success(f"🗑️ Profil '{pname}' dihapus.")
                                st.rerun()
                        with c2:
                            if st.button("❌ Batal", key=f"no_del_{pname}", use_container_width=True):
                                st.session_state.pop(f"_confirm_del_{pname}", None)
                                st.rerun()
                st.markdown("---")
    else:
        st.info("ℹ️ Belum ada profil tersimpan. Lakukan Test Koneksi pada provider di bawah, lalu klik **💾 SIMPAN Konfigurasi Saat Ini**.")
    st.markdown("---")
    if st.session_state.get('_auto_loaded_profile'):
        loaded_name = st.session_state.pop('_auto_loaded_profile')
        st.success(f"🚀 Profil default '**{loaded_name}**' otomatis dimuat saat startup.")
    st.markdown("---")
    st.subheader("Pilih AI Provider")
    provider = st.radio(
        "Pilih Provider AI:",
        options=["🔵 Google Gemini (Gratis - Rekomendasi)", "🟢 OpenAI (API Berbayar)", "⚫ Grok / xAI (Free Tier Tersedia)", "🟠 HuggingFace (100% Gratis)", "🟣 OpenRouter (Ada Model Gratis)"],
        index=0, key="provider_radio"
    )
    st.markdown("---")
    if "Gemini" in provider:
        st.markdown("""### 🔵 Google Gemini
Cara Mendapatkan API Key:
- Buka: https://aistudio.google.com/app/apikey
- Login & Klik "Create API Key"
- Copy API Key (format: `AIzaSy...`)""")
        st.markdown("### 📦 Status Library")
        lib_col1, lib_col2 = st.columns(2)
        with lib_col1:
            if GENAI_NEW_AVAILABLE:
                st.success("✅ `google-genai` (BARU) terinstall")
                try:
                    import google.genai; st.info(f"Versi: {google.genai.__version__}")
                except: pass
            else:
                st.error("❌ `google-genai` TIDAK terinstall"); st.code("pip install google-genai", language="bash")
        with lib_col2:
            if GENAI_OLD_AVAILABLE: st.warning(f"⚠️ `google-generativeai` (LAMA) terinstall v{genai_old.__version__}")
            else: st.info("ℹ️ google-generativeai tidak terinstall")
        st.markdown("---")
        gemini_key_input = st.text_input("Google Gemini API Key", type="password", key="gemini_key_input", placeholder="AIzaSy...", value=st.session_state.get('gemini_key', ''))
        if gemini_key_input:
            st.session_state['gemini_key'] = gemini_key_input
        col_load, col_test = st.columns([1, 1])
        with col_load:
            if st.button("📋 Muat Daftar Model Tersedia", type="secondary", use_container_width=True):
                with st.spinner("Mengambil daftar model..."):
                    if GENAI_NEW_AVAILABLE:
                        try:
                            models = list_available_gemini_models_new(gemini_key_input)
                            if models and not models[0].startswith('Error'):
                                st.session_state['gemini_available_models'] = models
                                st.success(f"✅ Ditemukan {len(models)} model tersedia")
                            else:
                                st.error(f"Error: {models[0] if models else 'Unknown'}")
                                st.session_state['gemini_available_models'] = []
                        except Exception as e:
                            st.error(f"Error: {e}")
                            st.session_state['gemini_available_models'] = []
                    else:
                        st.error("Install google-genai dulu")
                        st.session_state['gemini_available_models'] = []
        with col_test:
            if st.button("🔌 Test Koneksi (Auto-Pick)", type="primary", use_container_width=True):
                with st.spinner("Menguji koneksi..."):
                    if not GENAI_NEW_AVAILABLE:
                        st.error("❌ Library google-genai tidak terinstall!"); st.stop()
                    client, model_name = setup_gemini_new(gemini_key_input, selected_model=None)
                    if client and model_name:
                        st.success(f"✅ Koneksi berhasil! Model: {model_name}")
                        st.session_state.update({
                            'gemini_client': client,
                            'gemini_model_name': model_name,
                            'gemini_ready': True,
                            'gemini_use_new': True,
                            'gemini_manual_model': None
                        })
                    else:
                        st.error("❌ Gagal setup Gemini.")
        if 'gemini_available_models' in st.session_state and st.session_state['gemini_available_models']:
            st.markdown("---")
            st.markdown("Pilih model secara manual:")
            current_model = st.session_state.get('gemini_model_name', '')
            default_index = 0
            if current_model in st.session_state['gemini_available_models']:
                default_index = st.session_state['gemini_available_models'].index(current_model)
            selected_model = st.selectbox(
                "Model Gemini:",
                options=st.session_state['gemini_available_models'],
                index=default_index,
                key="gemini_model_selector",
                help="Pilih model AI yang ingin digunakan."
            )
            st.caption(f"Model terpilih: {selected_model}")
            if st.button(f"🔌 Test & Aktifkan Model: {selected_model}", type="primary", use_container_width=True):
                with st.spinner(f"Menguji model {selected_model}..."):
                    if not GENAI_NEW_AVAILABLE:
                        st.error("❌ Library google-genai tidak terinstall!"); st.stop()
                    client, model_name = setup_gemini_new(gemini_key_input, selected_model=selected_model)
                    if client and model_name:
                        st.success(f"✅ Model {model_name} berhasil diaktifkan!")
                        st.session_state.update({
                            'gemini_client': client,
                            'gemini_model_name': model_name,
                            'gemini_ready': True,
                            'gemini_use_new': True,
                            'gemini_manual_model': model_name
                        })
                    else:
                        st.error(f"❌ Gagal mengaktifkan model {selected_model}.")
        if st.session_state.get('gemini_ready', False):
            st.success(f"✅ Gemini siap digunakan dengan model **{st.session_state.get('gemini_model_name')}**")
    elif "OpenAI" in provider:
        st.markdown("""### 🟢 OpenAI
OpenAI adalah provider ChatGPT. Untuk menghubungkan aplikasi Python, diperlukan OpenAI API Key.

Cara mendapatkan API Key:
- Buka: https://platform.openai.com/api-keys
- Login ke akun OpenAI.
- Pilih Create new secret key.
- Salin API Key dan simpan dengan aman.

**Catatan:** Langganan ChatGPT (Free/Plus/Pro) terpisah dari tagihan API. Pemakaian API ditagihkan berdasarkan penggunaan.""")
        openai_key_input = st.text_input(
            "OpenAI API Key", type="password", key="openai_key_input",
            placeholder="sk-proj-...", help="API Key disimpan pada session aplikasi selama sesi berjalan.",
            value=st.session_state.get('openai_key', '')
        )
        if openai_key_input:
            st.session_state['openai_key'] = openai_key_input
        st.markdown("### 🤖 Pilih Model OpenAI API")
        openai_model_options = ["gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "gpt-4o"]
        saved_openai_model = st.session_state.get('openai_model_name', 'gpt-4.1-mini')
        default_openai_index = openai_model_options.index(saved_openai_model) if saved_openai_model in openai_model_options else 0
        selected_openai_model = st.selectbox(
            "Model OpenAI:", options=openai_model_options, index=default_openai_index,
            key="openai_model_selector", help="Pilih model API yang tersedia untuk akun OpenAI Anda."
        )
        custom_openai_model = st.text_input(
            "Atau masukkan ID model lain (opsional)", key="openai_custom_model",
            placeholder="Contoh: ID model yang tersedia pada akun API Anda"
        )
        if custom_openai_model.strip():
            selected_openai_model = custom_openai_model.strip()
        st.caption(f"Model API yang akan digunakan: **{selected_openai_model}**")
        if (st.session_state.get('openai_tested_key') != openai_key_input.strip()
                or st.session_state.get('openai_tested_model') != selected_openai_model):
            st.session_state['openai_ready'] = False
        if st.button("🔌 Test Koneksi OpenAI", type="primary", use_container_width=True):
            if not openai_key_input.strip():
                st.error("Masukkan OpenAI API Key terlebih dahulu.")
            elif not REQUESTS_AVAILABLE:
                st.error("Library requests belum terpasang. Jalankan: pip install requests")
            else:
                with st.spinner(f"Menguji koneksi OpenAI dengan {selected_openai_model}..."):
                    try:
                        test_result = analyze_with_openai(
                            openai_key_input.strip(),
                            'Katakan OK dan berikan JSON: {"hasil":"test"}',
                            model_name=selected_openai_model
                        )
                        if isinstance(test_result, dict) and test_result.get('hasil') == 'test':
                            st.session_state.update({
                                'openai_ready': True,
                                'openai_model_name': selected_openai_model,
                                'openai_key': openai_key_input.strip(),
                                'openai_tested_key': openai_key_input.strip(),
                                'openai_tested_model': selected_openai_model
                            })
                            st.success(f"✅ Koneksi OpenAI berhasil! Model: {selected_openai_model}")
                        else:
                            st.session_state['openai_ready'] = False
                            reason = test_result.get('alasan', str(test_result)) if isinstance(test_result, dict) else str(test_result)
                            st.error(f"❌ Test koneksi belum berhasil: {reason}")
                            if isinstance(test_result, dict) and test_result.get('status') != 'ERROR':
                                st.info("Respons API diterima, tetapi format uji tidak sesuai. Periksa konfigurasi model/API.")
                    except Exception as e:
                        st.session_state['openai_ready'] = False
                        st.error(f"❌ Error koneksi OpenAI: {e}")
        if st.session_state.get('openai_ready', False):
            st.success(f"OpenAI siap digunakan dengan model {st.session_state.get('openai_model_name', selected_openai_model)}.")
        st.caption("Keamanan: jangan membagikan API Key atau menyimpan key langsung di dalam source code aplikasi.")
    elif "Grok" in provider:
        st.markdown("""### ⚫ Grok (xAI)
Cara Mendapatkan API Key:
- Buka: https://console.x.ai/
- Login & Klik "API Keys"
- Create & Copy API Key""")
        grok_key_input = st.text_input("Grok API Key", type="password", key="grok_key_input", placeholder="Masukkan API Key xAI...", value=st.session_state.get('grok_key', ''))
        if grok_key_input:
            st.session_state['grok_key'] = grok_key_input
        st.markdown("### 🤖 Pilih Model Grok")
        grok_models = ["grok-3-mini", "grok-3", "grok-2", "grok-2-vision"]
        saved_grok_model = st.session_state.get('grok_model_name', 'grok-3-mini')
        default_grok_index = grok_models.index(saved_grok_model) if saved_grok_model in grok_models else 0
        selected_grok_model = st.selectbox("Model Grok:", options=grok_models, index=default_grok_index, key="grok_model_selector")
        st.caption(f"Model terpilih: {selected_grok_model}")
        if st.button("🔌 Test Koneksi Grok", type="primary"):
            with st.spinner("Menguji koneksi..."):
                try:
                    headers = {"Authorization": f"Bearer {grok_key_input}", "Content-Type": "application/json"}
                    data = {"model": selected_grok_model, "messages": [{"role": "user", "content": 'Katakan "OK" dalam JSON: {"hasil": "test"}'}], "temperature": 0.3, "max_tokens": 100}
                    response = requests.post("https://api.x.ai/v1/chat/completions", headers=headers, json=data, timeout=60)
                    if response.status_code == 200:
                        st.success(f"✅ Koneksi Grok berhasil dengan model {selected_grok_model}!")
                        st.session_state['grok_ready'] = True
                        st.session_state['grok_model_name'] = selected_grok_model
                    else:
                        st.error(f"❌ Error: {response.status_code} - {response.text[:200]}")
                except Exception as e: st.error(f"❌ Error: {e}")
        if st.session_state.get('grok_ready', False):
            st.success(f"✅ Grok siap digunakan dengan model **{st.session_state.get('grok_model_name')}**")
    elif "HuggingFace" in provider:
        st.markdown("""### 🟠 HuggingFace (GRATIS)
Cara Mendapatkan API Token:
- Buka: https://huggingface.co/
- Settings → Access Tokens → New Token (Read)
- Copy token (`hf_...`)""")
        hf_key_input = st.text_input("HuggingFace API Token", type="password", key="hf_key_input", placeholder="hf_xxxxxxxxxxxx", value=st.session_state.get('hf_key', ''))
        if hf_key_input:
            st.session_state['hf_key'] = hf_key_input
        st.markdown("### 🤖 Pilih Model HuggingFace")
        hf_models = [
            "mistralai/Mistral-7B-Instruct-v0.3",
            "meta-llama/Meta-Llama-3-8B-Instruct",
            "google/gemma-2-9b-it",
            "microsoft/Phi-3-mini-4k-instruct",
            "HuggingFaceH4/zephyr-7b-beta"
        ]
        saved_hf_model = st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
        default_hf_index = hf_models.index(saved_hf_model) if saved_hf_model in hf_models else 0
        selected_hf_model = st.selectbox("Model HuggingFace:", options=hf_models, index=default_hf_index, key="hf_model_selector")
        st.caption(f"Model terpilih: {selected_hf_model}")
        if st.button("🔌 Test Koneksi HuggingFace", type="primary"):
            with st.spinner("Menguji koneksi..."):
                try:
                    headers = {"Authorization": f"Bearer {hf_key_input}", "Content-Type": "application/json"}
                    data = {
                        "model": selected_hf_model,
                        "messages": [
                            {"role": "system", "content": "Jawab HANYA dalam format JSON."},
                            {"role": "user", "content": 'Katakan "OK" dalam format JSON: {"hasil": "test"}'}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 100
                    }
                    api_url = "https://router.huggingface.co/v1/chat/completions"
                    response = requests.post(api_url, headers=headers, json=data, timeout=120)
                    if response.status_code == 200:
                        result = response.json()
                        content = result['choices'][0]['message']['content']
                        st.success(f"✅ Koneksi HuggingFace berhasil dengan model {selected_hf_model}!")
                        st.session_state['hf_ready'] = True
                        st.session_state['hf_model_name'] = selected_hf_model
                        st.session_state['hf_test_response'] = content
                    elif response.status_code == 400:
                        error_detail = response.json().get('error', {}).get('message', 'Bad Request')
                        st.error(f"❌ Model tidak didukung: {error_detail}")
                        st.info("💡 Model ini mungkin memerlukan langganan Pro atau sudah tidak tersedia di free tier.")
                        st.session_state['hf_ready'] = False
                    elif response.status_code == 503:
                        st.warning(f"⚠️ Model {selected_hf_model} sedang dimuat (cold start).")
                        st.info("💡 Server HuggingFace perlu 30-60 detik untuk memuat model. Tunggu sebentar lalu coba lagi.")
                        st.session_state['hf_ready'] = False
                    elif response.status_code == 401:
                        st.error("❌ Token API tidak valid atau kedaluwarsa.")
                        st.session_state['hf_ready'] = False
                    else:
                        st.error(f"❌ Error: {response.status_code}")
                        st.code(response.text[:300], language="json")
                        st.session_state['hf_ready'] = False
                except Exception as e:
                    st.error(f"❌ Error koneksi: {e}")
                    st.session_state['hf_ready'] = False
        if st.session_state.get('hf_ready', False):
            st.success(f"✅ HuggingFace siap digunakan dengan model **{st.session_state.get('hf_model_name')}**")
    else:
        st.markdown("""### 🟣 OpenRouter (Ada Model Gratis)
Cara Mendapatkan API Key:
- Buka: https://openrouter.ai/
- Login & Klik "Keys" → Create Key
- Copy key (`sk-or-...`)""")
        or_key_input = st.text_input("OpenRouter API Key", type="password", key="or_key_input", placeholder="sk-or-xxxxxxxxxxxx", value=st.session_state.get('or_key', ''))
        if or_key_input:
            st.session_state['or_key'] = or_key_input
        st.markdown("### 🤖 Pilih Model OpenRouter")
        or_models = ["meta-llama/llama-3.2-3b-instruct:free", "meta-llama/llama-3.1-8b-instruct:free", "google/gemma-2-9b-it:free", "mistralai/mistral-7b-instruct:free", "qwen/qwen-2-7b-instruct:free"]
        saved_or_model = st.session_state.get('or_model_name', 'meta-llama/llama-3.2-3b-instruct:free')
        default_or_index = or_models.index(saved_or_model) if saved_or_model in or_models else 0
        selected_or_model = st.selectbox("Model OpenRouter:", options=or_models, index=default_or_index, key="or_model_selector")
        st.caption(f"Model terpilih: {selected_or_model}")
        if st.button("🔌 Test Koneksi OpenRouter", type="primary"):
            with st.spinner("Menguji koneksi..."):
                try:
                    headers = {"Authorization": f"Bearer {or_key_input}", "Content-Type": "application/json"}
                    data = {"model": selected_or_model, "messages": [{"role": "user", "content": 'Katakan "OK" dalam JSON: {"hasil": "test"}'}], "temperature": 0.3, "max_tokens": 100}
                    response = requests.post("https://openrouter.ai/api/v1/chat/completions", headers=headers, json=data, timeout=60)
                    if response.status_code == 200:
                        st.success(f"✅ Koneksi OpenRouter berhasil dengan model {selected_or_model}!")
                        st.session_state['or_ready'] = True
                        st.session_state['or_model_name'] = selected_or_model
                    else: st.error(f"❌ Error: {response.status_code}")
                except Exception as e: st.error(f"❌ Error: {e}")
        if st.session_state.get('or_ready', False):
            st.success(f"✅ OpenRouter siap digunakan dengan model **{st.session_state.get('or_model_name')}**")
    st.markdown("---")
    st.subheader("⚡ Parameter AI")
    col1, col2 = st.columns(2)
    with col1:
        use_cache = st.checkbox("✅ Gunakan Cache AI", value=st.session_state.get('use_cache', True), key="use_cache_checkbox")
        st.session_state['use_cache'] = use_cache
    with col2:
        delay = st.slider("⏱️ Delay antar request (detik)", 0.0, 5.0, float(st.session_state.get('delay', 0.5)), 0.1, key="delay_slider")
        st.session_state['delay'] = delay

# ============================================
# TAB 2: UPLOAD DATA (MULTI-FILE EXCEL - TIDAK DIUBAH)
# ============================================
with tab2:
    st.subheader("Upload Sumber Data/Informasi")
    tab_tabular, tab_docs = st.tabs(["📊 Data Tabular (Excel/CSV)", "🖼️ Dokumen & Gambar (PDF/Image)"])

    with tab_tabular:
        st.markdown("Upload file Excel atau CSV. Anda dapat meng-upload **lebih dari 1 file** sekaligus. Data ini dapat berperan sebagai **Data Utama** yang dianalisis, atau sebagai **Sumber Data/Referensi** (konteks global). Peran data ini ditentukan pada menu **Analisis AI** (Tab 3).")
        uploaded_sources = st.file_uploader(
            "Pilih file sumber data (bisa lebih dari 1)",
            type=["xlsx", "xls", "csv"],
            accept_multiple_files=True,
            key="source_file_uploader",
            help="Untuk file Excel, semua sheet akan dibaca otomatis. Anda bisa upload beberapa file sekaligus."
        )

        source_df = None
        if uploaded_sources:
            all_files_data = []
            combined_sheets = {}

            for uploaded_file in uploaded_sources:
                file_name = uploaded_file.name
                file_ext = file_name.lower().split('.')[-1]
                try:
                    if file_ext == 'csv':
                        df = pd.read_csv(io.BytesIO(uploaded_file.getvalue()))
                        for col in df.columns:
                            if df[col].dtype == 'object' or 'string' in str(df[col].dtype):
                                df[col] = df[col].fillna('').astype(str)
                        sheets_dict = {'Sheet1 (CSV)': df}
                        file_bytes = uploaded_file.getvalue()
                    else:
                        uploaded_file.seek(0)
                        file_bytes = uploaded_file.getvalue()
                        sheets_dict = pd.read_excel(
                            io.BytesIO(file_bytes),
                            sheet_name=None,
                            engine='openpyxl'
                        )
                        for sheet_name, df in sheets_dict.items():
                            for col in df.columns:
                                if df[col].dtype == 'object' or 'string' in str(df[col].dtype):
                                    df[col] = df[col].fillna('').astype(str)

                    all_files_data.append({
                        'file_name': file_name,
                        'file_bytes': file_bytes,
                        'sheets': sheets_dict
                    })

                    for sheet_name, df in sheets_dict.items():
                        key = f"{file_name}::{sheet_name}"
                        combined_sheets[key] = df

                except Exception as e:
                    st.error(f"❌ Error memuat file **{file_name}**: {e}")
                    import traceback
                    st.code(traceback.format_exc())

            if all_files_data:
                st.session_state['excel_files_data'] = all_files_data
                st.session_state['excel_sheets'] = combined_sheets

                if len(all_files_data) == 1:
                    st.session_state['excel_file_name'] = all_files_data[0]['file_name']
                    st.session_state['excel_file_bytes'] = all_files_data[0]['file_bytes']
                else:
                    st.session_state['excel_file_name'] = f"Multi-File ({len(all_files_data)} files)"
                    st.session_state['excel_file_bytes'] = b""

                total_files = len(all_files_data)
                total_sheets = len(combined_sheets)
                total_rows = sum(len(df) for df in combined_sheets.values())
                st.success(f"✅ **{total_files}** file berhasil dimuat — **{total_sheets}** sheet — **{total_rows}** total baris")

                st.markdown("**📂 Daftar File yang Dimuat:**")
                for fdata in all_files_data:
                    file_rows = sum(len(df) for df in fdata['sheets'].values())
                    st.caption(f"📄 **{fdata['file_name']}** — {len(fdata['sheets'])} sheet — {file_rows} baris")
                    for sname, sdf in fdata['sheets'].items():
                        size_kb = sdf.memory_usage(deep=True).sum() / 1024
                        st.caption(f"   └─ 📑 `{sname}`: {len(sdf)} baris × {len(sdf.columns)} kolom ({size_kb:.1f} KB)")

                st.markdown("---")

                if len(combined_sheets) > 1:
                    st.markdown("**🎯 Pilih sheet yang akan dianalisis oleh AI:**")
                    sheet_options = list(combined_sheets.keys())
                    default_index = 0
                    if 'selected_sheet' in st.session_state and st.session_state['selected_sheet'] in sheet_options:
                        default_index = sheet_options.index(st.session_state['selected_sheet'])
                    selected_sheet = st.selectbox(
                        "Sheet:",
                        options=sheet_options,
                        index=default_index,
                        key="excel_sheet_selector",
                        help="Pilih sheet mana yang akan menjadi data utama untuk dianalisis."
                    )
                else:
                    selected_sheet = list(combined_sheets.keys())[0]
                    st.info(f"ℹ️ Hanya ada 1 sheet: **{selected_sheet}**")

                st.session_state['selected_sheet'] = selected_sheet
                source_df = combined_sheets[selected_sheet]
                st.session_state['source_df'] = source_df
                st.session_state['data_df'] = source_df
                st.session_state['analyze_all_sheets'] = False

                st.markdown(f"**📋 Sheet Terpilih: `{selected_sheet}`**")
                st.markdown(f"**Kolom ({len(source_df.columns)}):** {', '.join(source_df.columns.tolist())}")

                with st.expander("🔍 Preview Data (10 baris pertama)", expanded=False):
                    st.dataframe(source_df.head(10), use_container_width=True)

                if len(combined_sheets) > 1:
                    st.markdown("---")
                    analyze_all = st.checkbox(
                        "🔄 Analisis SEMUA sheet dari SEMUA file secara berurutan",
                        value=False,
                        key="analyze_all_sheets_checkbox",
                        help="Jika dicentang, AI akan menganalisis semua sheet dari semua file satu per satu. Hasil akan digabung."
                    )
                    st.session_state['analyze_all_sheets'] = analyze_all
                    if analyze_all:
                        st.info(f"💡 AI akan menganalisis **{len(combined_sheets)} sheet** dari **{len(all_files_data)} file** secara berurutan. Total: **{total_rows}** baris data.")

    with tab_docs:
        st.markdown("Upload file **PDF** atau **Gambar** (JPG, PNG, BMP) untuk dianalisis AI (Multimodal).")
        uploaded_docs = st.file_uploader(
            "Pilih file PDF atau Gambar",
            type=["pdf", "jpg", "jpeg", "png", "bmp"],
            accept_multiple_files=True,
            key="doc_files_uploader"
        )
        st.markdown("---")
        st.markdown("### 📋 Paste Gambar dari Clipboard (Multi-Image)")
        paste_html = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; background: transparent; }
.paste-zone { border: 3px dashed #1565C0; padding: 30px 20px; text-align: center; background: linear-gradient(135deg, #f0f8ff 0%, #e3f2fd 100%); border-radius: 12px; cursor: pointer; transition: all 0.3s ease; outline: none; min-height: 120px; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.paste-zone:hover, .paste-zone:focus { border-color: #0d47a1; background: linear-gradient(135deg, #e3f2fd 0%, #bbdefb 100%); box-shadow: 0 4px 12px rgba(21, 101, 192, 0.2); }
.paste-zone.dragover { border-color: #0d47a1; background: linear-gradient(135deg, #bbdefb 0%, #90caf9 100%); transform: scale(1.01); }
.icon { font-size: 48px; margin-bottom: 8px; }
.title { font-size: 17px; font-weight: bold; color: #1565C0; margin-bottom: 6px; }
.subtitle { font-size: 13px; color: #666; margin-bottom: 12px; }
.kbd { display: inline-block; padding: 2px 6px; font-size: 11px; font-family: monospace; color: #1565C0; background: white; border: 1px solid #1565C0; border-radius: 4px; box-shadow: 0 1px 2px rgba(0,0,0,0.1); margin: 0 2px; }
.preview-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; margin-top: 15px; width: 100%; }
.preview-card { background: white; border-radius: 8px; padding: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.1); position: relative; display: flex; flex-direction: column; align-items: center; border: 2px solid #e3f2fd; }
.preview-card .card-number { position: absolute; top: -8px; left: -8px; background: #1565C0; color: white; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold; box-shadow: 0 2px 4px rgba(0,0,0,0.2); }
.preview-img { max-width: 100%; max-height: 140px; border-radius: 4px; object-fit: contain; background: #f5f5f5; }
.preview-info { margin-top: 6px; font-size: 11px; color: #555; text-align: center; word-break: break-all; width: 100%; }
.preview-info .file-name { font-weight: bold; color: #1565C0; font-size: 12px; }
.preview-actions { display: flex; gap: 4px; margin-top: 6px; width: 100%; }
.btn-small { flex: 1; padding: 5px 8px; font-size: 11px; font-weight: bold; border: none; border-radius: 4px; cursor: pointer; transition: all 0.2s ease; }
.btn-copy { background: #1565C0; color: white; }
.btn-copy:hover { background: #0d47a1; }
.btn-remove { background: #c62828; color: white; }
.btn-remove:hover { background: #b71c1c; }
.btn-main { display: inline-block; margin-top: 12px; padding: 10px 22px; background: linear-gradient(135deg, #1565C0 0%, #0d47a1 100%); color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 14px; font-weight: bold; box-shadow: 0 2px 8px rgba(21,101,192,0.3); transition: all 0.3s ease; }
.btn-main:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(21,101,192,0.4); }
.btn-main:disabled { background: #9e9e9e; cursor: not-allowed; transform: none; }
.btn-main.copied { background: linear-gradient(135deg, #2e7d32 0%, #1b5e20 100%); }
.btn-clear { background: linear-gradient(135deg, #c62828 0%, #b71c1c 100%); margin-left: 8px; }
.status { margin-top: 12px; padding: 8px 12px; border-radius: 6px; font-size: 13px; display: none; width: 100%; }
.status.success { background: #e8f5e9; color: #1b5e20; border: 1px solid #a5d6a7; display: block; }
.status.error { background: #ffebee; color: #c62828; border: 1px solid #ef9a9a; display: block; }
.status.info { background: #fff3e0; color: #e65100; border: 1px solid #ffcc80; display: block; }
.b64-textarea { width: 100%; margin-top: 12px; padding: 8px; font-family: monospace; font-size: 10px; border: 2px solid #1565C0; border-radius: 6px; resize: vertical; min-height: 80px; display: none; background: #f5f5f5; }
.hint-box { margin-top: 12px; padding: 10px; background: #fff8e1; border-left: 4px solid #ffa000; border-radius: 4px; font-size: 12px; color: #5d4037; }
.counter { display: inline-block; padding: 3px 10px; background: #1565C0; color: white; border-radius: 12px; font-size: 12px; font-weight: bold; margin-bottom: 8px; }
</style>
</head>
<body>
<div id="paste-zone" class="paste-zone" tabindex="0">
<div class="icon">📋</div>
<div class="title">Paste Gambar dari Clipboard (Multi-Image)</div>
<div class="subtitle">Klik di area ini, lalu tekan <span class="kbd">Ctrl</span> + <span class="kbd">V</span> <span style="margin-left: 6px;">atau</span> <span class="kbd">Cmd</span> + <span class="kbd">V</span> <span style="margin-left: 6px;">untuk paste. Bisa paste berulang!</span></div>
<div id="counter" class="counter" style="display:none;">0 gambar</div>
<div id="preview-grid" class="preview-grid"></div>
<div id="action-buttons" style="display:none; margin-top: 12px;">
<button id="copy-all-btn" class="btn-main">📋 Copy Semua Base64</button>
<button id="clear-btn" class="btn-main btn-clear">🗑️ Hapus Semua</button>
</div>
<textarea id="b64-textarea" class="b64-textarea" readonly></textarea>
<div id="status" class="status"></div>
</div>
<div class="hint-box">
💡 <b>Cara Pakai:</b><br>
1. Copy gambar dari mana saja (browser, file explorer, screenshot, dll)<br>
2. Klik area di atas dan tekan <span class="kbd">Ctrl+V</span> — bisa diulang untuk menambah gambar<br>
3. Setiap gambar akan diberi nama unik otomatis (contoh: <b>paste_img_001_1732896542123.png</b>)<br>
4. Setelah semua gambar terkumpul, klik tombol <b>"Copy Semua Base64"</b><br>
5. Scroll ke bawah dan paste (Ctrl+V) ke text area "Paste Base64 Gambar"
</div>
<script>
const zone = document.getElementById('paste-zone');
const previewGrid = document.getElementById('preview-grid');
const copyAllBtn = document.getElementById('copy-all-btn');
const clearBtn = document.getElementById('clear-btn');
const actionButtons = document.getElementById('action-buttons');
const status = document.getElementById('status');
const b64Textarea = document.getElementById('b64-textarea');
const counter = document.getElementById('counter');
let allImages = [];
let globalCounter = 0;
setTimeout(() => zone.focus(), 100);
function showStatus(msg, type) { status.className = 'status ' + type; status.innerHTML = msg; }
function updateCounter() {
if (allImages.length > 0) { counter.textContent = allImages.length + ' gambar'; counter.style.display = 'inline-block'; actionButtons.style.display = 'block'; }
else { counter.style.display = 'none'; actionButtons.style.display = 'none'; }
}
function generateUniqueName(ext, originalName) {
const timestamp = Date.now(); globalCounter++; const paddedCounter = String(globalCounter).padStart(3, '0');
const isDefaultName = !originalName || originalName === 'image.png' || originalName === 'image.jpg' || originalName === 'image.jpeg' || originalName === 'image.gif' || originalName === 'image.bmp' || originalName === 'image.webp';
if (isDefaultName) return 'paste_img_' + paddedCounter + '_' + timestamp + '.' + ext;
else { const nameWithoutExt = originalName.replace(/\\.[^.]+$/, ''); return nameWithoutExt + '_' + paddedCounter + '_' + timestamp + '.' + ext; }
}
function renderPreviews() {
previewGrid.innerHTML = '';
allImages.forEach((img, index) => {
const card = document.createElement('div'); card.className = 'preview-card'; card.dataset.id = img.id;
const sizeKB = (img.b64.length * 0.75 / 1024).toFixed(1);
card.innerHTML = '<div class="card-number">' + (index + 1) + '</div><img src="' + img.b64 + '" class="preview-img" alt="' + img.name + '" /><div class="preview-info"><div class="file-name">' + img.name + '</div><div>' + img.mime + ' • ' + sizeKB + ' KB</div></div><div class="preview-actions"><button class="btn-small btn-copy" data-id="' + img.id + '">📋 Copy</button><button class="btn-small btn-remove" data-id="' + img.id + '">🗑️</button></div>';
previewGrid.appendChild(card);
});
previewGrid.querySelectorAll('.btn-copy').forEach(btn => { btn.addEventListener('click', (e) => { const id = parseInt(e.target.dataset.id); copySingleBase64(id); }); });
previewGrid.querySelectorAll('.btn-remove').forEach(btn => { btn.addEventListener('click', (e) => { const id = parseInt(e.target.dataset.id); removeImage(id); }); });
updateCounter(); updateCombinedBase64();
}
function removeImage(id) { allImages = allImages.filter(img => img.id !== id); renderPreviews(); showStatus('✅ Gambar dihapus.', 'info'); }
function copySingleBase64(id) { const img = allImages.find(i => i.id === id); if (!img) return; copyToClipboard(img.b64, '✅ Base64 "' + img.name + '" berhasil di-copy!'); }
function updateCombinedBase64() {
if (allImages.length === 0) { b64Textarea.value = ''; b64Textarea.style.display = 'none'; return; }
let combined = '';
allImages.forEach((img) => { combined += '===STREAMLIT_IMG_START===\\nfilename: ' + img.name + '\\nmime: ' + img.mime + '\\n===BASE64_START===\\n' + img.b64 + '\\n===BASE64_END===\\n===STREAMLIT_IMG_END===\\n\\n'; });
b64Textarea.value = combined; b64Textarea.style.display = 'block';
}
async function copyToClipboard(text, successMsg) {
try {
if (navigator.clipboard && navigator.clipboard.writeText) { await navigator.clipboard.writeText(text); }
else { b64Textarea.value = text; b64Textarea.style.display = 'block'; b64Textarea.focus(); b64Textarea.select(); document.execCommand('copy'); }
showStatus(successMsg + ' Paste (Ctrl+V) di text area di bawah.', 'success');
copyAllBtn.textContent = '✅ Sudah Di-Copy!'; copyAllBtn.classList.add('copied');
setTimeout(() => { copyAllBtn.textContent = '📋 Copy Semua Base64'; copyAllBtn.classList.remove('copied'); }, 2000);
} catch (err) { showStatus('⚠️ Gagal copy otomatis. Silakan select all (Ctrl+A) dan copy (Ctrl+C) manual dari text area.', 'error'); b64Textarea.style.display = 'block'; b64Textarea.focus(); b64Textarea.select(); }
}
function handleImageFile(file) {
const reader = new FileReader();
reader.onload = function(event) {
const b64 = event.target.result; const ext = file.type.split('/')[1] || 'png';
const uniqueName = generateUniqueName(ext, file.name);
allImages.push({ id: ++globalCounter, name: uniqueName, b64: b64, mime: file.type || 'image/png', size: b64.length });
renderPreviews(); showStatus('✅ Gambar "<b>' + uniqueName + '</b>" ditambahkan! Total: ' + allImages.length + ' gambar.', 'success');
};
reader.onerror = function() { showStatus('❌ Gagal membaca gambar.', 'error'); };
reader.readAsDataURL(file);
}
zone.addEventListener('paste', (e) => {
const clipboardData = e.clipboardData || window.clipboardData;
if (!clipboardData) { showStatus('❌ Browser tidak mendukung clipboard API', 'error'); return; }
const items = clipboardData.items; let imageFound = false;
for (let i = 0; i < items.length; i++) {
if (items[i].type.indexOf('image') !== -1) { e.preventDefault(); imageFound = true; handleImageFile(items[i].getAsFile()); }
}
if (!imageFound) showStatus('ℹ️ Tidak ada gambar di clipboard. Pastikan Anda menyalin gambar (bukan teks).', 'info');
});
zone.addEventListener('dragover', (e) => { e.preventDefault(); zone.classList.add('dragover'); });
zone.addEventListener('dragleave', () => { zone.classList.remove('dragover'); });
zone.addEventListener('drop', (e) => { e.preventDefault(); zone.classList.remove('dragover'); const files = e.dataTransfer.files; for (let i = 0; i < files.length; i++) { if (files[i].type.startsWith('image/')) handleImageFile(files[i]); } });
copyAllBtn.addEventListener('click', async () => {
if (allImages.length === 0) { showStatus('❌ Tidak ada gambar untuk di-copy', 'error'); return; }
updateCombinedBase64(); await copyToClipboard(b64Textarea.value, '✅ Semua base64 (' + allImages.length + ' gambar) berhasil di-copy!');
setTimeout(() => { b64Textarea.focus(); b64Textarea.select(); }, 100);
});
clearBtn.addEventListener('click', () => { if (confirm('Hapus semua ' + allImages.length + ' gambar?')) { allImages = []; globalCounter = 0; renderPreviews(); showStatus('🗑️ Semua gambar dihapus.', 'info'); } });
zone.addEventListener('click', () => zone.focus());
</script>
</body>
</html>
"""
        components.html(paste_html, height=650, scrolling=True)
        st.markdown("---")
        pasted_b64 = st.text_area(
            "📋 **Paste Base64 Gambar di sini** (setelah copy dari area di atas — mendukung multi-gambar):",
            height=150,
            key="pasted_b64_textarea",
            placeholder="Tekan Ctrl+V di sini setelah Anda meng-copy base64 dari area paste di atas..."
        )
        doc_list = []
        if uploaded_docs:
            for f in uploaded_docs:
                mime = f.type
                if not mime:
                    if f.name.lower().endswith('.pdf'): mime = 'application/pdf'
                    elif f.name.lower().endswith(('.jpg', '.jpeg')): mime = 'image/jpeg'
                    elif f.name.lower().endswith('.png'): mime = 'image/png'
                    elif f.name.lower().endswith('.bmp'): mime = 'image/bmp'
                    else: mime = 'application/octet-stream'
                doc_list.append({
                    'name': f.name,
                    'bytes': f.getvalue(),
                    'mime': mime
                })
        if pasted_b64 and pasted_b64.strip():
            try:
                b64_text = pasted_b64.strip()
                import time as time_module
                if '===STREAMLIT_IMG_START===' in b64_text:
                    blocks = b64_text.split('===STREAMLIT_IMG_START===')
                    parsed_count = 0
                    for block in blocks:
                        block = block.strip()
                        if not block or '===STREAMLIT_IMG_END===' not in block: continue
                        block = block.split('===STREAMLIT_IMG_END===')[0].strip()
                        filename = None
                        mime = 'image/png'
                        b64_lines = []
                        in_base64 = False
                        for line in block.split('\n'):
                            line_stripped = line.strip()
                            if line_stripped.startswith('filename:'): filename = line_stripped[len('filename:'):].strip()
                            elif line_stripped.startswith('mime:'): mime = line_stripped[len('mime:'):].strip()
                            elif line_stripped == '===BASE64_START===': in_base64 = True
                            elif line_stripped == '===BASE64_END===': in_base64 = False
                            elif in_base64: b64_lines.append(line)
                        b64_data = ''.join(b64_lines).strip()
                        if b64_data and ',' in b64_data and b64_data.startswith('data:'):
                            try:
                                header, encoded = b64_data.split(",", 1)
                                actual_mime = header.split(":")[1].split(";")[0]
                                b64_bytes = base64.b64decode(encoded)
                                timestamp = int(time_module.time() * 1000) + parsed_count
                                ext = actual_mime.split('/')[-1] if '/' in actual_mime else 'png'
                                if ext == 'jpeg': ext = 'jpg'
                                if filename and filename != 'image.png' and filename != 'image.jpg':
                                    final_name = filename
                                else:
                                    final_name = f'paste_img_{parsed_count + 1:03d}_{timestamp}.{ext}'
                                doc_list.append({
                                    'name': final_name,
                                    'bytes': b64_bytes,
                                    'mime': actual_mime
                                })
                                parsed_count += 1
                            except Exception as inner_e:
                                st.warning(f"⚠️ Gagal decode 1 gambar: {inner_e}")
                                continue
                    if parsed_count > 0:
                        st.success(f"✅ **{parsed_count}** gambar dari clipboard berhasil dimuat!")
                    else:
                        st.error("❌ Tidak ada gambar valid yang ditemukan di base64 yang di-paste.")
                elif ',' in b64_text and b64_text.startswith('data:'):
                    header, encoded = b64_text.split(",", 1)
                    mime = header.split(":")[1].split(";")[0]
                    b64_bytes = base64.b64decode(encoded)
                    timestamp = int(time_module.time() * 1000)
                    ext = mime.split('/')[-1] if '/' in mime else 'png'
                    if ext == 'jpeg': ext = 'jpg'
                    doc_list.append({
                        'name': f'paste_img_{timestamp}.{ext}',
                        'bytes': b64_bytes,
                        'mime': mime
                    })
                    st.success(f"✅ Gambar dari clipboard berhasil dimuat!")
                else:
                    st.error("❌ Format Base64 tidak valid. Pastikan Anda meng-copy dari area paste di atas.")
            except Exception as e:
                st.error(f"❌ Error memproses base64: {e}")
        if doc_list:
            st.session_state['doc_files_list'] = doc_list
            st.success(f"✅ **{len(doc_list)}** file dokumen/gambar siap dianalisis.")
            st.markdown("**Daftar file yang akan diproses:**")
            for idx, d in enumerate(doc_list, 1):
                size_kb = len(d['bytes']) / 1024
                icon = "📄" if 'pdf' in d['mime'] else "🖼️"
                st.caption(f"{idx}. {icon} **{d['name']}** — {d['mime']} — {size_kb:.1f} KB")

# ============================================
# TAB 3: ANALISIS AI (DENGAN MERMAID SAFE - TANPA st.mermaid)
# ============================================
with tab3:
    st.subheader("Analisis Data dengan AI")

    source_df = st.session_state.get('source_df', st.session_state.get('data_df', None))
    doc_files = st.session_state.get('doc_files_list', [])

    if (source_df is None or source_df.empty) and not doc_files:
        st.warning("⚠️ Upload file sumber data (Tabular) atau Dokumen/Gambar di Tab 2 terlebih dahulu")
    else:
        # ============================================
        # BAGIAN 1: DATA YANG TERSEDIA
        # ============================================
        st.markdown("### 📊 Data yang Tersedia untuk Analisis")
        info_cols = st.columns(2)

        with info_cols[0]:
            if source_df is not None and not source_df.empty:
                st.success(f"✅ Data Tabular: {len(source_df)} baris × {len(source_df.columns)} kolom")
                excel_files_data = st.session_state.get('excel_files_data', None)
                excel_file_name = st.session_state.get('excel_file_name', '')
                if excel_files_data and len(excel_files_data) > 0:
                    st.markdown("**📂 File Excel/CSV yang di-upload:**")
                    for fdata in excel_files_data:
                        sheet_list = list(fdata.get('sheets', {}).keys())
                        total_rows_file = sum(len(df) for df in fdata.get('sheets', {}).values())
                        st.caption(
                            f"📄 **{fdata['file_name']}** — {len(sheet_list)} sheet — "
                            f"{total_rows_file} baris — sheet: {', '.join(sheet_list)}"
                        )
                elif excel_file_name:
                    st.caption(f"📄 **File:** `{excel_file_name}`")
                selected_sheet = st.session_state.get('selected_sheet', '')
                if selected_sheet:
                    st.caption(f"📑 **Sheet aktif:** `{selected_sheet}`")
                st.caption(f"Kolom: {', '.join(source_df.columns.tolist())}")
            else:
                st.info("ℹ️ Tidak ada data tabular")

        with info_cols[1]:
            if doc_files:
                st.success(f"✅ Dokumen/Gambar: {len(doc_files)} file")
                st.markdown("**📂 File Dokumen/Gambar yang di-upload:**")
                for idx, d in enumerate(doc_files, 1):
                    size_kb = len(d['bytes']) / 1024
                    icon = "📄" if 'pdf' in d['mime'] else "🖼️"
                    st.caption(f"{idx}. {icon} **{d['name']}** — {d['mime']} — {size_kb:.1f} KB")
            else:
                st.info("ℹ️ Tidak ada file dokumen/gambar")

        st.markdown("---")

        # ============================================
        # BAGIAN 2: INSTRUKSI ANALISIS
        # ============================================
        st.markdown("### 📝 Instruksi Analisis AI")
        use_mermaid = st.checkbox(
            "🎨 Minta AI menyajikan hasil dalam diagram Mermaid (pie chart, flowchart, grafik)",
            value=False,
            key="use_mermaid_checkbox",
            help="AI akan diminta membuat diagram menggunakan sintaks Mermaid.js yang akan dirender otomatis"
        )
        default_instruction = """Bertindaklah sebagai editor senior publikasi statistik resmi. Tugas Anda adalah melakukan fact-checking dan penyuntingan dengan membandingkan data antar file yang di-upload.

Lakukan analisis mendalam dengan langkah-langkah berikut:
1. Identifikasi sumber data dari setiap file
2. Cross-reference antar file untuk memverifikasi konsistensi
3. Temukan ketidaksesuaian, kesalahan, atau anomali
4. Berikan rekomendasi perbaikan
5. Sajikan hasil dalam format terstruktur dengan heading, bullet points, dan kesimpulan."""
        if use_mermaid:
            default_instruction += build_mermaid_instruction()
        main_instruction = st.text_area(
            "Instruksi Analisis",
            value=default_instruction,
            height=250 if use_mermaid else 200,
            key="main_instruction_input"
        )
        if use_mermaid:
            st.info("💡 **Tips Mermaid:** Sebutkan data apa yang ingin divisualisasikan (misal: 'buat pie chart distribusi anggaran', 'buat flowchart alur proses').")
        st.markdown("---")

        # ============================================
        # BAGIAN 3: PENGATURAN ANALISIS
        # ============================================
        st.markdown("### ⚙️ Pengaturan Analisis & Perlakuan Data")
        tabular_handling = st.radio(
            "📊 Perlakuan untuk Data Tabular (jika ada):",
            options=[
                "📚 Sebagai Sumber Data / Referensi (Konteks Global)",
                "🎯 Sebagai Data Utama untuk Dianalisis (Baris per Baris)"
            ],
            index=0,
            key="tabular_handling_radio",
            help="Pilih apakah data tabular hanya dijadikan konteks/referensi untuk AI, atau dianalisis secara mendalam baris per baris (menghasilkan output Excel)."
        )
        setting_cols = st.columns(3)
        with setting_cols[0]:
            analysis_mode = st.radio(
                "Mode Analisis:",
                options=["🔍 Analisis Mendalam (Recommended)", "⚡ Cepat", "📊 Hanya Ekstrak Data"],
                index=0,
                key="analysis_mode_radio"
            )
        with setting_cols[1]:
            output_format = st.radio(
                "Format Output:",
                options=["📝 Narasi Terstruktur (seperti Qwen)", "📋 Tabel JSON", "🔄 Otomatis"],
                index=0,
                key="output_format_radio"
            )
        with setting_cols[2]:
            max_records = 0
            if source_df is not None and not source_df.empty:
                max_records = st.number_input("Maks record tabular (0=all)", min_value=0, max_value=len(source_df), value=0, key="max_records_input")
        if "Mendalam" in analysis_mode:
            reasoning_depth = "deep"
            st.info("💡 Mode Mendalam: AI akan melakukan reasoning bertahap dengan temperature rendah untuk akurasi maksimal.")
        elif "Cepat" in analysis_mode:
            reasoning_depth = "fast"
        else:
            reasoning_depth = "extract"
        st.markdown("---")

        # ============================================
        # BAGIAN 4: INFO MODEL AI
        # ============================================
        st.markdown("### 🤖 Info Model AI")
        provider_name = provider if 'provider' in locals() or 'provider' in globals() else "Default"
        if "Gemini" in provider_name:
            model_name = st.session_state.get('gemini_model_name', 'Belum dipilih')
        elif "OpenAI" in provider_name:
            model_name = st.session_state.get('openai_model_name', 'Belum diuji')
        elif "Grok" in provider_name:
            model_name = st.session_state.get('grok_model_name', 'grok-3-mini')
        elif "HuggingFace" in provider_name:
            model_name = st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
        else:
            model_name = st.session_state.get('or_model_name', 'meta-llama/llama-3.2-3b-instruct:free')
        st.info(f"ℹ️ Model {model_name} siap digunakan")
        if doc_files and "Gemini" not in provider_name and "OpenAI" not in provider_name:
            st.warning(f"⚠️ Provider {provider_name} memiliki keterbatasan untuk analisis multimodal kompleks. Untuk hasil terbaik, gunakan Google Gemini.")
        if use_mermaid:
            st.info("🎨 **Mode Mermaid Aktif:** AI akan diminta menghasilkan diagram. Model yang lebih canggih (Gemini Flash, GPT-4) menghasilkan diagram lebih akurat.")
        st.markdown("---")

        # ============================================
        # BAGIAN 5: HASIL ANALISIS TERSIMPAN
        # ============================================
        excel_analysis_done = st.session_state.get('excel_analysis_done', False)

        if excel_analysis_done:
            analyzed_sheets = st.session_state.get('analyzed_sheets', {})
            excel_result_bytes = st.session_state.get('excel_analysis_result', None)
            excel_analysis_filename = st.session_state.get('excel_analysis_filename', '')
            markdown_report = st.session_state.get('excel_analysis_markdown', '')
            total_rows_processed = st.session_state.get('excel_total_rows', 0)

            st.markdown("### 📥 Hasil Analisis Excel (Tersimpan)")
            st.success(f"✅ File Excel hasil analisis siap! ({len(excel_result_bytes) / 1024:.1f} KB)")

            if analyzed_sheets:
                first_analyzed_sheet = list(analyzed_sheets.keys())[0]
                st.markdown(f"**Preview Sheet `{first_analyzed_sheet}` (dengan kolom AI_Analysis & Review_Notes):**")
                st.dataframe(analyzed_sheets[first_analyzed_sheet].head(10), use_container_width=True)
                if len(analyzed_sheets) > 1:
                    preview_sheet = st.selectbox(
                        "📄 Pilih sheet untuk preview:",
                        options=list(analyzed_sheets.keys()),
                        key="excel_preview_sheet_selector"
                    )
                    st.markdown(f"**Preview Sheet `{preview_sheet}`:**")
                    st.dataframe(analyzed_sheets[preview_sheet].head(10), use_container_width=True)
                st.session_state['results_df'] = analyzed_sheets[first_analyzed_sheet]

            st.markdown("---")
            st.markdown("### 📋 Laporan Analisis (.md)")
            with st.expander("Lihat Laporan Lengkap", expanded=False):
                st.markdown(markdown_report)

            mermaid_count = render_mermaid_diagrams(markdown_report, container_label="Diagram dari Laporan Analisis")
            if mermaid_count > 0:
                st.success(f"✅ Berhasil merender **{mermaid_count}** diagram Mermaid dari laporan.")

            dl_col1, dl_col2 = st.columns(2)
            with dl_col1:
                st.download_button(
                    label="📥 Download Hasil Excel (.xlsx)",
                    data=excel_result_bytes,
                    file_name=excel_analysis_filename,
                    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    use_container_width=True,
                    key="download_excel_btn_existing"
                )
            with dl_col2:
                md_bytes = markdown_report.encode('utf-8')
                st.download_button(
                    label="📥 Download Laporan (.md)",
                    data=md_bytes,
                    file_name=f"LAPORAN_ANALISIS_{excel_analysis_filename.replace('.xlsx','.md').replace('.xls','.md')}",
                    mime='text/markdown',
                    use_container_width=True,
                    key="download_md_btn_existing"
                )

            st.markdown("---")
            st.info("💡 Hasil analisis tersimpan. Klik tombol di bawah hanya jika ingin menganalisis ulang dengan instruksi berbeda.")
            if st.button("🔄 Analisis Ulang (Reset Hasil)", type="secondary", use_container_width=True):
                keys_to_clear = [
                    'excel_analysis_done', 'analyzed_sheets',
                    'excel_analysis_result', 'excel_analysis_filename',
                    'excel_analysis_markdown', 'excel_total_rows'
                ]
                for key in keys_to_clear:
                    if key in st.session_state:
                        del st.session_state[key]
                st.success("✅ Hasil analisis telah direset.")
                st.rerun()
            st.success(f"✅ Analisis Excel mendalam selesai! Total {total_rows_processed} baris.")

        else:
            # ============================================
            # BAGIAN 6: TOMBOL MULAI ANALISIS
            # ============================================
            if st.button("🤖 MULAI ANALISIS AI", type="primary", use_container_width=True):
                if not main_instruction or main_instruction.strip() == "":
                    st.error("⚠️ Instruksi Analisis AI tidak boleh kosong!")
                    st.rerun()

                selected_provider = None
                provider_error = None
                if "Gemini" in provider_name:
                    if not st.session_state.get('gemini_ready', False):
                        provider_error = "❌ Setup Gemini terlebih dahulu di Tab 1"
                    else:
                        selected_provider = "Gemini"
                elif "OpenAI" in provider_name:
                    if not st.session_state.get('openai_ready', False):
                        provider_error = "❌ Test koneksi OpenAI terlebih dahulu di Tab 1"
                    else:
                        selected_provider = "OpenAI"
                elif "Grok" in provider_name:
                    if not st.session_state.get('grok_ready', False):
                        provider_error = "❌ Test Grok terlebih dahulu di Tab 1"
                    else:
                        selected_provider = "Grok"
                elif "HuggingFace" in provider_name:
                    if not st.session_state.get('hf_ready', False):
                        provider_error = "❌ Test HuggingFace terlebih dahulu di Tab 1"
                    else:
                        selected_provider = "HuggingFace"
                else:
                    if not st.session_state.get('or_ready', False):
                        provider_error = "❌ Test OpenRouter terlebih dahulu di Tab 1"
                    else:
                        selected_provider = "OpenRouter"

                if provider_error:
                    st.error(provider_error)
                    st.rerun()

                try:
                    with st.spinner(f"🤖 AI ({selected_provider}) sedang menganalisis..."):
                        final_results_df = pd.DataFrame()
                        analysis_report = ""
                        is_tabular_reference = "Referensi" in tabular_handling

                        tabular_context_str = ""
                        if source_df is not None and not source_df.empty:
                            max_rows_context = 100
                            if len(source_df) > max_rows_context:
                                tabular_context_str = source_df.head(max_rows_context).to_csv(index=False)
                                tabular_context_str += f"\n\n... (dan {len(source_df) - max_rows_context} baris lainnya)"
                            else:
                                tabular_context_str = source_df.to_csv(index=False)
                            tabular_context_str = "\n\n### 📊 KONTEKS DATA REFERENSI (Tabular):\n" + _FENCE + "csv\n" + tabular_context_str + "\n" + _FENCE + "\n"

                        if doc_files:
                            if selected_provider == "Gemini":
                                st.markdown("#### 🖼️ Analisis Multimodal Mendalam (Semua File Sekaligus)")
                                st.caption("AI akan menganalisis semua file secara bersamaan untuk cross-referencing")
                                multimodal_prompt = f"""Anda adalah AI analisis data tingkat lanjut dengan kemampuan reasoning mendalam.

INSTRUKSI UTAMA:
{main_instruction}
{tabular_context_str}
KONTEKS ANALISIS:
Jumlah file yang dianalisis: {len(doc_files)} file
Mode analisis: {analysis_mode}
Kedalaman reasoning: {reasoning_depth}

LANGKAH-LANGKAH ANALISIS YANG HARUS DILAKUKAN:
1. PEMAHAMAN KONTEKS: Identifikasi jenis setiap file dan hubungan antar file.
2. EKSTRAKSI DATA: Catat nilai-nilai kunci, angka, persentase, dan informasi kritis.
3. CROSS-REFERENCING: Bandingkan data antar file untuk menemukan konsistensi atau ketidaksesuaian.
4. ANALISIS MENDALAM: Temukan anomali, outlier, atau kesalahan potensial (typo, salah satuan).
5. KESIMPULAN & REKOMENDASI: Rangkum temuan utama dan berikan rekomendasi tindakan.

FORMAT OUTPUT:
Sajikan hasil dalam format Markdown yang terstruktur (Heading, Bullet points, Tabel jika relevan). Gunakan bahasa Indonesia yang formal dan profesional. JANGAN membuat asumsi yang tidak didukung data."""
                                max_retries = 3
                                retry_delay = 5
                                multimodal_result_text = ""
                                for attempt in range(max_retries):
                                    try:
                                        client = st.session_state['gemini_client']
                                        model = st.session_state['gemini_model_name']
                                        contents = [multimodal_prompt]
                                        for file_info in doc_files:
                                            part = genai_types.Part.from_bytes(
                                                data=file_info['bytes'],
                                                mime_type=file_info['mime']
                                            )
                                            contents.append(part)
                                        config = genai_types.GenerateContentConfig(
                                            temperature=0.2,
                                            max_output_tokens=16384,
                                            response_mime_type="text/plain"
                                        )
                                        with st.spinner(f"🧠 AI sedang melakukan reasoning mendalam... (Percobaan {attempt + 1}/{max_retries})"):
                                            response = client.models.generate_content(
                                                model=model,
                                                contents=contents,
                                                config=config
                                            )
                                            multimodal_result_text = response.text or ""
                                            if multimodal_result_text:
                                                break
                                    except Exception as e:
                                        error_msg = str(e)
                                        if '503' in error_msg or 'UNAVAILABLE' in error_msg or 'RESOURCE_EXHAUSTED' in error_msg:
                                            if attempt < max_retries - 1:
                                                st.warning(f"⚠️ Rate limit terdeteksi, mencoba ulang dalam {retry_delay} detik...")
                                                time.sleep(retry_delay)
                                            else:
                                                st.error(f"❌ Gagal setelah {max_retries} percobaan karena batas penggunaan (Rate Limit).")
                                        else:
                                            st.error(f"❌ Error analisis multimodal: {error_msg[:300]}")
                                            break
                                if multimodal_result_text:
                                    analysis_report = multimodal_result_text
                                    st.session_state['analysis_report'] = analysis_report
                                    st.session_state['last_analysis_type'] = 'multimodal'
                                    st.success(f"✅ Analisis multimodal selesai! ({len(analysis_report)} karakter)")
                            else:
                                st.markdown("#### 🖼️ Memproses Dokumen & Gambar (Satu per Satu)...")
                                doc_results = []
                                progress_bar_doc = st.progress(0)
                                for idx, file_info in enumerate(doc_files):
                                    prompt = f"""Anda adalah asisten analisis data cerdas.
INSTRUKSI: {main_instruction}
{tabular_context_str}
ANALISIS FILE: {file_info['name']}
FORMAT OUTPUT: JSON valid atau narasi terstruktur sesuai instruksi."""
                                    res = None
                                    max_retries = 3
                                    for attempt in range(max_retries):
                                        try:
                                            if selected_provider == "OpenAI":
                                                res = analyze_file_with_openai(
                                                    st.session_state['openai_key'], prompt,
                                                    file_info['bytes'], file_info['mime'],
                                                    model_name=st.session_state.get('openai_model_name')
                                                )
                                            elif selected_provider == "Grok":
                                                res = analyze_file_with_grok(st.session_state['grok_key'], prompt, file_info['bytes'], file_info['mime'])
                                            elif selected_provider == "OpenRouter":
                                                res = analyze_file_with_openrouter(st.session_state['or_key'], prompt, file_info['bytes'], file_info['mime'])
                                            else:
                                                res = {"status": "ERROR", "alasan": "Provider ini belum mendukung analisis file gambar/PDF secara langsung."}
                                            if res and not (isinstance(res, dict) and res.get('status') == 'ERROR' and '503' in str(res.get('alasan', ''))):
                                                break
                                            if isinstance(res, dict) and '503' in str(res.get('alasan', '')):
                                                if attempt < max_retries - 1: time.sleep(5)
                                        except Exception as e:
                                            res = {"status": "ERROR", "alasan": f"Exception: {str(e)[:200]}"}
                                            if attempt < max_retries - 1: time.sleep(5)
                                    safe_result_dict = {"nama_file": file_info['name'], "tipe_file": file_info['mime']}
                                    if isinstance(res, dict):
                                        for k, v in res.items():
                                            key_name = k
                                            counter = 1
                                            while key_name in safe_result_dict:
                                                key_name = f"{k}_{counter}"; counter += 1
                                            safe_result_dict[key_name] = v
                                    elif res is not None:
                                        safe_result_dict['ai_result'] = str(res)
                                    doc_results.append(safe_result_dict)
                                    progress_bar_doc.progress((idx + 1) / len(doc_files))
                                    time.sleep(st.session_state.get('delay', 0.5))
                                if doc_results:
                                    final_results_df = pd.DataFrame(doc_results)
                                    st.session_state['results_df'] = final_results_df
                        else:
                            if is_tabular_reference:
                                st.markdown("#### 📊 Menganalisis Data sebagai Konteks/Referensi...")
                                text_prompt = f"""Anda adalah AI analisis data tingkat lanjut.
INSTRUKSI UTAMA:
{main_instruction}
{tabular_context_str}
TUGAS: Lakukan analisis berdasarkan instruksi dan konteks data referensi di atas.
OUTPUT: Berikan hasil analisis yang akurat dan terstruktur (Markdown)."""
                                ai_result = None
                                if selected_provider == "Gemini":
                                    use_new = st.session_state.get('gemini_use_new', True)
                                    if use_new:
                                        client = st.session_state['gemini_client']
                                        model = st.session_state['gemini_model_name']
                                        config = genai_types.GenerateContentConfig(
                                            temperature=0.3, max_output_tokens=8192, response_mime_type="text/plain"
                                        )
                                        try:
                                            response = client.models.generate_content(model=model, contents=text_prompt, config=config)
                                            raw = response.text or ""
                                            ai_result = {"ai_result": raw}
                                        except Exception as e:
                                            ai_result = {"status": "ERROR", "alasan": str(e)[:200]}
                                    else:
                                        ai_result = {"status": "ERROR", "alasan": "Library lama tidak didukung"}
                                elif selected_provider == "OpenAI":
                                    ai_result = analyze_with_openai(
                                        st.session_state['openai_key'], text_prompt,
                                        model_name=st.session_state.get('openai_model_name')
                                    )
                                elif selected_provider == "Grok":
                                    res = analyze_with_grok(st.session_state['grok_key'], text_prompt)
                                    ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                elif selected_provider == "HuggingFace":
                                    hf_model = st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
                                    res = analyze_with_huggingface(st.session_state['hf_key'], text_prompt, model_name=hf_model)
                                    ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                else:
                                    res = analyze_with_openrouter(st.session_state['or_key'], text_prompt)
                                    ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                if ai_result and isinstance(ai_result, dict) and ai_result.get('status') != 'ERROR':
                                    analysis_report = ai_result.get('ai_analysis', ai_result.get('ai_result', str(ai_result)))
                                    st.markdown("---")
                                    st.markdown("## 📋 Hasil Analisis AI")
                                    st.markdown(analysis_report)
                                    st.session_state['analysis_report_md'] = analysis_report
                                    st.success("✅ Analisis AI selesai!")
                                else:
                                    st.error(f"❌ Gagal analisis: {ai_result}")
                            else:
                                if source_df is not None:
                                    st.markdown("#### 📊 Memproses Data...")
                                    excel_sheets = st.session_state.get('excel_sheets', None)
                                    excel_file_name = st.session_state.get('excel_file_name', None)
                                    is_excel_file = (excel_sheets is not None and len(excel_sheets) > 0)
                                    if is_excel_file:
                                        analyze_all_sheets = st.session_state.get('analyze_all_sheets', False)
                                        selected_sheet_name = st.session_state.get('selected_sheet', None)
                                        if analyze_all_sheets and len(excel_sheets) > 1:
                                            sheets_to_process = excel_sheets
                                            st.info(f"🔄 Mode: Menganalisis **{len(sheets_to_process)} sheet** secara berurutan...")
                                        else:
                                            if selected_sheet_name and selected_sheet_name in excel_sheets:
                                                sheets_to_process = {selected_sheet_name: excel_sheets[selected_sheet_name]}
                                            else:
                                                first_key = list(excel_sheets.keys())[0]
                                                sheets_to_process = {first_key: excel_sheets[first_key]}
                                            st.info(f"🎯 Mode: Menganalisis sheet '**{list(sheets_to_process.keys())[0]}**' saja (sesuai pilihan di Tab 2).")
                                        analyzed_sheets = {}
                                        markdown_report_parts = []
                                        markdown_report_parts.append(f"# 📋 Laporan Analisis Mendalam\n")
                                        markdown_report_parts.append(f"**File:** `{excel_file_name}`\n")
                                        markdown_report_parts.append(f"**Jumlah Sheet Diproses:** {len(sheets_to_process)}\n")
                                        markdown_report_parts.append(f"**Instruksi:** {main_instruction}\n")
                                        markdown_report_parts.append("---\n")
                                        total_rows_processed = 0
                                        for sheet_name, current_df in sheets_to_process.items():
                                            st.markdown(f"**📄 Memproses sheet: `{sheet_name}`** ({len(current_df)} baris × {len(current_df.columns)} kolom)")
                                            result_df = current_df.copy()
                                            if 'AI_Analysis' not in result_df.columns:
                                                result_df['AI_Analysis'] = ''
                                            if 'Review_Notes' not in result_df.columns:
                                                result_df['Review_Notes'] = ''
                                            process_count = len(current_df) if max_records == 0 else min(int(max_records), len(current_df))
                                            ai_cache = {}
                                            progress_bar = st.progress(0)
                                            progress_text = st.empty()
                                            sheet_md_parts = []
                                            sheet_md_parts.append(f"\n## 📄 Sheet: `{sheet_name}`\n")
                                            sheet_md_parts.append(f"*Total baris: {len(current_df)}, Diproses: {process_count}*\n")
                                            for idx in range(process_count):
                                                row = current_df.iloc[idx]
                                                record_info = {}
                                                for col in current_df.columns:
                                                    val = row[col]
                                                    if pd.isna(val): record_info[col] = None
                                                    elif hasattr(val, 'item'): record_info[col] = val.item()
                                                    else: record_info[col] = val
                                                record_info['_nama_sheet'] = sheet_name
                                                record_info['_baris_ke'] = idx + 1
                                                cache_key = f"{sheet_name}_{str(record_info)}"
                                                if st.session_state.get('use_cache', True) and cache_key in ai_cache:
                                                    ai_result = ai_cache[cache_key]
                                                else:
                                                    prompt = f"""Anda adalah AI analisis data tingkat lanjut dengan kemampuan fact-checking dan review mendalam.

INSTRUKSI UTAMA:
{main_instruction}

DATA YANG DIPROSES:
Sheet: {sheet_name}
Baris ke-{idx + 1} dari {process_count}
Data: {json.dumps(record_info, ensure_ascii=False, indent=2)}

TUGAS ANDA:
Lakukan analisis mendalam terhadap data baris ini sesuai instruksi di atas.
Berikan catatan review/fact-checking yang spesifik untuk baris ini.
JANGAN mengulang isian yang sudah ada di data asli. Hanya lengkapi/koreksi jika diperlukan.

Berikan output dalam format JSON dengan kunci: "ai_analysis" (analisis mendalam) dan "review_notes" (catatan review singkat).

FORMAT OUTPUT JSON:
{{
  "ai_analysis": "Analisis mendalam dalam 2-3 kalimat...",
  "review_notes": "Catatan review singkat atau koreksi..."
}}"""
                                                    ai_result = None
                                                    if selected_provider == "Gemini":
                                                        use_new = st.session_state.get('gemini_use_new', True)
                                                        if use_new:
                                                            client = st.session_state['gemini_client']
                                                            model = st.session_state['gemini_model_name']
                                                            config = genai_types.GenerateContentConfig(
                                                                temperature=0.2,
                                                                max_output_tokens=4096,
                                                                response_mime_type="application/json"
                                                            )
                                                            try:
                                                                response = client.models.generate_content(
                                                                    model=model, contents=prompt, config=config
                                                                )
                                                                raw = response.text or ""
                                                                parsed = extract_json_from_text(raw)
                                                                ai_result = parsed if parsed else {"ai_analysis": raw, "review_notes": ""}
                                                            except Exception as e:
                                                                ai_result = {"ai_analysis": f"Error: {str(e)[:200]}", "review_notes": ""}
                                                        else:
                                                            ai_result = {"ai_analysis": "Library lama tidak didukung", "review_notes": ""}
                                                    elif selected_provider == "OpenAI":
                                                        ai_result = analyze_with_openai(
                                                            st.session_state['openai_key'], prompt,
                                                            model_name=st.session_state.get('openai_model_name')
                                                        )
                                                    elif selected_provider == "Grok":
                                                        res = analyze_with_grok(st.session_state['grok_key'], prompt)
                                                        ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                                    elif selected_provider == "HuggingFace":
                                                        hf_model = st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
                                                        res = analyze_with_huggingface(st.session_state['hf_key'], prompt, model_name=hf_model)
                                                        ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                                    else:
                                                        res = analyze_with_openrouter(st.session_state['or_key'], prompt)
                                                        ai_result = res if isinstance(res, dict) else {"ai_analysis": str(res), "review_notes": ""}
                                                    if st.session_state.get('use_cache', True):
                                                        ai_cache[cache_key] = ai_result
                                                    if st.session_state.get('delay', 0.5) > 0:
                                                        time.sleep(st.session_state['delay'])
                                                analysis_text = ai_result.get('ai_analysis', '') if isinstance(ai_result, dict) else str(ai_result)
                                                review_text = ai_result.get('review_notes', '') if isinstance(ai_result, dict) else ''
                                                result_df.at[idx, 'AI_Analysis'] = analysis_text
                                                result_df.at[idx, 'Review_Notes'] = review_text
                                                sheet_md_parts.append(f"\n### Baris {idx + 1}\n")
                                                sheet_md_parts.append(f"**Data Asli:**\n")
                                                for col in current_df.columns:
                                                    val = row[col]
                                                    if pd.notna(val) and str(val).strip():
                                                        sheet_md_parts.append(f"- {col}: `{val}`\n")
                                                sheet_md_parts.append(f"\n**🤖 AI Analysis:** {analysis_text}\n")
                                                if review_text:
                                                    sheet_md_parts.append(f"**📝 Review Notes:** {review_text}\n")
                                                sheet_md_parts.append("---\n")
                                                total_rows_processed += 1
                                                if (idx + 1) % 10 == 0 or idx == process_count - 1:
                                                    progress_bar.progress((idx + 1) / process_count)
                                                    progress_text.text(f"[{sheet_name}] Memproses {idx + 1} dari {process_count}...")
                                            analyzed_sheets[sheet_name] = result_df
                                            markdown_report_parts.extend(sheet_md_parts)
                                            st.success(f"✅ Sheet `{sheet_name}` selesai diproses!")
                                        output_excel = io.BytesIO()
                                        with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
                                            for sheet_name, df in analyzed_sheets.items():
                                                safe_sheet_name = safe_excel_sheet_name(sheet_name)
                                                df.to_excel(writer, index=False, sheet_name=safe_sheet_name)
                                        excel_result_bytes = output_excel.getvalue()
                                        if excel_file_name and '.' in str(excel_file_name):
                                            excel_analysis_filename = f"ANALISIS_{excel_file_name}"
                                        else:
                                            excel_analysis_filename = "ANALISIS_Multi-File.xlsx"
                                        markdown_report = "\n".join(markdown_report_parts)
                                        st.session_state['excel_analysis_done'] = True
                                        st.session_state['analyzed_sheets'] = analyzed_sheets
                                        st.session_state['excel_analysis_result'] = excel_result_bytes
                                        st.session_state['excel_analysis_filename'] = excel_analysis_filename
                                        st.session_state['excel_analysis_markdown'] = markdown_report
                                        st.session_state['excel_total_rows'] = total_rows_processed
                                        st.session_state['excel_file_name'] = excel_file_name
                                        first_analyzed_sheet = list(analyzed_sheets.keys())[0]
                                        st.session_state['results_df'] = analyzed_sheets[first_analyzed_sheet]
                                        st.success(f"✅ Analisis Excel mendalam selesai! Total {total_rows_processed} baris dari {len(sheets_to_process)} sheet.")
                                        st.rerun()
                                    else:
                                        process_count = len(source_df) if max_records == 0 else int(max_records)
                                        results_list = []
                                        ai_cache = {}
                                        progress_bar = st.progress(0)
                                        progress_text = st.empty()
                                        for idx in range(process_count):
                                            row = source_df.iloc[idx]
                                            record_info = {}
                                            for col in source_df.columns:
                                                val = row[col]
                                                if pd.isna(val): record_info[col] = None
                                                elif hasattr(val, 'item'): record_info[col] = val.item()
                                                else: record_info[col] = val
                                            cache_key = str(record_info)
                                            if st.session_state.get('use_cache', True) and cache_key in ai_cache:
                                                ai_result = ai_cache[cache_key]
                                            else:
                                                prompt = f"""Anda adalah AI analisis data tingkat lanjut.
INSTRUKSI:
{main_instruction}
DATA YANG DIPROSES (Baris {idx + 1}):
{json.dumps(record_info, ensure_ascii=False, indent=2)}
LANGKAH ANALISIS:
1. Pahami konteks data
2. Lakukan analisis sesuai instruksi
3. Berikan hasil dalam format yang diminta
OUTPUT: Berikan hasil analisis yang akurat dan terstruktur."""
                                                ai_result = None
                                                if selected_provider == "Gemini":
                                                    use_new = st.session_state.get('gemini_use_new', True)
                                                    if use_new:
                                                        client = st.session_state['gemini_client']
                                                        model = st.session_state['gemini_model_name']
                                                        if "JSON" in output_format or output_format == "🔄 Otomatis":
                                                            config = genai_types.GenerateContentConfig(
                                                                temperature=0.3, max_output_tokens=4096, response_mime_type="application/json"
                                                            )
                                                        else:
                                                            config = genai_types.GenerateContentConfig(
                                                                temperature=0.3, max_output_tokens=4096, response_mime_type="text/plain"
                                                            )
                                                        try:
                                                            response = client.models.generate_content(model=model, contents=prompt, config=config)
                                                            raw = response.text or ""
                                                            if "JSON" in output_format:
                                                                parsed = extract_json_from_text(raw)
                                                                ai_result = parsed if parsed else {"ai_result": raw}
                                                            else:
                                                                ai_result = {"ai_result": raw}
                                                        except Exception as e:
                                                            ai_result = {"status": "ERROR", "alasan": str(e)[:200]}
                                                    else:
                                                        ai_result = {"status": "ERROR", "alasan": "Library lama tidak didukung"}
                                                elif selected_provider == "OpenAI":
                                                    ai_result = analyze_with_openai(
                                                        st.session_state['openai_key'], prompt,
                                                        model_name=st.session_state.get('openai_model_name')
                                                    )
                                                elif selected_provider == "Grok":
                                                    ai_result = analyze_with_grok(st.session_state['grok_key'], prompt)
                                                elif selected_provider == "HuggingFace":
                                                    hf_model = st.session_state.get('hf_model_name', 'mistralai/Mistral-7B-Instruct-v0.3')
                                                    ai_result = analyze_with_huggingface(st.session_state['hf_key'], prompt, model_name=hf_model)
                                                else:
                                                    ai_result = analyze_with_openrouter(st.session_state['or_key'], prompt)
                                                if st.session_state.get('use_cache', True):
                                                    ai_cache[cache_key] = ai_result
                                                if st.session_state.get('delay', 0.5) > 0:
                                                    time.sleep(st.session_state['delay'])
                                            result_dict = {}
                                            for col in source_df.columns:
                                                val = row[col]
                                                try:
                                                    if pd.isna(val): result_dict[col] = ''
                                                    elif hasattr(val, 'item'): result_dict[col] = val.item()
                                                    else: result_dict[col] = val
                                                except: result_dict[col] = str(val) if val is not None else ''
                                            if isinstance(ai_result, dict):
                                                for k, v in ai_result.items():
                                                    result_dict[k] = v
                                            else:
                                                result_dict['ai_result'] = str(ai_result)
                                            results_list.append(result_dict)
                                            if (idx + 1) % 10 == 0 or idx == process_count - 1:
                                                progress_bar.progress((idx + 1) / process_count)
                                                progress_text.text(f"Memproses {idx + 1} dari {process_count}...")
                                        tabular_df = create_safe_results_df(results_list, source_df.columns)
                                        if not tabular_df.empty:
                                            final_results_df = tabular_df

                        if analysis_report:
                            st.markdown("---")
                            st.markdown("## 📋 Hasil Analisis AI")
                            st.markdown(analysis_report)
                            st.session_state['analysis_report_md'] = analysis_report
                            mermaid_count = render_mermaid_diagrams(analysis_report, container_label="Diagram Visualisasi (Mermaid.js)")
                            if mermaid_count > 0:
                                st.success(f"✅ Berhasil merender **{mermaid_count}** diagram Mermaid dari hasil analisis.")
                        if not final_results_df.empty:
                            st.markdown("---")
                            st.markdown("### 📊 Hasil Analisis Tabular")
                            st.dataframe(final_results_df.head(20), use_container_width=True)
                            st.session_state['results_df'] = final_results_df
                        if not analysis_report and final_results_df.empty:
                            st.warning("⚠️ Tidak ada data yang berhasil diproses. Periksa koneksi atau format data.")
                        else:
                            st.success("✅ Analisis AI selesai!")
                except Exception as e:
                    st.error(f"❌ Error saat proses analisis: {e}")
                    import traceback
                    st.code(traceback.format_exc())

# ============================================
# TAB 4: DOWNLOAD HASIL (TIDAK DIUBAH)
# ============================================
with tab4:
    st.subheader("Download Hasil Analisis AI")
    if 'results_df' not in st.session_state or st.session_state['results_df'].empty:
        st.info("📊 Belum ada hasil. Lakukan analisis di Tab 3")
    else:
        results_df = st.session_state['results_df']
        st.markdown(f"Total record/file: {len(results_df)}")
        try:
            st.dataframe(results_df, use_container_width=True, height=500)
            st.markdown("---")
            dl_col1, dl_col2 = st.columns(2)
            with dl_col1:
                try:
                    csv_data = results_df.to_csv(index=False, encoding='utf-8-sig').encode('utf-8')
                    st.download_button(label="📥 Download CSV", data=csv_data, file_name='hasil_analisis_ai.csv', mime='text/csv', use_container_width=True)
                except Exception as e: st.error(f"Error prepare CSV: {e}")
            with dl_col2:
                try:
                    output = io.BytesIO()
                    with pd.ExcelWriter(output, engine='openpyxl') as writer:
                        results_df.to_excel(writer, index=False, sheet_name='Hasil AI')
                    st.download_button(label="📥 Download Excel", data=output.getvalue(), file_name='hasil_analisis_ai.xlsx', mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', use_container_width=True)
                except Exception as e: st.error(f"Error prepare Excel: {e}")
        except Exception as e:
            st.error(f"❌ Error di Tab Download: {e}")
            import traceback
            st.code(traceback.format_exc())

# ============================================
# FOOTER
# ============================================
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; font-size: 12px;'>
<p>🤖 DataCheck AI - Universal Analyzer (Gemini, Grok, HuggingFace, OpenRouter)</p>
<p>Analisis Data Serbaguna dengan Kecerdasan Buatan (Mendukung Tabular, PDF, dan Gambar)</p>
</div>
""", unsafe_allow_html=True)