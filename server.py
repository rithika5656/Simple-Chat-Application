"""
Chat Server - Handles client connections and message routing
"""
import socket
import threading
import json
from datetime import datetime
from database import ChatDatabase

class ChatServer:
    def __init__(self, host='127.0.0.1', port=5000):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.clients = {}  # {username: socket}
        self.db = ChatDatabase()
        self.lock = threading.Lock()
    
    def start(self):
        """Start the chat server"""
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        print(f"[SERVER] Started on {self.host}:{self.port}")
        
        while True:
            client_socket, address = self.server_socket.accept()
            print(f"[CONNECTION] New connection from {address}")
            thread = threading.Thread(target=self.handle_client, args=(client_socket, address))
            thread.daemon = True
            thread.start()
    
    def handle_client(self, client_socket, address):
        """Handle individual client connections"""
        username = None
        try:
            # First message should be the username
            data = client_socket.recv(1024).decode('utf-8')
            message = json.loads(data)
            
            if message.get('type') == 'connect':
                username = message.get('username')
                
                with self.lock:
                    if username in self.clients:
                        self.send_message(client_socket, {
                            'type': 'error',
                            'message': 'Username already taken'
                        })
                        client_socket.close()
                        return
                    
                    self.clients[username] = client_socket
                
                # Register user in database
                self.db.add_user(username)
                
                # Send success response with chat history
                history = self.db.get_user_messages(username)
                self.send_message(client_socket, {
                    'type': 'connected',
                    'message': f'Welcome {username}!',
                    'history': history,
                    'online_users': list(self.clients.keys())
                })
                
                # Notify others
                self.broadcast_user_list()
                print(f"[LOGIN] {username} connected")
            
            # Main message loop
            while True:
                data = client_socket.recv(4096).decode('utf-8')
                if not data:
                    break
                
                message = json.loads(data)
                self.process_message(username, message)
                
        except (ConnectionResetError, json.JSONDecodeError) as e:
            print(f"[ERROR] {e}")
        finally:
            self.disconnect_client(username, client_socket)
    
    def process_message(self, sender, message):
        """Process incoming messages based on type"""
        msg_type = message.get('type')
        
        if msg_type == 'private':
            recipient = message.get('to')
            content = message.get('content')
            
            # Store message in database
            msg_id = self.db.save_message(sender, recipient, content)
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Create message payload
            payload = {
                'type': 'private',
                'from': sender,
                'to': recipient,
                'content': content,
                'timestamp': timestamp,
                'id': msg_id
            }
            
            # Send to recipient if online
            with self.lock:
                if recipient in self.clients:
                    self.send_message(self.clients[recipient], payload)
                
                # Send confirmation to sender
                if sender in self.clients:
                    self.send_message(self.clients[sender], {
                        **payload,
                        'type': 'sent'
                    })
        
        elif msg_type == 'get_history':
            other_user = message.get('with')
            history = self.db.get_conversation(sender, other_user)
            
            with self.lock:
                if sender in self.clients:
                    self.send_message(self.clients[sender], {
                        'type': 'history',
                        'with': other_user,
                        'messages': history
                    })
        
        elif msg_type == 'get_users':
            users = self.db.get_all_users()
            with self.lock:
                if sender in self.clients:
                    self.send_message(self.clients[sender], {
                        'type': 'user_list',
                        'users': users,
                        'online': list(self.clients.keys())
                    })
    
    def send_message(self, client_socket, message):
        """Send a JSON message to a client"""
        try:
            client_socket.send(json.dumps(message).encode('utf-8'))
        except Exception as e:
            print(f"[ERROR] Failed to send message: {e}")
    
    def broadcast_user_list(self):
        """Broadcast updated user list to all clients"""
        with self.lock:
            online_users = list(self.clients.keys())
            all_users = self.db.get_all_users()
            
            for username, client_socket in self.clients.items():
                self.send_message(client_socket, {
                    'type': 'user_list',
                    'users': all_users,
                    'online': online_users
                })
    
    def disconnect_client(self, username, client_socket):
        """Handle client disconnection"""
        with self.lock:
            if username and username in self.clients:
                del self.clients[username]
                print(f"[LOGOUT] {username} disconnected")
        
        try:
            client_socket.close()
        except:
            pass
        
        if username:
            self.broadcast_user_list()


if __name__ == '__main__':
    server = ChatServer()
    server.start()
