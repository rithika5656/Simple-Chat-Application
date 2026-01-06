"""
Chat Client - Command-line interface for the chat application
"""
import socket
import threading
import json
import sys

class ChatClient:
    def __init__(self, host='127.0.0.1', port=5000):
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.username = None
        self.current_chat = None
        self.running = True
        self.online_users = []
    
    def connect(self, username):
        """Connect to the chat server"""
        try:
            self.socket.connect((self.host, self.port))
            self.username = username
            
            # Send connection request
            self.send({
                'type': 'connect',
                'username': username
            })
            
            # Start receiver thread
            receiver = threading.Thread(target=self.receive_messages)
            receiver.daemon = True
            receiver.start()
            
            return True
        except ConnectionRefusedError:
            print("[ERROR] Could not connect to server")
            return False
    
    def send(self, message):
        """Send a message to the server"""
        try:
            self.socket.send(json.dumps(message).encode('utf-8'))
        except Exception as e:
            print(f"[ERROR] Failed to send: {e}")
    
    def receive_messages(self):
        """Receive messages from the server"""
        while self.running:
            try:
                data = self.socket.recv(4096).decode('utf-8')
                if not data:
                    break
                
                message = json.loads(data)
                self.handle_message(message)
                
            except (ConnectionResetError, json.JSONDecodeError):
                break
        
        print("\n[DISCONNECTED] Connection to server lost")
        self.running = False
    
    def handle_message(self, message):
        """Handle incoming messages"""
        msg_type = message.get('type')
        
        if msg_type == 'connected':
            print(f"\n{message.get('message')}")
            self.online_users = message.get('online_users', [])
            print(f"Online users: {', '.join(self.online_users)}")
            print("\nCommands: /users, /chat <username>, /quit")
            print("=" * 50)
        
        elif msg_type == 'error':
            print(f"\n[ERROR] {message.get('message')}")
            self.running = False
        
        elif msg_type == 'private':
            sender = message.get('from')
            content = message.get('content')
            timestamp = message.get('timestamp', '')
            
            if self.current_chat == sender:
                print(f"\n[{timestamp}] {sender}: {content}")
            else:
                print(f"\n[NEW MESSAGE from {sender}]: {content}")
        
        elif msg_type == 'sent':
            if self.current_chat == message.get('to'):
                timestamp = message.get('timestamp', '')
                print(f"[{timestamp}] You: {message.get('content')}")
        
        elif msg_type == 'user_list':
            self.online_users = message.get('online', [])
            all_users = message.get('users', [])
            print(f"\n[USERS] All: {', '.join(all_users)}")
            print(f"[ONLINE] {', '.join(self.online_users)}")
        
        elif msg_type == 'history':
            other_user = message.get('with')
            messages = message.get('messages', [])
            print(f"\n--- Chat history with {other_user} ---")
            for msg in messages:
                sender = "You" if msg['from'] == self.username else msg['from']
                print(f"[{msg['timestamp']}] {sender}: {msg['content']}")
            print("--- End of history ---\n")
    
    def send_private_message(self, recipient, content):
        """Send a private message"""
        self.send({
            'type': 'private',
            'to': recipient,
            'content': content
        })
    
    def get_history(self, other_user):
        """Request chat history with another user"""
        self.send({
            'type': 'get_history',
            'with': other_user
        })
    
    def get_users(self):
        """Request list of all users"""
        self.send({
            'type': 'get_users'
        })
    
    def run(self):
        """Main client loop"""
        print("\n=== Simple Chat Application ===")
        username = input("Enter your username: ").strip()
        
        if not username:
            print("Username cannot be empty")
            return
        
        if not self.connect(username):
            return
        
        # Give time for connection response
        import time
        time.sleep(0.5)
        
        while self.running:
            try:
                user_input = input().strip()
                
                if not user_input:
                    continue
                
                if user_input.startswith('/'):
                    self.handle_command(user_input)
                elif self.current_chat:
                    self.send_private_message(self.current_chat, user_input)
                else:
                    print("Use /chat <username> to start chatting")
                    
            except (KeyboardInterrupt, EOFError):
                break
        
        self.socket.close()
        print("Goodbye!")
    
    def handle_command(self, command):
        """Handle slash commands"""
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        
        if cmd == '/quit':
            self.running = False
        
        elif cmd == '/users':
            self.get_users()
        
        elif cmd == '/chat':
            if len(parts) < 2:
                print("Usage: /chat <username>")
                return
            
            target = parts[1].strip()
            self.current_chat = target
            self.get_history(target)
            print(f"\nNow chatting with {target}. Type messages to send.")
        
        elif cmd == '/back':
            self.current_chat = None
            print("Exited chat. Use /chat <username> to start a new chat.")
        
        elif cmd == '/help':
            print("\nCommands:")
            print("  /users        - List all users")
            print("  /chat <user>  - Start chat with user")
            print("  /back         - Exit current chat")
            print("  /quit         - Exit application")
        
        else:
            print(f"Unknown command: {cmd}. Type /help for commands.")


if __name__ == '__main__':
    client = ChatClient()
    client.run()
