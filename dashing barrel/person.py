import pygame
import level
import layout, sys, random
from pygame.locals import *

class Sprites():
    allSprites = pygame.sprite.Group()

board = layout.Board()

# --- Load heart icon once ---
HEART_IMG = pygame.image.load("heart.png").convert_alpha()
HEART_IMG = pygame.transform.scale(HEART_IMG, (28, 28))


class Person(pygame.sprite.Sprite):
    def __init__(self, name, startx, starty, image, image_width, image_height, points):
        pygame.sprite.Sprite.__init__(self)
        self.name = name
        self.posx, self.posy = startx, starty
        self.movex = self.movey = 0

        self.image = pygame.image.load(image).convert_alpha()
        self.image = pygame.transform.scale(self.image, (image_width, image_height))

        # Keep a clean copy for overlays
        self.base_image = self.image.copy()

        self.rect = self.image.get_rect()
        self.rect.x, self.rect.y = startx, starty

        self.onstair = False
        self.points = points

    def checkCollisions(self, withWhom, disappear):
        return pygame.sprite.spritecollide(self, withWhom, disappear)

    def getPosition(self):
        return [self.rect.x, self.rect.y]


class Donkey(Person):
    def handle_keys(self):
        allHits = self.checkCollisions(board.allBlocks, False)
        if len(allHits) > 0:
            self.movex *= -1
        self.rect.x += self.movex
        if self.rect.x >= 460 - 2 * board.border_width:
            self.movex *= -1


