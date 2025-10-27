# chat/memory.py - Final working version

import sqlite3
from datetime import datetime, date
from typing import List, Dict
from config import SQLITE_DB_PATH

class ChatHistory:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.db_path = SQLITE_DB_PATH
        self._init_db()

    def _init_db(self):
        """Initialize the SQLite database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chat_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        session_id TEXT NOT NULL,
                        message_type TEXT NOT NULL,
                        content TEXT NOT NULL,
                        timestamp DATETIME DEFAULT (datetime('now', 'localtime')),
                        conversation_title TEXT,
                        date_created TEXT DEFAULT (date('now'))
                    )
                ''')
                conn.commit()
        except Exception as e:
            print(f"Error initializing database: {e}")

    def add_user_message(self, message: str):
        """Add a user message"""
        conversation_title = self._get_or_create_conversation_title(message)
        self._add_message("user", message, conversation_title)

    def add_ai_message(self, message: str):
        """Add an AI message"""
        conversation_title = self._get_last_conversation_title()
        self._add_message("assistant", message, conversation_title)

    def _get_or_create_conversation_title(self, message: str) -> str:
        """Get existing title or create new one"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT conversation_title FROM chat_history 
                    WHERE session_id = ? AND conversation_title IS NOT NULL 
                    AND conversation_title != "" AND conversation_title != "None"
                    LIMIT 1
                ''', (self.session_id,))
                
                result = cursor.fetchone()
                return result[0] if result else self._generate_conversation_title(message)
        except Exception as e:
            return self._generate_conversation_title(message)

    def _add_message(self, message_type: str, content: str, conversation_title: str):
        """Add message to database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                local_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                current_date = datetime.now().strftime('%Y-%m-%d')
                
                cursor.execute('''
                    INSERT INTO chat_history (session_id, message_type, content, conversation_title, timestamp, date_created)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (self.session_id, message_type, content, conversation_title, local_time, current_date))
                conn.commit()
        except Exception as e:
            print(f"Error adding message: {e}")

    def _generate_conversation_title(self, first_message: str) -> str:
        """Generate conversation title"""
        title = first_message.strip()
        
        # Remove common prefixes
        prefixes = [
            "What are the", "what are the", "What are", "what are",
            "What is the", "what is the", "What is", "what is",
            "How do", "how do", "Can you", "can you", 
            "tell me about", "Tell me about", "Finally can i say", "finally can i say"
        ]
        
        for prefix in prefixes:
            if title.lower().startswith(prefix.lower()):
                title = title[len(prefix):].strip()
                break
        
        # Clean up
        title = title.replace("?", "").strip()
        if title.lower().startswith("if i have"):
            title = title[9:].strip()
        
        # Limit length
        if len(title) > 50:
            title = title[:50].strip() + "..."
        
        # Ensure not empty
        if not title or title == "...":
            title = "Chest Pain Discussion"
        
        # Capitalize
        if title:
            title = title[0].upper() + title[1:]
            
        return title

    def _get_last_conversation_title(self) -> str:
        """Get last conversation title"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT conversation_title FROM chat_history 
                    WHERE session_id = ? AND conversation_title IS NOT NULL
                    AND conversation_title != "" AND conversation_title != "None"
                    ORDER BY timestamp DESC LIMIT 1
                ''', (self.session_id,))
                
                result = cursor.fetchone()
                return result[0] if result else "Untitled Conversation"
        except Exception as e:
            return "Untitled Conversation"

    def get_messages(self, limit: int = 10) -> List[Dict]:
        """Get recent messages"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT message_type, content, timestamp, conversation_title
                    FROM chat_history 
                    WHERE session_id = ? 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (self.session_id, limit))
                
                messages = []
                for row in cursor.fetchall():
                    messages.append({
                        "type": row[0],
                        "content": row[1],
                        "timestamp": row[2],
                        "conversation_title": row[3]
                    })
                
                return list(reversed(messages))
        except Exception as e:
            print(f"Error retrieving messages: {e}")
            return []

    def get_all_conversations(self) -> Dict:
        """Get all conversations grouped by date"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT DISTINCT session_id, conversation_title, 
                           COALESCE(date_created, DATE(timestamp)) as conv_date,
                           MIN(timestamp) as first_message_time,
                           COUNT(*) as message_count
                    FROM chat_history 
                    WHERE conversation_title IS NOT NULL 
                    AND conversation_title != "" 
                    AND conversation_title != "None"
                    GROUP BY session_id, conversation_title
                    ORDER BY MIN(timestamp) DESC
                ''')
                
                conversations = []
                for row in cursor.fetchall():
                    conversations.append({
                        "session_id": row[0],
                        "title": row[1],
                        "date": row[2] or datetime.now().strftime('%Y-%m-%d'),
                        "first_message_time": row[3],
                        "message_count": row[4]
                    })
                
                print(f"✅ Retrieved {len(conversations)} conversations")
                return self._group_conversations_by_date(conversations)
        except Exception as e:
            print(f"Error retrieving conversations: {e}")
            return {}

    def _group_conversations_by_date(self, conversations: List[Dict]) -> Dict:
        """Group conversations by date"""
        today = date.today()
        grouped = {"Today": [], "Yesterday": [], "This Week": [], "Older": []}
        
        for conv in conversations:
            try:
                conv_date_str = conv["date"]
                conv_date = datetime.strptime(conv_date_str, "%Y-%m-%d").date()
                days_diff = (today - conv_date).days
                
                if days_diff == 0:
                    grouped["Today"].append(conv)
                elif days_diff == 1:
                    grouped["Yesterday"].append(conv)
                elif days_diff <= 7:
                    grouped["This Week"].append(conv)
                else:
                    grouped["Older"].append(conv)
            except:
                grouped["Older"].append(conv)
        
        # Remove empty groups
        result = {k: v for k, v in grouped.items() if v}
        print(f"✅ Grouped: {[(k, len(v)) for k, v in result.items()]}")
        return result

    def get_conversation_thread(self, target_session_id: str, conversation_title: str) -> List[Dict]:
        """Get conversation thread"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT message_type, content, timestamp
                    FROM chat_history 
                    WHERE session_id = ? AND conversation_title = ?
                    ORDER BY timestamp ASC
                ''', (target_session_id, conversation_title))
                
                return [{"type": row[0], "content": row[1], "timestamp": row[2]} 
                       for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error retrieving thread: {e}")
            return []

    def get_conversation_context(self, max_messages: int = 6) -> str:
        """Get conversation context for LLM"""
        messages = self.get_messages(limit=max_messages)
        if not messages:
            return ""
        
        context_parts = []
        for msg in messages:
            role = "Human" if msg["type"] == "user" else "Assistant"
            context_parts.append(f"{role}: {msg['content']}")
        
        return "\n".join(context_parts)

    def clear_history(self):
        """Clear session history"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM chat_history WHERE session_id = ?', (self.session_id,))
                conn.commit()
        except Exception as e:
            print(f"Error clearing history: {e}")

    def clear_all_history(self):
        """Clear all history"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM chat_history')
                conn.commit()
        except Exception as e:
            print(f"Error clearing all history: {e}")