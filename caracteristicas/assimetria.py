import cv2
# import matplotlib.pyplot as plt
import numpy as np
from skimage.color import rgb2lab
from pre_processamento.filtros import aplicar_filtro


def extrair_centro_e_eixos(mask):
    """Extrai o centro da lesão e os dois eixos principais: eixo principal e eixo ortogonal."""
    # mask: imagem binária (0 ou >0). Pode ser 0/255 ou booleano.
    mask_bin = (mask > 0).astype(np.uint8) * 255

    # Encontrar contornos (apenas o contorno externo mais relevante)
    contours, _ = cv2.findContours(mask_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if len(contours) == 0:
        return None, None, None, None

    # Usar o maior contorno por área
    cnt = max(contours, key=cv2.contourArea)

    # Calcular centro (centroide) via momentos
    M = cv2.moments(cnt)
    if M['m00'] == 0:
        cx, cy = np.mean(cnt.reshape(-1, 2), axis=0)
    else:
        cx = M['m10'] / M['m00']
        cy = M['m01'] / M['m00']

    # Calcular vetor principal: tentar ajuste de elipse (quando possível), senão PCA
    principal_vec = None
    if len(cnt) >= 5:
        try:
            (_, _), (MA, ma), ang = cv2.fitEllipse(cnt)
            # ang do OpenCV é o ângulo do eixo maior em graus (com referência horizontal)
            rad = np.deg2rad(ang)
            principal_vec = np.array([np.cos(rad), np.sin(rad)])
        except Exception:
            principal_vec = None

    if principal_vec is None:
        pts = cnt.reshape(-1, 2).astype(np.float32)
        mean = np.mean(pts, axis=0)
        cov = np.cov((pts - mean).T)
        eigvals, eigvecs = np.linalg.eigh(cov)
        principal_vec = eigvecs[:, np.argmax(eigvals)]
        # garantir vetor unitário
        principal_vec = principal_vec / np.linalg.norm(principal_vec)

    # Eixo ortogonal (rotaciona 90 graus)
    orth_vec = np.array([-principal_vec[1], principal_vec[0]])

    # Ângulos em graus (referencia horizontal, incremento anti-horário)
    ang_principal = np.degrees(np.arctan2(principal_vec[1], principal_vec[0]))
    ang_orth = np.degrees(np.arctan2(orth_vec[1], orth_vec[0]))

    # Normalizar para intervalo [-90, 90)
    def norm90(a):
        a = (a + 180) % 180 - 90
        return a
    ang_principal = norm90(ang_principal)
    ang_orth = norm90(ang_orth)

    return (cx, cy), (ang_principal, ang_orth), (principal_vec, orth_vec)


def rotacionar_em_centro(img, centro, ang_deg, interp=cv2.INTER_LINEAR, border_value=(0,0,0)):
    """Rotaciona `img` em torno do ponto `centro` (cx,cy) em graus no sentido anti-horário."""
    (cx, cy) = (float(centro[0]), float(centro[1]))
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((cx, cy), ang_deg, 1.0)
    rotated = cv2.warpAffine(img, M, (w, h), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=border_value)
    return rotated


# def aplicar_M(p, M):
#     x, y = p
#     xp = M[0,0]*x + M[0,1]*y + M[0,2]
#     yp = M[1,0]*x + M[1,1]*y + M[1,2]
#     return (int(round(xp)), int(round(yp)))


def calcular_assimetria_formato(mask_rotacionada, centro):
    """
    Calcula a assimetria do formato da lesão nos eixos horizontal e vertical.
    
    Args:
        mask_rotacionada: máscara binária (0/255) da lesão já rotacionada para alinhar 
                         o eixo principal na vertical.
    
    Returns:
        dict com chaves:
        - 'assimetria_vertical': float (0-100), percentual de diferença entre left/right
        - 'assimetria_horizontal': float (0-100), percentual de diferença entre top/bottom
        - 'eh_asimetrica_vertical': bool, True se assimetria_vertical > 2%
        - 'eh_asimetrica_horizontal': bool, True se assimetria_horizontal > 2%
        - 'area_lesao': int, número de pixels brancos (lesão)
        - 'area_left': int, pixels brancos na metade esquerda
        - 'area_right': int, pixels brancos na metade direita
        - 'area_top': int, pixels brancos na metade superior
        - 'area_bottom': int, pixels brancos na metade inferior
    """
    # Garantir que mask_rotacionada é binária (0 ou 255)
    mask_bin = (mask_rotacionada > 0).astype(np.uint8) * 255
    h, w = mask_bin.shape[:2]
    
    # Calcular área total (número de pixels brancos)
    area_total = np.count_nonzero(mask_bin)
    
    if area_total == 0:
        return {
            'assimetria_vertical': 0.0,
            'assimetria_horizontal': 0.0,
            'eh_asimetrica_vertical': False,
            'eh_asimetrica_horizontal': False,
            'area_lesao': 0,
            'area_left': 0,
            'area_right': 0,
            'area_top': 0,
            'area_bottom': 0
        }
    
    # Dividir nos eixos
    cx, cy = centro
    mid_x = int(round(cx)) # mid_x = w // 2
    mid_y = int(round(cy)) # mid_y = h // 2
    
    # Extrair regiões
    left_half = mask_bin[:, :mid_x]
    right_half = mask_bin[:, mid_x:]
    top_half = mask_bin[:mid_y, :]
    bottom_half = mask_bin[mid_y:, :]
    
    # Contar pixels brancos em cada região
    area_left = np.count_nonzero(left_half)
    area_right = np.count_nonzero(right_half)
    area_top = np.count_nonzero(top_half)
    area_bottom = np.count_nonzero(bottom_half)
    
    # Calcular diferenças absolutas
    diff_vertical = abs(area_left - area_right)
    diff_horizontal = abs(area_top - area_bottom)
    
    # Calcular percentuais em relação à área total
    assimetria_vertical_pct = (diff_vertical / area_total) * 100.0
    assimetria_horizontal_pct = (diff_horizontal / area_total) * 100.0
    
    # Verificar se ultrapassa 2%
    eh_asimetrica_vertical = assimetria_vertical_pct > 2.0
    eh_asimetrica_horizontal = assimetria_horizontal_pct > 2.0
    
    return {
        'assimetria_vertical': assimetria_vertical_pct,
        'assimetria_horizontal': assimetria_horizontal_pct,
        'eh_asimetrica_vertical': eh_asimetrica_vertical,
        'eh_asimetrica_horizontal': eh_asimetrica_horizontal,
        'area_lesao': int(area_total),
        'area_left': int(area_left),
        'area_right': int(area_right),
        'area_top': int(area_top),
        'area_bottom': int(area_bottom)
    }



def highlight_status_a(val):
    print(val)
    if val == 'Assimétrica':
        color = "rgba(255, 0, 0, 0.25)"   # vermelho suave
    else:
        color = "rgba(0, 200, 0, 0.25)"   # verde suave
    return f"background-color: {color}; font-weight: bold;"


def calcular_assimetria_brilho(gray_rotacionada, mask_rotacionada, centro):
    """
    Calcula a assimetria de brilho (intensidade luminosa) da lesão nos eixos horizontal e vertical.
    
    Args:
        gray_rotacionada: imagem em escala de cinza (0-255) já rotacionada para alinhar 
                         o eixo principal na vertical.
        mask_rotacionada: máscara binária (0/255) da lesão já rotacionada para alinhar 
                         o eixo principal na vertical.
    
    Returns:
        dict com chaves:
        - 'assimetria_brilho_vertical': float (0-100), percentual de diferença entre 
          brilho médio left/right relativo ao brilho médio total da lesão
        - 'assimetria_brilho_horizontal': float (0-100), percentual de diferença entre 
          brilho médio top/bottom relativo ao brilho médio total da lesão
        - 'eh_asimetrica_brilho_vertical': bool, True se assimetria > 3%
        - 'eh_asimetrica_brilho_horizontal': bool, True se assimetria > 3%
        - 'brilho_medio_lesao': float, intensidade luminosa média da lesão
        - 'brilho_medio_left': float, intensidade luminosa média da metade esquerda
        - 'brilho_medio_right': float, intensidade luminosa média da metade direita
        - 'brilho_medio_top': float, intensidade luminosa média da metade superior
        - 'brilho_medio_bottom': float, intensidade luminosa média da metade inferior
    """
    # Garantir que mask_rotacionada é binária (0 ou 255)
    mask_bin = (mask_rotacionada > 0).astype(np.uint8)
    
    # Garantir que gray_rotacionada está em escala correta (0-255)
    gray_bin = gray_rotacionada.astype(np.float32)
    
    h, w = mask_bin.shape[:2]

    # Calcular brilho médio total da lesão (apenas pixels dentro da máscara)
    pixels_lesao = gray_bin[mask_bin > 0]
    
    if len(pixels_lesao) == 0:
        return {
            'assimetria_brilho_vertical': 0.0,
            'assimetria_brilho_horizontal': 0.0,
            'eh_asimetrica_brilho_vertical': False,
            'eh_asimetrica_brilho_horizontal': False,
            'brilho_medio_lesao': 0.0,
            'brilho_medio_left': 0.0,
            'brilho_medio_right': 0.0,
            'brilho_medio_top': 0.0,
            'brilho_medio_bottom': 0.0
        }
    
    brilho_medio_total = np.mean(pixels_lesao)
    
    # Dividir nos eixos
    cx, cy = centro
    mid_x = int(round(cx)) # mid_x = w // 2
    mid_y = int(round(cy)) # mid_y = h // 2
    
    # Extrair regiões de máscara
    left_half_mask = mask_bin[:, :mid_x]
    right_half_mask = mask_bin[:, mid_x:]
    top_half_mask = mask_bin[:mid_y, :]
    bottom_half_mask = mask_bin[mid_y:, :]
    
    # Extrair regiões de intensidade (apenas onde a máscara é branca)
    left_half_gray = gray_bin[:, :mid_x][left_half_mask > 0]
    right_half_gray = gray_bin[:, mid_x:][right_half_mask > 0]
    top_half_gray = gray_bin[:mid_y, :][top_half_mask > 0]
    bottom_half_gray = gray_bin[mid_y:, :][bottom_half_mask > 0]
    
    # Calcular brilho médio em cada região
    brilho_left = np.mean(left_half_gray) if len(left_half_gray) > 0 else 0.0
    brilho_right = np.mean(right_half_gray) if len(right_half_gray) > 0 else 0.0
    brilho_top = np.mean(top_half_gray) if len(top_half_gray) > 0 else 0.0
    brilho_bottom = np.mean(bottom_half_gray) if len(bottom_half_gray) > 0 else 0.0
    
    # Calcular diferenças absolutas
    diff_brilho_vertical = abs(brilho_left - brilho_right)
    diff_brilho_horizontal = abs(brilho_top - brilho_bottom)
    
    # Calcular percentuais em relação ao brilho médio total
    assimetria_brilho_vertical_pct = (diff_brilho_vertical / brilho_medio_total) * 100.0 if brilho_medio_total > 0 else 0.0
    assimetria_brilho_horizontal_pct = (diff_brilho_horizontal / brilho_medio_total) * 100.0 if brilho_medio_total > 0 else 0.0
    
    # Verificar se ultrapassa 3%
    eh_asimetrica_vertical = assimetria_brilho_vertical_pct > 3.0
    eh_asimetrica_horizontal = assimetria_brilho_horizontal_pct > 3.0
    
    return {
        'assimetria_brilho_vertical': assimetria_brilho_vertical_pct,
        'assimetria_brilho_horizontal': assimetria_brilho_horizontal_pct,
        'eh_asimetrica_brilho_vertical': eh_asimetrica_vertical,
        'eh_asimetrica_brilho_horizontal': eh_asimetrica_horizontal,
        'brilho_medio_lesao': float(brilho_medio_total),
        'brilho_medio_left': float(brilho_left),
        'brilho_medio_right': float(brilho_right),
        'brilho_medio_top': float(brilho_top),
        'brilho_medio_bottom': float(brilho_bottom)
    }


def extrai_blocos(mask, img, block_size=20, min_fraction=0.75):
    h, w = mask.shape
    blocos = []

    for y in range(0, h - block_size + 1, block_size):
        for x in range(0, w - block_size + 1, block_size):

            block_mask = mask[y:y+block_size, x:x+block_size]
            block_img = img[y:y+block_size, x:x+block_size]

            # porcentagem do bloco dentro da lesão
            frac = np.mean(block_mask > 0)

            if frac >= min_fraction:
                blocos.append({
                    "x": x,
                    "y": y,
                    "frac": frac,
                    "mask": block_mask,
                    "img": block_img
                })

    return blocos


def media_lab_do_bloco(block_img, block_mask=None):
    """
    Converte o bloco (RGB) para L*a*b via skimage e retorna a média dos canais L,a,b.
    
    Se block_mask for fornecido, calcula a média apenas dos pixels dentro da máscara.
    
    Args:
        block_img: bloco RGB uint8 (0-255)
        block_mask: bloco binário (0/255) da máscara (opcional)
        
    Returns:
        array com média [L, a, b]
    """
    # skimage.rgb2lab espera float no intervalo [0,1]
    lab = rgb2lab(block_img / 255.0)
    
    if block_mask is not None:
        # Usar apenas pixels dentro da máscara
        mask_bin = (block_mask > 0).astype(bool)
        lab_masked = lab[mask_bin]
        if len(lab_masked) > 0:
            return lab_masked.mean(axis=0)
        else:
            return np.array([0.0, 0.0, 0.0])
    
    return lab.reshape(-1, 3).mean(axis=0)


def encontra_par_simetrico(bloco, blocos, eixo="horizontal", centro=None, block_size=20):
    """
    Encontra o bloco simétrico a `bloco` em relação ao centro `centro`.
    
    Se `centro` for None, estima a partir dos blocos disponíveis.

    Parâmetros:
    - eixo="horizontal": simetria em X (espelhar em relação ao eixo vertical que passa por `centro`)
    - eixo="vertical": simetria em Y (espelhar em relação ao eixo horizontal que passa por `centro`)
    
    Retorna o bloco correspondente ou None se não encontrado.
    """
    bx, by = bloco["x"], bloco["y"]

    # Calcular centro de referência a partir dos blocos se não dado
    if centro is None:
        xs = [b["x"] for b in blocos]
        ys = [b["y"] for b in blocos]
        if len(xs) == 0 or len(ys) == 0:
            return None
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        cx = (min_x + max_x + block_size) / 2.0
        cy = (min_y + max_y + block_size) / 2.0
    else:
        cx, cy = centro

    # Centro do bloco (em coordenadas contínuas)
    bx_c = bx + block_size / 2.0
    by_c = by + block_size / 2.0

    if eixo == "vertical": # horizontal
        # espelha em relação ao eixo vertical que passa por cx
        x_m = 2 * cx - bx_c
        # snap para grid
        target_x = int(round((x_m - block_size / 2.0) / block_size) * block_size)
        target_y = by
    elif eixo == "horizontal": # horizontal
        # espelha em relação ao eixo horizontal que passa por cy
        y_m = 2 * cy - by_c
        # snap para grid
        target_y = int(round((y_m - block_size / 2.0) / block_size) * block_size)
        target_x = bx
    else:
        return None

    # Buscar bloco com coordenadas exatas (top-left)
    for b in blocos:
        if b["x"] == target_x and b["y"] == target_y:
            return b
    return None


def calcula_assimetria_por_eixo(blocos, eixo, centro=None, block_size=20, jnd_threshold=6.0):
    """
    Para um conjunto de blocos (extraidos por extrai_blocos), computa quantos pares
    são simétricos vs assimétricos no `eixo` especificado.
    
    Retorna: simetricos, assimetricos, distancias (lista de distâncias LAB entre pares),
             pares_encontrados (lista de tuplas (bloco1, bloco2, dist, eh_simetrico))
    """
    simetricos = 0
    assimetricos = 0
    usados = set()
    distancias = []
    pares_encontrados = []

    for i, bloco in enumerate(blocos):
        if i in usados:
            continue

        par = encontra_par_simetrico(bloco, blocos, eixo=eixo, centro=centro, block_size=block_size)

        if par is None:
            assimetricos += 1
            continue

        try:
            j = blocos.index(par)
        except ValueError:
            assimetricos += 1
            continue

        usados.add(i)
        usados.add(j)

        # Calcular média LAB usando apenas pixels dentro da máscara
        c1 = media_lab_do_bloco(bloco["img"], bloco["mask"])
        c2 = media_lab_do_bloco(par["img"], par["mask"])

        dist = np.linalg.norm(c1 - c2)
        distancias.append(dist)

        # JND threshold: se distancia <= jnd_threshold => percebido como simétrico
        eh_simetrico = dist <= jnd_threshold
        if eh_simetrico:
            simetricos += 1
        else:
            assimetricos += 1
        
        pares_encontrados.append({
            "bloco1": bloco,
            "bloco2": par,
            "dist": dist,
            "eh_simetrico": eh_simetrico
        })

    return simetricos, assimetricos, distancias, pares_encontrados


def calcular_assimetria_cor(mask_rot, img_rot, centro=None, block_size=20, min_fraction=0.75, jnd_threshold=6.0):
    """
    Calcula a assimetria de cores dividindo a imagem em blocos e comparando pares simétricos
    usando distância Euclidiana em espaço L*a*b.

    Args:
        mask_rot: máscara rotacionada (binária)
        img_rot: imagem RGB rotacionada (uint8)
        centro: tupla (cx,cy) do centro da lesão na imagem rotacionada (opcional)
        block_size: tamanho do bloco (padrão 20)
        min_fraction: fração mínima do bloco dentro da lesão para ser considerado
        jnd_threshold: limite de JND (<=) para considerar bloco simétrico (padrão 6)

    Returns: dicionário com contagens, listas de distâncias, e pares por eixo
    """
    blocos = extrai_blocos(mask_rot, img_rot, block_size=block_size, min_fraction=min_fraction)

    sim_h, assim_h, dist_h, pares_h = calcula_assimetria_por_eixo(blocos, eixo="horizontal", centro=centro, block_size=block_size, jnd_threshold=jnd_threshold)
    sim_v, assim_v, dist_v, pares_v = calcula_assimetria_por_eixo(blocos, eixo="vertical", centro=centro, block_size=block_size, jnd_threshold=jnd_threshold)

    return {
        "blocos": blocos,
        "num_blocos": len(blocos),
        
        "simetricos_horizontal": sim_h,
        "assimetricos_horizontal": assim_h,
        "dist_horizontal": dist_h,
        "pares_horizontal": pares_h,
        "simetria_horizontal": sim_h > assim_h,

        "simetricos_vertical": sim_v,
        "assimetricos_vertical": assim_v,
        "dist_vertical": dist_v,
        "pares_vertical": pares_v,
        "simetria_vertical": sim_v > assim_v
    }


def textos_topo_base(img, txt_top, txt_bottom,
                     font=cv2.FONT_HERSHEY_SIMPLEX,
                     scale=1.0, color=(255,255,255), thickness=2):
    """
    Coloca dois textos centralizados horizontalmente:
    - txt_top no topo
    - txt_bottom na parte inferior
    """
    h, w = img.shape[:2]

    # --- Texto superior ---
    (tw, th), _ = cv2.getTextSize(txt_top, font, scale, thickness)
    x_top = (w - tw) // 2 - 50
    y_top = th + 10  # pequeno offset
    cv2.putText(img, txt_top, (x_top, y_top), font, scale, color, thickness, cv2.LINE_AA)

    # --- Texto inferior ---
    (tw, th), _ = cv2.getTextSize(txt_bottom, font, scale, thickness)
    x_bottom = (w - tw) // 2 - 50
    y_bottom = h - 10
    cv2.putText(img, txt_bottom, (x_bottom, y_bottom), font, scale, color, thickness, cv2.LINE_AA)

    return img


def textos_esq_dir(img, txt_left, txt_right,
                   font=cv2.FONT_HERSHEY_SIMPLEX,
                   scale=1.0, color=(255,255,255), thickness=2):
    """
    Coloca dois textos centralizados verticalmente:
    - txt_left alinhado à esquerda
    - txt_right alinhado à direita
    """
    h, w = img.shape[:2]

    # --- Texto esquerdo ---
    (tw, th), _ = cv2.getTextSize(txt_left, font, scale, thickness)
    x_left = 10
    y_left = (h // 2) + (th // 2) - 30
    cv2.putText(img, txt_left, (x_left, y_left), font, scale, color, thickness, cv2.LINE_AA)

    # --- Texto direito ---
    (tw, th), _ = cv2.getTextSize(txt_right, font, scale, thickness)
    x_right = w - tw - 10
    y_right = (h // 2) + (th // 2) - 30
    cv2.putText(img, txt_right, (x_right, y_right), font, scale, color, thickness, cv2.LINE_AA)

    return img