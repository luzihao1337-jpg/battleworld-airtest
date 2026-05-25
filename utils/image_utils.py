"""
图像工具模块
提供截图对比、分辨率适配、模板预处理等功能
"""

import os
import cv2
import numpy as np
from typing import Tuple, Optional


class ImageUtils:
    """图像处理工具类"""

    @staticmethod
    def resize_image(image_path: str, target_size: Tuple[int, int], output_path: str = None) -> str:
        """
        调整图片尺寸

        Args:
            image_path: 原图路径
            target_size: (宽, 高)
            output_path: 输出路径，为空则覆盖原图
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        resized = cv2.resize(img, target_size, interpolation=cv2.INTER_AREA)

        out = output_path or image_path
        cv2.imwrite(out, resized)
        return out

    @staticmethod
    def get_image_size(image_path: str) -> Tuple[int, int]:
        """获取图片尺寸 (宽, 高)"""
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")
        h, w = img.shape[:2]
        return (w, h)

    @staticmethod
    def compare_images(img1_path: str, img2_path: str) -> float:
        """
        对比两张图片的相似度（SSIM）

        Returns:
            相似度 0~1
        """
        img1 = cv2.imread(img1_path)
        img2 = cv2.imread(img2_path)

        if img1 is None or img2 is None:
            return 0.0

        # 统一尺寸
        h, w = img1.shape[:2]
        img2 = cv2.resize(img2, (w, h))

        # 转为灰度
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

        # 计算 SSIM
        from skimage.metrics import structural_similarity as ssim
        score, _ = ssim(gray1, gray2, full=True)
        return score

    @staticmethod
    def crop_image(image_path: str, region: Tuple[int, int, int, int], output_path: str) -> str:
        """
        裁剪图片区域

        Args:
            region: (x, y, w, h)
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        x, y, w, h = region
        cropped = img[y:y+h, x:x+w]
        cv2.imwrite(output_path, cropped)
        return output_path

    @staticmethod
    def add_mask(image_path: str, mask_regions: list, output_path: str = None) -> str:
        """
        对图片添加遮罩（将指定区域涂黑，避免干扰匹配）

        Args:
            mask_regions: [(x, y, w, h), ...]
        """
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"无法读取图片: {image_path}")

        for (x, y, w, h) in mask_regions:
            img[y:y+h, x:x+w] = (0, 0, 0)

        out = output_path or image_path
        cv2.imwrite(out, img)
        return out

    @staticmethod
    def batch_resize_for_devices(image_dir: str, devices: list, output_base_dir: str = None):
        """
        批量生成多分辨率适配的图片

        Args:
            image_dir: 原始图片目录（基准分辨率图片）
            devices: 设备分辨率列表 [(1080, 1920), (720, 1280), ...]
            output_base_dir: 输出根目录
        """
        if output_base_dir is None:
            output_base_dir = image_dir

        for filename in os.listdir(image_dir):
            if not filename.lower().endswith((".png", ".jpg", ".jpeg")):
                continue

            src_path = os.path.join(image_dir, filename)
            base_w, base_h = ImageUtils.get_image_size(src_path)

            for dev_w, dev_h in devices:
                # 按比例缩放
                scale_w = dev_w / base_w
                scale_h = dev_h / base_h
                scale = min(scale_w, scale_h)

                new_w = int(base_w * scale)
                new_h = int(base_h * scale)

                out_dir = os.path.join(output_base_dir, f"{dev_w}x{dev_h}")
                os.makedirs(out_dir, exist_ok=True)
                out_path = os.path.join(out_dir, filename)

                ImageUtils.resize_image(src_path, (new_w, new_h), out_path)
                print(f"[ImageUtils] 生成 {dev_w}x{dev_h}: {filename}")
