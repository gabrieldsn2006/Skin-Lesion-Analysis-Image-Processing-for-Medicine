import numpy as np
import cv2
import streamlit as st
from scipy.interpolate import UnivariateSpline
import matplotlib.pyplot as plt
# import boxcounting


# def indice_irregularidade_borda(contour, tecnica=None):
# 	"""Calcula índices de irregularidade da borda de uma lesão.

# 	A função aceita ou um contorno no formato do OpenCV (Nx1x2 ou Nx2) ou
# 	uma máscara binária 2D (np.ndarray). Se for dada uma máscara, o maior
# 	contorno conectado é usado.

# 	Retorna um dicionário com as seguintes chaves:
# 	  - area: área do contorno (float)
# 	  - perimeter: comprimento do contorno (float)
# 	  - circularity: circularidade definida como 4*pi*area / perimeter^2
# 					 (vale 1 para um círculo perfeito; valores menores
# 					 indicam formas mais irregulares)
# 	  - irregularity_index: razão perimeter / (2*sqrt(pi*area))
# 					 (vale 1 para um círculo perfeito; valores maiores
# 					 indicam formas mais irregulares)

# 	Observação: foi usado um índice baseado em
# 	perímetro/x área; foi implementado as duas medidas mais comuns
# 	(circularidade e razão perímetro-área).

# 	Exemplo de uso:
# 	  res = indice_irregularidade_borda(mask)  # mask = np.uint8 binary image
# 	  print(res['irregularity_index'])

# 	"""

# 	if tecnica == "box_count":
# 		"""Implementar técnica de box counting : 
# 		    Este método é um dos mais populares algoritmos para calcular a dimensão 
# 			fractal de um objeto de forma irregular. Este método foi originalmente desenvolvido 
# 			por Voss (GONSCHOROWSKI, 2007). Segundo  Ethadtavakol,  Lucas  e  Sadri  (2010),  o  cálculo  da  dimensão  pode 
# 			ser  expresso  em  uma  relação  entre  D,  a  dimensão  por  similaridade,  e  "a",  indica  o 
# 			número de partes similares em um fator de redução (1/S):
# 			a & 1/S^D
# 			onde D é definido como:                            
# 			D = log(a) / log(1/S)                                      
# 			O Box-Counting tem como objetivo cobrir o fractal com uma grade de caixas 
# 			n-dimensionais ou hiper cubos todos com lado r, e conta-se o número de caixas não 
# 			vazias N, como mostra a Figura 20, onde pode ser usado recursivamente diferentes 
# 			tamanhos de cubos."""
# 		# construir máscara binária e contorno (cnt) a partir da entrada
        
        
# 		if isinstance(contour, np.ndarray) and contour.ndim == 2:
# 			mask = (contour > 0).astype(np.uint8)
# 			contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
# 			if not contours:
# 				return {'area': 0.0, 'perimeter': 0.0, 'circularity': 0.0, 'irregularity_index': 0.0, 'fractal_dimension': 0.0, 'contour': None}
# 			cnt = max(contours, key=cv2.contourArea)
# 			if cnt.ndim == 2 and cnt.shape[1] == 2:
# 				cnt = cnt.reshape((-1, 1, 2)).astype(np.int32)
# 			# criar máscara apenas do bounding box do contorno (para reduzir tamanho)
# 			x, y, w, h = cv2.boundingRect(cnt)
# 			mask = np.zeros((h, w), dtype=np.uint8)
# 			cnt_shift = cnt.copy()
# 			cnt_shift[:, 0, 0] -= x
# 			cnt_shift[:, 0, 1] -= y
# 			cv2.drawContours(mask, [cnt_shift], -1, 1, thickness=-1)
# 		else:
# 			# assume que foi passado um contorno (Nx1x2 ou Nx2)
# 			cnt = np.asarray(contour)
# 			if cnt.ndim == 2 and cnt.shape[1] == 2:
# 				cnt = cnt.reshape((-1, 1, 2)).astype(np.int32)
# 			# construir máscara a partir do contorno
# 			x, y, w, h = cv2.boundingRect(cnt)
# 			mask = np.zeros((h, w), dtype=np.uint8)
# 			cnt_shift = cnt.copy()
# 			cnt_shift[:, 0, 0] -= x
# 			cnt_shift[:, 0, 1] -= y
# 			cv2.drawContours(mask, [cnt_shift], -1, 1, thickness=-1)

# 		# medidas geométricas clássicas (área/perímetro/circularidade)
# 		area = float(cv2.contourArea(cnt))
# 		perimeter = float(cv2.arcLength(cnt, True))
# 		if area <= 0 or perimeter <= 0:
# 			circularity = 0.0
# 			irregularity = 0.0
# 		else:
# 			circularity = (4.0 * np.pi * area) / (perimeter ** 2)
# 			irregularity = perimeter / (2.0 * np.sqrt(np.pi * area))

