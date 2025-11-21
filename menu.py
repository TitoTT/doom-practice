import pygame as pg
from settings import *
import sys


class Button:
    """Clase para crear botones interactivos"""
    def __init__(self, x, y, width, height, text, color, hover_color, action=None):
        self.rect = pg.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.current_color = color
        self.action = action
        self.font = pg.font.Font(None, 48)

    def draw(self, screen):
        """Dibuja el botón"""
        pg.draw.rect(screen, self.current_color, self.rect)
        pg.draw.rect(screen, (255, 255, 255), self.rect, 3)
        
        text_surf = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def check_hover(self, mouse_pos):
        """Verifica si el mouse está sobre el botón"""
        if self.rect.collidepoint(mouse_pos):
            self.current_color = self.hover_color
            return True
        else:
            self.current_color = self.color
            return False

    def is_clicked(self, mouse_pos, mouse_click):
        """Verifica si el botón fue clickeado"""
        if self.rect.collidepoint(mouse_pos) and mouse_click:
            if self.action:
                self.action()
            return True
        return False


class MainMenu:
    """Menú principal del juego"""
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.running = True
        self.font_title = pg.font.Font(None, 96)
        self.font_button = pg.font.Font(None, 48)
        
        # Crear botones
        button_width = 400
        button_height = 70
        button_x = HALF_WIDTH - button_width // 2
        start_y = 250
        spacing = 90
        
        self.buttons = [
            Button(button_x, start_y, button_width, button_height, 
                   "NUEVO JUEGO", (139, 0, 0), (200, 0, 0), self.new_game),
            Button(button_x, start_y + spacing, button_width, button_height,
                   "CONTINUAR", (139, 0, 0), (200, 0, 0), self.continue_game),
            Button(button_x, start_y + spacing * 2, button_width, button_height,
                   "CARGAR PARTIDA", (139, 0, 0), (200, 0, 0), self.load_game),
            Button(button_x, start_y + spacing * 3, button_width, button_height,
                   "CONFIGURACION", (139, 0, 0), (200, 0, 0), self.settings),
            Button(button_x, start_y + spacing * 4, button_width, button_height,
                   "LAN PARTY", (0, 100, 0), (0, 150, 0), self.lan_party),
            Button(button_x, start_y + spacing * 5, button_width, button_height,
                   "SALIR", (50, 50, 50), (100, 100, 100), self.quit_game),
        ]

    def new_game(self):
        """Inicia un nuevo juego"""
        self.running = False
        self.game.game_state = 'playing'
        self.game.new_game()

    def continue_game(self):
        """Carga la última partida guardada"""
        try:
            from save_system import SaveSystem
            save_system = SaveSystem(self.game)
            if save_system.load_last_save():
                self.running = False
                self.game.game_state = 'playing'
            else:
                print("No hay partida guardada para continuar")
        except Exception as e:
            print(f"Error al continuar: {e}")

    def load_game(self):
        """Abre el menú de carga"""
        self.game.game_state = 'load_menu'
        self.running = False

    def settings(self):
        """Abre el menú de configuración"""
        self.game.game_state = 'settings'
        self.running = False

    def lan_party(self):
        """Abre el menú LAN"""
        self.game.game_state = 'lan_menu'
        self.running = False

    def quit_game(self):
        """Cierra el juego"""
        pg.quit()
        sys.exit()

    def draw(self):
        """Dibuja el menú principal"""
        self.screen.fill((20, 20, 20))
        
        # Título
        title = self.font_title.render("PYTHON DOOM", True, (200, 0, 0))
        title_rect = title.get_rect(center=(HALF_WIDTH, 120))
        self.screen.blit(title, title_rect)
        
        # Botones
        for button in self.buttons:
            button.draw(self.screen)

    def update(self):
        """Actualiza el menú"""
        mouse_pos = pg.mouse.get_pos()
        mouse_click = pg.mouse.get_pressed()[0]
        
        for button in self.buttons:
            button.check_hover(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_click):
                pg.time.wait(200)  # Pequeño delay para evitar doble click

    def run(self):
        """Loop principal del menú"""
        while self.running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_ESCAPE:
                        self.quit_game()

            self.update()
            self.draw()
            pg.display.flip()
            self.game.clock.tick(FPS)


