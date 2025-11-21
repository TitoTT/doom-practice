import pygame as pg
from settings import *
from menu import Button
from multiplayer import LANServer, LANClient
import socket
import threading


class LANMenu:
    def __init__(self, game):
        self.game = game
        self.screen = game.screen
        self.running = False
        self.font_title = pg.font.Font(None, 72)
        self.font_text = pg.font.Font(None, 36)
        self.font_small = pg.font.Font(None, 24)
        
        self.mode = 'menu'  # 'menu', 'host', 'join', 'lobby'
        self.server = None
        self.client = None
        self.discovered_servers = []
        self.scanning = False
        
        # IP input
        self.ip_input = ""
        self.ip_active = False
        self.ip_rect = pg.Rect(HALF_WIDTH - 200, 300, 400, 50)
        
        # Username input
        self.username = "Player"
        self.username_active = False
        self.username_rect = pg.Rect(HALF_WIDTH - 200, 400, 400, 50)
        
        self.create_buttons()

    def create_buttons(self):
        """Crea los botones del menú"""
        button_width = 400
        button_height = 70
        button_x = HALF_WIDTH - button_width // 2
        
        # Botones menú principal
        self.main_buttons = [
            Button(button_x, 250, button_width, button_height,
                   "CREAR SERVIDOR", (0, 100, 0), (0, 150, 0), self.host_game),
            Button(button_x, 350, button_width, button_height,
                   "UNIRSE A SERVIDOR", (0, 0, 139), (0, 0, 200), self.join_game),
            Button(button_x, 450, button_width, button_height,
                   "BUSCAR SERVIDORES", (139, 0, 139), (200, 0, 200), self.scan_servers),
            Button(button_x, 550, button_width, button_height,
                   "VOLVER", (50, 50, 50), (100, 100, 100), self.go_back),
        ]
        
        # Botones de host
        self.host_buttons = [
            Button(button_x, 500, button_width, button_height,
                   "INICIAR PARTIDA", (0, 100, 0), (0, 150, 0), self.start_game),
            Button(button_x, 600, button_width, button_height,
                   "CANCELAR", (139, 0, 0), (200, 0, 0), self.cancel_host),
        ]
        
        # Botones de join
        self.join_buttons = [
            Button(button_x, 500, button_width, button_height,
                   "CONECTAR", (0, 100, 0), (0, 150, 0), self.connect_to_server),
            Button(button_x, 600, button_width, button_height,
                   "VOLVER", (50, 50, 50), (100, 100, 100), self.back_to_main),
        ]
        
        # Botones lobby
        self.lobby_buttons = [
            Button(button_x, 650, button_width, button_height,
                   "LISTO", (0, 100, 0), (0, 150, 0), self.ready_up),
            Button(button_x, 750, button_width, button_height,
                   "SALIR", (139, 0, 0), (200, 0, 0), self.leave_lobby),
        ]

    def host_game(self):
        """Crea un servidor"""
        self.mode = 'host'
        self.server = LANServer()
        if self.server.start():
            # También conectarse como cliente
            self.client = LANClient(self.game)
            self.client.connect('localhost')
            self.mode = 'lobby'
        else:
            self.server = None
            print("Error al crear servidor")

    def join_game(self):
        """Mostrar pantalla para unirse"""
        self.mode = 'join'

    def scan_servers(self):
        """Escanea la red local en busca de servidores"""
        if not self.scanning:
            self.scanning = True
            self.discovered_servers = []
            scan_thread = threading.Thread(target=self._scan_network)
            scan_thread.daemon = True
            scan_thread.start()

    def _scan_network(self):
        """Escanea la red en busca de servidores activos"""
        # Obtener IP local
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            # Escanear red local
            ip_parts = local_ip.split('.')
            network_prefix = '.'.join(ip_parts[:3])
            
            for i in range(1, 255):
                if not self.scanning:
                    break
                
                ip = f"{network_prefix}.{i}"
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.1)
                    result = sock.connect_ex((ip, 5555))
                    if result == 0:
                        self.discovered_servers.append(ip)
                        print(f"Servidor encontrado: {ip}")
                    sock.close()
                except:
                    pass
            
        except Exception as e:
            print(f"Error escaneando red: {e}")
        finally:
            self.scanning = False

    def connect_to_server(self):
        """Conecta al servidor usando IP ingresada"""
        if self.ip_input:
            self.client = LANClient(self.game)
            if self.client.connect(self.ip_input):
                self.mode = 'lobby'
            else:
                print("Error al conectar")
                self.client = None

    def start_game(self):
        """Inicia la partida (solo host)"""
        if self.server:
            self.running = False
            self.game.game_state = 'playing'
            self.game.multiplayer = True
            self.game.is_host = True

    def cancel_host(self):
        """Cancela el servidor"""
        if self.server:
            self.server.stop()
            self.server = None
        if self.client:
            self.client.disconnect()
            self.client = None
        self.back_to_main()

    def ready_up(self):
        """Marca al jugador como listo"""
        if self.client:
            # Enviar señal de listo al servidor
            pass

    def leave_lobby(self):
        """Sale del lobby"""
        if self.client:
            self.client.disconnect()
            self.client = None
        if self.server:
            self.server.stop()
            self.server = None
        self.back_to_main()

    def back_to_main(self):
        """Vuelve al menú principal LAN"""
        self.mode = 'menu'

    def go_back(self):
        """Vuelve al menú principal del juego"""
        self.running = False
        self.game.game_state = 'main_menu'

    def draw(self):
        """Dibuja el menú según el modo actual"""
        self.screen.fill((20, 20, 20))
        
        if self.mode == 'menu':
            self.draw_main_menu()
        elif self.mode == 'host':
            self.draw_host_screen()
        elif self.mode == 'join':
            self.draw_join_screen()
        elif self.mode == 'lobby':
            self.draw_lobby()

    def draw_main_menu(self):
        """Dibuja el menú principal LAN"""
        title = self.font_title.render("LAN PARTY", True, (0, 200, 0))
        title_rect = title.get_rect(center=(HALF_WIDTH, 120))
        self.screen.blit(title, title_rect)
        
        # Tu IP
        local_ip = self.get_local_ip()
        ip_text = self.font_text.render(f"Tu IP: {local_ip}", True, (255, 255, 255))
        self.screen.blit(ip_text, (HALF_WIDTH - ip_text.get_width() // 2, 180))
        
        for button in self.main_buttons:
            button.draw(self.screen)
        
        # Mostrar servidores encontrados
        if self.discovered_servers:
            y_offset = 700
            servers_text = self.font_small.render("Servidores encontrados:", True, (255, 255, 255))
            self.screen.blit(servers_text, (50, y_offset))
            
            for i, ip in enumerate(self.discovered_servers[:5]):
                server_text = self.font_small.render(f"• {ip}", True, (0, 255, 0))
                self.screen.blit(server_text, (70, y_offset + 30 + i * 25))

    def draw_host_screen(self):
        """Dibuja pantalla de host"""
        title = self.font_title.render("CREAR SERVIDOR", True, (0, 200, 0))
        title_rect = title.get_rect(center=(HALF_WIDTH, 120))
        self.screen.blit(title, title_rect)
        
        # Información del servidor
        info_texts = [
            f"IP del servidor: {self.get_local_ip()}",
            f"Puerto: 5555",
            f"Jugadores conectados: {len(self.server.clients) if self.server else 0}/8",
            "",
            "Esperando jugadores..."
        ]
        
        y_offset = 250
        for text in info_texts:
            text_surf = self.font_text.render(text, True, (255, 255, 255))
            text_rect = text_surf.get_rect(center=(HALF_WIDTH, y_offset))
            self.screen.blit(text_surf, text_rect)
            y_offset += 50
        
        for button in self.host_buttons:
            button.draw(self.screen)

    def draw_join_screen(self):
        """Dibuja pantalla para unirse"""
        title = self.font_title.render("UNIRSE A SERVIDOR", True, (0, 100, 200))
        title_rect = title.get_rect(center=(HALF_WIDTH, 120))
        self.screen.blit(title, title_rect)
        
        # Input de IP
        ip_label = self.font_text.render("IP del servidor:", True, (255, 255, 255))
        self.screen.blit(ip_label, (self.ip_rect.x, self.ip_rect.y - 40))
        
        color = (0, 200, 0) if self.ip_active else (100, 100, 100)
        pg.draw.rect(self.screen, color, self.ip_rect, 2)
        
        ip_text = self.font_text.render(self.ip_input, True, (255, 255, 255))
        self.screen.blit(ip_text, (self.ip_rect.x + 10, self.ip_rect.y + 10))
        
        for button in self.join_buttons:
            button.draw(self.screen)

    def draw_lobby(self):
        """Dibuja el lobby"""
        title = self.font_title.render("LOBBY", True, (200, 200, 0))
        title_rect = title.get_rect(center=(HALF_WIDTH, 80))
        self.screen.blit(title, title_rect)
        
        # Lista de jugadores
        if self.client:
            y_offset = 200
            players_text = self.font_text.render("Jugadores:", True, (255, 255, 255))
            self.screen.blit(players_text, (200, y_offset))
            
            y_offset += 50
            # Jugador local
            local_text = self.font_text.render(f"Tú (ID: {self.client.player_id})", True, (0, 255, 0))
            self.screen.blit(local_text, (250, y_offset))
            
            y_offset += 40
            # Otros jugadores
            for player_id, player in self.client.network_players.items():
                player_text = self.font_text.render(
                    f"{player.username} (ID: {player_id})", 
                    True, (255, 255, 255)
                )
                self.screen.blit(player_text, (250, y_offset))
                y_offset += 40
        
        for button in self.lobby_buttons:
            button.draw(self.screen)

    def update(self):
        """Actualiza el menú"""
        mouse_pos = pg.mouse.get_pos()
        mouse_click = pg.mouse.get_pressed()[0]
        
        # Actualizar botones según modo
        if self.mode == 'menu':
            buttons = self.main_buttons
        elif self.mode == 'host':
            buttons = self.host_buttons
        elif self.mode == 'join':
            buttons = self.join_buttons
        elif self.mode == 'lobby':
            buttons = self.lobby_buttons
        else:
            buttons = []
        
        for button in buttons:
            button.check_hover(mouse_pos)
            if button.is_clicked(mouse_pos, mouse_click):
                pg.time.wait(200)

    def handle_text_input(self, event):
        """Maneja la entrada de texto"""
        if self.mode == 'join' and self.ip_active:
            if event.key == pg.K_BACKSPACE:
                self.ip_input = self.ip_input[:-1]
            elif event.key == pg.K_RETURN:
                self.ip_active = False
            elif len(self.ip_input) < 15:  # Límite de caracteres
                if event.unicode in '0123456789.':
                    self.ip_input += event.unicode

    def get_local_ip(self):
        """Obtiene la IP local"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except:
            return "No disponible"

    def run(self):
        """Loop principal del menú LAN"""
        self.running = True
        
        while self.running:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    import sys
                    pg.quit()
                    sys.exit()
                
                if event.type == pg.KEYDOWN:
                    if event.key == pg.K_ESCAPE:
                        if self.mode == 'menu':
                            self.go_back()
                        else:
                            self.back_to_main()
                    
                    self.handle_text_input(event)
                
                if event.type == pg.MOUSEBUTTONDOWN:
                    if self.mode == 'join':
                        # Activar/desactivar input de IP
                        if self.ip_rect.collidepoint(event.pos):
                            self.ip_active = True
                        else:
                            self.ip_active = False

            self.update()
            self.draw()
            pg.display.flip()
            self.game.clock.tick(FPS)