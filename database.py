"""
Database module for storing chat messages and user data
"""
import sqlite3
import threading
from datetime import datetime

class ChatDatabase:
    def __init__(self, db_name='chat.db'):
        self.db_name = db_name
        self.local = threading.local()
        self._init_database()
    
    def _get_connection(self):
        """Get thread-local database connection"""
        if not hasattr(self.local, 'connection'):
            self.local.connection = sqlite3.connect(self.db_name)
            self.local.connection.row_factory = sqlite3.Row
        return self.local.connection
    
    def _init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP
            )
        ''')
        
        # Messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                recipient TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                read INTEGER DEFAULT 0,
                FOREIGN KEY (sender) REFERENCES users(username),
                FOREIGN KEY (recipient) REFERENCES users(username)
            )
        ''')
        
        # Create indexes for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_messages_sender 
            ON messages(sender)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_messages_recipient 
            ON messages(recipient)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_messages_timestamp 
            ON messages(timestamp)
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, username):
        """Add a new user or update last seen"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO users (username, last_seen) 
            VALUES (?, ?)
            ON CONFLICT(username) 
            DO UPDATE SET last_seen = ?
        ''', (username, datetime.now(), datetime.now()))
        
        conn.commit()
    
    def get_all_users(self):
        """Get list of all registered users"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT username FROM users ORDER BY username')
        return [row['username'] for row in cursor.fetchall()]
    
    def save_message(self, sender, recipient, content):
        """Save a message to the database"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO messages (sender, recipient, content, timestamp)
            VALUES (?, ?, ?, ?)
        ''', (sender, recipient, content, datetime.now()))
        
        conn.commit()
        return cursor.lastrowid
    
    def get_conversation(self, user1, user2, limit=50):
        """Get conversation between two users"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, sender, recipient, content, timestamp
            FROM messages
            WHERE (sender = ? AND recipient = ?)
               OR (sender = ? AND recipient = ?)
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (user1, user2, user2, user1, limit))
        
        messages = []
        for row in cursor.fetchall():
            messages.append({
                'id': row['id'],
                'from': row['sender'],
                'to': row['recipient'],
                'content': row['content'],
                'timestamp': row['timestamp']
            })
        
        return list(reversed(messages))
    
    def get_user_messages(self, username, limit=100):
        """Get all messages for a user (sent and received)"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, sender, recipient, content, timestamp
            FROM messages
            WHERE sender = ? OR recipient = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (username, username, limit))
        
        messages = []
        for row in cursor.fetchall():
            messages.append({
                'id': row['id'],
                'from': row['sender'],
                'to': row['recipient'],
                'content': row['content'],
                'timestamp': row['timestamp']
            })
        
        return list(reversed(messages))
    
    def mark_messages_read(self, sender, recipient):
        """Mark messages as read"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE messages
            SET read = 1
            WHERE sender = ? AND recipient = ? AND read = 0
        ''', (sender, recipient))
        
        conn.commit()
    
    def get_unread_count(self, username):
        """Get count of unread messages for a user"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT sender, COUNT(*) as count
            FROM messages
            WHERE recipient = ? AND read = 0
            GROUP BY sender
        ''', (username,))
        
        return {row['sender']: row['count'] for row in cursor.fetchall()}
