import streamlit as st
from datetime import date
from database.conexao_mysql import mysql_db
from utils.helpers import informacoes_medico

st.set_page_config(page_title="Pacientes", layout="centered")

if "medico_logado" in st.session_state:
    informacoes_medico()

st.title("🩺 Pacientes")

if "medico_logado" not in st.session_state:
    st.warning("Você precisa fazer login primeiro.")
    st.stop()



opcao = st.radio("Selecione uma opção:", ["Selecionar Paciente", "Cadastrar Paciente"], horizontal=True)



if opcao == "Cadastrar Paciente":
    st.subheader("Cadastro de Paciente")

    with st.form("form_paciente"):
        nome = st.text_input("Nome completo")
        cpf = st.text_input("CPF")
        telefone = st.text_input("Telefone")
        email = st.text_input("E-mail")
        endereco = st.text_input("Endereço")
        genero = st.selectbox("Gênero", ["M", "F"])
        data_nasc = st.date_input(
            "Data de nascimento",
            min_value=date(1900, 1, 1),
            max_value=date.today(),
        )
        submitted = st.form_submit_button("Cadastrar")

    if submitted:
        if not nome or not cpf:
            st.error("Os campos **Nome** e **CPF** são obrigatórios.")
        else:
            try:
                db = mysql_db()
                db.insert_paciente(
                    nome=nome,
                    cpf=cpf,
                    telefone=telefone,
                    email=email,
                    endereco=endereco,
                    genero=genero,
                    data_nasc=data_nasc.strftime("%Y-%m-%d")
                )
                db.close()
                
                st.success(f"Paciente **{nome}** cadastrado com sucesso!")
            except Exception as e:
                st.error(f"Erro ao cadastrar médico: {e}")



if opcao == "Selecionar Paciente":
    db = mysql_db()
    query = " SELECT * FROM pacientes "
    db.cursor.execute(query)
    result = db.cursor.fetchall()
    db.close()
    
    # Renderiza cada cliente como um botão
    for paciente in result:
        id = paciente.get('id_paciente')
        nome = paciente.get('nome')
        data_nasc = paciente.get('data_nascimento')
        idade = date.today().year - data_nasc.year
        genero = paciente.get('genero')
        btn_label = f"**{nome}**  \n idade: {idade} anos - gênero: {genero}"
        
        if st.button(btn_label, key=f"card_{id}", width='stretch'):
            st.session_state["id_paciente"] = id
            st.session_state["paciente_selecionado"] = nome
            st.session_state["pagina"] = "lesões"
            st.switch_page("pages/2_lesoes.py")  # 🔁 redireciona
    

