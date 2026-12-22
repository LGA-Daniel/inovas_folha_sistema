import os
import streamlit as st
from database import init_db
from services.core import listar_competencias, listar_municipios
from views.cadastros import (
    render_admissoes_demissoes,
    render_cadastro_municipio,
    render_profissionais,
)
from views.dashboard import (
    render_conciliacao,
    render_dashboard,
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


@st.cache_resource
def _bootstrap_db():
    init_db()
    return True


_bootstrap_db()

LOGO_PATH = os.path.join(os.path.dirname(__file__), "static", "img", "logo_inovas.png")
if os.path.exists(LOGO_PATH):
    st.logo(LOGO_PATH)

with st.sidebar:
    st.title("INOVAS PE")
    st.caption("Sistema de Folha & Prestação de Contas")
    st.divider()
    st.subheader("Contexto Ativo")

municipios = listar_municipios()
if not municipios:
    st.warning("Nenhum município cadastrado. Utilize a tela de cadastro abaixo.")
    render_cadastro_municipio(None)
    st.stop()

mun_map = {f"{m['nome']}/{m['uf']}": m for m in municipios}
mun_labels = list(mun_map.keys())
mun_idx = 0
if "mun_id" in st.session_state:
    for i, m in enumerate(municipios):
        if m["id"] == st.session_state["mun_id"]:
            mun_idx = i
            break

mun_sel = st.sidebar.selectbox("Município", mun_labels, index=mun_idx)
mun_atual = mun_map[mun_sel]
st.session_state["mun_id"] = mun_atual["id"]

competencias = listar_competencias(mun_atual["id"])
comp_atual = None
if competencias:
    comp_map = {c["competencia_str"]: c for c in competencias}
    comp_labels = list(comp_map.keys())
    comp_idx = 0
    if "comp_id" in st.session_state:
        for i, c in enumerate(competencias):
            if c["id"] == st.session_state["comp_id"]:
                comp_idx = i
                break
    comp_sel = st.sidebar.selectbox("Competência", comp_labels, index=comp_idx)
    comp_atual = comp_map[comp_sel]
    st.session_state["comp_id"] = comp_atual["id"]
else:
    st.sidebar.info("Nenhuma competência aberta para este município.")


def _require_comp(fn):
    def _wrapper():
        if not comp_atual:
            st.info("Abra uma competência em **Conciliação & Repasses** para acessar os lançamentos.")
            return
        fn()
    return _wrapper


pages = {
    "Visão Geral": [
        st.Page(_require_comp(lambda: render_dashboard(mun_atual, comp_atual)), title="Dashboard", icon="📊", url_path="dashboard", default=True),
    ],
    "Financeiro & Folha": [
        st.Page(_require_comp(lambda: render_folha(mun_atual, comp_atual)), title="Folha de Pagamento", icon="💵", url_path="folha"),
        st.Page(lambda: render_conciliacao(mun_atual, comp_atual), title="Conciliação & Repasses", icon="🏦", url_path="conciliacao"),
        st.Page(_require_comp(lambda: render_financeiro(mun_atual, comp_atual)), title="Movimentações Financeiras", icon="💳", url_path="financeiro"),
    ],
    "Assistencial": [
        st.Page(_require_comp(lambda: render_atividades(mun_atual, comp_atual)), title="Atividades de Saúde", icon="🩺", url_path="atividades"),
    ],
    "Relatórios & Prestação de Contas": [
        st.Page(_require_comp(lambda: render_relatorios_blocos(comp_atual)), title="Relatórios por Bloco", icon="📑", url_path="relatorios-blocos"),
        st.Page(_require_comp(lambda: render_prestacao_contas(mun_atual, comp_atual)), title="Prestação de Contas & Exportação", icon="📄", url_path="prestacao-contas"),
    ],
    "Cadastros & RH": [
        st.Page(lambda: render_profissionais(mun_atual), title="Profissionais", icon="👨‍⚕️", url_path="profissionais"),
        st.Page(lambda: render_admissoes_demissoes(mun_atual), title="Admissões & Demissões", icon="📋", url_path="admissoes-demissoes"),
        st.Page(lambda: render_cadastro_municipio(mun_atual), title="Município & Unidades", icon="🏛️", url_path="cadastro-municipio"),
    ],
}

pg = st.navigation(pages)
pg.run()
