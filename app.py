import streamlit as st
from database.conexao_mysql import mysql_db

# --- Configuração da página ---
st.set_page_config(page_title="Sistema Médico", page_icon="🏥", layout="centered")

st.title("🏥 Cadastro e Login Médico")

if "medico_logado" in st.session_state:
    st.info(f"Você está logado como Dr(a). {st.session_state['medico_logado']} 👨‍⚕️")
    st.button("Sair", on_click=lambda: st.session_state.clear())
    st.stop()

# --- Escolha de ação ---
opcao = st.radio("Selecione uma opção:", ["Fazer Login", "Cadastrar Médico"], horizontal=True)

# =====================================================
# 🔐 LOGIN MÉDICO
# =====================================================
if opcao == "Fazer Login":
    st.subheader("🔐 Login do Médico")
    crm = st.text_input("CRM", max_chars=20)
    entrar = st.button("Entrar")
    
    if entrar:
        if not crm:
            st.warning("Por favor, insira seu CRM.")
        else:
            try:
                db = mysql_db()
                query = f"SELECT nome, id_medico FROM medicos WHERE crm = '{crm}'"
                db.cursor.execute(query)
                result = db.cursor.fetchone()
                db.close()

                if result:
                    st.session_state["crm_medico"] = crm
                    st.session_state["medico_logado"] = result["nome"]
                    st.session_state["id_medico"] = result["id_medico"]
                    st.session_state["pagina"] = "pacientes"
                    st.switch_page("pages/1_pacientes.py")  # 🔁 redireciona
                else:
                    st.error("CRM não encontrado. Verifique e tente novamente.")
            except Exception as e:
                st.error(f"Erro ao verificar login: {e}")

# =====================================================
# 🩺 CADASTRO MÉDICO
# =====================================================
elif opcao == "Cadastrar Médico":
    st.subheader("🩺 Cadastro de Médico")
    with st.form("form_medico"):
        nome = st.text_input("Nome completo")
        crm = st.text_input("CRM")
        especializacao = st.text_input("Especialização")
        telefone = st.text_input("Telefone")
        email = st.text_input("E-mail")
        submitted = st.form_submit_button("Cadastrar")

    if submitted:
        if not nome or not crm:
            st.error("Os campos **Nome** e **CRM** são obrigatórios.")
        else:
            try:
                db = mysql_db()
                db.insert_medico(
                    nome=nome,
                    crm=crm,
                    especializacao=especializacao,
                    telefone=telefone,
                    email=email
                )
                db.close()

                st.success(f"Médico **{nome}** cadastrado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao cadastrar médico: {e}")