class Player(Person):
    lives = 3

    # powerup immunity
    immune = False
    immune_timer = 0
    IMMUNE_DURATION_FRAMES = int(60 * 2.5)

    # respawn shield
    forcefield = False
    forcefield_timer = 0
    FORCEFIELD_DURATION_FRAMES = int(60 * 3)

    # hammer
    hammer_cooldown_frames = 0
    HAMMER_COOLDOWN_FRAMES = 15 * 60
    hammer_swinging = False
    hammer_duration_frames = 8
    hammer_timer = 0

    # heckermode
    heck_fly = False
    heck_god = False
    heck_active = False
    flying_space_down = False
    is_flying = False

    def changespeed(self, coor):
        self.movex += coor[0]
        self.movey += coor[1]

    def handle_keys(self):
        # stairs
        if len(self.checkCollisions(board.allStairs, False)) > 0:
            if self.movey > board.change:
                self.movey = 0
            self.onstair = True
        else:
            self.onstair = False

        # gravity
        if not (self.onstair or (self.is_flying and self.heck_fly)):
            self.__stickBelow()

        # movement
        self.rect.x += self.movex
        self.__checkHor()
        self.rect.y += self.movey
        self.__checkVer()

        # pickups
        self.__collectCoins()
        self.__collectPowerUps()

        # hammer timers
        if self.hammer_cooldown_frames > 0:
            self.hammer_cooldown_frames -= 1

        if self.hammer_timer > 0:
            self.hammer_timer -= 1
            if self.hammer_timer == 0:
                self.hammer_swinging = False

        # immunity affects
        if self.immune:
            self.immune_timer -= 1
            if self.immune_timer <= 0:
                self.immune = False

        if self.forcefield:
            self.forcefield_timer -= 1
            if self.forcefield_timer <= 0:
                self.forcefield = False

        # fireball damage
        self.__hitFireballs()

    def __checkHor(self):
        for hit in self.checkCollisions(board.allBlocks, False):
            if self.movex > 0:
                self.rect.right = hit.rect.left
            elif self.movex < 0:
                self.rect.left = hit.rect.right

    def __checkVer(self):
        for hit in self.checkCollisions(board.allBlocks, False):
            if self.movey > 0:
                self.rect.bottom = hit.rect.top
            elif self.movey < 0:
                self.rect.top = hit.rect.bottom
            self.movey = 0

    def jump(self):
        if self.heck_fly and self.is_flying:
            return

        if not self.onstair:
            self.rect.y += 3
            hits = self.checkCollisions(board.allBlocks, False)
            self.rect.y -= 3
            if len(hits) > 0 or self.rect.bottom >= board.screen_height - 3 * board.border_width:
                self.movey = -5

    def __stickBelow(self):
        if not self.onstair:
            if self.movey == 0:
                self.movey = 1
            else:
                self.movey += board.acc_val

    def __collectCoins(self):
        coinHits = self.checkCollisions(board.allCoins, True)
        for _ in coinHits:
            self.points += 5

    def __collectPowerUps(self):
        powerHits = self.checkCollisions(board.allPowerUps, True)
        for _ in powerHits:
            self.immune = True
            self.immune_timer = Player.IMMUNE_DURATION_FRAMES

    def __hitFireballs(self):
        if self.heck_god or self.forcefield or self.immune:
            return

        fireHits = self.checkCollisions(board.allFireballs, True)
        if len(fireHits):
            self.lives -= 1
            self.points = max(0, self.points - 25)
            self.rect.x = board.border_width + 1
            self.rect.y = board.screen_height - 8 * board.border_width
            self.forcefield = True
            self.forcefield_timer = Player.FORCEFIELD_DURATION_FRAMES

    def swing_hammer(self):
        if self.hammer_cooldown_frames == 0 and not self.hammer_swinging:
            self.hammer_swinging = True
            self.hammer_timer = self.hammer_duration_frames
            self.hammer_cooldown_frames = self.HAMMER_COOLDOWN_FRAMES

            for fb in list(board.allFireballs):
                if fb.rect.x >= self.rect.right and abs(fb.rect.y - self.rect.y) < self.rect.height:
                    try:
                        board.allFireballs.remove(fb)
                        board.allSprites.remove(fb)
                    except:
                        pass

    def draw_hammer(self, surface):
        if self.hammer_swinging:
            surf = pygame.Surface((48, 48), pygame.SRCALPHA)
            pygame.draw.rect(surf, (110, 60, 25), (6, 5, 26, 5))
            pygame.draw.rect(surf, (200, 200, 200), (25, 2, 10, 14))
            sx = self.rect.right if self.movex >= 0 else self.rect.left - 30
            surface.blit(surf, (sx, self.rect.y + 8))

    def draw_hammer_cooldown(self, surface):
        if self.hammer_cooldown_frames > 0:
            center_x = self.rect.centerx
            center_y = self.rect.top - 20
            radius = 18
            pygame.draw.circle(surface, (50, 50, 50), (center_x, center_y), radius)
            progress = self.hammer_cooldown_frames / self.HAMMER_COOLDOWN_FRAMES
            if progress > 0.6:
                color = (0, 255, 0)
            elif progress > 0.3:
                color = (255, 200, 0)
            else:
                color = (255, 50, 50)
            pygame.draw.circle(surface, color, (center_x, center_y), radius - 4,
                               int(radius * 2 * progress))
            icon_rect = pygame.Rect(center_x - 3, center_y - 10, 5, 20)
            pygame.draw.rect(surface, (110, 60, 25), icon_rect)
            pygame.draw.rect(surface, (200, 200, 200), (center_x - 7, center_y - 12, 15, 9))

    def _draw_glow(self, surface, color_rgba):
        w, h = self.image.get_size()
        glow_w = int(w * 1.4)
        glow_h = int(h * 1.4)
        glow = pygame.Surface((glow_w, glow_h), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, color_rgba, (0, 0, glow_w, glow_h))
        gx = self.rect.x - (glow_w - w) // 2
        gy = self.rect.y - (glow_h - h) // 2 - 4
        surface.blit(glow, (gx, gy))

    def draw(self):
        # Visual effects
        try:
            if self.heck_god:
                self._draw_glow(board.screen, (255, 120, 200, 200))
                board.screen.blit(self.base_image, (self.rect.x, self.rect.y))
            elif self.immune:
                self._draw_glow(board.screen, (255, 40, 40, 220))
                tinted = self.base_image.copy()
                tint_surface = pygame.Surface(tinted.get_size(), pygame.SRCALPHA)
                tint_surface.fill((255, 40, 40, 90))
                tinted.blit(tint_surface, (0, 0))
                board.screen.blit(tinted, (self.rect.x, self.rect.y))
            elif self.forcefield:
                self._draw_glow(board.screen, (30, 144, 255, 200))
                tinted = self.base_image.copy()
                tint_surface = pygame.Surface(tinted.get_size(), pygame.SRCALPHA)
                tint_surface.fill((50, 120, 255, 70))
                tinted.blit(tint_surface, (0, 0))
                board.screen.blit(tinted, (self.rect.x, self.rect.y))
            else:
                board.screen.blit(self.base_image, (self.rect.x, self.rect.y))
        except:
            board.screen.blit(self.base_image, (self.rect.x, self.rect.y))

        # ────────────────────── WHITE IN-GAME TEXT ──────────────────────
        # Score
        score_text = board.myFont.render(f"Score : {self.points}", True, board.white)
        board.screen.blit(score_text, (4 * board.border_width, board.screen_height - 2 * board.border_width))

        # Level
        level_text = board.myFont.render(f"Level : {level.level}", True, board.white)
        board.screen.blit(level_text, (board.screen_width - 9*board.border_width, board.screen_height - 2*board.border_width))

        # HeckerMode message
        if self.heck_active:
            hm_text = board.myFont.render("HECKERMODE ACTIVE", True, (180, 0, 180))
            board.screen.blit(hm_text, (board.screen_width - 14*board.border_width, 20))

        # GOD text
        if self.heck_god:
            gm = board.myFont.render("GOD", True, (255, 105, 180))
            board.screen.blit(gm, (board.screen_width - 9*board.border_width, 40))

        # Hammer
        self.draw_hammer(board.screen)
        self.draw_hammer_cooldown(board.screen)

        # Lives (hearts)
        spacing = 35
        base_x = board.screen_width - 10 * spacing - 20
        y = board.screen_height - 1 * board.border_width - 15
        for i in range(self.lives):
            board.screen.blit(HEART_IMG, (base_x + i * spacing, y))


class livingBeings:
    def __init__(self):
        self.player = Player("UMESH", board.border_width + 1, board.screen_height - 8 * board.border_width,
                             board.mario, 3 * board.border_width - 10, 3 * board.border_width - 10, 0)
        self.donkey = Donkey("DONKEY", board.border_width + 1, board.gap,
                             board.donkey, 4 * board.border_width, 4 * board.border_width, 0)
        self.donkey.movex = 3
        self.donkey1 = None
        if level.level > 1:
            self.donkey1 = Donkey("DONKEY", 200, 2 * board.gap,
                                  board.donkey, 4 * board.border_width, 4 * board.border_width, 0)
            self.donkey1.movex = 3
            board.allSprites.add(self.donkey1)

        self.princess = Player("PRINCESS", 120, board.border_width,
                               board.princess, 2 * board.border_width, 4 * board.border_width, 0)

        board.princessSprite.add(self.princess)
        board.allSprites.add(self.donkey)
        board.allSprites.add(self.princess)
        board.allSprites.add(self.player)