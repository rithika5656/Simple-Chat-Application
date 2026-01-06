# Simple Chat Application

A lightweight one-to-one chat application built with Python featuring both command-line and web interfaces.

## Features

- 👤 **One-to-One Private Messaging** - Send direct messages to other users
- 💾 **Message Storage** - All messages are stored in SQLite database
- ⚡ **Real-time Communication** - Instant message delivery using sockets
- 🌐 **Web Interface** - Modern, responsive web UI
- 💻 **CLI Client** - Command-line interface for terminal users
- 📜 **Chat History** - View previous conversations

## Architecture

```
┌─────────────────┐     ┌─────────────────┐
│   CLI Client    │────▶│                 │
│   (client.py)   │     │   Chat Server   │
└─────────────────┘     │   (server.py)   │
                        │                 │
┌─────────────────┐     │   ┌──────────┐  │
│   Web Client    │────▶│   │ SQLite   │  │
│   (Browser)     │     │   │ Database │  │
└─────────────────┘     │   └──────────┘  │
        │               └─────────────────┘
        │
        ▼
┌─────────────────┐
│   Web Server    │
│  (web_server.py)│
└─────────────────┘
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/rithika5656/Simple-Chat-Application.git
cd Simple-Chat-Application
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Option 1: Web Interface (Recommended)

1. Start the web server:
```bash
python web_server.py
```

2. Open your browser and navigate to: `http://127.0.0.1:5001`

3. Enter a username and start chatting!

### Option 2: Command Line Interface

1. Start the chat server:
```bash
python server.py
```

2. In separate terminals, start clients:
```bash
python client.py
```

3. Available commands:
   - `/users` - List all users
   - `/chat <username>` - Start chatting with a user
   - `/back` - Exit current chat
   - `/help` - Show help
   - `/quit` - Exit application

## Project Structure

```
Simple-Chat-Application/
├── server.py          # Socket server for CLI clients
├── client.py          # Command-line chat client
├── web_server.py      # Flask web server with SocketIO
├── database.py        # SQLite database operations
├── templates/
│   ├── login.html     # Web login page
│   └── chat.html      # Web chat interface
├── requirements.txt   # Python dependencies
└── README.md          # This file
```

## Technical Details

- **Backend**: Python with Flask and Flask-SocketIO
- **Database**: SQLite for message persistence
- **Real-time**: Socket.IO for web, raw sockets for CLI
- **Frontend**: Vanilla JavaScript with modern CSS

## Database Schema

### Users Table
| Column     | Type      | Description          |
|------------|-----------|----------------------|
| id         | INTEGER   | Primary key          |
| username   | TEXT      | Unique username      |
| created_at | TIMESTAMP | Account creation     |
| last_seen  | TIMESTAMP | Last activity        |

### Messages Table
| Column    | Type      | Description          |
|-----------|-----------|----------------------|
| id        | INTEGER   | Primary key          |
| sender    | TEXT      | Sender username      |
| recipient | TEXT      | Recipient username   |
| content   | TEXT      | Message content      |
| timestamp | TIMESTAMP | Send time            |
| read      | INTEGER   | Read status          |

## License

MIT License - feel free to use and modify!

## Author

Created as a simple demonstration of real-time chat functionality using Python.
