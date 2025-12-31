from __future__ import annotations

import numpy as np
import pygame
from collections import Counter


def _sample_background_color(surf: pygame.Surface) -> np.ndarray:
    """Sample a background color (use corners) for masking."""
    arr = pygame.surfarray.pixels3d(surf)
    corners = [
        arr[0, 0],
        arr[-1, 0],
        arr[0, -1],
        arr[-1, -1],
    ]
    color = np.mean(corners, axis=0)
    del arr
    return color


def load_trimmed(path: str, scale: float = 1.0, rotate_deg: float = 0.0) -> pygame.Surface:
    """Load an image, trim transparent padding, then optionally rotate/scale."""
    surf = pygame.image.load(path).convert_alpha()
    mask = pygame.mask.from_surface(surf)
    rects = mask.get_bounding_rects()
    rect = rects[0] if rects else surf.get_rect()
    trimmed = surf.subsurface(rect).copy()
    if rotate_deg:
        trimmed = pygame.transform.rotate(trimmed, rotate_deg)
    if scale != 1.0:
        trimmed = pygame.transform.rotozoom(trimmed, 0, scale)
    return trimmed


def load_trimmed_clean(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    bg_tolerance: float = 12.0,
    alpha_threshold: int = 5,
) -> pygame.Surface:
    """
    Load an image, remove pixels close to the corner background color,
    trim, then rotate/scale. Preserves original colors while clearing flat backdrops.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    bg_color = _sample_background_color(surf)
    diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
    mask = (alpha >= alpha_threshold) & (diff >= bg_tolerance)

    alpha[:] = alpha * mask
    rgb[~mask] = 0
    del rgb, alpha

    cleaned = load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)
    return cleaned


def load_trimmed_from_surface(surf: pygame.Surface, scale: float = 1.0, rotate_deg: float = 0.0) -> pygame.Surface:
    mask = pygame.mask.from_surface(surf)
    rects = mask.get_bounding_rects()
    rect = rects[0] if rects else surf.get_rect()
    trimmed = surf.subsurface(rect).copy()
    if rotate_deg:
        trimmed = pygame.transform.rotate(trimmed, rotate_deg)
    if scale != 1.0:
        trimmed = pygame.transform.rotozoom(trimmed, 0, scale)
    return trimmed


def load_cut_background(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    color_tolerance: float = 20.0,
    alpha_threshold: int = 1,
) -> pygame.Surface:
    """
    Remove a nearly uniform background by sampling the corner color and masking
    out pixels within a given tolerance. Keeps sprite colors intact.
    If masking removes everything, falls back to simple trim to avoid invisible sprites.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    bg_color = _sample_background_color(surf)
    diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
    mask = (diff > color_tolerance) & (alpha >= alpha_threshold)

    if not mask.any():
        del rgb, alpha
        return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)

    alpha[:] = alpha * mask
    rgb[~mask] = 0
    del rgb, alpha

    return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)


def load_safe_mask(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    bg_brightness: float = 245.0,
    bg_tolerance: float = 10.0,
    alpha_threshold: int = 5,
    min_keep_ratio: float = 0.08,
) -> pygame.Surface:
    """
    Mask out a near-uniform background using brightness and color tolerance,
    but fall back to simple trim if masking would erase most of the sprite.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    bg_color = _sample_background_color(surf)
    diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
    brightness = rgb.mean(axis=2)
    mask = (brightness < bg_brightness) & (diff >= bg_tolerance) & (alpha >= alpha_threshold)

    total_pixels = mask.size
    kept = mask.sum()
    keep_ratio = kept / total_pixels if total_pixels else 0

    if keep_ratio < min_keep_ratio:
        del rgb, alpha
        return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)

    alpha[:] = alpha * mask
    rgb[~mask] = 0
    del rgb, alpha

    return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)


def load_corner_transparent(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    color_tolerance: float = 30.0,
    alpha_threshold: int = 5,
    min_keep_ratio: float = 0.08,
) -> pygame.Surface:
    """
    Make pixels similar to the corner color fully transparent, keeping the sprite.
    Falls back to simple trim if masking would remove most of the image.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    bg_color = _sample_background_color(surf)
    diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
    mask = (diff > color_tolerance) & (alpha >= alpha_threshold)

    total_pixels = mask.size
    kept = mask.sum()
    keep_ratio = kept / total_pixels if total_pixels else 0

    if keep_ratio < min_keep_ratio:
        del rgb, alpha
        return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)

    alpha[:] = alpha * mask
    rgb[~mask] = 0
    del rgb, alpha

    return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)


