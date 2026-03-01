import cv2
import numpy as np

def aplicar_correcao_area(mask):

    mask_bin = (mask > 0).astype(np.uint8) * 255

    new_mask = np.zeros_like(mask_bin)


    # # REMOÇÃO DE COMPONENTES PEQUENOS
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask_bin, connectivity=8)
    
    # considerar apenas a maior das areas
    # print(len(stats[1:, cv2.CC_STAT_AREA]))

    if num_labels > 1:
        largest_label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        new_mask[labels == largest_label] = 255
    
    return new_mask

