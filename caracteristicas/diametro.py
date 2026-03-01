import cv2
# CLasse de exmplo, será apagada depois.
def calcular_diametro(mask):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    indice_D = 0
    if contours:
        c = max(contours, key=cv2.contourArea)
        (_, _), radius = cv2.minEnclosingCircle(c)
        indice_D = radius * 2
    return indice_D


def indice_d(diametro_mm: float) -> int:
    """
    Converte o diâmetro (em mm) para o índice D do TDS (0 a 5).
    Baseado em faixas usadas em implementações computacionais da regra ABCD.
    """
    if diametro_mm < 6:
        return 0.0

    elif diametro_mm == 6:
        return 1.0
    elif diametro_mm == 7:
        return 2.0
    elif diametro_mm == 8:
        return 3.0
    elif diametro_mm == 9:
        return 4.0

    elif diametro_mm == 10:
        return 5.0
    
    elif diametro_mm > 10:
        return 5.0
