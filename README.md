# 🩺 Skin Lesion Analysis – Image Processing for Medicine

## CONSIDERAÇÕES INICIAIS

Este projeto foi desenvolvido como trabalho extensionista da disciplina de Processamento Digital de Imagens (PDI), cursada no quarto semestre (2025.2) da graduação. A proposta integrou os conteúdos teóricos da disciplina com uma aplicação prática voltada a um problema real, permitindo consolidar conhecimentos em análise de imagens, extração de características e desenvolvimento de soluções computacionais com impacto social.

Equipe responsável:
- [@gabrieldsn2006](@gabrieldsn2006)
- [@LorenzoPinheiro](https://github.com/LorenzoPinheiro)
- [@Victor-Lins14](https://github.com/Victor-Lins14)
- [@Gifowny](https://github.com/Gifowny)

## 📌 Sobre o Projeto

Esta aplicação foi desenvolvida com o objetivo de realizar a análise automática de imagens de lesões de pele, fornecendo uma pré-classificação inicial (benigna, suspeita ou maligna) como apoio ao processo de triagem médica.

O sistema utiliza técnicas de Processamento Digital de Imagens (PDI) para extrair características visuais relevantes da lesão com base nos critérios:
- A — Assimetria
- B — Borda
- C — Cor

> ⚠️ Este projeto tem fins acadêmicos e demonstrativos. Não substitui diagnóstico médico profissional.

## 🎯 Objetivo

Demonstrar a aplicação prática de técnicas de:
- Processamento Digital de Imagens
- Extração de características
- Análise computacional de padrões
- Integração com banco de dados
- Desenvolvimento de interface interativa com Streamlit

O projeto também serve como base para futuras integrações com modelos de Machine Learning.

## ⚙️ Funcionalidades

- Upload de imagens de lesões de pele
- Processamento automático da imagem
- Extração dos índices ABC (Assimetria, Borda e Cor)
- Armazenamento de imagens e resultados em banco de dados
- Registro de informações básicas do paciente (idade, gênero)
- Visualização de métricas calculadas

## 🛠️ Tecnologias Utilizadas

- Python
- Streamlit (Interface Web)
- OpenCV (Processamento de imagens)
- NumPy
- Scikit-Image
- Pillow
- Matplotlib
- MySQL / MongoDB (armazenamento de dados)

## 📦 Instalação
Clone o repostório:
```bash
git clone https://github.com/seu-usuario/nome-do-repositorio.git
cd nome-do-repositorio
```
Instale as dependências:
```bash
pip install streamlit opencv-python pillow numpy scikit-image mysql-connector-python pymongo matplotlib
```

▶️ Executando
A aplicação completa:
```bash
streamlit run app.py
```

Apenas a parte exclusiva de PDI:
```bash
streamlit run pdi.py
```

## RESULTADOS
<img src="./screenshots/Captura de tela 1.png">
<img src="./screenshots/Captura de tela 2.png">
<img src="./screenshots/Captura de tela 3.png">
<img src="./screenshots/Captura de tela 4.png">
<img src="./screenshots/Captura de tela 5.png">
<img src="./screenshots/Captura de tela 6.png">
<img src="./screenshots/Captura de tela 7.png">
<img src="./screenshots/Captura de tela 8.png">
<img src="./screenshots/Captura de tela 9.png">
<img src="./screenshots/Captura de tela 10.png">
