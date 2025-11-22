import pygame as pg
from settings import *


class ObjectRenderer:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.wall_textures = self.load_wall_textures()
        self.sky_image = self.get_texture('resources/textures/sky.png', (WIDTH, HALF_HEIGHT))
        self.sky_offset = 0
        self.blood_screen = self.get_texture('resources/textures/blood_screen.png', RES)
        self.digit_size = 90
        self.digit_images = [self.get_texture(f'resources/textures/digits/{i}.png', [self.digit_size] * 2)
                             for i in range(11)]
        self.digits = dict(zip(map(str, range(11)), self.digit_images))
        self.game_over_image = self.get_texture('resources/textures/game_over.png', RES)
        self.win_image = self.get_texture('resources/textures/win.png', RES)
        # HUD
        self.font_hud = pg.font.Font(None, 36)
        self.font_flash = pg.font.Font(None, 48)

    def draw(self):
        self.draw_background()
        self.render_game_objects()
        self.draw_player_health()

    def draw_weapon_hud(self):
        """Dibuja nombre del arma y munición en el HUD, y efecto visual al cambiar arma."""
        if not hasattr(self.game, 'weapon'):
            return

        weapon = self.game.weapon
        name = weapon.current_weapon.upper()
        ammo = weapon.ammo
        max_ammo = weapon.weapons_stats.get(weapon.current_weapon, {}).get('max_ammo', 0)

        # Texto arma
        text = f"{name}  {ammo}/{max_ammo}"
        surf = self.font_hud.render(text, True, (255, 255, 255))
        rect = surf.get_rect()
        rect.topleft = (20, HEIGHT - 50)
        self.screen.blit(surf, rect)

        # Flash al cambiar arma
        try:
            time_now = pg.time.get_ticks()
            if getattr(weapon, 'flash_until', 0) > time_now:
                flash_surf = self.font_flash.render(weapon.flash_text, True, (255, 200, 0))
                flash_rect = flash_surf.get_rect(center=(HALF_WIDTH, HEIGHT - 120))
                self.screen.blit(flash_surf, flash_rect)
        except Exception:
            pass

    def win(self):
        self.screen.blit(self.win_image, (0, 0))

    def game_over(self):
        self.screen.blit(self.game_over_image, (0, 0))

    def draw_player_health(self):
        health = str(self.game.player.health)
        for i, char in enumerate(health):
            self.screen.blit(self.digits[char], (i * self.digit_size, 0))
        self.screen.blit(self.digits['10'], ((i + 1) * self.digit_size, 0))

    def player_damage(self):
        self.screen.blit(self.blood_screen, (0, 0))

    def draw_background(self):
        self.sky_offset = (self.sky_offset + 4.5 * self.game.player.rel) % WIDTH
        self.screen.blit(self.sky_image, (-self.sky_offset, 0))
        self.screen.blit(self.sky_image, (-self.sky_offset + WIDTH, 0))
        # floor
        pg.draw.rect(self.screen, FLOOR_COLOR, (0, HALF_HEIGHT, WIDTH, HEIGHT))

    def render_game_objects(self):
        list_objects = sorted(self.game.raycasting.objects_to_render, key=lambda t: t[0], reverse=True)
        for depth, image, pos in list_objects:
            self.screen.blit(image, pos)

    @staticmethod
    def get_texture(path, res=(TEXTURE_SIZE, TEXTURE_SIZE)):
        texture = pg.image.load(path).convert_alpha()
        return pg.transform.scale(texture, res)

    def load_wall_textures(self):
        return {
            1: self.get_texture('resources/textures/1.png'),
            2: self.get_texture('resources/textures/2.png'),
            3: self.get_texture('resources/textures/3.png'),
            4: self.get_texture('resources/textures/4.png'),
            5: self.get_texture('resources/textures/5.png'),
        }