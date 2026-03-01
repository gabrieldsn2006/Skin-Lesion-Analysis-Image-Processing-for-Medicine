import numpy as np
import cv2

#function to detect colors in the lesion area
def detectar_cores(mask, image):
    # Imagem original com apenas a área da lesão
    return cv2.bitwise_and(image, image, mask=mask)


def indice_homogeneidade_cores(mask, image):
    """
    Calcula o índice de homogeneidade das cores na área da lesão.
    Quanto menor o valor, mais homogênea é a cor.
    """
    # Isola apenas os pixels da lesão
    lesion_pixels = image[mask > 0]
    if lesion_pixels.size == 0:
        return 0.0

    # Converte para HSV
    #image_hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    lesion_RGB = image[mask > 0]

    # Calcula o desvio padrão de cada canal
    std_R = np.std(lesion_RGB[:, 0])/255.0  # Normaliza para [0,1]
    std_G = np.std(lesion_RGB[:, 1])/255.0
    std_B = np.std(lesion_RGB[:, 2])/255.0
    # Índice bruto de dispersão entre canais (quanto maior, menos homogêneo)
    raw_dispersion = np.std([std_R, std_G, std_B])

    # --- MAPEAMENTO EMPÍRICO FIXO ---
    # Para tornar o índice comparável entre imagens e garantir intervalo [0,1],
    # mapeamos `raw_dispersion` para um intervalo empírico fixo [min_disp, max_disp].
    # - min_disp: valor de dispersão correspondente à LESÃO mais homogênea (por ex. 0.0)
    # - max_disp: valor de dispersão correspondente à LESÃO menos homogênea possível
    # Estes valores são empíricos e podem ser ajustados conforme o dataset.
    min_disp = 0.777
    max_disp = 0.999  # valor empírico padrão (ajustável). Veja observações abaixo.

    # Normaliza e limita no intervalo [0,1]
    if max_disp <= min_disp:
        # Proteção contra configuração inválida
        normalized = 0.0
    else:
        normalized = (raw_dispersion - min_disp) / (max_disp - min_disp)
        normalized = np.clip(normalized, 0.0, 1.0)

    # Queremos: 1.0 = mais homogênea, 0.0 = menos homogênea (lesão)
    homogeneity_index = 1.0 - normalized

    print(f"std_R: {std_R:.4f}, std_G: {std_G:.4f}, std_B: {std_B:.4f}, raw_disp: {raw_dispersion:.4f}, normalized: {normalized:.4f}, homogeneity: {homogeneity_index:.4f}")
    return float(homogeneity_index)
    
    # OBS: no PDF: Melanomas malignos possuem maior variação entre mais de um tom de cor, pois os três níveis 
    # RGB possuem valores próximos, indicando que há uma coloração em quantidade de pixels semelhante entre elas, 
    # mostrando que são tons bem acentuados (grande presença de tons avermelhados, esverdiados e azulados em uma única lesão).


