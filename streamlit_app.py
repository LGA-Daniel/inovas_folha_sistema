import os
import streamlit as st
from database import init_db
from services.core import listar_competencias, listar_contratantes, listar_contratos
from views.cadastros import (
    render_contratos_rh,
    render_menu_cadastros,
    render_profissionais,
    render_unidades_contrato,
)
from views.conciliacao import render_conciliacao_rubricas
from views.dashboard import (
    render_competencias,
    render_conciliacao,
    render_dashboard,
    render_home_portal,
    render_relatorios_blocos,
)
from views.financeiro import render_atividades, render_financeiro
from views.folha import render_folha
from views.prestacao import render_prestacao_contas

st.set_page_config(
    page_title="INOVAS PE — Folha & Prestação de Contas",
    page_icon="🏥",
    layout="wide",
)


def _apply_inovas_theme():
    """Aplica o esquema de cores institucional da INOVAS PE (azul-marinho e azul-celeste do logo)."""
    st.markdown(
        """
        <style>
        /* Paleta INOVAS PE: Marinho #002C6C | Azul PE #0078D4 | Celeste #30A0F0 | Gelo #F0F6FC */
        :root {
            --inovas-navy: #002C6C;
            --inovas-navy-dark: #002054;
            --inovas-blue: #0078D4;
            --inovas-sky: #30A0F0;
            --inovas-ice: #F0F6FC;
            --inovas-border: #D6E6F5;
        }

        h1, h2, h3, .stMarkdown h4 {
            color: var(--inovas-navy);
        }

        [data-testid="stSidebar"] {
            background-color: var(--inovas-ice);
            border-right: 1px solid var(--inovas-border);
        }

        [data-testid="stSidebarHeader"] {
            height: auto;
            padding-top: 1rem;
            padding-bottom: 0.75rem;
        }

        [data-testid="stLogo"] {
            height: auto !important;
            max-height: 96px !important;
            width: 100% !important;
            max-width: 230px !important;
            object-fit: contain;
        }

        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {
            color: var(--inovas-navy);
        }

        [data-testid="stSidebarNavLink"][aria-current="page"] {
            background-color: #E1EFFC;
            border-left: 3px solid var(--inovas-blue);
            color: var(--inovas-navy);
            font-weight: 600;
        }

        [data-testid="stMetric"] {
            background-color: #F7FAFE;
            border: 1px solid var(--inovas-border);
            border-left: 4px solid var(--inovas-blue);
            border-radius: 8px;
            padding: 0.75rem 1rem;
        }

        [data-testid="stMetricLabel"] {
            color: #3B5578;
        }

        [data-testid="stMetricValue"] {
            color: var(--inovas-navy);
        }

        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            background-color: var(--inovas-blue);
            border-color: var(--inovas-blue);
            color: #FFFFFF;
        }

        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            background-color: var(--inovas-navy);
            border-color: var(--inovas-navy);
            color: #FFFFFF;
        }

        .stButton > button[kind="secondary"],
        .stFormSubmitButton > button[kind="secondary"] {
            border-color: var(--inovas-blue);
            color: var(--inovas-navy);
        }

        .stButton > button[kind="secondary"]:hover,
        .stFormSubmitButton > button[kind="secondary"]:hover {
            border-color: var(--inovas-navy);
            background-color: var(--inovas-ice);
            color: var(--inovas-navy);
        }

        button[data-baseweb="tab"][aria-selected="true"] {
            color: var(--inovas-navy);
            border-bottom-color: var(--inovas-blue);
        }

        hr {
            border-color: var(--inovas-border);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


_apply_inovas_theme()


@st.cache_resource
def _bootstrap_db(schema_version: str = "v7_mov_ref"):
    init_db()
    return schema_version


_bootstrap_db("v7_mov_ref")

LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "img", "logo_inovas.png")
if os.path.exists(LOGO_PATH):
    st.logo(LOGO_PATH)

with st.sidebar:
    st.title("INOVAS PE")
    st.caption("Sistema de Folha & Prestação de Contas")
    st.divider()

try:
    contratos = listar_contratos()
    contratantes = listar_contratantes()
except Exception:
    _bootstrap_db.clear()
    _bootstrap_db("v7_mov_ref")
    contratos = listar_contratos()
    contratantes = listar_contratantes()

contrato_atual = None
comp_atual = None
competencias = []

if contratos and st.session_state.get("contrato_id") is not None:
    contrato_id_ativo = st.session_state.get("contrato_id")
    for c in contratos:
        if c["id"] == contrato_id_ativo:
            contrato_atual = c
            break
    if contrato_atual is None:
        st.session_state.pop("contrato_id", None)
        st.session_state.pop("comp_id", None)

if contrato_atual:
    competencias = listar_competencias(contrato_atual["id"])
    if competencias:
        comp_id_ativo = st.session_state.get("comp_id")
        comp_atual = next((c for c in competencias if c["id"] == comp_id_ativo), competencias[0])
        st.session_state["comp_id"] = comp_atual["id"]
    else:
        st.session_state.pop("comp_id", None)


def _require_contrato(fn):
    def _wrapper():
        if not contrato_atual:
            st.info("Nenhum contrato selecionado. Escolha um contrato em **Início** para acessar esta área.")
            return
        fn()
    return _wrapper


def _require_comp(fn):
    def _wrapper():
        if not contrato_atual:
            st.info("Nenhum contrato selecionado. Escolha um contrato em **Início**.")
            return
        if not comp_atual:
            st.info("Cadastre ou selecione uma competência em **Gestão Financeira → Competências** para acessar esta área.")
            return
        fn()
    return _wrapper


def _render_configuracoes():
    st.subheader("Configurações do Sistema")
    st.info("Área reservada para configurações globais do sistema (em breve).", icon="⚙️")


def _executar_sair_contrato():
    st.session_state.pop("contrato_id", None)
    st.session_state.pop("comp_id", None)
    st.session_state["go_to_inicio"] = True
    st.rerun()


page_cadastros = st.Page(lambda: render_menu_cadastros(contrato_atual), title="Cadastros", icon="🗂️", url_path="cadastros")
page_configuracoes = st.Page(_render_configuracoes, title="Configurações do Sistema", icon="⚙️", url_path="configuracoes")
page_sair_contrato = st.Page(_executar_sair_contrato, title="Sair do Contrato", icon="🚪", url_path="sair-contrato")
page_contrato_dashboard = st.Page(
    _require_comp(lambda: render_dashboard(contrato_atual, comp_atual)),
    title="Dashboard do Contrato",
    icon="📊",
    url_path="contrato-dashboard",
    default=bool(contrato_atual),
)
page_inicio = st.Page(
    lambda: render_home_portal(contratos, contratantes, contrato_atual, page_cadastros, page_contrato_dashboard),
    title="Início",
    icon="🏠",
    url_path="inicio",
    default=not bool(contrato_atual),
)

if contrato_atual:
    pages = {
        "Operação do Contrato": [
            page_contrato_dashboard,
            st.Page(_require_contrato(lambda: render_unidades_contrato(contrato_atual)), title="Locais de Trabalho (Unidades)", icon="🏥", url_path="unidades"),
            st.Page(_require_contrato(lambda: render_atividades(contrato_atual, comp_atual)), title="Atividades de Saúde", icon="🩺", url_path="atividades"),
        ],
        "Recursos Humanos": [
            st.Page(_require_contrato(lambda: render_profissionais(contrato_atual)), title="Profissionais & Prestadores", icon="👨‍⚕️", url_path="profissionais"),
            st.Page(_require_contrato(lambda: render_contratos_rh(contrato_atual, "CLT")), title="Contratos CLT", icon="📋", url_path="contratos-clt"),
            st.Page(_require_contrato(lambda: render_contratos_rh(contrato_atual, "PF_PREST")), title="Contratos PF", icon="🧾", url_path="contratos-pf"),
            st.Page(_require_contrato(lambda: render_contratos_rh(contrato_atual, "PJ")), title="Contratos PJ", icon="🏢", url_path="contratos-pj"),
        ],
        "Gestão Financeira": [
            st.Page(_require_contrato(lambda: render_competencias(contrato_atual, comp_atual)), title="Competências", icon="📅", url_path="competencias"),
            st.Page(_require_comp(lambda: render_conciliacao(contrato_atual, comp_atual)), title="Repasses", icon="🏦", url_path="conciliacao"),
            st.Page(_require_comp(lambda: render_folha(contrato_atual, comp_atual, "CLT")), title="Folha CLT", icon="💵", url_path="folha-clt"),
            st.Page(_require_comp(lambda: render_folha(contrato_atual, comp_atual, "PF")), title="Folha PF", icon="🧾", url_path="folha-pf"),
            st.Page(_require_comp(lambda: render_folha(contrato_atual, comp_atual, "PJ")), title="Folha PJ", icon="🏢", url_path="folha-pj"),
            st.Page(_require_comp(lambda: render_financeiro(contrato_atual, comp_atual)), title="Movimentações Financeiras", icon="💳", url_path="financeiro"),
            st.Page(_require_contrato(lambda: render_conciliacao_rubricas(contrato_atual, comp_atual)), title="Conciliação", icon="⚖️", url_path="conciliacao-rubricas"),
        ],
        "Relatórios & Prestação de Contas": [
            st.Page(_require_comp(lambda: render_relatorios_blocos(comp_atual)), title="Relatórios por Bloco", icon="📑", url_path="relatorios-blocos"),
            st.Page(_require_comp(lambda: render_prestacao_contas(contrato_atual, comp_atual)), title="Prestação de Contas & Exportação", icon="📄", url_path="prestacao-contas"),
        ],
        "Administração do Sistema": [
            page_cadastros,
            page_configuracoes,
            page_sair_contrato,
        ],
    }
else:
    pages = {
        "Portal": [
            page_inicio,
        ],
        "Administração do Sistema": [
            page_cadastros,
            page_configuracoes,
        ],
    }

_FORM_STATE_PREFIXES = (
    "prof_prefill_",
    "prof_lookup_err_",
    "prof_dup_confirm_",
    "prof_reopen_",
    "doc_busca_",
    "uni_prefill_",
    "uni_lookup_err_",
    "uni_dup_confirm_",
    "uni_reopen_",
    "cnes_busca_",
    "ativ_prefill_",
    "ativ_lookup_err_",
    "ativ_dup_confirm_",
    "ativ_reopen_",
    "titulo_busca_",
    "modal_sel_base_ct_",
    "modal_adm_prof_sel",
    "m_folha_gu_",
    "form_modal_",
)


def _limpar_estado_formularios():
    for k in list(st.session_state.keys()):
        if k.startswith(_FORM_STATE_PREFIXES):
            st.session_state.pop(k, None)


pg = st.navigation(pages)

_route_key = (pg.url_path, st.session_state.get("contrato_id"))
if st.session_state.get("_active_route_key") != _route_key:
    _limpar_estado_formularios()
    st.session_state["_active_route_key"] = _route_key

if st.session_state.pop("go_to_contrato_dashboard", False) and contrato_atual:
    st.switch_page(page_contrato_dashboard)
if st.session_state.pop("go_to_inicio", False):
    st.switch_page(page_inicio)

_GESTAO_FINANCEIRA_PATHS = {
    "competencias",
    "folha-clt",
    "folha-pf",
    "folha-pj",
    "conciliacao",
    "financeiro",
    "conciliacao-rubricas",
}

if contrato_atual:
    with st.container(border=True):
        b_info, b_exit = st.columns([5.2, 1.3], vertical_alignment="center")
        with b_info:
            comp_line = ""
            if pg.url_path in _GESTAO_FINANCEIRA_PATHS:
                if comp_atual:
                    comp_line = f"  \n**Competência Ativa:** {comp_atual['competencia_str']} ({comp_atual.get('status_fechamento') or 'Aberta'})"
                else:
                    comp_line = "  \n**Competência Ativa:** Nenhuma selecionada"
            st.markdown(
                f"**Contrato Ativo:** {contrato_atual['titulo_contrato']}  \n"
                f"<small>Contratante: {contrato_atual['contratante_nome']} · Status: {contrato_atual['status']}</small>"
                f"{comp_line}",
                unsafe_allow_html=True,
            )
        with b_exit:
            if st.button("Sair do Contrato", type="secondary", use_container_width=True, key="btn_sair_contrato"):
                st.session_state.pop("contrato_id", None)
                st.session_state.pop("comp_id", None)
                st.session_state["go_to_inicio"] = True
                st.rerun()

pg.run()
