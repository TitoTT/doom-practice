import pygame as pg


class _NullSound:
    def play(self, *_, **__):
        return None


class Sound:
    def __init__(self, game):
        self.game = game
        self.path = 'resources/sound/'
        try:
            pg.mixer.init()
            self.shotgun = pg.mixer.Sound(self.path + 'shotgun.wav')
            # cargar sonidos por arma si existen
            try:
                self.pistol = pg.mixer.Sound(self.path + 'pistol.wav')
            except Exception:
                self.pistol = self.shotgun
            try:
                self.machinegun = pg.mixer.Sound(self.path + 'machinegun.wav')
            except Exception:
                self.machinegun = self.shotgun
            try:
                self.rocket = pg.mixer.Sound(self.path + 'rocket.wav')
            except Exception:
                self.rocket = self.shotgun
            try:
                self.chainsaw = pg.mixer.Sound(self.path + 'chainsaw.wav')
            except Exception:
                self.chainsaw = _NullSound()
            self.npc_pain = pg.mixer.Sound(self.path + 'npc_pain.wav')
            self.npc_death = pg.mixer.Sound(self.path + 'npc_death.wav')
            self.npc_shot = pg.mixer.Sound(self.path + 'npc_attack.wav')
            self.npc_shot.set_volume(0.2)
            self.player_pain = pg.mixer.Sound(self.path + 'player_pain.wav')
            try:
                pg.mixer.music.load(self.path + 'theme.mp3')
                pg.mixer.music.set_volume(0.3)
                pg.mixer.music.play(-1)
            except Exception as e:
                print(f"No se pudo reproducir la música: {e}")
        except Exception as e:
            print(f"Error inicializando audio: {e}")
            # Fallback silencioso
            self.shotgun = _NullSound()
            self.npc_pain = _NullSound()
            self.npc_death = _NullSound()
            self.npc_shot = _NullSound()
            self.player_pain = _NullSound()

    def set_volumes(self, volumes: dict):
        """Aplica los volúmenes desde el menú de configuración.

        volumes keys: 'general', 'music', 'enemies', 'weapons'
        """
        try:
            general = volumes.get('general', 1.0)
            music = volumes.get('music', 1.0)
            enemies = volumes.get('enemies', 1.0)
            weapons = volumes.get('weapons', 1.0)

            # Música
            try:
                pg.mixer.music.set_volume(music * general)
            except Exception:
                pass

            # Efectos
            if hasattr(self, 'npc_shot'):
                try:
                    self.npc_shot.set_volume(0.2 * enemies * general)
                except Exception:
                    pass
            if hasattr(self, 'npc_pain'):
                try:
                    self.npc_pain.set_volume(0.8 * enemies * general)
                except Exception:
                    pass
            if hasattr(self, 'npc_death'):
                try:
                    self.npc_death.set_volume(0.9 * enemies * general)
                except Exception:
                    pass
            if hasattr(self, 'shotgun'):
                try:
                    self.shotgun.set_volume(0.9 * weapons * general)
                except Exception:
                    pass
            if hasattr(self, 'pistol'):
                try:
                    self.pistol.set_volume(0.9 * weapons * general)
                except Exception:
                    pass
            if hasattr(self, 'machinegun'):
                try:
                    self.machinegun.set_volume(0.9 * weapons * general)
                except Exception:
                    pass
            if hasattr(self, 'rocket'):
                try:
                    self.rocket.set_volume(0.9 * weapons * general)
                except Exception:
                    pass
            if hasattr(self, 'chainsaw'):
                try:
                    # motosierra uso sonidos más bajos
                    self.chainsaw.set_volume(0.7 * weapons * general)
                except Exception:
                    pass
            if hasattr(self, 'player_pain'):
                try:
                    self.player_pain.set_volume(0.8 * general)
                except Exception:
                    pass
        except Exception as e:
            print(f"Error aplicando volúmenes: {e}")