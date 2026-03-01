import streamlit as st
import cv2
import numpy as np
import pandas as pd
import base64
from datetime import datetime
from bson import ObjectId

from database.conexao_mysql import mysql_db
from database.conexao_mongodb import mongo_db
from pre_processamento.filtros import aplicar_filtro
from pre_processamento.hair_remove import *
from segmentacao.segmentacao import segmentar_lesao
from caracteristicas.assimetria import *
from caracteristicas.bordas import *
from caracteristicas.cores import *
from caracteristicas.diametro import *

from utils.helpers import *


st.set_page_config(page_title="Análise da Lesão", layout="centered")

if "medico_logado" in st.session_state:
    informacoes_medico()

if "paciente_selecionado" in st.session_state:
    informacoes_paciente()

if "id_lesao" in st.session_state:
    informacoes_lesao()

st.title("🩺 Registro de Análise da Lesão")

if "medico_logado" not in st.session_state:
    st.warning("Você precisa fazer login primeiro.")
    st.stop()

if "paciente_selecionado" not in st.session_state:
    st.warning("Você precisa selecionar um paciente primeiro.")
    st.stop()

if "id_lesao" not in st.session_state:
    st.warning("Você precisa selecionar uma lesão primeiro")
    st.stop()

opcao = st.radio("Selecione uma opção:", ["Análisar lesão", "Histórico de análises"], horizontal=True)

