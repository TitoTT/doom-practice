import mysql.connector
from mysql.connector import Error
from datetime import datetime


class Database:
    def __init__(self):
        """Inicializa la conexión a la base de datos"""
        self.connection = None
        self.cursor = None
        self.connect()
        self.create_tables()

    def connect(self):
        """Establece conexión con MySQL"""
        try:
            self.connection = mysql.connector.connect(
                host='localhost',
                database='doom_game',  # Cambia esto según tu configuración
                user='root',           # Cambia esto según tu configuración
                password='tu_password' # Cambia esto según tu configuración
            )
            
            if self.connection.is_connected():
                self.cursor = self.connection.cursor(dictionary=True)
                print("Conexión exitosa a MySQL")
                return True
        except Error as e:
            print(f"Error al conectar a MySQL: {e}")
            return False

    def create_tables(self):
        """Crea las tablas necesarias si no existen"""
        try:
            # Tabla de jugadores
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    player_id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Tabla de estadísticas
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS player_stats (
                    stat_id INT AUTO_INCREMENT PRIMARY KEY,
                    player_id INT,
                    npc_kills INT DEFAULT 0,
                    player_kills INT DEFAULT 0,
                    total_playtime INT DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(player_id)
                )
            """)
            
            # Tabla de inventario
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS player_inventory (
                    inventory_id INT AUTO_INCREMENT PRIMARY KEY,
                    player_id INT,
                    weapon_name VARCHAR(50),
                    ammo INT DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(player_id),
                    UNIQUE KEY unique_weapon (player_id, weapon_name)
                )
            """)
            
            # Tabla de sesiones
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS game_sessions (
                    session_id INT AUTO_INCREMENT PRIMARY KEY,
                    player_id INT,
                    session_start TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    session_end TIMESTAMP NULL,
                    duration INT DEFAULT 0,
                    FOREIGN KEY (player_id) REFERENCES players(player_id)
                )
            """)
            
            self.connection.commit()
            print("Tablas creadas/verificadas correctamente")
        except Error as e:
            print(f"Error al crear tablas: {e}")

    def create_player(self, username):
        """Crea un nuevo jugador"""
        try:
            self.cursor.execute(
                "INSERT INTO players (username) VALUES (%s)",
                (username,)
            )
            self.connection.commit()
            player_id = self.cursor.lastrowid
            
            # Crear estadísticas iniciales
            self.cursor.execute(
                "INSERT INTO player_stats (player_id) VALUES (%s)",
                (player_id,)
            )
            
            # Crear inventario inicial
            weapons = ['pistol', 'shotgun', 'machinegun', 'rocket_launcher', 'chainsaw']
            ammo_values = [200, 50, 200, 10, 100]
            
            for weapon, ammo in zip(weapons, ammo_values):
                self.cursor.execute(
                    "INSERT INTO player_inventory (player_id, weapon_name, ammo) VALUES (%s, %s, %s)",
                    (player_id, weapon, ammo)
                )
            
            self.connection.commit()
            print(f"Jugador '{username}' creado con ID: {player_id}")
            return player_id
        except Error as e:
            print(f"Error al crear jugador: {e}")
            return None

    def get_player(self, username):
        """Obtiene información del jugador"""
        try:
            self.cursor.execute(
                "SELECT * FROM players WHERE username = %s",
                (username,)
            )
            return self.cursor.fetchone()
        except Error as e:
            print(f"Error al obtener jugador: {e}")
            return None

    def update_stats(self, player_id, npc_kills=None, player_kills=None, playtime=None):
        """Actualiza las estadísticas del jugador"""
        try:
            updates = []
            values = []
            
            if npc_kills is not None:
                updates.append("npc_kills = npc_kills + %s")
                values.append(npc_kills)
            
            if player_kills is not None:
                updates.append("player_kills = player_kills + %s")
                values.append(player_kills)
            
            if playtime is not None:
                updates.append("total_playtime = total_playtime + %s")
                values.append(playtime)
            
            if updates:
                values.append(player_id)
                query = f"UPDATE player_stats SET {', '.join(updates)} WHERE player_id = %s"
                self.cursor.execute(query, tuple(values))
                self.connection.commit()
                return True
        except Error as e:
            print(f"Error al actualizar estadísticas: {e}")
            return False

    def get_stats(self, player_id):
        """Obtiene las estadísticas del jugador"""
        try:
            self.cursor.execute(
                "SELECT * FROM player_stats WHERE player_id = %s",
                (player_id,)
            )
            return self.cursor.fetchone()
        except Error as e:
            print(f"Error al obtener estadísticas: {e}")
            return None

    def update_inventory(self, player_id, weapon_name, ammo):
        """Actualiza la munición de un arma"""
        try:
            self.cursor.execute("""
                INSERT INTO player_inventory (player_id, weapon_name, ammo)
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE ammo = %s
            """, (player_id, weapon_name, ammo, ammo))
            
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error al actualizar inventario: {e}")
            return False

    def get_inventory(self, player_id):
        """Obtiene el inventario del jugador"""
        try:
            self.cursor.execute(
                "SELECT weapon_name, ammo FROM player_inventory WHERE player_id = %s",
                (player_id,)
            )
            inventory = {}
            for row in self.cursor.fetchall():
                inventory[row['weapon_name']] = row['ammo']
            return inventory
        except Error as e:
            print(f"Error al obtener inventario: {e}")
            return {}

    def start_session(self, player_id):
        """Inicia una nueva sesión de juego"""
        try:
            self.cursor.execute(
                "INSERT INTO game_sessions (player_id) VALUES (%s)",
                (player_id,)
            )
            self.connection.commit()
            return self.cursor.lastrowid
        except Error as e:
            print(f"Error al iniciar sesión: {e}")
            return None

    def end_session(self, session_id, duration):
        """Finaliza una sesión de juego"""
        try:
            self.cursor.execute("""
                UPDATE game_sessions 
                SET session_end = CURRENT_TIMESTAMP, duration = %s 
                WHERE session_id = %s
            """, (duration, session_id))
            
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error al finalizar sesión: {e}")
            return False

    def get_leaderboard(self, stat_type='npc_kills', limit=10):
        """Obtiene el ranking de jugadores"""
        try:
            valid_stats = ['npc_kills', 'player_kills', 'total_playtime']
            if stat_type not in valid_stats:
                stat_type = 'npc_kills'
            
            query = f"""
                SELECT p.username, ps.{stat_type}, ps.npc_kills, ps.player_kills, ps.total_playtime
                FROM players p
                JOIN player_stats ps ON p.player_id = ps.player_id
                ORDER BY ps.{stat_type} DESC
                LIMIT %s
            """
            
            self.cursor.execute(query, (limit,))
            return self.cursor.fetchall()
        except Error as e:
            print(f"Error al obtener leaderboard: {e}")
            return []

    def save_game_state(self, player_id, game_data):
        """Guarda el estado completo del juego en la BD"""
        try:
            # Actualizar estadísticas
            self.update_stats(
                player_id,
                npc_kills=game_data.get('npc_kills_delta', 0),
                player_kills=game_data.get('player_kills_delta', 0),
                playtime=game_data.get('playtime_delta', 0)
            )
            
            # Actualizar inventario
            if 'weapons' in game_data:
                for weapon_name, ammo in game_data['weapons'].items():
                    self.update_inventory(player_id, weapon_name, ammo)
            
            return True
        except Exception as e:
            print(f"Error al guardar estado del juego: {e}")
            return False

    def close(self):
        """Cierra la conexión a la base de datos"""
        if self.connection and self.connection.is_connected():
            self.cursor.close()
            self.connection.close()
            print("Conexión a MySQL cerrada")


class PlayerDatabaseHandler:
    """Manejador de base de datos para el jugador"""
    def __init__(self, game, username='Player1'):
        self.game = game
        self.db = Database()
        self.username = username
        self.player_id = None
        self.session_id = None
        self.initialize_player()

    def initialize_player(self):
        """Inicializa o carga el jugador"""
        player = self.db.get_player(self.username)
        
        if player:
            self.player_id = player['player_id']
            print(f"Jugador existente cargado: {self.username}")
        else:
            self.player_id = self.db.create_player(self.username)
            print(f"Nuevo jugador creado: {self.username}")
        
        # Iniciar sesión
        self.session_id = self.db.start_session(self.player_id)
        
        # Cargar inventario
        self.load_inventory()

    def load_inventory(self):
        """Carga el inventario desde la BD"""
        inventory = self.db.get_inventory(self.player_id)
        if inventory and hasattr(self.game, 'weapon'):
            for weapon_name, ammo in inventory.items():
                if weapon_name in self.game.weapon.weapons_stats:
                    self.game.weapon.weapons_stats[weapon_name]['ammo'] = ammo

    def save_progress(self):
        """Guarda el progreso actual"""
        if not hasattr(self.game, 'weapon'):
            return
        
        game_data = {
            'npc_kills_delta': getattr(self.game, 'npc_kills_delta', 0),
            'player_kills_delta': getattr(self.game, 'player_kills_delta', 0),
            'playtime_delta': getattr(self.game, 'session_time', 0),
            'weapons': {
                weapon: stats['ammo']
                for weapon, stats in self.game.weapon.weapons_stats.items()
            }
        }
        
        self.db.save_game_state(self.player_id, game_data)
        
        # Resetear deltas
        self.game.npc_kills_delta = 0
        self.game.player_kills_delta = 0

    def end_session(self):
        """Finaliza la sesión actual"""
        if self.session_id:
            duration = getattr(self.game, 'session_time', 0)
            self.db.end_session(self.session_id, duration)
            self.db.close()

    def get_stats(self):
        """Obtiene las estadísticas del jugador"""
        return self.db.get_stats(self.player_id)