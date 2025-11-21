import json
import os
from datetime import datetime
import pickle


class SaveSystem:
    def __init__(self, game):
        self.game = game
        self.save_dir = 'saves'
        if not os.path.exists(self.save_dir):
            os.makedirs(self.save_dir)

    def save_game(self):
        """Guarda el estado actual del juego"""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"save_{timestamp}.json"
        filepath = os.path.join(self.save_dir, filename)
        
        save_data = {
            'timestamp': timestamp,
            'player': {
                'pos': self.game.player.pos,
                'angle': self.game.player.angle,
                'health': self.game.player.health,
                'current_weapon': self.game.weapon.current_weapon,
                'weapons_ammo': {
                    weapon: self.game.weapon.weapons_stats[weapon]['ammo']
                    for weapon in self.game.weapon.weapons_stats
                }
            },
            'map': {
                'current_map': self.game.current_map_id,
            },
            'stats': {
                'npc_kills': getattr(self.game, 'npc_kills', 0),
                'player_kills': getattr(self.game, 'player_kills', 0),
                'playtime': getattr(self.game, 'playtime', 0)
            },
            'enemies': self.save_enemies_state()
        }
        
        try:
            with open(filepath, 'w') as f:
                json.dump(save_data, f, indent=4)
            
            # Guardar también como última partida
            last_save_path = os.path.join(self.save_dir, 'last_save.json')
            with open(last_save_path, 'w') as f:
                json.dump(save_data, f, indent=4)
            
            print(f"Partida guardada: {filename}")
            return True
        except Exception as e:
            print(f"Error al guardar: {e}")
            return False

    def save_enemies_state(self):
        """Guarda el estado de los enemigos"""
        enemies_data = []
        if hasattr(self.game, 'object_handler') and hasattr(self.game.object_handler, 'npc_list'):
            for npc in self.game.object_handler.npc_list:
                enemies_data.append({
                    'pos': npc.pos if hasattr(npc, 'pos') else (0, 0),
                    'health': npc.health if hasattr(npc, 'health') else 100,
                    'alive': npc.alive if hasattr(npc, 'alive') else True
                })
        return enemies_data

    def load_game(self, filename):
        """Carga una partida guardada"""
        filepath = os.path.join(self.save_dir, filename)
        
        try:
            with open(filepath, 'r') as f:
                save_data = json.load(f)
            
            # Restaurar jugador
            player_data = save_data['player']
            self.game.player.x, self.game.player.y = player_data['pos']
            self.game.player.angle = player_data['angle']
            self.game.player.health = player_data['health']
            
            # Restaurar armas
            self.game.weapon.switch_weapon(player_data['current_weapon'])
            for weapon, ammo in player_data['weapons_ammo'].items():
                self.game.weapon.weapons_stats[weapon]['ammo'] = ammo
            
            # Restaurar mapa
            self.game.current_map_id = save_data['map']['current_map']
            
            # Restaurar estadísticas
            self.game.npc_kills = save_data['stats']['npc_kills']
            self.game.player_kills = save_data['stats']['player_kills']
            self.game.playtime = save_data['stats']['playtime']
            
            print(f"Partida cargada: {filename}")
            return True
        except Exception as e:
            print(f"Error al cargar: {e}")
            return False

    def load_last_save(self):
        """Carga la última partida guardada"""
        last_save_path = os.path.join(self.save_dir, 'last_save.json')
        if os.path.exists(last_save_path):
            return self.load_game('last_save.json')
        return False

    def get_save_files(self):
        """Obtiene lista de archivos guardados"""
        saves = []
        if os.path.exists(self.save_dir):
            for filename in os.listdir(self.save_dir):
                if filename.endswith('.json') and filename != 'last_save.json':
                    filepath = os.path.join(self.save_dir, filename)
                    try:
                        with open(filepath, 'r') as f:
                            data = json.load(f)
                            saves.append({
                                'filename': filename,
                                'timestamp': data['timestamp'],
                                'health': data['player']['health'],
                                'map': data['map']['current_map']
                            })
                    except:
                        pass
        
        # Ordenar por fecha
        saves.sort(key=lambda x: x['timestamp'], reverse=True)
        return saves

    def delete_save(self, filename):
        """Elimina una partida guardada"""
        filepath = os.path.join(self.save_dir, filename)
        try:
            os.remove(filepath)
            return True
        except:
            return False


