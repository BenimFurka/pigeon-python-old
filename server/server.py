import asyncio
import io
import os
import re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote
from typing import List, Dict, Optional, Tuple

from fastapi import FastAPI, UploadFile, File, Form, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.websockets import WebSocket
from starlette.responses import FileResponse, JSONResponse, HTMLResponse
from PIL import Image
import uvicorn
import sqlite3

from Cipher import Cipher

class User(BaseModel):
    username: str
    display_name: str
    password: str

class LoginUser(BaseModel):
    username: str
    password: str

class Message(BaseModel):
    sender: str
    receiver: str
    content: str
    reply_to: Optional[int] = None

class DeleteMessageRequest(BaseModel):
    message_id: int
    sender: str
    receiver: str

class NewDisplayName(BaseModel):
    username: str
    new_display_name: str
    password: str

app = FastAPI()
app.mount("/site/static", StaticFiles(directory="site/static"), name="static")

connected_clients: Dict[str, WebSocket] = {}

request_history = defaultdict(list)

def create_dm_table(user1, user2):
    conn = sqlite3.connect('chat.db')
    c = conn.cursor()

    table_name = f"dm_{min(user1, user2)}_{max(user1, user2)}"
    c.execute(f'''CREATE TABLE IF NOT EXISTS {table_name}
    (id INTEGER PRIMARY KEY,
        sender TEXT,
        receiver TEXT,
        content TEXT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        is_read BOOLEAN DEFAULT 0,
        reply_to INTEGER)''')

    conn.commit()
    conn.close()

def get_password_by_username(display_name):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    c.execute("SELECT username FROM users WHERE password = ?", (display_name,))
    result = c.fetchone()
    conn.close()

def get_username_by_display_name(display_name):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT username FROM users WHERE display_name = ?", (display_name,))
    result = c.fetchone()
    
    conn.close()
    
    return result[0] if result else display_name
    
def get_display_name_by_username(username):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    c.execute("SELECT display_name FROM users WHERE username = ?", (username,))
    result = c.fetchone()
    
    conn.close()
    
    return result[0] if result else username

def get_username_name_by_password(password):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT username FROM users WHERE password = ?", (password,))
    result = c.fetchone()
    
    conn.close()
    
    return result[0] if result else password

def check_user_password(username: str, password: str) -> Tuple[bool, Optional[str]]:
    try:
        with sqlite3.connect("users.db") as db:
            cursor = db.cursor()
            cursor.execute("SELECT password, display_name FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()

            if user is None:
                return False, "User not found"

            if user[0] != password:
                return False, "Invalid password"

            return True, user[1]

    except sqlite3.Error as e:
        return False, f"Database error: {str(e)}"
    except Exception as e:
        return False, f"An unexpected error occurred: {str(e)}"

def rate_limit(sender: str, limit: int = 30, period: int = 60):
    now = datetime.now()


    request_history[sender] = [time for time in request_history[sender] if now - time < timedelta(seconds=period)]

    if len(request_history[sender]) >= limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    request_history[sender].append(now)

def get_bot_by_username(display_name):
    conn = sqlite3.connect('users.db')
    
    c = conn.cursor()
    c.execute("SELECT is_bot FROM users WHERE username = ?", (display_name,))
    result = c.fetchone()
    
    conn.close()

    return result[0] if result else display_name

@app.get("/static/logo.ico")
async def icon():
    file_path = "site/static/logo.ico"
    
    return FileResponse(file_path)

@app.get("/download/{filename}.zip")
async def download(filename: str):
    file_path = f"files/{filename}.zip"

    if not os.path.exists(file_path):
        raise HTTPException(status=404, detail="файл не найден")
    
    return FileResponse(file_path, filename=f"{filename}.zip")

def init_db():
    conn = sqlite3.connect('users.db')
    
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
    (username TEXT PRIMARY KEY, display_name TEXT, password TEXT, is_bot BOOLEAN DEFAULT 0)''')
    
    conn.commit()
    conn.close()

    conn = sqlite3.connect('chat.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS messages
    (id INTEGER PRIMARY KEY AUTOINCREMENT,
        sender TEXT,
        receiver TEXT,
        content TEXT,
        timestamp TEXT,
        is_read BOOLEAN DEFAULT 0,
        reply_to INTEGER)
    ''')

    conn.commit()
    conn.close()

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("site/main.html", "r", encoding="utf-8") as f:
        content = f.read()

    return content

