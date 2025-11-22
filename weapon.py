from sprite_object import *
import json
import os
import math


class Weapon(AnimatedSprite):
    def __init__(self, game, path='resources/sprites/weapon/shotgun/0.png', scale=0.4, animation_time=90):
        super().__init__(game=game, path=path, scale=scale, animation_time=animation_time)
        self.scale = scale
        # Escalar todas las armas a una altura fija para mantener tamaño visual consistente
        target_h = int(HEIGHT * 0.45)
        base_imgs = []
        for img in self.images:
            h = img.get_height()
            w = img.get_width()
            if h == 0:
                continue
            new_h = target_h
            new_w = int(w * new_h / h)
            base_imgs.append(pg.transform.smoothscale(img, (new_w, new_h)))
        self.base_images = base_imgs
        self.images = deque(base_imgs)
        # Control por índices en lugar de rotación para animaciones precisas
        self.current_frame_index = 0
        self.image = self.base_images[self.current_frame_index] if self.base_images else self.image
        # Secuencia de frames a reproducir en cada disparo (se establece en shoot())
        self.frame_sequence = []
        self.frame_sequence_index = 0
        # Toggle para alternar frames en machinegun
        self._mg_toggle = False
        self.weapon_pos = (HALF_WIDTH - self.images[0].get_width() // 2, HEIGHT - self.images[0].get_height())
        self.reloading = False
        self.num_images = len(self.images)
        self.frame_counter = 0
        self.damage = 50
        # Si el jugador mantiene pulsado el botón de disparo
        self.is_firing = False
        # Armas automáticas (mantener pulsado para disparo continuo)
        self.auto_fire = ['machinegun']
        # Cuántos frames debemos animar por disparo (por arma). Si no está en el dict,
        # se usa el número total de imágenes.
        self.shot_frame_counts = {
            'machinegun': 2,
            'pistol': 5,
            'rocket_launcher': 5,
            'chainsaw': self.num_images
        }

        # Armas y munición (valores por defecto)
        self.weapons_stats = {
            'pistol': {'ammo': 200, 'max_ammo': 200, 'fire_rate': 200, 'damage': 20},
            'shotgun': {'ammo': 50, 'max_ammo': 50, 'fire_rate': 600, 'damage': 80},
            'machinegun': {'ammo': 200, 'max_ammo': 200, 'fire_rate': 100, 'damage': 15},
            'rocket_launcher': {'ammo': 10, 'max_ammo': 10, 'fire_rate': 1000, 'damage': 200},
            'chainsaw': {'ammo': 100, 'max_ammo': 100, 'fire_rate': 300, 'damage': 120}
        }
        self.current_weapon = 'shotgun'
        # Permitir disparo inmediato al iniciar o cambiar arma
        try:
            fr = self.weapons_stats.get(self.current_weapon, {}).get('fire_rate', 0)
            self.last_shot_time = pg.time.get_ticks() - fr
        except Exception:
            self.last_shot_time = 0
        # Aplicar configuración externa si existe
        try:
            cfg_path = os.path.join('resources', 'weapons.json')
            if os.path.exists(cfg_path):
                with open(cfg_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                for wname, wcfg in cfg.items():
                    if wname in self.weapons_stats:
                        self.weapons_stats[wname].update(wcfg)
                    else:
                        self.weapons_stats[wname] = wcfg
        except Exception:
            pass

        # Ajustar daño inicial según arma actual
        self.damage = self.weapons_stats.get(self.current_weapon, {}).get('damage', self.damage)
        # Efecto visual al cambiar arma
        self.flash_until = 0
        self.flash_text = ''

    def set_firing(self, val: bool):
        self.is_firing = bool(val)
        # Si se deja de sostener, detener animación continua
        if not self.is_firing and self.current_weapon == 'chainsaw':
            # asegurar que la motosierra vuelva a reposo (frame 0)
            try:
                # resetear al frame 0 (reposo)
                self.frame_sequence = []
                self.frame_sequence_index = 0
                self.current_frame_index = 0
                try:
                    self.image = self.base_images[self.current_frame_index]
                except Exception:
                    pass
                self.reloading = False
                self.frame_counter = 0
            except Exception:
                pass

    def animate_shot(self):
        if self.reloading:
            if self.animation_trigger:
                # Si hay una secuencia definida para este disparo, usarla
                if self.frame_sequence:
                    try:
                        idx = self.frame_sequence[self.frame_sequence_index]
                        self.current_frame_index = idx % len(self.base_images)
                        self.image = self.base_images[self.current_frame_index]
                    except Exception:
                        pass
                    self.frame_sequence_index += 1
                    # Si es chainsaw y se mantiene, loopear la secuencia
                    if self.current_weapon == 'chainsaw' and self.is_firing:
                        if self.frame_sequence_index >= len(self.frame_sequence):
                            self.frame_sequence_index = 0
                    else:
                        if self.frame_sequence_index >= len(self.frame_sequence):
                            # finalizar animación
                            self.reloading = False
                            self.frame_sequence = []
                            self.frame_sequence_index = 0
                            # volver a reposo
                            self.current_frame_index = 0
                            try:
                                self.image = self.base_images[self.current_frame_index]
                            except Exception:
                                pass
                else:
                    # sin secuencia, comportamiento por defecto: mantener frame 0
                    try:
                        self.image = self.base_images[self.current_frame_index]
                    except Exception:
                        pass

    def draw(self):
        try:
            self.game.screen.blit(self.image, self.weapon_pos)
        except Exception:
            try:
                self.game.screen.blit(self.images[0], self.weapon_pos)
            except Exception:
                pass

    def update(self):
        self.check_animation_time()
        # Si se está sosteniendo el disparo, disparar automáticamente para armas automáticas
        try:
            if self.is_firing:
                # Máquina: disparo automático por fire_rate
                if self.current_weapon in self.auto_fire and self.can_shoot():
                    self.shoot()
                # Motosierra: consumir combustible/animar mientras se mantiene
                elif self.current_weapon == 'chainsaw':
                    # can_shoot permite respetar fire_rate y munición
                    if self.can_shoot():
                        # usar el flujo normal de shoot() para motosierra (maneja consumo, sonido y melee)
                        self.shoot()
        except Exception:
            pass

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
            # actualizar posición/imagen: cargar carpeta de sprite correspondiente si existe
            # asumimos que las carpetas están en resources/sprites/weapon/<weapon_name>/
            try:
                new_path = f'resources/sprites/weapon/{weapon_name}/0.png'
                # actualizar ruta y recargar imágenes
                self.path = new_path
                imgs = self.get_images(self.path.rsplit('/', 1)[0])
                if imgs:
                    # Escalar usando altura grande para shotgun y la mitad para las demás
                    big_h = int(HEIGHT * 0.45)
                    if weapon_name == 'shotgun':
                        target_h = big_h
                    else:
                        target_h = max(8, big_h // 2)
                    base_imgs = []
                    for img in imgs:
                        h = img.get_height()
                        w = img.get_width()
                        if h == 0:
                            continue
                        new_h = target_h
                        new_w = int(w * new_h / h)
                        base_imgs.append(pg.transform.smoothscale(img, (new_w, new_h)))
                    self.base_images = base_imgs
                    # reset indices and use base_images
                    self.images = deque(base_imgs)
                    self.base_images = base_imgs
                    self.current_frame_index = 0
                    try:
                        self.image = self.base_images[self.current_frame_index]
                    except Exception:
                        pass
                    self.weapon_pos = (HALF_WIDTH - self.images[0].get_width() // 2, HEIGHT - self.images[0].get_height())
                    self.num_images = len(self.images)
                    # actualizar conteo de frames de disparo para armas que dependen del número de imágenes
                    self.shot_frame_counts['chainsaw'] = self.num_images
                    # si no hay entrada específica para el arma, equilibrar con num_images
                    if self.current_weapon not in self.shot_frame_counts:
                        self.shot_frame_counts[self.current_weapon] = self.num_images
            except Exception:
                # silencioso si no existen sprites nuevos
                pass

            # Ajustar daño y reset timing: permitir disparo inmediato
            self.damage = self.weapons_stats.get(self.current_weapon, {}).get('damage', self.damage)
            try:
                fr = self.weapons_stats.get(self.current_weapon, {}).get('fire_rate', 0)
                self.last_shot_time = pg.time.get_ticks() - fr
            except Exception:
                self.last_shot_time = 0
            # Al cambiar de arma, detener estado de hold
            self.is_firing = False
            self.reloading = False
            try:
                self.flash_text = f"{weapon_name.upper()}"
                self.flash_until = pg.time.get_ticks() + 800
            except Exception:
                self.flash_text = ''
                self.flash_until = 0
            return True
        return False

    def shoot(self):
        """Ejecuta la lógica de disparo: munición, tiempo y sonido."""
        if not self.can_shoot():
            return False

        # Actualizar tiempo
        self.last_shot_time = pg.time.get_ticks()

        # Consumo de munición: motosierra consume 25 por uso, resto 1
        if self.current_weapon in self.weapons_stats:
            if self.current_weapon == 'chainsaw':
                self.weapons_stats[self.current_weapon]['ammo'] = max(
                    0, self.weapons_stats[self.current_weapon]['ammo'] - 25)
            else:
                self.weapons_stats[self.current_weapon]['ammo'] = max(
                    0, self.weapons_stats[self.current_weapon]['ammo'] - 1)

        # iniciar animación de disparo
        self.reloading = True
        self.game.player.shot = True

        # Definir secuencia de frames según el arma
        try:
            if self.current_weapon == 'machinegun':
                # alternar entre firing1 y firing2 por disparo
                if not getattr(self, '_mg_toggle', False):
                    self.frame_sequence = [1, 0]
                else:
                    # usar el otro firing frame si existe
                    alt = 3 if self.num_images > 3 else 1
                    self.frame_sequence = [alt, 0]
                self._mg_toggle = not getattr(self, '_mg_toggle', False)
            elif self.current_weapon == 'pistol':
                # reproducir la secuencia completa 1..n then reposo
                seq = list(range(1, self.num_images))
                seq.append(0)
                self.frame_sequence = seq
            elif self.current_weapon == 'rocket_launcher':
                seq = list(range(1, self.num_images))
                seq.append(0)
                self.frame_sequence = seq
            elif self.current_weapon == 'chainsaw':
                # ciclos de 1..(n-1) mientras se mantenga
                self.frame_sequence = list(range(1, self.num_images))
            else:
                # comportamiento por defecto: mostrar el primer frame de disparo si existe
                if self.num_images > 1:
                    self.frame_sequence = [1, 0]
                else:
                    self.frame_sequence = [0]
        except Exception:
            self.frame_sequence = []
        self.frame_sequence_index = 0

        # reproducir sonido específico si existe
        try:
            sound_name = self.current_weapon
            if sound_name == 'rocket_launcher':
                sound_name = 'rocket'
            getattr(self.game.sound, sound_name).play()
        except Exception:
            try:
                self.game.sound.shotgun.play()
            except Exception:
                pass

        # Si es motosierra, también aplicar daño melee a NPCs cercanos en el cono frontal
        if self.current_weapon == 'chainsaw':
            try:
                px, py = self.game.player.pos
                p_ang = self.game.player.angle
                melee_range = 1.6
                melee_angle = math.radians(45)
                for npc in list(self.game.object_handler.npc_list):
                    if not getattr(npc, 'alive', False):
                        continue
                    dx = npc.x - px
                    dy = npc.y - py
                    dist = math.hypot(dx, dy)
                    if dist <= melee_range:
                        ang_to_npc = math.atan2(dy, dx)
                        # normalizar diferencia angular
                        a = abs((ang_to_npc - p_ang + math.pi) % (math.tau) - math.pi)
                        if a <= melee_angle:
                            # aplicar daño
                            dmg = self.weapons_stats.get('chainsaw', {}).get('damage', self.damage)
                            try:
                                npc.health -= dmg
                                npc.pain = True
                                npc.check_health()
                                try:
                                    self.game.sound.npc_pain.play()
                                except Exception:
                                    pass
                            except Exception:
                                pass
            except Exception:
                pass

        return True