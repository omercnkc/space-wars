from __future__ import annotations

from typing import List, Optional, Tuple

import pygame

from game.assets import load_clean_by_brightness, load_trimmed_clean


def _brighten(color: Tuple[int, int, int], amount: int = 40) -> Tuple[int, int, int]:
    """Return a slightly brighter color."""
    return tuple(min(255, c + amount) for c in color)


def create_colored_bullet(
    color: Tuple[int, int, int],
    width: int = 10,
    height: int = 26,
) -> pygame.Surface:
    """
    Build a simple glowing bullet sprite in memory so we don't depend on image files.
    Creates a triangular tip and rounded body with a lighter core.
    """
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    tip_h = max(4, height // 4)
    base_color = pygame.Color(*color)
    core_color = pygame.Color(*_brighten(color, 35))

    # Tip
    pygame.draw.polygon(
        surf,
        core_color,
        [
            (width // 2, 0),
            (max(0, int(width * 0.12)), tip_h),
            (min(width, int(width * 0.88)), tip_h),
        ],
    )
    # Body
    body_rect = pygame.Rect(int(width * 0.08), tip_h - 2, int(width * 0.84), height - tip_h)
    pygame.draw.rect(surf, base_color, body_rect, border_radius=width // 3)
    # Inner core
    core_rect = pygame.Rect(int(width * 0.32), tip_h, int(width * 0.36), height - tip_h - 2)
    pygame.draw.rect(surf, core_color, core_rect, border_radius=width // 4)

    return surf


class Bullet:
    """Bullet with code-driven glow and trail effects."""

    def __init__(self, image: pygame.Surface, speed: float, direction: int = -1):
        self.image = image
        self.rect = self.image.get_rect()
        self.speed = speed
        self.active = False
        self.trail: List[Tuple[int, int]] = []
        self.direction = direction

        glow_size = (int(self.image.get_width() * 1.6), int(self.image.get_height() * 1.6))
        self.glow_image = pygame.transform.smoothscale(self.image, glow_size)
        self.trail_image = pygame.transform.smoothscale(
            self.image,
            (
                max(2, int(self.image.get_width() * 0.45)),
                max(2, int(self.image.get_height() * 0.45)),
            ),
        )

    def fire(self, x: int, y: int) -> None:
        self.rect.midbottom = (x, y)
        self.trail.clear()
        self._add_trail(self.rect.center)
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def update(self, dt: float, screen_height: int) -> None:
        if not self.active:
            return
        self.rect.y += int(self.speed * dt * self.direction)
        self._add_trail(self.rect.center)
        if self.rect.bottom < 0 or self.rect.top > screen_height:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return

        glow = self.glow_image.copy()
        glow.set_alpha(90)
        glow_rect = glow.get_rect(center=self.rect.center)
        surface.blit(glow, glow_rect)

        rect = self.image.get_rect(center=self.rect.center)
        surface.blit(self.image, rect)

        for i, pos in enumerate(self.trail):
            alpha = min(180, 40 + i * 25)
            trail_sprite = self.trail_image.copy()
            trail_sprite.set_alpha(alpha)
            trail_rect = trail_sprite.get_rect(center=pos)
            surface.blit(trail_sprite, trail_rect)

    def _add_trail(self, pos: Tuple[int, int]) -> None:
        self.trail.append(pos)
        if len(self.trail) > 6:
            self.trail.pop(0)


class BulletPool:
    """Object pooling for bullets to avoid frequent allocations."""

    def __init__(
        self,
        capacity: int,
        bullet_image_path: Optional[str],
        speed: float = 800,
        scale: float = 0.1,
        rotate_deg: float = -90,
        direction: int = -1,
        use_trimmed_clean: bool = False,
        bg_brightness: float = 235,
        bg_tolerance: float = 14,
        color: Optional[Tuple[int, int, int]] = None,
        size: Tuple[int, int] = (10, 26),
    ):
        if color is not None:
            sprite = create_colored_bullet(color, width=size[0], height=size[1])
            if rotate_deg or scale != 1.0:
                sprite = pygame.transform.rotozoom(sprite, rotate_deg, scale)
            self.prototype = sprite
        elif bullet_image_path:
            if use_trimmed_clean:
                # Mild cleanup: drop flat backdrops but preserve color.
                self.prototype = load_trimmed_clean(
                    bullet_image_path,
                    scale=scale,
                    rotate_deg=rotate_deg,
                    bg_tolerance=14,
                    alpha_threshold=5,
                )
            else:
                # Remove light background by brightness while keeping original colors.
                self.prototype = load_clean_by_brightness(
                    bullet_image_path,
                    scale=scale,
                    rotate_deg=rotate_deg,
                    bg_brightness=bg_brightness,
                    alpha_threshold=5,
                    bg_tolerance=bg_tolerance,
                )
        else:
            # Last-resort: build a neutral sprite to keep the game running.
            sprite = create_colored_bullet((220, 220, 220), width=size[0], height=size[1])
            self.prototype = pygame.transform.rotozoom(sprite, rotate_deg, scale) if rotate_deg or scale != 1.0 else sprite
        self.speed = speed
        self.direction = direction
        self.bullets: List[Bullet] = [Bullet(self.prototype, speed, direction) for _ in range(capacity)]

    def spawn(self, x: int, y: int) -> bool:
        for bullet in self.bullets:
            if not bullet.active:
                bullet.fire(x, y)
                return True
        return False

    def update(self, dt: float, screen_height: int) -> None:
        for bullet in self.bullets:
            bullet.update(dt, screen_height)

    def draw(self, surface: pygame.Surface) -> None:
        for bullet in self.bullets:
            bullet.draw(surface)

    def active_bullets(self) -> List[Bullet]:
        return [b for b in self.bullets if b.active]