class PauseMenu:
    """Menú de pausa"""
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.running = False
        self.font_title = pg.font.Font(None, 72)
        
        button_width = 400
        button_height = 70
        button_x = HALF_WIDTH - button_width // 2
        start_y = 250
        spacing = 90
        
        self.buttons = [
            Button(button_x, start_y, button_width, button_height,
                   "CONTINUAR", (0, 100, 0), (0, 150, 0), self.resume),
            Button(button_x, start_y + spacing, button_width, button_height,
                   "CONFIGURACION", (139, 0, 0), (200, 0, 0), self.settings),
            Button(button_x, start_y + spacing * 2, button_width, button_height,
                   "GUARDAR", (0, 0, 139), (0, 0, 200), self.save_game),
            Button(button_x, start_y + spacing * 3, button_width, button_height,
                   "CARGAR PARTIDA", (139, 0, 0), (200, 0, 0), self.load_game),
            Button(button_x, start_y + spacing * 4, button_width, button_height,
                   "MENU PRINCIPAL", (50, 50, 50), (100, 100, 100), self.main_menu),
        ]

    def resume(self):
        """Continúa el juego"""
        self.running = False
        self.game.paused = False
        pg.mouse.set_visible(False)  # Ocultar mouse al volver al juego

    def settings(self):
        """Abre configuración"""
        self.game.game_state = 'settings'
        self.running = False

    def save_game(self):
        """Guarda la partida actual"""
        try:
            from save_system import SaveSystem
            save_system = SaveSystem(self.game)
            save_system.save_game()
            print("¡Partida guardada!")
        except Exception as e:
            print(f"Error al guardar: {e}")

    def load_game(self):
        """Abre menú de carga"""
        self.game.game_state = 'load_menu'
        self.running = False

    def main_menu(self):
        """Vuelve al menú principal"""
        self.running = False
        self.game.paused = False
        self.game.game_state = 'main_menu'

    def draw(self):
        """Dibuja el menú de pausa"""
        # Semi-transparente sobre el juego
        overlay = pg.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(128)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))
        
        # Título
        title = self.font_title.render("PAUSA", True, (255, 255, 255))
        title_rect = title.get_rect(center=(HALF_WIDTH, 150))
        self.screen.blit(title, title_rect)
        
        # Botones
        for button in self.buttons:
            button.draw(self.screen)

    def update(self):
        """Actualiza el menú de pausa"""
        mouse_pos = pg.mouse.get_pos()
        mouse_click = pg.mouse.get_pressed()[0]
        
        for button in self.buttons:
            button.check_hover(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_click):
                pg.time.wait(200)

    def run(self):
        """Loop del menú de pausa"""
        self.running = True
        while self.running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    pg.quit()
                    sys.exit()
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_ESCAPE:
                        self.resume()

            self.update()
            self.draw()
            pg.display.flip()
            self.game.clock.tick(FPS)


class SettingsMenu:
    """Menú de configuración"""
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.running = False
        self.font_title = pg.font.Font(None, 72)
        self.font_text = pg.font.Font(None, 36)
        
        # Volúmenes
        self.volumes = {
            'general': 0.7,
            'music': 0.5,
            'enemies': 0.6,
            'weapons': 0.8
        }
        
        self.sliders = self.create_sliders()
        
        button_width = 300
        button_height = 60
        self.back_button = Button(HALF_WIDTH - button_width // 2, 700, 
                                   button_width, button_height,
                                   "VOLVER", (50, 50, 50), (100, 100, 100), self.go_back)

    def create_sliders(self):
        """Crea los sliders de volumen"""
        sliders = []
        start_y = 250
        spacing = 100
        
        for i, (name, value) in enumerate(self.volumes.items()):
            slider = {
                'name': name,
                'rect': pg.Rect(300, start_y + i * spacing, 400, 20),
                'handle': pg.Rect(300 + int(value * 400), start_y + i * spacing - 10, 20, 40),
                'value': value,
                'dragging': False
            }
            sliders.append(slider)
        
        return sliders

    def go_back(self):
        """Vuelve al menú anterior"""
        self.running = False
        if self.game.paused:
            self.game.game_state = 'pause'
        else:
            self.game.game_state = 'main_menu'

    def draw(self):
        """Dibuja el menú de configuración"""
        self.screen.fill((20, 20, 20))
        
        # Título
        title = self.font_title.render("CONFIGURACION", True, (255, 255, 255))
        title_rect = title.get_rect(center=(HALF_WIDTH, 120))
        self.screen.blit(title, title_rect)
        
        # Sliders de volumen
        labels = {
            'general': 'Volumen General',
            'music': 'Volumen Música',
            'enemies': 'Volumen Enemigos',
            'weapons': 'Volumen Armas'
        }
        
        for slider in self.sliders:
            # Label
            label = self.font_text.render(labels[slider['name']], True, (255, 255, 255))
            self.screen.blit(label, (slider['rect'].x, slider['rect'].y - 40))
            
            # Barra
            pg.draw.rect(self.screen, (100, 100, 100), slider['rect'])
            
            # Handle
            pg.draw.rect(self.screen, (200, 0, 0), slider['handle'])
            
            # Valor
            value_text = self.font_text.render(f"{int(slider['value'] * 100)}%", True, (255, 255, 255))
            self.screen.blit(value_text, (slider['rect'].x + 450, slider['rect'].y - 10))
        
        self.back_button.draw(self.screen)

    def update(self):
        """Actualiza el menú de configuración"""
        mouse_pos = pg.mouse.get_pos()
        mouse_pressed = pg.mouse.get_pressed()[0]
        
        for slider in self.sliders:
            if mouse_pressed and slider['handle'].collidepoint(mouse_pos):
                slider['dragging'] = True
            
            if not mouse_pressed:
                slider['dragging'] = False
            
            if slider['dragging']:
                new_x = max(slider['rect'].x, min(mouse_pos[0], slider['rect'].x + slider['rect'].width))
                slider['handle'].x = new_x
                slider['value'] = (new_x - slider['rect'].x) / slider['rect'].width
                self.volumes[slider['name']] = slider['value']
                # Aplicar cambios de volumen inmediatamente
                try:
                    if hasattr(self.game, 'sound') and self.game.sound:
                        self.game.sound.set_volumes(self.volumes)
                except Exception as e:
                    print(f"Error aplicando volúmenes desde menú: {e}")
        
        self.back_button.check_hover(mouse_pos)
        if self.back_button.is_clicked(mouse_pos, mouse_pressed):
            pg.time.wait(200)

    def run(self):
        """Loop del menú de configuración"""
        self.running = True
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