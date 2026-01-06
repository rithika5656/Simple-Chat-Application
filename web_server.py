"""
Web Server - Provides a web interface for the chat application
Uses Flask and Flask-SocketIO for real-time communication
"""
from flask import Flask, render_template, request, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from database import ChatDatabase
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.urandom(24)
socketio = SocketIO(app, cors_allowed_origins="*")

db = ChatDatabase()
online_users = {}  # {username: sid}


@app.route('/')
def index():
    """Home page - login or redirect to chat"""
    if 'username' in session:
        return redirect(url_for('chat'))
    return render_template('login.html')


@app.route('/login', methods=['POST'])
def login():
    """Handle login"""
    username = request.form.get('username', '').strip()
    
    if not username:
        return redirect(url_for('index'))
    
    if username in online_users:
        return render_template('login.html', error='Username already taken')
    
    session['username'] = username
    db.add_user(username)
    return redirect(url_for('chat'))


@app.route('/chat')
def chat():
    """Chat page"""
    if 'username' not in session:
        return redirect(url_for('index'))
    return render_template('chat.html', username=session['username'])


@app.route('/logout')
def logout():
    """Handle logout"""
    session.pop('username', None)
    return redirect(url_for('index'))


# SocketIO Events
@socketio.on('connect')
def handle_connect():
    """Handle new socket connection"""
    if 'username' not in session:
        return False
    
    username = session['username']
    online_users[username] = request.sid
    join_room(username)
    
    # Broadcast updated user list
    broadcast_users()
    
    print(f"[WEB] {username} connected")


@socketio.on('disconnect')
def handle_disconnect():
    """Handle socket disconnection"""
    if 'username' in session:
        username = session['username']
        if username in online_users:
            del online_users[username]
            leave_room(username)
            broadcast_users()
            print(f"[WEB] {username} disconnected")


@socketio.on('send_message')
def handle_message(data):
    """Handle incoming chat message"""
    if 'username' not in session:
        return
    
    sender = session['username']
    recipient = data.get('to')
    content = data.get('content', '').strip()
    
    if not recipient or not content:
        return
    
    # Save to database
    msg_id = db.save_message(sender, recipient, content)
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    message_data = {
        'id': msg_id,
        'from': sender,
        'to': recipient,
        'content': content,
        'timestamp': timestamp
    }
    
    # Send to recipient if online
    if recipient in online_users:
        emit('new_message', message_data, room=recipient)
    
    # Send confirmation to sender
    emit('message_sent', message_data)


@socketio.on('get_history')
def handle_get_history(data):
    """Get chat history with another user"""
    if 'username' not in session:
        return
    
    username = session['username']
    other_user = data.get('with')
    
    if not other_user:
        return
    
    messages = db.get_conversation(username, other_user)
    emit('chat_history', {
        'with': other_user,
        'messages': messages
    })


@socketio.on('get_users')
def handle_get_users():
    """Get list of all users"""
    if 'username' not in session:
        return
    
    all_users = db.get_all_users()
    emit('user_list', {
        'users': all_users,
        'online': list(online_users.keys())
    })


def broadcast_users():
    """Broadcast updated user list to all connected clients"""
    all_users = db.get_all_users()
    socketio.emit('user_list', {
        'users': all_users,
        'online': list(online_users.keys())
    })


if __name__ == '__main__':
    print("[WEB SERVER] Starting on http://127.0.0.1:5001")
    socketio.run(app, host='127.0.0.1', port=5001, debug=True)
