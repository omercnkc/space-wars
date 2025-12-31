from __future__ import annotations

import random
from typing import List

import pygame

from game.assets import load_mask_checkerboard
from game.bullet import BulletPool


def load_enemy_images() -> List[pygame.Surface]:
    paths = [
        "assets/icons/enemy/enemy-ship.png",
        "assets/icons/enemy/enemy-ship2.png",
        "assets/icons/enemy/enemy-ship3.png",
        "assets/icons/enemy/enemy-ship4.png",
    ]
    images: List[pygame.Surface] = []
    for path in paths:
        try:
            images.append(load_mask_checkerboard(path, scale=0.32))
        except FileNotFoundError:
            continue
    return images


class Enemy:
    def __init__(self, image: pygame.Surface, x: int, y: int, speed: float, bullet_pool: BulletPool):
        self.image = image
        self.rect = self.image.get_rect(center=(x, y))
        self.speed = speed
        self.bullet_pool = bullet_pool
        self.fire_timer = random.uniform(0.8, 1.6)
        self.alive = True

    def update(self, dt: float, screen_height: int) -> None:
        self.rect.y += int(self.speed * dt)
        self.fire_timer -= dt
        if self.fire_timer <= 0:
            self.bullet_pool.spawn(self.rect.centerx, self.rect.bottom)
            self.fire_timer = random.uniform(0.9, 1.6)

        if self.rect.top > screen_height:
            self.alive = False

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.image, self.rect)


class EnemyManager:
    def __init__(self, screen_width: int, screen_height: int, bullet_pool: BulletPool, images: List[pygame.Surface]):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.bullet_pool = bullet_pool
        self.images = images
        self.enemies: List[Enemy] = []
        self.spawn_timer = 0.6

    def update(self, dt: float) -> None:
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_enemy()
            self.spawn_timer = random.uniform(0.4, 0.9)

        for enemy in list(self.enemies):
            enemy.update(dt, self.screen_height)
            if not enemy.alive:
                self.enemies.remove(enemy)

    def draw(self, surface: pygame.Surface) -> None:
        for enemy in self.enemies:
            enemy.draw(surface)

    def handle_player_hits(self, player_bullets: BulletPool) -> int:
        destroyed = 0
        for bullet in player_bullets.active_bullets():
            for enemy in self.enemies:
                if enemy.rect.colliderect(bullet.rect):
                    enemy.alive = False
                    bullet.deactivate()
                    destroyed += 1
                    break
        self.enemies = [e for e in self.enemies if e.alive]
        return destroyed

    def _spawn_enemy(self) -> None:
        if not self.images:
            return
        image = random.choice(self.images)
        x = random.randint(image.get_width() // 2, self.screen_width - image.get_width() // 2)
        y = -image.get_height()
        speed = random.uniform(90, 140)
        self.enemies.append(Enemy(image, x, y, speed, self.bullet_pool))
