"""
Streamlit Front-End for SDR Assistant Flow (ES)
-----------------------------------------------
UI para:
1) Cargar o agregar leads
2) Analizar leads (incremental o completo)
3) Generar emails personalizados (incremental o completo, en español)
4) Revisar & descargar resultados (texto)

Ejecutar:
$ streamlit run app.py
"""

from __future__ import annotations

import json
from io import StringIO
from typing import Dict, List, Any

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components  # para snippets HTML/JS

# ---- Backend imports -------------------------------------------------------
from src.sdr_assistant_flow.crews.analyze_customer_profile_crew.analyze_customer_profile_crew import (
    AnalyzeCustomerProfileCrew,
)
from src.sdr_assistant_flow.crews.draft_cold_email_crew.draft_cold_email_crew import (
    DraftColdEmailCrew,
)
from src.sdr_assistant_flow.lead_types import LeadReadinessResult

# ---------------------------------------------------------------------------
# Page Config ----------------------------------------------------------------
st.set_page_config(page_title="SDR Assistant", page_icon="✉️", layout="wide")

# ---- CSS -------------------------------------------------------------------
st.markdown(
    """
    <style>
        :root { --primary-color: #0F4C81; --secondary-color: #FF6F61; --card-bg: #FFFFFF; }
        html, body, [class*="st-"] {
            font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, "Helvetica Neue", Arial;
        }
        .stButton>button {
            background: var(--primary-color); color: #fff; border: none;
            padding: .5rem 1.25rem; border-radius: 8px;
        }
        .stButton>button:hover { background: var(--secondary-color); transition: background .2s ease; }
        .card { padding: 1rem; border-radius: 12px; background: var(--card-bg);
                box-shadow: 0 4px 8px rgba(0,0,0,.05); margin-bottom: 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---- JS anti-autocomplete (robusto) ----------------------------------------
components.html(
    """
    <script>
      (function(){
        const randSeed = Math.random().toString(36).slice(2);
        const tweak = (el) => {
          if (!el || el.dataset.__noAutoFill) return;
          el.dataset.__noAutoFill = "1";

          // Atributos que desactivan heurísticas de autocompletado
          try {
            el.setAttribute('autocomplete', 'off');
            el.setAttribute('autocorrect', 'off');
            el.setAttribute('autocapitalize', 'none');
            el.setAttribute('spellcheck', 'false');
            el.setAttribute('aria-autocomplete', 'none');
          } catch (e) {}

          // Cambiar name y id para que el navegador no los reconozca
          try {
            const now = Date.now().toString(36);
            el.name = (el.name || 'field') + '_' + randSeed + '_' + now;
            el.id   = (el.id   || 'id')    + '_' + randSeed + '_' + now;
          } catch (e) {}

          // Truco: readonly hasta enfocarlo -> reduce sugerencias
          try {
            el.setAttribute('readonly', 'readonly');
            el.addEventListener('focus', () => {
              setTimeout(() => el.removeAttribute('readonly'), 60);
            }, { once: true });
          } catch (e) {}
        };

        const scan = () => {
          document.querySelectorAll('input, textarea').forEach(tweak);
        };

        // Observa cambios en todo el documento (Streamlit re-renderiza)
        const obs = new MutationObserver(() => scan());
        obs.observe(document.documentElement, { childList: true, subtree: true });

        // Escaneos iniciales/periódicos defensivos
        setTimeout(scan, 0);
        setTimeout(scan, 150);
        setInterval(scan, 750);
      })();
    </script>
    """,
    height=0,
)

# ---------------------------------------------------------------------------
# Session State --------------------------------------------------------------
if "leads" not in st.session_state:
    st.session_state.leads: List[Dict] = []
if "analysis" not in st.session_state:
    st.session_state.analysis: List[LeadReadinessResult] = []
if "emails" not in st.session_state:
    st.session_state.emails: List[str] = []

# ---------------------------------------------------------------------------
# Helpers --------------------------------------------------------------------
def _crew_language_payload() -> Dict[str, Any]:
    """Banderas redundantes para maximizar la probabilidad de salida en español."""
    return {
        "language": "es",
        "target_language": "es",
        "idioma": "es",
        "idioma_destino": "es",
        "locale": "es-ES",
        "target_locale": "es-ES",
        "language_code": "es",
        "system_hint": (
            "Responde estrictamente en español (variante neutra). "
            "No utilices inglés en ningún caso."
        ),
        "style": "Español claro y profesional; conciso, con viñetas donde aplique.",
    }


def analyse_single_lead(lead_data: Dict) -> LeadReadinessResult:
    """Ejecuta el crew de análisis para un lead (forzando salida en español)."""
    payload = {"lead_data": lead_data, **_crew_language_payload()}
    result = (
        AnalyzeCustomerProfileCrew()
        .crew()
        .kickoff(inputs=payload)
        .pydantic
    )
    return result


def draft_email(lead_result: LeadReadinessResult) -> str:
    """Genera email en español a partir del resultado del análisis."""
    lead_dict = lead_result.model_dump()
    payload = {
        "personal_info": lead_dict["personal_info"],
        "company_info": lead_dict["company_info"],
        "engagement_fit": lead_dict["engagement_fit"],
        **_crew_language_payload(),
    }
    email = (
        DraftColdEmailCrew()
        .crew()
        .kickoff(inputs=payload)
        .raw
    )
    return email


# ---------- Mapeos y formateadores de texto (análisis) ----------------------
KEY_MAP_ES = {
    # personales
    "name": "Nombre",
    "job_title": "Posición",
    "location": "Ubicación",
    "seniority": "Seniority",
    "department": "Departamento",
    "linkedin": "LinkedIn",
    "twitter": "Twitter",
    "website": "Sitio web",
    "phone": "Teléfono",
    "use_case": "Servicio/Producto de interés",
    # empresa
    "company_name": "Empresa",
    "name_company": "Empresa",
    "industry": "Industria",
    "sector": "Sector",
    "size": "Tamaño",
    "hq": "Sede",
    "headquarters": "Sede",
    "founded": "Fundación",
    "website_company": "Sitio web",
    # engagement/readiness
    "score": "Puntaje de preparación",
    "reasoning": "Fundamento del puntaje",
    "explanation": "Fundamento del puntaje",
    "summary": "Resumen",
    "fit_summary": "Resumen",
    "fit_reasoning": "Resumen",
    "signals": "Señales",
    "triggers": "Disparadores",
    "pain_points": "Puntos de dolor",
    "pains": "Puntos de dolor",
    "opportunities": "Oportunidades",
    "risks": "Riesgos",
    "recommended_channels": "Canales recomendados",
    "likely_objections": "Objeciones probables",
    "conversation_starters": "Arrancadores de conversación",
    "sources": "Fuentes",
    "readiness score": "Puntaje de preparación",
    "alignment notes": "Notas de alineación",
}


def _es_label(key: str) -> str:
    k = key.strip().lower().replace(" ", "_")
    return KEY_MAP_ES.get(k, KEY_MAP_ES.get(key, key.replace("_", " ").capitalize()))


def _fmt_kv(label: str, value: Any) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        return ""
    return f"**{label}:** {value}"


def _fmt_list(label: str, items: Any) -> str:
    if not items:
        return ""
    if isinstance(items, str):
        return _fmt_kv(label, items)
    if isinstance(items, (list, tuple, set)):
        bullets = "\n".join([f"- {str(x)}" for x in items if str(x).strip()])
        if not bullets:
            return ""
        return f"**{label}:**\n{bullets}"
    return _fmt_kv(label, items)


def _flatten_dict_for_bullets_es(d: Dict[str, Any]) -> str:
    """Convierte dicts arbitrarios a viñetas legibles con etiquetas en español."""
    if not isinstance(d, dict) or not d:
        return ""
    lines = []
    for k, v in d.items():
        key_es = _es_label(k)
        if isinstance(v, (list, tuple, set)):
            v = [vi for vi in v if str(vi).strip()]
            if not v:
                continue
            lines.append(f"- {key_es}:")
            for it in v:
                if isinstance(it, dict):
                    inner = _flatten_dict_for_bullets_es(it)
                    if inner:
                        inner = "\n".join([f"  {ln}" for ln in inner.splitlines()])
                        lines.append(inner)
                else:
                    lines.append(f"  - {it}")
        elif isinstance(v, dict):
            inner = _flatten_dict_for_bullets_es(v)
            if inner:
                lines.append(f"- {key_es}:")
                inner = "\n".join([f"  {ln}" for ln in inner.splitlines()])
                lines.append(inner)
        else:
            if str(v).strip():
                lines.append(f"- {key_es}: {v}")
    return "\n".join(lines)


def summarize_analysis_text_full(res: LeadReadinessResult) -> str:
    """
    Resumen rico en español. Cubre perfil del lead, empresa y encaje.
    """
    d = res.model_dump()
    pi = d.get("personal_info", {}) or {}
    ci = d.get("company_info", {}) or {}
    rs = d.get("readiness_score", {}) or {}
    ef = d.get("engagement_fit", {}) or {}

    partes: List[str] = []

    # Encabezados principales
    partes.append(_fmt_kv("Nombre", pi.get("name", "N/A")) or "**Nombre:** N/A")
    empresa = ci.get("company_name") or ci.get("name") or "N/A"
    partes.append(_fmt_kv("Empresa", empresa) or "**Empresa:** N/A")
    partes.append(_fmt_kv("Posición", pi.get("job_title", "N/A")) or "**Posición:** N/A")

    # Perfil del lead (todo lo que no sea duplicado)
    perfil_lead = {k: v for k, v in pi.items() if k not in {"name", "job_title"} and v}
    if perfil_lead:
        partes.append("**Perfil del lead:**\n" + _flatten_dict_for_bullets_es(perfil_lead))

    # Datos de la empresa
    empresa_extras = {k: v for k, v in ci.items() if k not in {"company_name", "name"} and v}
    if empresa_extras:
        partes.append("**Datos de la empresa:**\n" + _flatten_dict_for_bullets_es(empresa_extras))

    # Readiness
    score = rs.get("score")
    if score is not None:
        partes.append(f"**Puntaje de Preparación (Readiness):** {score}/100")
    if rs.get("reasoning") or rs.get("explanation"):
        partes.append(_fmt_kv("Fundamento del puntaje", rs.get("reasoning") or rs.get("explanation")))

    # Engagement fit
    if ef:
        resumen = ef.get("summary") or ef.get("fit_summary") or ef.get("fit_reasoning")
        if resumen:
            partes.append(f"**Resumen:** {resumen}")

        partes.append(_fmt_list("Señales", ef.get("signals") or ef.get("triggers")))
        partes.append(_fmt_list("Puntos de dolor", ef.get("pain_points") or ef.get("pains")))
        partes.append(_fmt_list("Oportunidades", ef.get("opportunities")))
        partes.append(_fmt_list("Riesgos", ef.get("risks")))
        partes.append(_fmt_list("Canales recomendados", ef.get("recommended_channels")))
        partes.append(_fmt_list("Objeciones probables", ef.get("likely_objections")))
        partes.append(_fmt_list("Arrancadores de conversación", ef.get("conversation_starters")))
        # Fuentes / links
        fuentes = ef.get("sources") or ci.get("sources") or pi.get("sources")
        if fuentes:
            partes.append(_fmt_list("Fuentes", fuentes))

        # extras no cubiertos
        leftovers = {}
        for k, v in ef.items():
            if k in {
                "summary", "fit_summary", "fit_reasoning", "signals", "triggers",
                "pain_points", "pains", "opportunities", "risks",
                "recommended_channels", "likely_objections",
                "conversation_starters", "sources"
            }:
                continue
            leftovers[k] = v
        extra_block = _flatten_dict_for_bullets_es(leftovers)
        if extra_block:
            partes.append("**Detalles adicionales de encaje (engagement fit):**\n" + extra_block)

    partes = [p for p in partes if p]
    return "\n\n".join(partes) if partes else "No hay información disponible."


def normalize_csv_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Acepta columnas alternativas y las mapea a:
    name, job_title, company, email, use_case
    """
    col_map = {c: c for c in df.columns}
    lower = {c.lower().strip(): c for c in df.columns}

    # name
    for key in ["nombre", "name"]:
        if key in lower: col_map[lower[key]] = "name"
    # job_title (Posición Empresa)
    for key in ["posicion_empresa", "posición empresa", "titulo_profesional", "título profesional",
                "job title", "position", "title", "cargo"]:
        if key in lower: col_map[lower[key]] = "job_title"
    # company
    for key in ["empresa", "company", "company_name", "compañia", "compania"]:
        if key in lower: col_map[lower[key]] = "company"
    # email
    for key in ["email", "e-mail", "correo", "mail"]:
        if key in lower: col_map[lower[key]] = "email"
    # use_case (Servicio/Producto)
    for key in ["servicio/producto", "servicio_producto", "servicio", "producto", "use case", "use-case", "interes"]:
        if key in lower: col_map[lower[key]] = "use_case"

    return df.rename(columns=col_map)

# ---------------------------------------------------------------------------
# Sidebar Navigation ---------------------------------------------------------
menu_choice = st.sidebar.radio(
    "Navegación",
    ("📥 Cargar Leads", "🔍 Analizar Leads", "✉️ Generar Emails", "📊 Resultados"),
)

st.sidebar.markdown("---")
st.sidebar.write("### Estado actual")
st.sidebar.write(f"Leads: {len(st.session_state.leads)}")
st.sidebar.write(f"Analizados: {len(st.session_state.analysis)}")
st.sidebar.write(f"Emails: {len(st.session_state.emails)}")

# ---------------------------------------------------------------------------
# 1) Cargar Leads ------------------------------------------------------------
if menu_choice == "📥 Cargar Leads":
    st.title("📥 Carga de Leads")

    tab_manual, tab_csv = st.tabs(["Carga Manual", "Subir CSV"])

    with tab_manual:
        st.subheader("Agregar Lead Manualmente")
        with st.form("lead_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Nombre", value="", autocomplete="off")
                job_title = st.text_input("Posición Empresa", value="", autocomplete="off")
                company = st.text_input("Empresa", value="", autocomplete="off")
            with c2:
                # Cambiamos el label para no activar heurísticas por "Email"
                email = st.text_input("Correo electrónico", value="", autocomplete="off")
                use_case = st.text_area("Servicio/Producto", value="")  # JS lo desactiva
            submitted = st.form_submit_button("Añadir Lead")

        if submitted:
            if not (name and job_title and company and email):
                st.warning("Completa todos los campos obligatorios.")
            else:
                st.session_state.leads.append(
                    {
                        "lead_data": {
                            "name": name,
                            "job_title": job_title,
                            "company": company,
                            "email": email,
                            "use_case": use_case,
                        }
                    }
                )
                st.success(f"Lead '{name}' añadido correctamente.")

    with tab_csv:
        st.subheader("Subir Leads desde CSV")
        csv_file = st.file_uploader("Elige un archivo CSV", type=["csv"])
        if csv_file is not None:
            try:
                df = pd.read_csv(csv_file)
                df = normalize_csv_columns(df)
                expected = {"name", "job_title", "company", "email", "use_case"}
                if not expected.issubset(set(df.columns)):
                    st.error(
                        "El CSV debe contener columnas mapeables a: "
                        + ", ".join(sorted(expected))
                    )
                else:
                    for _, row in df.iterrows():
                        st.session_state.leads.append(
                            {"lead_data": row[list(expected)].to_dict()}
                        )
                    st.success("Leads cargados exitosamente.")
            except Exception as e:
                st.error(f"Error al procesar CSV: {e}")

    if st.session_state.leads:
        st.markdown("### Leads actuales")
        st.dataframe(pd.json_normalize(st.session_state.leads), use_container_width=True)

# ---------------------------------------------------------------------------
# 2) Analizar Leads ----------------------------------------------------------
elif menu_choice == "🔍 Analizar Leads":
    st.title("🔍 Análisis de Leads")

    if not st.session_state.leads:
        st.info("No hay leads para analizar. Carga algunos en la sección anterior.")
    else:
        st.write("Leads pendientes / existentes:")
        st.dataframe(pd.json_normalize(st.session_state.leads), height=220, use_container_width=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            run_new = st.button("Analizar solo nuevos", type="primary", use_container_width=True)
        with c2:
            run_all = st.button("Re-analizar todo", use_container_width=True)
        with c3:
            clear_analysis = st.button("🧹 Limpiar análisis", use_container_width=True)

        if clear_analysis:
            st.session_state.analysis = []
            st.session_state.emails = []  # si limpiamos análisis, invalidamos emails
            st.success("Análisis limpiado.")

        if run_all:
            st.session_state.analysis = []
            run_new = True  # fuerza a procesar todos como nuevos

        if run_new:
            start_idx = len(st.session_state.analysis)
            total = len(st.session_state.leads)
            if start_idx >= total:
                st.info("No hay leads nuevos para analizar.")
            else:
                to_process = st.session_state.leads[start_idx:]
                analysed: List[LeadReadinessResult] = []
                progress = st.progress(0, text="Analizando leads…")
                for i, lead in enumerate(to_process, start=1):
                    with st.spinner(f"Analizando {lead['lead_data']['name']}…"):
                        try:
                            result = analyse_single_lead(lead["lead_data"])
                            analysed.append(result)
                        except Exception as e:
                            st.error(f"Error analizando {lead['lead_data']['name']}: {e}")
                    progress.progress(i / len(to_process))
                st.session_state.analysis.extend(analysed)
                st.success("Análisis completado.")

        if st.session_state.analysis:
            st.markdown("### Resultados de Análisis (resumen)")
            for res in st.session_state.analysis:
                with st.expander(res.personal_info.name):
                    st.markdown(summarize_analysis_text_full(res))

# ---------------------------------------------------------------------------
# 3) Generar Emails ----------------------------------------------------------
elif menu_choice == "✉️ Generar Emails":
    st.title("✉️ Generación de Correos")

    if not st.session_state.analysis:
        st.info("Necesitas analizar leads antes de generar emails.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            gen_new = st.button("Generar emails nuevos", type="primary", use_container_width=True)
        with c2:
            regen_all = st.button("Regenerar todos", use_container_width=True)
        with c3:
            clear_emails = st.button("🧹 Limpiar emails", use_container_width=True)

        if clear_emails:
            st.session_state.emails = []
            st.success("Emails limpiados.")

        if regen_all:
            st.session_state.emails = []
            gen_new = True

        if gen_new:
            start_idx = len(st.session_state.emails)
            total = len(st.session_state.analysis)
            if start_idx >= total:
                st.info("No hay análisis nuevos para generar emails.")
            else:
                to_process = st.session_state.analysis[start_idx:]
                emails: List[str] = []
                progress = st.progress(0, text="Generando emails…")
                for i, res in enumerate(to_process, start=1):
                    with st.spinner(f"Generando email para {res.personal_info.name}…"):
                        try:
                            email = draft_email(res)
                            emails.append(email)
                        except Exception as e:
                            st.error(f"Error generando email: {e}")
                    progress.progress(i / len(to_process))
                st.session_state.emails.extend(emails)
                st.success("Emails generados.")

        if st.session_state.emails:
            st.markdown("### Emails Generados")
            for email, res in zip(st.session_state.emails, st.session_state.analysis):
                with st.expander(f"Email para {res.personal_info.name}"):
                    st.code(email, language="markdown")

# ---------------------------------------------------------------------------
# 4) Resultados --------------------------------------------------------------
else:  # "📊 Resultados"
    st.title("📊 Resultados Completos")

    if not st.session_state.emails:
        st.info("Una vez generes emails, los verás aquí.")
    else:
        for email, res in zip(st.session_state.emails, st.session_state.analysis):
            st.markdown("---")
            c1, c2 = st.columns([1, 2])
            with c1:
                st.subheader(res.personal_info.name)
                d = res.model_dump()
                company = d.get("company_info", {}).get("company_name") or d.get("company_info", {}).get("name", "N/A")
                score = d.get("readiness_score", {}).get("score", "N/A")
                st.markdown(
                    f"**Empresa**: {company}\n\n"
                    f"**Posición**: {res.personal_info.job_title}\n\n"
                    f"**Puntaje de Preparación:** {score}/100"
                )
            with c2:
                st.code(email, language="markdown")

        # Descargas en texto
        if st.session_state.analysis:
            buffer = StringIO()
            for res in st.session_state.analysis:
                buffer.write(res.personal_info.name + "\n")
                buffer.write(summarize_analysis_text_full(res) + "\n")
                buffer.write("\n" + "-" * 60 + "\n\n")
            st.download_button(
                "Descargar análisis (.txt)",
                data=buffer.getvalue().encode("utf-8"),
                file_name="analisis.txt",
                mime="text/plain",
            )
        if st.session_state.emails:
            st.download_button(
                "Descargar emails (.txt)",
                data="\n\n---\n\n".join(st.session_state.emails).encode("utf-8"),
                file_name="emails.txt",
                mime="text/plain",
            )
