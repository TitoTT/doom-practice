import socket
import threading
import json
import pickle
from datetime import datetime


class NetworkPlayer:
    """Representa un jugador en red"""
    def __init__(self, player_id, username, pos, angle):
        self.player_id = player_id
        self.username = username
        self.x, self.y = pos
        self.angle = angle
        self.health = 100
        self.weapon = 'shotgun'
        self.last_update = datetime.now()

    def update_position(self, pos, angle):
        self.x, self.y = pos
        self.angle = angle
        self.last_update = datetime.now()


class LANServer:
    """Servidor para modo multijugador LAN"""
    def __init__(self, host='0.0.0.0', port=5555, max_players=8):
        self.host = host
        self.port = port
        self.max_players = max_players
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.clients = {}  # {client_socket: player_data}
        self.running = False
        self.player_id_counter = 0

    def start(self):
        """Inicia el servidor"""
        try:
            self.socket.bind((self.host, self.port))
            self.socket.listen(self.max_players)
            self.running = True
            print(f"Servidor iniciado en {self.host}:{self.port}")
            
            # Thread para aceptar conexiones
            accept_thread = threading.Thread(target=self.accept_connections)
            accept_thread.daemon = True
            accept_thread.start()
            
            return True
        except Exception as e:
            print(f"Error al iniciar servidor: {e}")
            return False

    def accept_connections(self):
        """Acepta nuevas conexiones de clientes"""
        while self.running:
            try:
                client_socket, address = self.socket.accept()
                print(f"Nueva conexión desde {address}")
                
                if len(self.clients) < self.max_players:
                    # Asignar ID al jugador
                    player_id = self.player_id_counter
                    self.player_id_counter += 1
                    
                    # Enviar ID al cliente
                    welcome_data = {
                        'type': 'welcome',
                        'player_id': player_id,
                        'message': 'Conectado al servidor'
                    }
                    self.send_to_client(client_socket, welcome_data)
                    
                    # Thread para manejar cliente
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, player_id)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                else:
                    # Servidor lleno
                    error_data = {'type': 'error', 'message': 'Servidor lleno'}
                    self.send_to_client(client_socket, error_data)
                    client_socket.close()
                    
            except Exception as e:
                if self.running:
                    print(f"Error aceptando conexión: {e}")

    def handle_client(self, client_socket, player_id):
        """Maneja comunicación con un cliente"""
        self.clients[client_socket] = {
            'player_id': player_id,
            'username': f'Player{player_id}',
            'pos': (0, 0),
            'angle': 0,
            'health': 100,
            'weapon': 'shotgun'
        }
        
        try:
            while self.running:
                data = self.receive_from_client(client_socket)
                if not data:
                    break
                
                self.process_client_data(client_socket, data)
                
        except Exception as e:
            print(f"Error con cliente {player_id}: {e}")
        finally:
            self.disconnect_client(client_socket)

    def process_client_data(self, client_socket, data):
        """Procesa datos recibidos del cliente"""
        msg_type = data.get('type')
        
        if msg_type == 'update':
            # Actualizar posición del jugador
            self.clients[client_socket].update({
                'pos': data.get('pos'),
                'angle': data.get('angle'),
                'health': data.get('health'),
                'weapon': data.get('weapon')
            })
            
            # Broadcast a otros clientes
            self.broadcast_game_state(exclude=client_socket)
            
        elif msg_type == 'shoot':
            # Procesar disparo
            shoot_data = {
                'type': 'player_shot',
                'player_id': self.clients[client_socket]['player_id'],
                'target_pos': data.get('target_pos'),
                'weapon': data.get('weapon')
            }
            self.broadcast(shoot_data, exclude=client_socket)
            
        elif msg_type == 'hit':
            # Procesar impacto
            target_id = data.get('target_id')
            damage = data.get('damage')
            
            # Buscar socket del objetivo
            for sock, player_data in self.clients.items():
                if player_data['player_id'] == target_id:
                    player_data['health'] -= damage
                    hit_data = {
                        'type': 'take_damage',
                        'damage': damage,
                        'from_player': self.clients[client_socket]['player_id']
                    }
                    self.send_to_client(sock, hit_data)
                    break

    def broadcast_game_state(self, exclude=None):
        """Envía el estado del juego a todos los clientes"""
        game_state = {
            'type': 'game_state',
            'players': []
        }
        
        for sock, player_data in self.clients.items():
            game_state['players'].append({
                'player_id': player_data['player_id'],
                'username': player_data['username'],
                'pos': player_data['pos'],
                'angle': player_data['angle'],
                'health': player_data['health'],
                'weapon': player_data['weapon']
            })
        
        self.broadcast(game_state, exclude=exclude)

    def broadcast(self, data, exclude=None):
        """Envía datos a todos los clientes"""
        for client_socket in list(self.clients.keys()):
            if client_socket != exclude:
                try:
                    self.send_to_client(client_socket, data)
                except:
                    self.disconnect_client(client_socket)

    def send_to_client(self, client_socket, data):
        """Envía datos a un cliente específico"""
        try:
            message = json.dumps(data).encode('utf-8')
            message_size = len(message).to_bytes(4, byteorder='big')
            client_socket.sendall(message_size + message)
        except Exception as e:
            print(f"Error enviando datos: {e}")
            raise

    def receive_from_client(self, client_socket):
        """Recibe datos de un cliente"""
        try:
            # Leer tamaño del mensaje
            size_data = client_socket.recv(4)
            if not size_data:
                return None
            
            message_size = int.from_bytes(size_data, byteorder='big')
            
            # Leer mensaje completo
            chunks = []
            bytes_received = 0
            while bytes_received < message_size:
                chunk = client_socket.recv(min(message_size - bytes_received, 4096))
                if not chunk:
                    return None
                chunks.append(chunk)
                bytes_received += len(chunk)
            
            message = b''.join(chunks)
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            print(f"Error recibiendo datos: {e}")
            return None

    def disconnect_client(self, client_socket):
        """Desconecta un cliente"""
        if client_socket in self.clients:
            player_id = self.clients[client_socket]['player_id']
            print(f"Jugador {player_id} desconectado")
            
            # Notificar a otros clientes
            disconnect_data = {
                'type': 'player_disconnect',
                'player_id': player_id
            }
            self.broadcast(disconnect_data, exclude=client_socket)
            
            del self.clients[client_socket]
            
        try:
            client_socket.close()
        except:
            pass

    def stop(self):
        """Detiene el servidor"""
        self.running = False
        for client_socket in list(self.clients.keys()):
            self.disconnect_client(client_socket)
        self.socket.close()
        print("Servidor detenido")