# 		# algoritmo de box-counting
# 		h, w = mask.shape
# 		min_dim = min(h, w)
# 		# precisa de pelo menos duas escalas para ajustar uma reta
# 		if min_dim < 2:
# 			return {
# 				'area': area,
# 				'perimeter': perimeter,
# 				'circularity': float(circularity),
# 				'irregularity_index': float(0.0),
# 				'fractal_dimension': float(0.0),
# 				'contour': cnt
# 			}

# 		max_exp = int(np.floor(np.log2(min_dim)))
# 		sizes = np.array([2 ** i for i in range(max_exp, 0, -1)], dtype=int)

# 		N = []
# 		for s in sizes:
# 			# preencher imagem para que seja divisível por s
# 			pad_h = (s - (h % s)) % s
# 			pad_w = (s - (w % s)) % s
# 			padded = np.pad(mask, ((0, pad_h), (0, pad_w)), mode='constant', constant_values=0)
# 			H2, W2 = padded.shape
# 			# dividir em blocos s x s e verificar ocupação
# 			blocks = padded.reshape(H2 // s, s, W2 // s, s)
# 			occupied = blocks.any(axis=(1, 3))
# 			N.append(np.count_nonzero(occupied))

# 		N = np.array(N, dtype=float)
# 		valid = N > 0
# 		if valid.sum() < 2:
# 			fractal_dim = 0.0
# 		else:
# 			logS = np.log(sizes[valid])
# 			logN = np.log(N[valid])
# 			# ajuste linear: logN = m * logS + c  => dimensão fractal D = -m
# 			m, _ = np.polyfit(logS, logN, 1)
# 			fractal_dim = float(-m)

# 		# retornar dimensão fractal como índice de irregularidade (além das medidas clássicas)
# 		return {
# 			'area': area,
# 			'perimeter': perimeter,
# 			'circularity': float(circularity),
# 			'irregularity_index': float(fractal_dim),
# 			'fractal_dimension': float(fractal_dim),
# 			'contour': cnt
# 		}
# 	else:
# 		# se foi passada uma máscara (2D ndarray), extrai o maior contorno
# 		if isinstance(contour, np.ndarray) and contour.ndim == 2:
# 			mask = contour.astype(np.uint8)
# 			# findContours altera a imagem, passar cópia
# 			contours, _ = cv2.findContours(mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
# 			if not contours:
# 				return {'area': 0.0, 'perimeter': 0.0, 'circularity': 0.0, 'irregularity_index': 0.0, 'contour': None}
# 			# escolher o maior contorno por área
# 			contour = max(contours, key=cv2.contourArea)

# 		# garantir que o contorno esteja em formato Nx1x2 (OpenCV)
# 		cnt = np.asarray(contour)
# 		if cnt.ndim == 2 and cnt.shape[1] == 2:
# 			cnt = cnt.reshape((-1, 1, 2)).astype(np.int32)

# 		area = float(cv2.contourArea(cnt))
# 		perimeter = float(cv2.arcLength(cnt, True))

# 		# proteger contra divisões por zero
# 		if area <= 0 or perimeter <= 0:
# 			circularity = 0.0
# 			irregularity = 0.0
# 		else:
# 			circularity = (4.0 * np.pi * area) / (perimeter ** 2)
# 			irregularity = perimeter / (2.0 * np.sqrt(np.pi * area))

# 		return {
# 			'area': area,
# 			'perimeter': perimeter,
# 			'circularity': float(circularity),
# 			'irregularity_index': float(irregularity),
# 			'contour': cnt
# 		}



from scipy.interpolate import UnivariateSpline
from scipy.spatial.distance import euclidean
from scipy.ndimage import uniform_filter1d