@app.post("/register")
async def register(user: User):
    cipher = Cipher(seed=user.username)
    user.password = cipher.decode(text=user.password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))

    if not re.match(r'^[a-z0-9_-]+$', user.username):
        raise HTTPException(status_code=400, detail="Invalid username format")

    if len(user.password) < 6:
        raise HTTPException(status_code=400, detail="Password too short")

    conn = sqlite3.connect('users.db')
    c = conn.cursor()

    try:
        c.execute("INSERT INTO users VALUES (?, ?, ?, 0)", (user.username, user.display_name, user.password))
        conn.commit()

        return {"message": "Success"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Username already exists")
    finally:
        conn.close()

@app.post("/login")
async def login(user: LoginUser):
    conn = sqlite3.connect('users.db')
    cipher = Cipher(seed=user.username)
    user.password = cipher.decode(text=user.password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (user.username, user.password))
    result = c.fetchone()
    
    conn.close()
    
    if result:
        return {"message": "Success"}
    else:
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.post("/delete_message/{password}")
async def delete_message(request: DeleteMessageRequest, password: str):
    request.sender = get_username_by_display_name(request.sender)
    request.receiver = get_username_by_display_name(request.receiver)

    cipher = Cipher(seed=request.sender)

    password = unquote(password)
    password = password.replace("wt!wt", "/")
    password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    success, result = check_user_password(request.sender, password)

    if not success:
        raise HTTPException(status_code=401, detail=result)

    if request.receiver == "pigeongroup" or "Общий Чат Pigeon":
        table_name = "pigeongroup"
    else:
        table_name = f"dm_{min(request.sender, request.receiver)}_{max(request.sender, request.receiver)}"

    conn = sqlite3.connect('chat.db')
    c = conn.cursor()

    c.execute(f"SELECT sender FROM {table_name} WHERE id = ?", (request.message_id,))
    result = c.fetchone()
    
    if not result:
        raise HTTPException(status_code=404, detail="Message not found")
    if result[0] != request.sender:
        raise HTTPException(status_code=403, detail="You can only delete your own messages")

    c.execute(f"DELETE FROM {table_name} WHERE id = ?", (request.message_id,))
    conn.commit()
    conn.close()

    if request.receiver in connected_clients:
        await connected_clients[request.receiver].send_json({
        "type": "message_deleted",
        "message_id": request.message_id,
        "sender": request.sender
        })

    return {"status": "Message deleted"}

@app.post("/send_message/{password}")
async def send_message(message: Message, password: str
):
    if len(message.content) > 2000:
        raise HTTPException(status_code=400, detail="Message content exceeds 2000 characters")

    if message.sender == password:
        message.sender = get_username_name_by_password(password)
    else:
        cipher = Cipher(seed=message.sender)
        password = unquote(password)
        password = password.replace("wt!wt", "/")
        password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    
    sender = message.sender
    
    if not sender:
        raise HTTPException(status_code=400, detail="Sender not provided")

    rate_limit(sender)
    success, result = check_user_password(message.sender, password)

    if not success:
        raise HTTPException(status_code=401, detail=result)
    
    receiver_username = get_username_by_display_name(message.receiver)
    
    if not receiver_username:
        raise HTTPException(status_code=404, detail="Receiver not found")
    
    if receiver_username in ["pigeongroup", "Общий Чат Pigeon"]:
        table_name = "pigeongroup"
    else:
        table_name = f"dm_{min(message.sender, receiver_username)}_{max(message.sender, receiver_username)}"
        create_dm_table(message.sender, receiver_username)
    
    current_time = datetime.now(timezone.utc).isoformat()

    conn = sqlite3.connect('chat.db')
    c = conn.cursor()
    
    c.execute(f"INSERT INTO {table_name} (sender, receiver, content, timestamp, reply_to) VALUES (?, ?, ?, ?, ?)",
    (message.sender, message.receiver, message.content, current_time, message.reply_to))
    conn.commit()

    connu = sqlite3.connect('users.db')
    cu = connu.cursor()
    cu.execute("SELECT display_name FROM users WHERE username = ?", (message.sender,))
    
    sender_display_name = cu.fetchone()
    sender_display_name = sender_display_name[0] if sender_display_name else message.sender

    reply_to_dict = None
    
    if message.reply_to:
        c.execute(f"SELECT id, sender, content FROM {table_name} WHERE id = ?", (message.reply_to,))
        reply_info = c.fetchone()
        if reply_info:
            reply_to_dict = {
                "id": reply_info[0],
                "sender": reply_info[1],
                "content": reply_info[2][:50]
            }

    c.execute(f"SELECT MAX(id) FROM {table_name}")
    last_id = c.fetchone()[0]

    conn.close()
    connu.close()

    message_dict = message.dict()
    message_dict['sender_username'] = get_username_by_display_name(message.sender)
    message_dict['sender'] = sender_display_name
    message_dict['timestamp'] = current_time
    message_dict['id'] = last_id
    message_dict['reply_to'] = reply_to_dict
    message_dict['type'] = "chat_message"
    
    if receiver_username in connected_clients:
        await connected_clients[receiver_username].send_json(message_dict)

    return {"status": "Message sent", "id": last_id}

@app.get("/chats/{username}/{password}")
async def get_chats(username: str, password: str):
    password = unquote(password)
    cipher = Cipher(seed=username)

    password = password.replace("wt!wt", "/")
    password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    success, result = check_user_password(username, password)
    
    if not success:
        raise HTTPException(status_code=401, detail=result)
    
    conn_pigeon = sqlite3.connect('chat.db')
    conn_users = sqlite3.connect('users.db')
    
    c_pigeon = conn_pigeon.cursor()
    c_users = conn_users.cursor()

    try:
        c_pigeon.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'dm_%';")
    
        tables = c_pigeon.fetchall()
        dm_tables = [table[0] for table in tables if username in table[0]]
        dm_list = []
    
        for table in dm_tables:
            other_user = table.replace('dm_', '').replace(username, '').replace('_', '')

            c_users.execute("SELECT display_name FROM users WHERE username = ?", (other_user,))
            display_name_result = c_users.fetchone()

            if display_name_result:
                c_pigeon.execute(f"SELECT sender, content, timestamp FROM {table} ORDER BY timestamp DESC LIMIT 1")

                display_name = display_name_result[0]
                last_message = c_pigeon.fetchone()

                dm_info = {
                    "username": other_user,
                    "display_name": display_name,
                    "last_message": {
                        "sender": last_message[0] if last_message else None,
                        "content": last_message[1][:20] + '...' if len(last_message[1]) > 20 else last_message[1],
                        "timestamp": last_message[2] if last_message else None
                    }
                }
                dm_list.append(dm_info)

        c_pigeon.execute(f"SELECT sender, content, timestamp FROM pigeongroup ORDER BY timestamp DESC LIMIT 1")
        last_message = c_pigeon.fetchone()
        
        if not dm_list:
            raise HTTPException(status_code=404, detail="No chats found")
        
        dm_list.sort(key=lambda x: x['last_message']['timestamp'], reverse=True)

        return dm_list

    finally:
        conn_pigeon.close()
        conn_users.close()
@app.get("/messages/{password}/{username}/{other_user}")
async def get_messages(password: str, username: str, other_user: str, offset: int = 0):
    password = unquote(password)
    cipher = Cipher(seed=username)
    
    password = password.replace("wt!wt", "/")
    password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    
    success, result = check_user_password(username, password)
    
    if not success:
        raise HTTPException(status_code=401, detail=result)

    other_user = get_username_by_display_name(other_user)
    table_name = f"dm_{min(username, other_user)}_{max(username, other_user)}"
    
    conn = sqlite3.connect('chat.db')
    c = conn.cursor()

    c.execute(f"SELECT id, sender, content, timestamp, is_read, reply_to FROM {table_name} ORDER BY timestamp DESC LIMIT 50 OFFSET ?", (offset,))
    messages = c.fetchall()

    if not messages:
        conn.close()
        raise HTTPException(status_code=404, detail="No messages found")

    result = []
    
    for msg in reversed(messages):
        reply_to = None
        
        if msg[5]:
            c.execute(f"SELECT id, sender, content FROM {table_name} WHERE id=?", (msg[5],))
            reply_to_msg = c.fetchone()
            
            if reply_to_msg:
                reply_to = {
                    "id": reply_to_msg[0],
                    "author": reply_to_msg[1],
                    "content": reply_to_msg[2]
                }
        
        result.append({
            "id": msg[0],
            "sender": msg[1],
            "content": msg[2],
            "timestamp": msg[3],
            "is_read": bool(msg[4]),
            "reply_to": reply_to
        })

    conn.close()
    
    return result

async def notify_status_change(username: str, status: str):
    for client in connected_clients.values():
        await client.send_json({"type": "status_update", "username": username, "status": status})

async def send_online_users(websocket: WebSocket):
    online_users = list(connected_clients.keys())
    await websocket.send_json({"type": "online_users", "users": online_users})

@app.websocket("/ws/{username}/{password}/")
async def websocket_endpoint(websocket: WebSocket, username: str, password: str):
    password = unquote(password)

    cipher = Cipher(seed=username)
    password = password.replace("wt!wt", "/")

    password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))
    success, result = check_user_password(username, password)

    if not success:
        raise HTTPException(status_code=401, detail=result)

    await websocket.accept()

    await send_online_users(websocket)

    connected_clients[username] = websocket
    await notify_status_change(username, "online")

    try:
        while True:
            await websocket.receive_text()

    except starlette.websockets.WebSocketDisconnect:
        print(f"Connection closed for {username}")
    finally:
        del connected_clients[username]
        await notify_status_change(username, "offline")

    return result[0] if result else display_name

