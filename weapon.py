from sprite_object import *


class Weapon(AnimatedSprite):
    def __init__(self, game, path='resources/sprites/weapon/shotgun/0.png', scale=0.4, animation_time=90):
        super().__init__(game=game, path=path, scale=scale, animation_time=animation_time)
        self.images = deque(
            [pg.transform.smoothscale(img, (self.image.get_width() * scale, self.image.get_height() * scale))
             for img in self.images])
        self.weapon_pos = (HALF_WIDTH - self.images[0].get_width() // 2, HEIGHT - self.images[0].get_height())
        self.reloading = False
        self.num_images = len(self.images)
        self.frame_counter = 0
        self.damage = 50

        # Armas y munición (valores por defecto)
        self.weapons_stats = {
            'pistol': {'ammo': 200, 'max_ammo': 200, 'fire_rate': 200},
            'shotgun': {'ammo': 50, 'max_ammo': 50, 'fire_rate': 600},
            'machinegun': {'ammo': 200, 'max_ammo': 200, 'fire_rate': 100},
            'rocket_launcher': {'ammo': 10, 'max_ammo': 10, 'fire_rate': 1000},
            'chainsaw': {'ammo': 100, 'max_ammo': 100, 'fire_rate': 300}
        }
        self.current_weapon = 'shotgun'
        self.last_shot_time = 0

    def animate_shot(self):
        if self.reloading:
            self.game.player.shot = False
            if self.animation_trigger:
                self.images.rotate(-1)
                self.image = self.images[0]
                self.frame_counter += 1
                if self.frame_counter == self.num_images:
                    self.reloading = False
                    self.frame_counter = 0

    def draw(self):
        self.game.screen.blit(self.images[0], self.weapon_pos)

    def update(self):
        self.check_animation_time()
        self.animate_shot()

    def can_shoot(self):
        """Devuelve True si el arma puede disparar ahora."""
        stats = self.weapons_stats.get(self.current_weapon, None)
        if not stats:
            return False
        # No puede disparar si no tiene munición
        if stats['ammo'] <= 0:
            return False
        # Respetar el fire_rate
        time_now = pg.time.get_ticks()
        if time_now - getattr(self, 'last_shot_time', 0) < stats.get('fire_rate', 0):
            return False
        return True

    @property
    def ammo(self):
        return self.weapons_stats.get(self.current_weapon, {}).get('ammo', 0)

    @ammo.setter
    def ammo(self, value):
        if self.current_weapon in self.weapons_stats:
            self.weapons_stats[self.current_weapon]['ammo'] = value

    def switch_weapon(self, weapon_name):
        """Cambia el arma actual si existe en el diccionario."""
        if weapon_name in self.weapons_stats:
            self.current_weapon = weapon_name
            # actualizar posición/imagen si es necesario
            self.last_shot_time = 0
            return True
        return False

    def shoot(self):
        """Ejecuta la lógica de disparo: munición, tiempo y sonido."""
        if not self.can_shoot():
            return False

        # Actualizar tiempo y munición
        self.last_shot_time = pg.time.get_ticks()
        # decrementar munición del arma actual
        if self.current_weapon in self.weapons_stats:
            self.weapons_stats[self.current_weapon]['ammo'] = max(
                0, self.weapons_stats[self.current_weapon]['ammo'] - 1)

        # iniciar animación de disparo
        self.reloading = True
        self.game.player.shot = True

        # reproducir sonido (fallback silencioso si no hay audio)
        try:
            # si hay sonido específico - por ahora usar shotgun como genérico
            self.game.sound.shotgun.play()
        except Exception:
            pass

        return True