if opcao == "Análisar lesão":

    db = mongo_db()
    doc = db.get_document_by_id('lesoes', st.session_state['id_imagem'])
    db.close()

    if doc:
        encoded_image = doc['imagem_original']
        decoded_image = base64.b64decode(encoded_image)
        nparr = np.frombuffer(decoded_image, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    st.image(image, caption="Imagem carregada", width='stretch')

    st.subheader("📏 Diametro da Lesão")
    diametro = st.text_input("Insira um valor em *mm*: ")
    try: 
        diametro = indice_d(float(diametro))
        st.write(f"**Índice D: {diametro}**")
    except:
        pass

    # Hair Remove
    remove = st.selectbox("Processamento para remover fios de cabelo:", ["Sem Processamento", "Remover Fios de Cabelo"])
    if remove == "Remover Fios de Cabelo":
        remover = HairRemovalDermoscopy(sigma=1.5, threshold_percentile=90)
        res, curvature, mask = remover.process(image)
        c1, c2 = st.columns(2)
        with c1:
            st.image(curvature, caption="Fios de Cabelo Identificados", width='stretch')
        with c2:
            st.image(res, caption="Fios Removidos", width='stretch')
        image = res

    # Filtros e Segmentação
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    filtro = st.selectbox("Escolha o filtro de pré-processamento:", ["Difusão Anisotrópica", "Mediana"])
    gray_proc = aplicar_filtro(gray, filtro)
    mask = segmentar_lesao(gray_proc)

    c3, c4 = st.columns(2)
    with c3:
        st.image(gray_proc, caption="Imagem filtrada", channels="GRAY", width='stretch')
    with c4:
        st.image(mask, caption="Máscara Segmentada", width='stretch')



    # ===== Características de Assimetria ====== #

    (cx, cy), (ang_p, ang_o), (v_p, v_o) = extrair_centro_e_eixos(mask)
    length = max(mask.shape[:2]) * 0.6
    p1 = (int(cx - v_p[0] * length), int(cy - v_p[1] * length))
    p2 = (int(cx + v_p[0] * length), int(cy + v_p[1] * length))
    o1 = (int(cx - v_o[0] * length), int(cy - v_o[1] * length))
    o2 = (int(cx + v_o[0] * length), int(cy + v_o[1] * length))
    image_overlay = image.copy()
    cv2.line(image_overlay, p1, p2, (0,0,255), 2)
    cv2.line(image_overlay, o1, o2, (0,0,255), 2)

    angle_vp = np.degrees(np.arctan2(v_p[1], v_p[0]))
    ang_para_vertical = 90.0 - angle_vp
    image_overlay_rot = rotacionar_em_centro(image_overlay, (cx, cy), -ang_para_vertical)
    
    st.subheader("Resultados da Análise de Assimetria")

    col1, col2 = st.columns(2)
    with col1:
        st.image(image_overlay, caption="Eixos Identificados", width='stretch')
    with col2:
        st.image(image_overlay_rot, caption="Imagem Rotacionada", width='stretch')


    img_rot = rotacionar_em_centro(image, (cx, cy), -ang_para_vertical, interp=cv2.INTER_LINEAR, border_value=(0,0,0))
    mask_rot = rotacionar_em_centro(mask, (cx, cy), -ang_para_vertical, interp=cv2.INTER_NEAREST, border_value=0)
    gray_rot = rotacionar_em_centro(gray_proc, (cx, cy), -ang_para_vertical, interp=cv2.INTER_LINEAR, border_value=0)
    
    gray_overlay = cv2.cvtColor(gray_proc, cv2.COLOR_GRAY2RGB)
    cv2.line(gray_overlay, p1, p2, (0,0,255), 2)
    cv2.line(gray_overlay, o1, o2, (0,0,255), 2)
    mask_overlay = cv2.cvtColor(((mask > 0).astype(np.uint8) * 255), cv2.COLOR_GRAY2RGB)
    cv2.line(mask_overlay, p1, p2, (0,0,255), 2)
    cv2.line(mask_overlay, o1, o2, (0,0,255), 2)
    overlay_mask_rot = rotacionar_em_centro(mask_overlay, (cx, cy), -ang_para_vertical, interp=cv2.INTER_NEAREST, border_value=0)
    overlay_gray_rot = rotacionar_em_centro(gray_overlay, (cx, cy), -ang_para_vertical, interp=cv2.INTER_LINEAR, border_value=0)
    


    # ===== Assimetria de Cores da Lesão ===== #
    st.markdown("#### Assimetria de Cores da Lesão")
    block_size = 20
    assimetria_cores = calcular_assimetria_cor(mask_rot, img_rot, centro=(cx, cy), block_size=block_size, min_fraction=0.75, jnd_threshold=6.0)
    
    img_h = img_rot.copy()
    pares_h = assimetria_cores["pares_horizontal"]
    pares_v = assimetria_cores["pares_vertical"]
    img_v = img_rot.copy()
    overlay_h = img_h.copy()
    overlay_v = img_v.copy()
    for par in pares_h:
        b1 = par["bloco1"]
        b2 = par["bloco2"]
        cor = (0, 255, 0) if par["eh_simetrico"] else (255, 0, 0)  # verde ou vermelho
        # Desenhar retângulo para bloco 1
        cv2.rectangle(overlay_h, (b1["x"], b1["y"]), (b1["x"] + block_size, b1["y"] + block_size), cor, -1)
        # Desenhar retângulo para bloco 2
        cv2.rectangle(overlay_h, (b2["x"], b2["y"]), (b2["x"] + block_size, b2["y"] + block_size), cor, -1)
    img_h = cv2.addWeighted(overlay_h, 0.25, img_h, 1 - 0.25, 0)
    
    for par in pares_v:
        b1 = par["bloco1"]
        b2 = par["bloco2"]
        cor = (0, 255, 0) if par["eh_simetrico"] else (255, 0, 0)  # verde ou vermelho
        # Desenhar retângulo para bloco 1
        cv2.rectangle(overlay_v, (b1["x"], b1["y"]), (b1["x"] + block_size, b1["y"] + block_size), cor, -1)
        # Desenhar retângulo para bloco 2
        cv2.rectangle(overlay_v, (b2["x"], b2["y"]), (b2["x"] + block_size, b2["y"] + block_size), cor, -1)
    img_v = cv2.addWeighted(overlay_v, 0.25, img_v, 1 - 0.25, 0)

    with st.expander(f"Total de blocos extraídos:  {assimetria_cores['num_blocos']}", expanded=False):
        colA, colB = st.columns(2)
        with colA:
            st.image(img_h, caption="Assimetria Horizontal de Cores", width='stretch')
        with colB:
            st.image(img_v, caption="Assimetria Vertical de Cores", width='stretch')
    
    st.write("Assimetria Vertical (Esquerda vs Direita):")
    rows_v = []
    rows_v.append({
        'Blocos simétricos': f"{assimetria_cores['simetricos_vertical']}",
        'Blocos assimétricos': f"{assimetria_cores['assimetricos_vertical']}",
        'Total de pares': f"{len(assimetria_cores['pares_vertical'])}",
        'Distância média': f"{np.mean(assimetria_cores['dist_vertical']):.2f}",
        'Status': f"{'Simétrica' if assimetria_cores['simetria_vertical'] else 'Assimétrica'}"
    })
    df_cores_v = pd.DataFrame(rows_v)
    df_cores_v = df_cores_v.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_cores_v, use_container_width=True, hide_index=True)
    
    st.write("Assimetria Horizontal (Superior vs Inferior):")
    rows_h = []
    rows_h.append({
        'Blocos simétricos': f"{assimetria_cores['simetricos_horizontal']}",
        'Blocos assimétricos': f"{assimetria_cores['assimetricos_horizontal']}",
        'Total de pares': f"{len(assimetria_cores['pares_horizontal'])}",
        'Distância média': f"{np.mean(assimetria_cores['dist_horizontal']):.2f}",
        'Status': f"{'Simétrica' if assimetria_cores['simetria_horizontal'] else 'Assimétrica'}"
    })
    df_cores_h = pd.DataFrame(rows_h)
    df_cores_h = df_cores_h.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_cores_h, use_container_width=True, hide_index=True)
    
    sim_cores_h = not assimetria_cores['simetria_vertical']
    sim_cores_v = not assimetria_cores['simetria_horizontal']




    # ===== Assimetria de Brilho da Lesão ===== #
    st.markdown("#### Assimetria de Brilho da Lesão")
    assimetria_brilho = calcular_assimetria_brilho(gray_rot, mask_rot, (cx, cy))
    gray_v = overlay_gray_rot.copy()
    gray_h = overlay_gray_rot.copy()
    gray_v = textos_esq_dir(
        gray_v,
        f"{assimetria_brilho['brilho_medio_left']:.2f}",
        f"{assimetria_brilho['brilho_medio_right']:.2f}",
        color=(0,0,255)
    )
    gray_h = textos_topo_base(
        gray_h,
        f"{assimetria_brilho['brilho_medio_top']:.2f}",
        f"{assimetria_brilho['brilho_medio_bottom']:.2f}",
        color=(0,0,255)
    )

    with st.expander(f"Brilho médio geral da lesão: {assimetria_brilho['brilho_medio_lesao']:.2f}", expanded=False):
        colC, colD = st.columns(2)
        with colC:
            st.image(gray_h, caption="Assimetria Horizontal", width='stretch')
        with colD:
            st.image(gray_v, caption="Assimetria Vertical", width='stretch')

    
    st.write("Assimetria Vertical (Esquerda vs Direita):")
    rows_v = []
    rows_v.append({
        'Percentual': f"{assimetria_brilho['assimetria_brilho_vertical']:.2f}%",
        'Brilho médio esquerda': f"{assimetria_brilho['brilho_medio_left']}",
        'Brilho médio direita': f"{assimetria_brilho['brilho_medio_right']}",
        'Status': f"{'Assimétrica' if assimetria_brilho['eh_asimetrica_brilho_vertical'] else 'Simétrica'}"
    })
    df_brilho_v = pd.DataFrame(rows_v)
    df_brilho_v = df_brilho_v.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_brilho_v, use_container_width=True, hide_index=True)

    st.write("Assimetria Horizontal (Superior vs Inferior):")
    rows_h = []
    rows_h.append({
        'Percentual': f"{assimetria_brilho['assimetria_brilho_horizontal']:.2f}%",
        'Brilho médio superior': f"{assimetria_brilho['brilho_medio_top']}",
        'Brilho médio inferior': f"{assimetria_brilho['brilho_medio_bottom']}",
        'Status': f"{'Assimétrica' if assimetria_brilho['eh_asimetrica_brilho_horizontal'] else 'Simétrica'}"
    })
    df_brilho_h = pd.DataFrame(rows_h)
    df_brilho_h = df_brilho_h.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_brilho_h, use_container_width=True, hide_index=True)

    sim_brilho_h = assimetria_brilho['eh_asimetrica_brilho_horizontal']
    sim_brilho_v = assimetria_brilho['eh_asimetrica_brilho_vertical']




    # ===== Assimetria do Formato da Lesão ===== #
    st.markdown("#### Assimetria do Formato da Lesão")
    assimetria_formato = calcular_assimetria_formato(mask_rot, (cx, cy))
    
    mask_v = overlay_mask_rot.copy()
    mask_h = overlay_mask_rot.copy()
    mask_v = textos_esq_dir(
        mask_v,
        f"{assimetria_formato['area_left']} px",
        f"{assimetria_formato['area_right']} px",
        color=(0,0,255)
    )
    mask_h = textos_topo_base(
        mask_h,
        f"{assimetria_formato['area_top']} px",
        f"{assimetria_formato['area_right']} px",
        color=(0,0,255)
    )

    with st.expander(f"Área total da lesão: {assimetria_formato['area_lesao']} px", expanded=False):
        colE, colF = st.columns(2)
        with colE:
            st.image(mask_h, caption="Assimetria Horizontal", width='stretch')
        with colF:
            st.image(mask_v, caption="Assimetria Vertical", width='stretch')

    st.write("Assimetria Vertical (Esquerda vs Direita):")
    rows_v = []
    rows_v.append({
        'Percentual': f"{assimetria_formato['assimetria_vertical']:.2f}%",
        'Área esquerda': f"{assimetria_formato['area_left']} px",
        'Área direita': f"{assimetria_formato['area_right']} px",
        'Status': f"{'Assimétrica' if assimetria_formato['eh_asimetrica_vertical'] else 'Simétrica'}"
    })
    df_formato_v = pd.DataFrame(rows_v)    
    df_formato_v = df_formato_v.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_formato_v, use_container_width=True, hide_index=True)

    st.write("Assimetria Horizontal (Superior vs Inferior):")
    rows_h = []
    rows_h.append({
        'Percentual': f"{assimetria_formato['assimetria_horizontal']:.2f}%",
        'Área esquerda': f"{assimetria_formato['area_top']} px",
        'Área direita': f"{assimetria_formato['area_bottom']} px",
        'Status': f"{'Assimétrica' if assimetria_formato['eh_asimetrica_horizontal'] else 'Simétrica'}"
    })
    df_formato_h = pd.DataFrame(rows_h)    
    df_formato_h = df_formato_h.style.applymap(highlight_status_a, subset=["Status"])
    st.dataframe(df_formato_h, use_container_width=True, hide_index=True)

    sim_form_h = assimetria_formato['eh_asimetrica_horizontal']
    sim_form_v = assimetria_formato['eh_asimetrica_vertical']

    sim_h = sim_brilho_h & sim_cores_h
    sim_v = sim_brilho_v & sim_cores_v
    # sim_h = sim_cores_h
    # sim_v = sim_cores_v
    A = 0
    if sim_h and sim_v: A = 2
    elif sim_h and not sim_v: A = 1
    elif not sim_h and sim_v: A = 1

    
    # # Conta quantas simetrias estão presentes em cada direção
    # sim_h_count = sum([sim_form_h, sim_brilho_h, sim_cores_h])
    # sim_v_count = sum([sim_form_v, sim_brilho_v, sim_cores_v])

    # A = 0
    # # Simétrico se pelo menos 2 simetrias em cada direção
    # if sim_h_count >= 2 and sim_v_count >= 2:
    #     A = 2
    # elif sim_h_count >= 2 or sim_v_count >= 2:
    #     A = 1

    st.write(f"**ÍNDICE A: {A}**")

    # ========================================== #



    # ======= Características da Borda ========= # alterar ordem (deve vir antes das cores)

    B, irregular_octants, erros, octants = indice_b(mask)
    st.subheader("Resultados da Análise da Borda")
    # st.write("bem que podia ter uma imagem da lesão dividida em 8 eixos né...")
    exibir_octants(octants, B)
    st.write(f"Índice B (Octantes Irregulares Identificados): {B}/8")

    st.write(f"**ÍNDICE B: {B}**")

    # ========================================== #



    # ========= Características de cor ========= #

    resultados = indice_c(mask, image, pixel_threshold=0.35)
    color_pixels_count = resultados['all_counts']
    lesion_pixels_total = resultados['lesion_total_pixels']
    percentage_min = resultados['percentage_min']
    colors_identified = {}
    total_colors_found = 0
    
    rows = [] # Criar lista de linhas da tabela
    for color_name, count in color_pixels_count.items():
        percentage = (count / lesion_pixels_total * 100) if lesion_pixels_total > 0 else 0
        identified = count > percentage_min

        if identified:
            colors_identified[color_name] = {
                'pixels': count,
                'percentage': percentage
            }
            total_colors_found += 1

        rows.append({
            "Cor": color_name,
            "Pixels": count,
            "Percentual (%)": round(percentage, 2),
            "Status": "Identificada" if identified else "Não identificada"
        })
    df_resultados = pd.DataFrame(rows)
    df_resultados = (
        df_resultados.style
            .applymap(highlight_status_c, subset=["Status"])
            .applymap(highlight_colors, subset=["Cor"])
    )

    st.subheader("Resultados da Análise de Cores")

    # Histograma Grayscale
    # with st.expander(f"Visualizar histograma (grayscale)", expanded=False):
    #     # st.caption("<p style='text-align: center'>Histograma</p>", unsafe_allow_html=True)
    #     hist = cv2.calcHist([gray_proc], [0], None, [256], [0, 256])
    #     st.bar_chart(hist.ravel())
    # Histograma RBG
    with st.expander(f"Visualizar histograma (RGB)", expanded=False):
        # st.caption("<p style='text-align: center'>Histograma dos Canais RGB</p>", unsafe_allow_html=True)
        colG, colH = st.columns(2)
        with colG:
            colors = ('R', 'G', 'B')
            hist_data = {}
            for i, color in enumerate(colors):
                hist = cv2.calcHist([image], [i], None, [256], [0, 256])
                hist_data[color] = hist.ravel()
            st.bar_chart(hist_data, color=('#FF0000', '#00FF00', '#0000FF'))
        with colH:
            st.image(image, caption="Imagem da Lesão", width='stretch')
    
    st.dataframe(df_resultados, use_container_width=True)
    st.write(f"Total de cores identificadas: {total_colors_found}/6")

    C = total_colors_found
    st.write(f"**ÍNDICE C: {C}**")

    # ========================================== #


    
    if diametro or diametro == 0:
        D = int(diametro)
        st.subheader("📊 Resultados da Análise")
        TDS = A*1.3 + B*0.1 + C*0.5 + D*0.5
        st.write(f"TDS = {A}\*1.3 + {B}\*0.1 + {C}\*0.5 +{D}\*0.5 = {TDS}")

        if (TDS > 5.45): st.write("**Lesão Maligna**")
        elif (TDS > 4.75): st.write("**Lesão Suspeita**")
        else: st.write("**Lesão Benigna**")

        st.info("⚠️ Esta é apenas uma pré-classificação para apoio, não substitui diagnóstico médico. ⚠️")

        if st.button("Salvar Análise"):
            # db_mongo = mongo_db()
            db_mysql = mysql_db()

            # placeholder (subtituir pelas tecnicas de segmentação, morfologia, etc)
            # tec = {
            #     "descricao": "tec",
            #     "json_param": None,
            #     "imagem_result": None
            # }
            # registro_tec = {
            #     "_id": ObjectId(),
            #     "tecnicas": [tec, tec, tec]
            # }
            # id_registro_tec = str(registro_tec["_id"])

            # collection = db_mongo.get_collection('lesoes')
            # collection.update_one(
            #     {"_id": ObjectId(st.session_state['id_imagem'])},
            #     {"$push": {"tecnicas_aplicadas": registro_tec}}
            # )
            # db_mongo.close()

            diagnostico = ""
            if (TDS > 5.45): diagnostico = "Lesão Maligna"
            elif (TDS > 4.75): diagnostico = "Lesão Suspeita"
            else: diagnostico = "Lesão Benigna"
            # if (TDS > 5.45): 
            # elif (TDS > 4.75): 
            # else: 

            id_score = db_mysql.insert_score(A,B,C,TDS)

            db_mysql.insert_registro(
                None,
                st.session_state['id_lesao'],
                id_score,
                datetime.now().strftime("%Y-%m-%d"),
                diagnostico,
                "..."
            )
            db_mysql.close()
            
            st.success(f"Análise salva com sucesso - {st.session_state['id_imagem']} - {None}")

if opcao == "Histórico de análises":

    db_mysql = mysql_db()
    sql = f"""
        SELECT id_registro, data_diagnostico, diagnostico, observacoes
        FROM registros
        WHERE id_lesao_fk = {st.session_state['id_lesao']}
        ORDER BY data_diagnostico DESC
    """

    db_mysql.cursor.execute(sql)
    registros = db_mysql.cursor.fetchall()
    db_mysql.close()

    for registro in registros:
        st.subheader(f"ID Registro: {registro.get('id_registro')}")
        st.write(f"**Data do Diagnóstico:** {registro.get('data_diagnostico')}")
        st.write(f"**Diagnóstico:** {registro.get('diagnostico')}")
        st.write(f"**Observações:** {registro.get('observacoes')}")
        st.markdown("---")
