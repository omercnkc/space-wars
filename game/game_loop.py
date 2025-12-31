from __future__ import annotations

import cv2
import pygame
from pathlib import Path
from pygame import Surface

from game.bullet import BulletPool
from game.input import Action, HandInputController
from game.player import Player
from game.settings import FPS, SCREEN_HEIGHT, SCREEN_WIDTH
from game.enemy import EnemyManager, load_enemy_images


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Wars - Hand Control")
        self.clock = pygame.time.Clock()
        self.running = True
        self.background = self._load_background()
        self.bg_offset = 0.0
        self.bg_speed = 80.0  # pixels per second

        self.font_small = pygame.font.SysFont("arial", 18)
        self.font_large = pygame.font.SysFont("arial", 22, bold=True)
        self.font_huge = pygame.font.SysFont("arial", 48, bold=True)

        self.input = HandInputController()
        self._init_round()

    def _init_round(self):
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 70)
        self.bullets = BulletPool(
            capacity=30,
            bullet_image_path=None,
            direction=-1,
            rotate_deg=0,
            scale=1.0,
            color=(90, 180, 255),
            size=(8, 22),
        )
        self.enemy_bullets = BulletPool(
            capacity=50,
            bullet_image_path=None,
            direction=1,
            rotate_deg=0,
            scale=1.0,
            speed=600,
            use_trimmed_clean=False,
            bg_brightness=255,
            bg_tolerance=4,
            color=(230, 70, 70),
            size=(8, 18),
        )
        enemy_images = load_enemy_images()
        self.enemies = EnemyManager(SCREEN_WIDTH, SCREEN_HEIGHT, self.enemy_bullets, enemy_images)
        self.last_fire_time = 0
        self.fire_cooldown = 0.25  # seconds
        self.score = 0
        self.game_over = False

    def run(self):
        self.input.start()
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self._handle_events()
            if not self.game_over:
                self._handle_input()
            self._update(dt)
            self._draw()
        self._shutdown()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            if self.game_over and event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_y, pygame.K_RETURN, pygame.K_SPACE):
                    self._init_round()
                elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                    self.running = False

    def _handle_input(self):
        state = self.input.get_state()
        if state:
            # Invert horizontal control: hand right -> ship left
            self.player.set_direction(-state.movement.value)
            if state.action == Action.FIRE:
                self._fire()
            elif state.action == Action.SPECIAL:
                self._fire(special=True)
        else:
            self.player.set_direction(0)

    def _update(self, dt: float):
        self.bg_offset = (self.bg_offset + self.bg_speed * dt) % SCREEN_HEIGHT
        if self.game_over:
            return
        bounds = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
        self.player.update(dt, bounds)
        self.bullets.update(dt, SCREEN_HEIGHT)
        self.enemy_bullets.update(dt, SCREEN_HEIGHT)
        self.enemies.update(dt)
        destroyed = self.enemies.handle_player_hits(self.bullets)
        if destroyed:
            self.score += destroyed * 10
        self._check_player_hits()

    def _draw(self):
        offset = int(self.bg_offset)
        self.screen.blit(self.background, (0, offset - SCREEN_HEIGHT))
        self.screen.blit(self.background, (0, offset))
        self.player.draw(self.screen)
        self.bullets.draw(self.screen)
        self.enemies.draw(self.screen)
        self.enemy_bullets.draw(self.screen)
        self._draw_scoreboard()
        self._draw_camera_feed()
        self._draw_instructions()
        if self.game_over:
            self._draw_game_over()
        pygame.display.flip()

    def _draw_camera_feed(self):
        frame = self.input.get_frame()
        if frame is None:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, _ = rgb.shape
        surf = pygame.image.frombuffer(rgb.tobytes(), (w, h), "RGB")
        surf = pygame.transform.smoothscale(surf, (260, int(260 * h / w)))
        self.screen.blit(surf, (10, 10))

    def _draw_instructions(self):
        # Instructions hidden per request.
        return

    def _draw_scoreboard(self):
        label = self.font_large.render(f"SKOR: {self.score}", True, (255, 240, 120))
        rect = label.get_rect(topright=(SCREEN_WIDTH - 16, 16))
        bg = pygame.Surface((rect.width + 12, rect.height + 8), pygame.SRCALPHA)
        bg.fill((15, 20, 40, 160))
        bg_rect = bg.get_rect(center=rect.center)
        self.screen.blit(bg, bg_rect)
        self.screen.blit(label, rect)

    def _fire(self, special: bool = False):
        now = pygame.time.get_ticks() / 1000.0
        cooldown = self.fire_cooldown * (0.6 if special else 1.0)
        if now - self.last_fire_time < cooldown:
            return
        spawn_success = self.bullets.spawn(self.player.rect.centerx, self.player.rect.top)
        if spawn_success:
            self.last_fire_time = now

    def _check_player_hits(self):
        for bullet in self.enemy_bullets.active_bullets():
            if bullet.rect.colliderect(self.player.rect):
                bullet.deactivate()
                self._trigger_game_over()
                return
        for enemy in self.enemies.enemies:
            if enemy.rect.colliderect(self.player.rect):
                self._trigger_game_over()
                return

    def _load_background(self) -> Surface:
        candidates = [
            Path("assets/icons/background/background.png"),
            Path("assets/icons/background/backround.png"),
            Path("assets/icons/background/backround.jpg"),
        ]
        for path in candidates:
            if path.exists():
                bg = pygame.image.load(path).convert()
                if bg.get_size() != (SCREEN_WIDTH, SCREEN_HEIGHT):
                    bg = pygame.transform.smoothscale(bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
                return bg
        return pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()

    def _draw_game_over(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))

        title = self.font_huge.render("OYUN BITTI", True, (255, 80, 80))
        prompt = self.font_large.render("Tekrar oynamak ister misin? [Y] Evet / [N] Hayir", True, (230, 230, 230))
        self.screen.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20)))
        self.screen.blit(prompt, prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30)))

    def _trigger_game_over(self):
        self.game_over = True

    def _shutdown(self):
        self.input.stop()
        pygame.quit()
