import pygame as pg
import sys
from settings import *
from player import *
from raycasting import *
from object_renderer import *
from weapon import *
from map import Map
from sound import *
from pathfinding import *
from object_handler import *
from menu import *
from save_system import *
from database import *
from lan_menu import *
from multiplayer import *
import time
import random


class Game:
    def __init__(self):
        pg.init()
        self.screen = pg.display.set_mode(RES)
        pg.display.set_caption('Python Doom')
        self.clock = pg.time.Clock()
        self.delta_time = 1
        pg.mouse.set_visible(True)  # Mostrar mouse inicialmente
        
        # Estados del juego
        self.game_state = 'main_menu'  # 'main_menu', 'playing', 'pause', 'settings', 'load_menu', 'lan_menu'
        self.paused = False
        self.multiplayer = False
        self.is_host = False
        
        # Mapas
        self.current_map_id = 1
        
        # Estadísticas
        self.npc_kills = 0
        self.player_kills = 0
        self.npc_kills_delta = 0
        self.player_kills_delta = 0
        self.session_time = 0
        self.session_start = time.time()
        
        # Base de datos
        self.db_handler = None
        try:
            self.db_handler = PlayerDatabaseHandler(self, username='Player1')
        except Exception as e:
            print(f"No se pudo conectar a la base de datos: {e}")
        
        # Menús
        self.main_menu = MainMenu(self)
        self.pause_menu = None
        self.settings_menu = None
        self.load_menu = None
        self.lan_menu = None
        
        # Multijugador
        self.lan_client = None
        self.lan_server = None
        # Sonido
        try:
            self.sound = Sound(self)
            # aplicar volúmenes iniciales (mismo esquema que SettingsMenu por defecto)
            try:
                self.sound.set_volumes({
                    'general': 0.7,
                    'music': 0.5,
                    'enemies': 0.6,
                    'weapons': 0.8
                })
            except Exception:
                pass
        except Exception as e:
            print(f"No se pudo inicializar Sound: {e}")
            self.sound = None
        
        # Iniciar en menú principal
        self.show_main_menu()
        # Global animation trigger (usado por NPC.animate_death)
        self.global_trigger = False
        self._global_trigger_time = pg.time.get_ticks()
        self._global_trigger_interval = 120

    def new_game(self, map_id=1):
        """Inicia un nuevo juego"""
        self.current_map_id = map_id
        self.map = Map(self, map_id)
        self.player = Player(self)
        self.object_renderer = ObjectRenderer(self)
        self.raycasting = RayCasting(self)
        # pathfinding antes de spawnear NPCs
        self.pathfinding = PathFinding(self)
        # manejar objetos y NPCs
        self.object_handler = ObjectHandler(self)
        self.weapon = Weapon(self)
        # Ocultar el cursor durante la partida
        pg.mouse.set_visible(False)
        
        # Reiniciar estadísticas de sesión
        self.npc_kills_delta = 0
        self.player_kills_delta = 0
        self.session_start = time.time()
        
        # Si hay base de datos, cargar inventario
        if self.db_handler:
            self.db_handler.load_inventory()

    def show_main_menu(self):
        """Muestra el menú principal"""
        self.game_state = 'main_menu'
        pg.mouse.set_visible(True)
        self.main_menu = MainMenu(self)
        self.main_menu.run()

    def show_pause_menu(self):
        """Muestra el menú de pausa"""
        self.paused = True
        self.game_state = 'pause'
        pg.mouse.set_visible(True)
        if not self.pause_menu:
            self.pause_menu = PauseMenu(self)
        self.pause_menu.run()

    def show_settings_menu(self):
        """Muestra el menú de configuración"""
        pg.mouse.set_visible(True)
        if not self.settings_menu:
            self.settings_menu = SettingsMenu(self)
        self.settings_menu.run()

    def show_load_menu(self):
        """Muestra el menú de carga"""
        if not self.load_menu:
            self.load_menu = LoadGameMenu(self)
        self.load_menu.run()

    def show_lan_menu(self):
        """Muestra el menú LAN"""
        if not self.lan_menu:
            self.lan_menu = LANMenu(self)
        self.lan_menu.run()

    def update(self):
        """Actualiza el juego"""
        if self.game_state == 'playing' and not self.paused:
            # actualizar jugador
            self.player.update()
            # Actualizar estado del arma (disparo continuo y animaciones) ANTES de raycasting
            if hasattr(self, 'weapon') and self.weapon:
                try:
                    self.weapon.update()
                except Exception:
                    pass

            # Raycast para paredes
            self.raycasting.ray_cast()

            # Preparar columnas de pared para render
            self.raycasting.get_objects_to_render()

            # Actualizar NPCs y sprites (se basan en el mapa y el raycasting)
            # Los sprites añadirán sus proyecciones a `raycasting.objects_to_render`
            if hasattr(self, 'object_handler') and self.object_handler:
                # Actualizar el trigger global de animación
                time_now = pg.time.get_ticks()
                if time_now - getattr(self, '_global_trigger_time', 0) > getattr(self, '_global_trigger_interval', 120):
                    self.global_trigger = True
                    self._global_trigger_time = time_now
                else:
                    self.global_trigger = False

                self.object_handler.update()
            
            # Actualizar tiempo de sesión
            self.session_time = int(time.time() - self.session_start)
            
            # Verificar recolección de munición
            if self.map.collect_ammo(self.player.x, self.player.y):
                # Dar munición aleatoria
                weapon_name = random.choice(['pistol', 'shotgun', 'machinegun', 'rocket_launcher', 'chainsaw'])
                current_ammo = self.weapon.weapons_stats[weapon_name]['ammo']
                max_ammo = self.weapon.weapons_stats[weapon_name]['max_ammo']
                ammo_amount = min(50, max_ammo - current_ammo)
                self.weapon.weapons_stats[weapon_name]['ammo'] += ammo_amount
                print(f"Recogida munición: +{ammo_amount} {weapon_name}")
            
            # Actualizar multijugador
            if self.multiplayer and self.lan_client:
                self.lan_client.send_update()
            
            # Guardar en BD periódicamente (cada 60 segundos)
            if self.db_handler and self.session_time % 60 == 0 and self.session_time > 0:
                self.db_handler.save_progress()
        
        pg.display.flip()
        self.delta_time = self.clock.tick(FPS)
        pg.display.set_caption(f'{self.clock.get_fps() :.1f} FPS')

    def draw(self):
        """Dibuja el juego"""
        if self.game_state == 'playing':
            self.object_renderer.draw()
            self.weapon.draw()
            # HUD del arma
            try:
                self.object_renderer.draw_weapon_hud()
            except Exception:
                pass
            
            # Dibujar jugadores en red
            if self.multiplayer and self.lan_client:
                self.draw_network_players()

    def draw_network_players(self):
        """Dibuja sprites de otros jugadores en red"""
        if not self.lan_client:
            return
        
        for player_id, net_player in self.lan_client.network_players.items():
            # Aquí deberías renderizar el sprite del jugador
            # Por ahora solo imprimimos su posición
            pass

    def check_events(self):
        """Maneja eventos del juego"""
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.quit_game()
            
            if event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    if self.game_state == 'playing':
                        if not self.paused:
                            self.show_pause_menu()
                        else:
                            self.paused = False
                            self.game_state = 'playing'
                    elif self.game_state == 'pause':
                        self.paused = False
                        self.game_state = 'playing'
                
                # Disparo con teclado
                if event.key == pg.K_SPACE and self.game_state == 'playing':
                    if hasattr(self, 'weapon') and self.weapon.can_shoot():
                        self.weapon.shoot()
                        # Enviar disparo en multijugador
                        if self.multiplayer and self.lan_client:
                            self.lan_client.send_shoot(self.player.pos)
                
                # Cambio de mapa (para testing)
                if event.key == pg.K_F1 and self.game_state == 'playing':
                    self.change_map(1)
                elif event.key == pg.K_F2 and self.game_state == 'playing':
                    self.change_map(2)
                elif event.key == pg.K_F3 and self.game_state == 'playing':
                    self.change_map(3)
                elif event.key == pg.K_F4 and self.game_state == 'playing':
                    self.change_map(4)
                # Cambio de arma con teclas 1-5
                weapon_keys = {
                    pg.K_1: 'pistol',
                    pg.K_2: 'shotgun',
                    pg.K_3: 'machinegun',
                    pg.K_4: 'rocket_launcher',
                    pg.K_5: 'chainsaw'
                }
                if event.key in weapon_keys and self.game_state == 'playing':
                    desired = weapon_keys[event.key]
                    if hasattr(self, 'weapon'):
                        switched = self.weapon.switch_weapon(desired)
                        if switched:
                            print(f"Arma cambiada a: {desired}")
            # Disparo con ratón (botón izquierdo)
            if event.type == pg.MOUSEBUTTONDOWN and self.game_state == 'playing':
                if event.button == 1 and hasattr(self, 'weapon'):
                    # empezar a sostener el disparo
                    self.weapon.set_firing(True)
                    # disparo inmediato en el primer clic (si puede)
                    if self.weapon.can_shoot():
                        self.weapon.shoot()
                        if self.multiplayer and self.lan_client:
                            self.lan_client.send_shoot(self.player.pos)
            if event.type == pg.MOUSEBUTTONUP and self.game_state == 'playing':
                if event.button == 1 and hasattr(self, 'weapon'):
                    # dejar de sostener el disparo
                    self.weapon.set_firing(False)

    def change_map(self, map_id):
        """Cambia al mapa especificado"""
        print(f"Cambiando a mapa {map_id}")
        self.new_game(map_id)

    def on_npc_kill(self):
        """Registra muerte de NPC"""
        self.npc_kills += 1
        self.npc_kills_delta += 1

    def on_player_kill(self):
        """Registra muerte de jugador"""
        self.player_kills += 1
        self.player_kills_delta += 1

    def quit_game(self):
        """Cierra el juego correctamente"""
        # Guardar progreso
        if self.db_handler:
            self.db_handler.save_progress()
            self.db_handler.end_session()
        
        # Cerrar conexiones de red
        if self.lan_client:
            self.lan_client.disconnect()
        if self.lan_server:
            self.lan_server.stop()
        
        pg.quit()
        sys.exit()

    def run(self):
        """Loop principal del juego"""
        while True:
            self.check_events()
            
            # Actualizar según el estado
            if self.game_state == 'main_menu':
                self.show_main_menu()
            elif self.game_state == 'settings':
                self.show_settings_menu()
            elif self.game_state == 'load_menu':
                self.show_load_menu()
            elif self.game_state == 'lan_menu':
                self.show_lan_menu()
            elif self.game_state == 'playing':
                self.update()
                self.draw()


if __name__ == '__main__':
    game = Game()
    game.run()