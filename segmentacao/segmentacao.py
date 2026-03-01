import cv2
import numpy as np

def segmentar_lesao(gray_proc):
    # Segmentação Otsu
    _, mask = cv2.threshold(gray_proc, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Abertura e fechamento morfológico
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    mask = cv2.bitwise_not(mask)

    mask_bin = (mask > 0).astype(np.uint8) * 255
    new_mask = np.zeros_like(mask_bin)

    # REMOÇÃO DE COMPONENTES PEQUENOS
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask_bin, connectivity=8)
    
    # CONSIDERAR APENAS A MAIOR ÁREA
    if num_labels > 1:
        largest_label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        new_mask[labels == largest_label] = 255
    
    return new_mask