class LANClient:
    """Cliente para conectarse a servidor LAN"""
    def __init__(self, game):
        self.game = game
        self.socket = None
        self.connected = False
        self.player_id = None
        self.network_players = {}  # {player_id: NetworkPlayer}
        self.receive_thread = None

    def connect(self, host, port=5555):
        """Conecta al servidor"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))
            self.connected = True
            
            # Recibir bienvenida
            welcome_data = self.receive()
            if welcome_data and welcome_data.get('type') == 'welcome':
                self.player_id = welcome_data['player_id']
                print(f"Conectado como jugador {self.player_id}")
                
                # Iniciar thread para recibir datos
                self.receive_thread = threading.Thread(target=self.receive_loop)
                self.receive_thread.daemon = True
                self.receive_thread.start()
                
                return True
            
            return False
        except Exception as e:
            print(f"Error conectando: {e}")
            self.connected = False
            return False

    def receive_loop(self):
        """Loop para recibir datos del servidor"""
        while self.connected:
            try:
                data = self.receive()
                if not data:
                    break
                
                self.process_server_data(data)
            except Exception as e:
                print(f"Error en receive_loop: {e}")
                break
        
        self.disconnect()

    def process_server_data(self, data):
        """Procesa datos del servidor"""
        msg_type = data.get('type')
        
        if msg_type == 'game_state':
            # Actualizar jugadores en red
            for player_data in data.get('players', []):
                pid = player_data['player_id']
                
                if pid != self.player_id:  # No procesar propio jugador
                    if pid not in self.network_players:
                        self.network_players[pid] = NetworkPlayer(
                            pid,
                            player_data['username'],
                            player_data['pos'],
                            player_data['angle']
                        )
                    else:
                        self.network_players[pid].update_position(
                            player_data['pos'],
                            player_data['angle']
                        )
                        self.network_players[pid].health = player_data['health']
                        self.network_players[pid].weapon = player_data['weapon']
        
        elif msg_type == 'player_shot':
            # Otro jugador disparó
            print(f"Jugador {data['player_id']} disparó")
            # Aquí agregar efectos visuales/sonoros
        
        elif msg_type == 'take_damage':
            # Recibir daño
            if hasattr(self.game, 'player'):
                self.game.player.health -= data['damage']
                print(f"Recibido {data['damage']} de daño")
        
        elif msg_type == 'player_disconnect':
            # Jugador desconectado
            pid = data['player_id']
            if pid in self.network_players:
                del self.network_players[pid]

    def send_update(self):
        """Envía actualización de posición al servidor"""
        if not self.connected or not hasattr(self.game, 'player'):
            return
        
        update_data = {
            'type': 'update',
            'pos': self.game.player.pos,
            'angle': self.game.player.angle,
            'health': self.game.player.health,
            'weapon': self.game.weapon.current_weapon if hasattr(self.game, 'weapon') else 'shotgun'
        }
        
        self.send(update_data)

    def send_shoot(self, target_pos):
        """Envía información de disparo"""
        shoot_data = {
            'type': 'shoot',
            'target_pos': target_pos,
            'weapon': self.game.weapon.current_weapon if hasattr(self.game, 'weapon') else 'shotgun'
        }
        self.send(shoot_data)

    def send(self, data):
        """Envía datos al servidor"""
        if not self.connected:
            return
        
        try:
            message = json.dumps(data).encode('utf-8')
            message_size = len(message).to_bytes(4, byteorder='big')
            self.socket.sendall(message_size + message)
        except Exception as e:
            print(f"Error enviando datos: {e}")
            self.disconnect()

    def receive(self):
        """Recibe datos del servidor"""
        try:
            # Leer tamaño
            size_data = self.socket.recv(4)
            if not size_data:
                return None
            
            message_size = int.from_bytes(size_data, byteorder='big')
            
            # Leer mensaje
            chunks = []
            bytes_received = 0
            while bytes_received < message_size:
                chunk = self.socket.recv(min(message_size - bytes_received, 4096))
                if not chunk:
                    return None
                chunks.append(chunk)
                bytes_received += len(chunk)
            
            message = b''.join(chunks)
            return json.loads(message.decode('utf-8'))
        except Exception as e:
            print(f"Error recibiendo datos: {e}")
            return None

    def disconnect(self):
        """Desconecta del servidor"""
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        print("Desconectado del servidor")