def indice_b(mask, threshold_erro=5.0):
    """
    Extrai o Índice B (Border Index)
    
    Processo:
    1. Encontra os contornos da lesão
    2. Divide o contorno em 8 octantes (45° cada)
    3. Aproxima cada sub-contorno com spline de terceira ordem COM SUAVIZAÇÃO
    4. Calcula o erro RMS do ajuste para cada octante
    5. Classifica irregularidades (erro RMS > threshold)
    
    Args:
        mask: Imagem binária da máscara da lesão
        (cx, cy): centro da lesão
        threshold_erro: Limiar de erro RMS (em pixels) para considerar irregular
    
    Returns:
        score: Score de 0-8 (8 = regular, 0 = muito irregular)
        irregular_octants: Lista de octantes irregulares
        erros: Lista de erros RMS para cada octante
    """
    
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    
    if len(contours) == 0:
        return 0, [], []
    
    contorno = max(contours, key=cv2.contourArea)
    contorno = contorno.reshape(-1, 2).astype(np.float32)
    
    # Encontrar o centro do contorno
    M = cv2.moments(contorno)
    if M["m00"] != 0:
        cx = M["m10"] / M["m00"]
        cy = M["m01"] / M["m00"]
    else:
        cx, cy = contorno.mean(axis=0)
    
    # Converter para coordenadas polares relativas ao centro
    pontos_polares = []
    for ponto in contorno:
        x, y = ponto
        angulo = np.arctan2(y - cy, x - cx)
        raio = np.sqrt((x - cx)**2 + (y - cy)**2)
        pontos_polares.append((angulo, raio))
    
    pontos_polares = np.array(pontos_polares)
    
    # Ordenar por ângulo
    indices_ordenados = np.argsort(pontos_polares[:, 0])
    angulos_ord = pontos_polares[indices_ordenados, 0]
    raios_ord = pontos_polares[indices_ordenados, 1]
    
    angulos_ord = np.mod(angulos_ord, 2 * np.pi) # Normalizar ângulos para [0, 2π]
    
    n_octantes = 8 # Dividir em 8 octantes (45° cada)
    tamanho_octante = 2 * np.pi / n_octantes
    
    erros = []
    irregular_octants = []
    score = 0

    octants = {} # !
    
    for octante_idx in range(n_octantes):
        octants[octante_idx] = {} # !

        # Limites do octante
        inicio_ang = octante_idx * tamanho_octante
        fim_ang = (octante_idx + 1) * tamanho_octante
        
        # Encontrar pontos neste octante
        mascara_octante = (angulos_ord >= inicio_ang) & (angulos_ord < fim_ang)
        indices_octante = np.where(mascara_octante)[0]
        
        if len(indices_octante) < 4:  # Precisa de pelo menos 4 pontos para spline
            erros.append(np.inf)
            irregular_octants.append(octante_idx)
            continue
        
        x_octante = np.arange(len(indices_octante))
        y_octante = raios_ord[indices_octante]

        octants[octante_idx]['x_octante'] = x_octante # !
        octants[octante_idx]['y_octante'] = y_octante # !

        try:
            # Criar spline de terceira ordem (grau 3) COM SUAVIZAÇÃO REAL
            n_pontos = len(x_octante)
            
            # Calcular variância local (ruído esperado)
            if n_pontos > 2:
                diferencas = np.diff(y_octante)
                variancia_ruido = np.var(diferencas) if len(diferencas) > 1 else np.var(y_octante)
                s_value = variancia_ruido * n_pontos * 10
            else:
                s_value = len(x_octante)
            
            # UnivariateSpline com suavização
            spline = UnivariateSpline(x_octante, y_octante, k=min(3, len(x_octante)-1), s=s_value)
            
            # Calcular valores preditos
            y_pred = spline(x_octante)

            octants[octante_idx]['y_pred'] = y_pred # !
            
            # Calcular erro RMS (Root Mean Square) em PIXELS
            # Este é o desvio médio real do spline em relação aos pontos
            erro_rms = np.sqrt(np.mean((y_pred - y_octante)**2))
            
            octants[octante_idx]['error'] = erro_rms

            # Também calcular desvio máximo para referência
            # erro_max = np.max(np.abs(y_pred - y_octante))
            
            erros.append(erro_rms)
            octants[octante_idx]['error'] = erro_rms # !
            
            # Verificar se é irregular comparando com o threshold
            if erro_rms > threshold_erro:
                irregular_octants.append(octante_idx)
                score += 1 # Cada octante irregular adiciona 1 ao score
                octants[octante_idx]['irregular'] = True # !
            else: octants[octante_idx]['irregular'] = False # !
        
        except Exception as e:
            erros.append(np.inf)
            irregular_octants.append(octante_idx)
    
    return score, irregular_octants, erros, octants


def exibir_octants(octants, score):
    with st.expander(label=f"Octantes Irregulares: {score}", expanded=False):
        col_1, col_2 = st.columns(2)
        with col_1:
            plot_octant(octants, 0)
            plot_octant(octants, 2)
            plot_octant(octants, 4)
            plot_octant(octants, 6)
        with col_2:
            plot_octant(octants, 1)
            plot_octant(octants, 3)
            plot_octant(octants, 5)
            plot_octant(octants, 7)

def plot_octant(octants, i):
    fig, ax = plt.subplots()
    ax.plot(
        octants[i]['x_octante'], 
        octants[i]['y_octante'], 
        'b.', label='Pontos', markersize=4
    )
    ax.plot(
        octants[i]['x_octante'], 
        octants[i]['y_pred'], 
        'r-', label='Spline', linewidth=2.5
    )
    ax.vlines(
        octants[i]['x_octante'], 
        octants[i]['y_octante'], 
        octants[i]['y_pred'], 
        colors='gray', alpha=0.4, linewidth=1
    )
    cor_titulo = 'red' if octants[i]['irregular'] else 'green'
    ax.set_title(
        f"Octante {i}\nErro: {octants[i]['error']:.2f}px", 
        color=cor_titulo, fontweight='bold'
    )
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)