@app.websocket("/runbot/{token}")
async def run_bot(websocket: WebSocket, token: str):
    token = unquote(token)
    username = get_password_by_username(token)
    success, result = check_user_password(username, token)

    if not (True if get_bot_by_username(username) == 1 else False):
        return

    if not success:
        raise HTTPException(status_code=401, detail=result)

    await websocket.accept()

    await send_online_users(websocket)

    connected_clients[username] = websocket
    await notify_status_change(username, "online")

    try:
        while True:
            await websocket.receive_text()

    except starlette.websockets.WebSocketDisconnect:
        print(f"Connection closed for {username}")
    finally:
        del connected_clients[username]
        await notify_status_change(username, "offline")

@app.get("/search_users/{query}")
async def search_users(query: str):
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    
    c.execute("SELECT username, display_name FROM users WHERE username LIKE ? OR display_name LIKE ?", (f"%{query}%", f"%{query}%"))
    users = c.fetchall()
    
    conn.close()
    
    return [{"username": user[0], "display_name": user[1]} for user in users]

@app.get("/get_avatar/{username}")
async def get_avatar(username: str):
    username = get_username_by_display_name(username)
    avatar_path = f"data/avatars/{username}.png"
    
    if os.path.exists(avatar_path):
        return FileResponse(avatar_path)
    else:
        default_avatar_path = "data/default.png"
    
    if os.path.exists(default_avatar_path):
        return FileResponse(default_avatar_path)
    else:
        raise HTTPException(status_code=404, detail="Avatar not found")

