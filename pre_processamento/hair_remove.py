# import libs
import cv2
import matplotlib.pyplot as plt
import numpy as np
from skimage import morphology, measure
from scipy import ndimage
from scipy.ndimage import gaussian_filter

class HairRemovalDermoscopy:
    """
    Algoritmo de detecção e remoção de pelos em imagens dermoscópicas
    usando o método de Curvatura Principal Adaptativa.
    """
    
    def __init__(self, sigma: float = 2.0, threshold_percentile: float = 95):
        """
        Parâmetros:
        -----------
        sigma : float
            Desvio padrão do filtro Gaussiano para suavização
        threshold_percentile : float
            Percentil para binarização da máscara (0-100)
        """
        self.sigma = sigma
        self.threshold_percentile = threshold_percentile
    
    def compute_hessian_eigenvalues(self, image_gray: np.ndarray):
        """
        Calcula os autovalores da matriz Hessiana para cada pixel.
        
        A matriz Hessiana H(x;σ) é definida como:
        H = [[∂²w/∂x₁², ∂²w/∂x₁∂x₂],
             [∂²w/∂x₁∂x₂, ∂²w/∂x₂²]]
        
        onde w = G_σ * imagem (convolução com filtro Gaussiano)
        
        Parâmetros:
        -----------
        image_gray : np.ndarray
            Imagem em escala de cinza normalizada [0, 1]
            
        Retorna:
        --------
        lambda_max, lambda_min : Tuple[np.ndarray, np.ndarray]
            Autovalores máximo (λ⁺) e mínimo (λ⁻) da Hessiana
        """
        # Aplicar filtro Gaussiano: G_σ(y) = (1/2πσ²) × exp(-(y₁² + y₂²)/2σ²)
        smoothed = gaussian_filter(image_gray, sigma=self.sigma)
        
        # Calcular derivadas de segunda ordem
        # ∂²w/∂x₁² (segunda derivada em relação a x)
        Ixx = ndimage.gaussian_filter(smoothed, sigma=self.sigma, order=[2, 0])
        
        # ∂²w/∂x₂² (segunda derivada em relação a y)
        Iyy = ndimage.gaussian_filter(smoothed, sigma=self.sigma, order=[0, 2])
        
        # ∂²w/∂x₁∂x₂ (derivada mista)
        Ixy = ndimage.gaussian_filter(smoothed, sigma=self.sigma, order=[1, 1])
        
        # Calcular autovalores da matriz Hessiana 2x2 para cada pixel
        # Para matriz [[a, b], [b, c]], os autovalores são:
        # λ = (a + c ± √((a - c)² + 4b²)) / 2
        
        trace = Ixx + Iyy  # a + c
        determinant = Ixx * Iyy - Ixy**2  # ac - b²
        
        # Discriminante: √((a - c)² + 4b²) = √(trace² - 4*det)
        discriminant = np.sqrt(np.maximum(trace**2 - 4*determinant, 0))
        
        # Autovalores (ordenados por magnitude)
        lambda_1 = (trace + discriminant) / 2
        lambda_2 = (trace - discriminant) / 2
        
        # λ⁺ (maior magnitude) e λ⁻ (menor magnitude)
        lambda_max = np.maximum(np.abs(lambda_1), np.abs(lambda_2))
        lambda_min = np.minimum(np.abs(lambda_1), np.abs(lambda_2))
        
        return lambda_max, lambda_min
    
    def detect_hair(self, image: np.ndarray):
        """
        Detecta pelos na imagem usando Curvatura Principal Adaptativa.
        
        Curvatura Principal Adaptativa: Λ = (3λ⁺ + λ⁻) / 2
        
        Esta medida é sensível a estruturas alongadas (pelos) pois:
        - Para pelos: λ⁺ >> λ⁻ → Λ é grande
        - Para regiões uniformes: λ⁺ ≈ λ⁻ ≈ 0 → Λ é pequeno
        
        Parâmetros:
        -----------
        image : np.ndarray
            Imagem RGB de entrada (shape: H x W x 3)
            
        Retorna:
        --------
        curvature_map : np.ndarray
            Mapa de curvatura principal adaptativa
        hair_mask : np.ndarray
            Máscara binária dos pelos detectados (uint8)
        """
        # Converter RGB para escala de cinza usando ponderação perceptual
        # Luminância = 0.299*R + 0.587*G + 0.114*B
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        gray_normalized = gray.astype(np.float64) / 255.0
        
        # Calcular autovalores da Hessiana
        lambda_max, lambda_min = self.compute_hessian_eigenvalues(gray_normalized)
        
        # Curvatura Principal Adaptativa: Λ = (3λ⁺ + λ⁻) / 2
        # O fator 3 enfatiza a contribuição do autovalor máximo
        curvature_map = (3 * lambda_max + lambda_min) / 2
        
        # Normalizar para visualização
        curvature_normalized = cv2.normalize(curvature_map, None, 0, 255, 
                                            cv2.NORM_MINMAX).astype(np.uint8)
        
        # Criar máscara binária usando threshold adaptativo baseado em percentil
        # Isso se adapta automaticamente à intensidade dos pelos na imagem
        threshold_value = np.percentile(curvature_map, self.threshold_percentile)
        hair_mask = (curvature_map > threshold_value).astype(np.uint8) * 255
        
        # Morfologia: remover ruído pequeno e conectar componentes próximos
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        
        # Opening: remove ruído
        hair_mask = cv2.morphologyEx(hair_mask, cv2.MORPH_OPEN, kernel, iterations=1)
        
        # Closing: preenche gaps em pelos
        hair_mask = cv2.morphologyEx(hair_mask, cv2.MORPH_CLOSE, kernel, iterations=2)
        
        return curvature_normalized, hair_mask
    
    def remove_hair(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Remove pelos da imagem usando inpainting.
        
        O método Telea (Fast Marching) propaga informação de pixels vizinhos
        para preencher as regiões mascaradas de forma suave.
        
        Parâmetros:
        -----------
        image : np.ndarray
            Imagem RGB original
        mask : np.ndarray
            Máscara binária dos pelos (255 = pelo, 0 = pele)
            
        Retorna:
        --------
        result : np.ndarray
            Imagem com pelos removidos
        """
        # Dilatar máscara ligeiramente para garantir remoção completa
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        mask_dilated = cv2.dilate(mask, kernel, iterations=2)
        
        # Aplicar inpainting
        # cv2.INPAINT_TELEA: Fast Marching Method (melhor para texturas finas)
        # cv2.INPAINT_NS: Navier-Stokes (melhor para estruturas maiores)
        result = cv2.inpaint(image, mask_dilated, 
                            inpaintRadius=5, 
                            flags=cv2.INPAINT_TELEA)
        
        return result
    
    def process(self, image: np.ndarray):
        """
        Pipeline completo: detecção + remoção de pelos.
        
        Parâmetros:
        -----------
        image : np.ndarray
            Imagem RGB de entrada
            
        Retorna:
        --------
        result : np.ndarray
            Imagem final sem pelos
        curvature_map : np.ndarray
            Mapa de curvatura
        hair_mask : np.ndarray
            Máscara de pelos
        """
        # print("🔍 Detectando pelos...")
        curvature_map, hair_mask = self.detect_hair(image)
        
        # print("🧹 Removendo pelos...")
        result = self.remove_hair(image, hair_mask)
        
        return result, curvature_map, hair_mask
    
    def visualize_results(self, original: np.ndarray, curvature: np.ndarray, 
                         mask: np.ndarray, result: np.ndarray):
        """
        Visualiza resultados em subplot 2x2.
        """
        # fig, axes = plt.subplots(2, 2, figsize=(14, 12))
        
        # # Original
        # axes[0, 0].imshow(original)
        # axes[0, 0].set_title('Imagem Original', fontsize=14, fontweight='bold')
        # axes[0, 0].axis('off')
        
        # # Mapa de Curvatura
        # im1 = axes[0, 1].imshow(curvature, cmap='hot')
        # axes[0, 1].set_title('Curvatura Principal Adaptativa\nΛ = (3λ⁺ + λ⁻)/2', 
        #                     fontsize=14, fontweight='bold')
        # axes[0, 1].axis('off')
        # plt.colorbar(im1, ax=axes[0, 1], fraction=0.046, pad=0.04)
        
        # # Máscara de Pelos
        # axes[1, 0].imshow(mask, cmap='gray')
        # axes[1, 0].set_title('Máscara Binária de Pelos', fontsize=14, fontweight='bold')
        # axes[1, 0].axis('off')
        
        # # Resultado Final
        # axes[1, 1].imshow(result)
        # axes[1, 1].set_title('Resultado: Pelos Removidos', fontsize=14, fontweight='bold')
        # axes[1, 1].axis('off')
        
        # plt.tight_layout()
        # # plt.savefig('hair_removal_results.png', dpi=150, bbox_inches='tight')
        # # print("✅ Visualização salva: hair_removal_results.png")
        # plt.show()