class LoadGameMenu:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.running = False
        self.font_title = pg.font.Font(None, 72)
        self.font_text = pg.font.Font(None, 32)
        self.save_system = SaveSystem(game)
        self.saves = []
        self.selected_save = None
        self.scroll_offset = 0
        
        # Botones
        button_width = 300
        button_height = 60
        self.load_button = Button(WIDTH - 350, HEIGHT - 100, button_width, button_height,
                                   "CARGAR", (0, 100, 0), (0, 150, 0), self.load_selected)
        self.back_button = Button(50, HEIGHT - 100, button_width, button_height,
                                   "VOLVER", (50, 50, 50), (100, 100, 100), self.go_back)

    def load_selected(self):
        if self.selected_save:
            if self.save_system.load_game(self.selected_save['filename']):
                self.running = False
                self.game.game_state = 'playing'
                pg.mouse.set_visible(False)  # Ocultar mouse al cargar partida

    def go_back(self):
        self.running = False
        if self.game.paused:
            self.game.game_state = 'pause'
        else:
            self.game.game_state = 'main_menu'

    def draw(self):
        self.screen.fill((20, 20, 20))
        
        # Título
        title = self.font_title.render("CARGAR PARTIDA", True, (255, 255, 255))
        title_rect = title.get_rect(center=(HALF_WIDTH, 80))
        self.screen.blit(title, title_rect)
        
        # Lista de guardados
        y_offset = 150
        for i, save in enumerate(self.saves):
            save_rect = pg.Rect(100, y_offset + i * 80 - self.scroll_offset, WIDTH - 200, 70)
            
            # Resaltar seleccionado
            if self.selected_save == save:
                pg.draw.rect(self.screen, (0, 100, 0), save_rect)
            else:
                pg.draw.rect(self.screen, (50, 50, 50), save_rect)
            
            pg.draw.rect(self.screen, (255, 255, 255), save_rect, 2)
            
            # Información del guardado
            date_text = self.font_text.render(save['timestamp'], True, (255, 255, 255))
            health_text = self.font_text.render(f"Salud: {save['health']}", True, (255, 255, 255))
            map_text = self.font_text.render(f"Mapa: {save['map']}", True, (255, 255, 255))
            
            self.screen.blit(date_text, (save_rect.x + 20, save_rect.y + 10))
            self.screen.blit(health_text, (save_rect.x + 20, save_rect.y + 40))
            self.screen.blit(map_text, (save_rect.x + 400, save_rect.y + 40))
        
        # Botones
        self.load_button.draw(self.screen)
        self.back_button.draw(self.screen)

    def update(self):
        mouse_pos = pg.mouse.get_pos()
        mouse_click = pg.mouse.get_pressed()[0]
        
        # Seleccionar guardado
        y_offset = 150
        for i, save in enumerate(self.saves):
            save_rect = pg.Rect(100, y_offset + i * 80 - self.scroll_offset, WIDTH - 200, 70)
            if save_rect.collidepoint(mouse_pos) and mouse_click:
                self.selected_save = save
                pg.time.wait(200)
        
        # Botones
        self.load_button.check_hover(mouse_pos)
        self.back_button.check_hover(mouse_pos)
        
        if self.load_button.is_clicked(mouse_pos, mouse_click):
            pg.time.wait(200)
        if self.back_button.is_clicked(mouse_pos, mouse_click):
            pg.time.wait(200)

    def run(self):
        self.running = True
        self.saves = self.save_system.get_save_files()
        
        while self.running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_ESCAPE:
                        self.go_back()

            self.update()
            self.draw()
            pg.display.flip()
            self.game.clock.tick(FPS)


# Importaciones necesarias
import pygame as pg
from settings import *
from menu import Button
import sys