import streamlit as st
import base64
from database.conexao_mysql import mysql_db
from database.conexao_mongodb import mongo_db
from datetime import datetime

from utils.helpers import informacoes_medico
from utils.helpers import informacoes_paciente


st.set_page_config(page_title="Lesões", layout="centered")

if "medico_logado" in st.session_state:
    informacoes_medico()

if "paciente_selecionado" in st.session_state:
    informacoes_paciente()


st.title("🩺 Lesões")

if "medico_logado" not in st.session_state:
    st.warning("Você precisa fazer login primeiro.")
    st.stop()

if "paciente_selecionado" not in st.session_state:
    st.warning("Você precisa selecionar um paciente primeiro.")
    st.stop()


opcao = st.radio("Selecione uma opção:", ["Selecionar lesão", "Carregar nova lesão"], horizontal=True)



if opcao == "Carregar nova lesão":
    st.subheader("Carregar nova lesão")    
    uploaded_file = st.file_uploader("Selecione uma imagem de lesão", type=["jpg", "jpeg", "png"])
    localizacao = st.text_input("Localização da lesão no corpo (ex: braço, perna, rosto)")    
    
    if uploaded_file is not None:
        st.image(uploaded_file, caption="Imagem carregada", width='stretch')
    
        if st.button("Salvar lesão"):
            encoded_image = base64.b64encode(uploaded_file.getvalue()).decode("utf-8")
            doc = {'imagem_original': encoded_image, 'tecnicas_aplicadas':[]}
            
            db = mongo_db()
            collection = db.get_collection('lesoes')
            result = collection.insert_one(doc)
            db.close()

            db = mysql_db()
            db.insert_lesao(
                str(result.inserted_id),
                st.session_state['id_medico'],
                st.session_state['id_paciente'],
                datetime.now().strftime("%Y-%m-%d"),
                localizacao
            )
            db.close()
            
            st.success("Lesão salva com sucesso.")

if opcao == "Selecionar lesão":
    st.subheader("Selecionar lesão")

    db_sql = mysql_db()
    query = f" SELECT * FROM lesoes WHERE id_paciente_fk = {st.session_state['id_paciente']} "
    db_sql.cursor.execute(query)
    lesoes = db_sql.cursor.fetchall()
    db_sql.close()

    db_mongo = mongo_db()
    for lesao in lesoes:
        id_lesao = lesao.get('id_lesao')
        id_imagem = lesao.get('id_imagem')
        data = lesao.get('data_envio')
        localizacao = lesao.get('localizacao')
        
        doc = db_mongo.get_document_by_id('lesoes', lesao.get('id_imagem'))

        if doc:
            encoded_image = doc['imagem_original']
            decoded_image = base64.b64decode(encoded_image)
            st.image(decoded_image, caption=f"Localização: {localizacao} | Data: {data}", width=400)
            
            if st.button(f"Selecionar Lesão", key=f"lesao_{id_lesao}"):
                db_mongo.close()
                st.session_state['id_lesao'] = id_lesao
                st.session_state['id_imagem'] = id_imagem
                st.session_state['localizacao'] = localizacao
                st.session_state['pagina'] = 'registros'
                st.switch_page("pages/3_registros.py")
        else:
            st.info('Doc não encontrado')