def load_mask_checkerboard(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    color_tolerance: float = 18.0,
    alpha_threshold: int = 1,
    min_keep_ratio: float = 0.15,
) -> pygame.Surface:
    """
    Remove common checkerboard/background colors by sampling corners and masking
    the most frequent colors found there. Falls back to trim if masking is too aggressive.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    sample = np.concatenate(
        [
            rgb[:8, :8].reshape(-1, 3),
            rgb[-8:, :8].reshape(-1, 3),
            rgb[:8, -8:].reshape(-1, 3),
            rgb[-8:, -8:].reshape(-1, 3),
        ],
        axis=0,
    )
    colors = [tuple(c.tolist()) for c in sample]
    most_common = [c for c, _ in Counter(colors).most_common(2)]

    mask = np.zeros(rgb.shape[:2], dtype=bool)
    for bg in most_common:
        bg_arr = np.array(bg)
        diff = np.sqrt(((rgb - bg_arr) ** 2).sum(axis=2))
        mask |= diff <= color_tolerance

    keep = (~mask) & (alpha >= alpha_threshold)
    total = keep.size
    keep_ratio = keep.sum() / total if total else 0

    if keep_ratio < min_keep_ratio:
        del rgb, alpha
        return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)

    alpha[:] = alpha * keep
    rgb[~keep] = 0
    del rgb, alpha

    return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)


def load_clean_by_brightness(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    bg_brightness: float = 240.0,
    alpha_threshold: int = 5,
    bg_tolerance: float = 0.0,
) -> pygame.Surface:
    """
    Remove near-white background (by brightness) while preserving sprite colors.
    Optionally also remove pixels close to the sampled corner background color.
    Useful when the PNG has a baked light background.
    """
    surf = pygame.image.load(path).convert_alpha()
    rgb = pygame.surfarray.pixels3d(surf)
    alpha = pygame.surfarray.pixels_alpha(surf)

    brightness = rgb.mean(axis=2)
    mask = (brightness < bg_brightness) & (alpha >= alpha_threshold)
    if bg_tolerance > 0:
        bg_color = _sample_background_color(surf)
        diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
        mask &= diff >= bg_tolerance

    alpha[:] = alpha * mask
    del rgb, alpha

    return load_trimmed_from_surface(surf, scale=scale, rotate_deg=rotate_deg)


def load_core(
    path: str,
    scale: float = 1.0,
    rotate_deg: float = 0.0,
    alpha_threshold: int = 5,
    bg_tolerance: float = 12.0,
    max_brightness_keep: float = 255.0,
    min_brightness_keep: float = 0.0,
) -> pygame.Surface:
    """
    Load an image and strip non-core pixels by:
    - Removing pixels close to the sampled background color (corners).
    - Removing pixels above max_brightness_keep (bright backgrounds) or below min_brightness_keep (dark backgrounds).
    Then trim, rotate, and scale.
    """
    surf = pygame.image.load(path).convert_alpha()
    core = surf.copy()

    rgb = pygame.surfarray.pixels3d(core)
    alpha = pygame.surfarray.pixels_alpha(core)

    bg_color = _sample_background_color(core)
    diff = np.sqrt(((rgb - bg_color) ** 2).sum(axis=2))
    brightness = rgb.mean(axis=2)

    core_mask = (
        (alpha >= alpha_threshold)
        & (diff >= bg_tolerance)
        & (brightness <= max_brightness_keep)
        & (brightness >= min_brightness_keep)
    )

    alpha[:] = alpha * core_mask
    rgb[~core_mask] = 0
    del rgb, alpha

    mask = pygame.mask.from_surface(core)
    rects = mask.get_bounding_rects()
    rect = rects[0] if rects else core.get_rect()
    trimmed = core.subsurface(rect).copy()

    if rotate_deg:
        trimmed = pygame.transform.rotate(trimmed, rotate_deg)
    if scale != 1.0:
        trimmed = pygame.transform.rotozoom(trimmed, 0, scale)
    return trimmed