@app.post("/upload/")
async def create_upload_file(file: UploadFile = File(...), username: str = Form(...), password: str = Form(...)):
    password = unquote(password)
    cipher = Cipher(seed=username)

    password = password.replace("wt!wt", "/")
    password = cipher.decode(text=password, encode_time=datetime.utcnow().strftime("%Y%m%d%H"))

    success, result = check_user_password(username, password)

    if not success:
        raise HTTPException(status_code=401, detail=result)

    try:
        contents = await file.read()
        img = Image.open(io.BytesIO(contents))
        img = img.resize((256, 256))

        os.makedirs('data/avatars', exist_ok=True)
        file_extension = os.path.splitext(file.filename)[1].lower()

        allowed_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.ico', '.heic']
        if file_extension not in allowed_extensions:
            return JSONResponse(content={"message": "Unsupported file format"}, status_code=400)

        img = img.convert('RGBA')
        filename = os.path.join('data/avatars', f"{username}.png")

        if os.path.exists(filename):
            os.remove(filename)
            message = f"Avatar for {username} updated and resized"
        else:
            message = f"New avatar for {username} uploaded and resized"

        img.save(filename, format='PNG')
        return JSONResponse(content={"message": message}, status_code=200)
    except Exception as e:
        return JSONResponse(content={"message": str(e)}, status_code=500)

@app.post("/new_display_name")
async def new_display_name(user_data: NewDisplayName):
    try:
        if len(user_data.new_display_name) < 3 or len(user_data.new_display_name) > 30:
            raise HTTPException(status_code=400, detail="Display name must be between 3 and 30 characters")

        with sqlite3.connect("users.db") as db:
            cursor = db.cursor()
            cursor.execute("SELECT password FROM users WHERE username = ?", (user_data.username,))
            user = cursor.fetchone()

            if user is None:
                raise HTTPException(status_code=404, detail="User not found")

            if user[0] != user_data.password:
                raise HTTPException(status_code=401, detail="Invalid password")

            cursor.execute("UPDATE users SET display_name = ? WHERE username = ?",
                           (user_data.new_display_name, user_data.username))
            db.commit()

        return {"message": "Display name updated successfully"}

    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")

if __name__ == "__main__":
    init_db()
    uvicorn.run(app, host="0.0.0.0", port=8080)
