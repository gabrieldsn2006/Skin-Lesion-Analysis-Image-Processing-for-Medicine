import numpy as np
from PIL import Image
import cv2
import streamlit as st
from database.conexao_mysql import mysql_db

def carregar_imagem(uploaded_file):
    image = Image.open(uploaded_file)
    img_array = np.array(image)
    gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    return img_array, gray

def informacoes_medico():
    db = mysql_db()
    query = f" SELECT * FROM medicos WHERE id_medico = {st.session_state['id_medico']} "
    db.cursor.execute(query)
    result = db.cursor.fetchall()
    db.close()
    crm = result[0].get('crm')
    telefone = result[0].get('telefone')
    email = result[0].get('email')
    especializacao = result[0].get('especializacao')
    
    with st.expander(f"Você está logado como {st.session_state['medico_logado']} 👨‍⚕️", expanded=False):
        st.write(f"- **CRM:** {crm}")
        st.write(f"- **Telefone:** {telefone}")
        st.write(f"- **E-mail:** {email}")
        st.write(f"- **Especialidade:** {especializacao}")

def informacoes_paciente():
    db = mysql_db()
    query = f" SELECT cpf, telefone, email, endereco, genero, data_nascimento FROM pacientes WHERE id_paciente = {st.session_state['id_paciente']} "
    db.cursor.execute(query)
    result = db.cursor.fetchall()
    db.close()
    cpf = result[0].get('cpf')
    telefone = result[0].get('telefone')
    email = result[0].get('email')
    endereco = result[0].get('endereco')
    genero = result[0].get('genero')
    data_nascimento = result[0].get('data_nascimento').strftime("%d/%m/%Y")
    
    with st.expander(f"Paciente selecionado: {st.session_state['paciente_selecionado']}", expanded=False):
        st.write(f"- **CPF:** {cpf}")
        st.write(f"- **Telefone:** {telefone}")
        st.write(f"- **E-mail:** {email}")
        st.write(f"- **Endereço:** {endereco}")
        st.write(f"- **Gênero:** {genero}")
        st.write(f"- **Data de Nascimento:** {data_nascimento}")

def informacoes_lesao():
    with st.expander("Lesão selecionada", expanded=False):
        st.write(f"Lesão selecionada: {st.session_state['id_lesao']}")
        st.write(f"imagem: {st.session_state['id_imagem']}")
        st.write(f"localização: {st.session_state['localizacao']}")