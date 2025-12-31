from __future__ import annotations

import pygame

from game.assets import load_mask_checkerboard, load_trimmed


class Player:
    def __init__(self, x: int, y: int, speed: float = 350):
        # Keep sprite intact; only trim transparent padding. (Use a proper PNG with alpha for best results.)
        # Strip baked-in checkerboard background, then trim.
        self.image = load_mask_checkerboard("assets/sprites/guard/guard-ship-2.png", scale=0.26)
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = speed
        self.direction = 0  # -1 left, 0 idle, 1 right

    def set_direction(self, direction: int) -> None:
        self.direction = max(-1, min(1, direction))

    def update(self, dt: float, bounds: pygame.Rect) -> None:
        dx = self.direction * self.speed * dt
        self.rect.x += int(dx)
        if self.rect.left < bounds.left:
            self.rect.left = bounds.left
        if self.rect.right > bounds.right:
            self.rect.right = bounds.right

    def draw(self, screen: pygame.Surface) -> None:
        screen.blit(self.image, self.rect)