# Função para detectar cores suspeitas na lesão
def indice_c(lesion, imagem_original, color_list=None, pixel_threshold=0.4, percentage_threshold=0.05):
    """
    Detecta cores suspeitas em uma lesão através de distância Euclidiana normalizada.
    
    Parâmetros:
    - lesion: máscara da lesão isolada
    - imagem_original: imagem original em RGB
    - color_list: lista de cores suspeitas em RGB
    - pixel_threshold: limiar de distância normalizada (padrão 0.4)
    - percentage_threshold: limiar de porcentagem de pixels (padrão 5%)
    
    Retorna:
    - Dicionário com informações sobre cores detectadas
    - Total de cores identificadas
    """

    if color_list is None:
        WHITE       = (197, 188, 217)
        BLACK       = ( 41,  31,  30)
        RED         = (118,  21,  17)
        LIGHT_BROWN = (163,  82,  16)
        DARK_BROWN  = (135,  44,   5)
        BLUE_GRAY   = (113, 108, 139)
        COULOR_LIST = [WHITE, BLACK, RED, LIGHT_BROWN, DARK_BROWN, BLUE_GRAY]
        color_list = COULOR_LIST

    height, width = lesion.shape[:2] # Obter dimensões da imagem
    
    color_names = ['WHITE', 'BLACK', 'RED', 'LIGHT_BROWN', 'DARK_BROWN', 'BLUE_GRAY']
    color_pixels_count = {name: 0 for name in color_names} # Inicializar contadores para cada cor
    

    max_distance = np.sqrt(255**2 + 255**2 + 255**2) # Máximo valor de distância euclidiana possível para normalização
    
    lesion_pixels_total = np.count_nonzero(lesion) # Total de pixels na lesão
    percentage_min = lesion_pixels_total * percentage_threshold
    
    print(f"Total de pixels na lesão: {lesion_pixels_total}")
    print(f"Mínimo de pixels para cor válida (5%): {percentage_min:.0f} pixels")
    print("-" * 60)
    
    
    for y in range(height): # Percorrer cada pixel da lesão
        for x in range(width):
            
            if lesion[y, x] > 0: # Verificar se o pixel está dentro da lesão
                pixel_rgb = imagem_original[y, x] # Obter valor RGB do pixel
                
                # Encontrar a cor MAIS PRÓXIMA para este pixel
                min_distance = float('inf')
                closest_color = None
                for color_name, color_rgb in zip(color_names, color_list):
                    r_diff = float(pixel_rgb[0]) - float(color_rgb[0])
                    g_diff = float(pixel_rgb[1]) - float(color_rgb[1])
                    b_diff = float(pixel_rgb[2]) - float(color_rgb[2])
                    euclidean_distance = np.sqrt(r_diff**2 + g_diff**2 + b_diff**2)
                    normalized_distance = euclidean_distance / max_distance
                    if normalized_distance < min_distance:
                        min_distance = normalized_distance
                        closest_color = color_name
                # Contar o pixel apenas para a cor mais próxima, se atender ao threshold
                if min_distance < pixel_threshold and closest_color is not None:
                    color_pixels_count[closest_color] += 1
    
    # Verificar quais cores foram identificadas (> 5% dos pixels da lesão)
    colors_identified = {}
    total_colors_found = 0
    
    print("\nResultados da detecção de cores:")
    print("-" * 60)
    
    for color_name, count in color_pixels_count.items():
        percentage = (count / lesion_pixels_total * 100) if lesion_pixels_total > 0 else 0
        
        if count > percentage_min:
            colors_identified[color_name] = {
                'pixels': count,
                'percentage': percentage
            }
            total_colors_found += 1
            status = "✓ IDENTIFICADA"
        else:
            status = "✗ NÃO IDENTIFICADA"
        
        print(f"{color_name:12} | Pixels: {count:6} ({percentage:5.2f}%) | {status}")
    
    print("-" * 60)
    print(f"\nTotal de cores identificadas: {total_colors_found}/6")
    
    return {
        'colors_identified': colors_identified,
        'total_colors': total_colors_found,
        'all_counts': color_pixels_count,
        'lesion_total_pixels': lesion_pixels_total,
        'percentage_min': percentage_min
    }


def highlight_status_c(val):
    if val == "Identificada":
        color = "rgba(0, 200, 0, 0.25)"   # verde suave
    else:
        color = "rgba(255, 0, 0, 0.25)"   # vermelho suave
    return f"background-color: {color}; font-weight: bold;"

def highlight_colors(val):
    if val == "WHITE":
        color = "rgb(197, 188, 217)"
    elif val == "BLACK":
        color = "rgb(41, 31, 30)"
    elif val == "RED":
        color = "rgb(118, 21, 17)"
    elif val == "LIGHT_BROWN":
        color = "rgb(163, 82, 16)"
    elif val == "DARK_BROWN":
        color = "rgb(135, 44, 5)"
    elif val == "BLUE_GRAY":
        color = "rgb(113, 108, 139)"
    return f"background-color: {color}; font-weight: bold;"