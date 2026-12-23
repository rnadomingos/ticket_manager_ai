import os

import pandas as pd
import streamlit as st

from components.escopo import ocultar_botoes_streamlit
from components.filtros import opcoes_filtro
from database.repository import Repository


st.set_page_config(page_title="Gestão de Técnicos", page_icon="TM", layout="wide")
st.title("Gestão de Técnicos")
ocultar_botoes_streamlit()

repository = Repository(os.getenv("SQLITE_DATABASE_PATH", "data/ticket_manager.db"))
technicians = repository.list_tecnicos()
options = opcoes_filtro(repository)

if technicians:
    technician_rows = pd.DataFrame([
        {
            "id": technician.tecnico_id,
            "nome": technician.nome,
            "equipe": technician.equipe or "",
            "ativo": technician.ativo,
        }
        for technician in technicians
    ])
    edited = st.data_editor(
        technician_rows,
        column_config={
            "id": st.column_config.TextColumn("ID", disabled=True),
            "nome": st.column_config.TextColumn("Técnico", disabled=True),
            "equipe": st.column_config.TextColumn("Equipe", disabled=True),
            "ativo": st.column_config.CheckboxColumn("Ativo", default=True),
        },
        hide_index=True,
        use_container_width=True,
        key="tecnicos_ativos_editor",
    )
    if st.button("Salvar técnicos ativos", type="primary"):
        for row in edited.to_dict("records"):
            repository.set_tecnico_ativo(str(row["id"]), bool(row["ativo"]))
        st.success("Cadastro de técnicos atualizado.")
        st.rerun()
else:
    st.info("Nenhum técnico cadastrado para gerenciamento.")

unregistered = options["tecnicos_sem_cadastro"]
if unregistered:
    st.subheader("Técnicos sem cadastro de atividade")
    st.dataframe(
        pd.DataFrame({"Técnico": unregistered}),
        use_container_width=True,
        hide_index=True,
    )
