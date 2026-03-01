import cv2
import numpy as np
from skimage import img_as_float
from skimage.restoration import denoise_tv_chambolle

def clarear_imagem(gray, method, alpha=1.0, beta=30):
    if method == "Linear (alpha,beta)":
        return cv2.convertScaleAbs(gray, alpha=alpha, beta=beta)
    return gray

def aplicar_filtro(gray, filtro):
    if filtro == "Mediana":
        return cv2.medianBlur(gray, 11)

    elif filtro == "Difusão Anisotrópica":
        gray_float = img_as_float(gray)
        gray_aniso = denoise_tv_chambolle(gray_float, weight=0.2, channel_axis=None)
        return (gray_aniso * 255).astype(np.uint8)

    else:
        return gray
