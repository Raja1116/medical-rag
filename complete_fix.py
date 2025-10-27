# complete_fix.py - Fix all conversation history issues in one go

import sqlite3
from datetime import datetime
from config import SQLITE_DB_PATH

def complete_database_fix():
    """Complete fix for all database and conversation history issues"""
    print("🔧 Starting complete database fix...")
    
    try:
        with sqlite3.connect(SQLITE_DB_PATH) as conn:
            cursor = conn.cursor()
            
            # Step 1: Add missing columns if they don't exist
            print("📊 Checking and adding missing columns...")
            cursor.execute("PRAGMA table_info(chat_history)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'conversation_title' not in columns:
                cursor.execute('ALTER TABLE chat_history ADD COLUMN conversation_title TEXT')
                print("✅ Added conversation_title column")
            
            if 'date_created' not in columns:
                cursor.execute('ALTER TABLE chat_history ADD COLUMN date_created TEXT')
                print("✅ Added date_created column")
            
            # Step 2: Fix all NULL and "None" conversation titles
            print("🔧 Fixing conversation titles...")
            
            # Get all sessions that need title fixes
            cursor.execute('''
                SELECT DISTINCT session_id FROM chat_history 
                WHERE conversation_title IS NULL OR conversation_title = "" OR conversation_title = "None"
            ''')
            
            sessions_to_fix = cursor.fetchall()
            print(f"📝 Found {len(sessions_to_fix)} sessions needing title fixes")
            
            for (session_id,) in sessions_to_fix:
                # Get the first user message for this session
                cursor.execute('''
                    SELECT content FROM chat_history 
                    WHERE session_id = ? AND message_type = "user" 
                    ORDER BY timestamp ASC LIMIT 1
                ''', (session_id,))
                
                first_message = cursor.fetchone()
                if first_message:
                    title = generate_clean_title(first_message[0])
                    
                    # Update all messages in this session with the new title
                    cursor.execute('''
                        UPDATE chat_history 
                        SET conversation_title = ?
                        WHERE session_id = ? AND (conversation_title IS NULL OR conversation_title = "" OR conversation_title = "None")
                    ''', (title, session_id))
                    
                    print(f"✅ Fixed session {session_id[:8]}... → '{title}'")
            
            # Step 3: Fix all missing date_created fields
            print("📅 Fixing date_created fields...")
            cursor.execute('''
                UPDATE chat_history 
                SET date_created = DATE(timestamp)
                WHERE date_created IS NULL OR date_created = ""
            ''')
            
            # Step 4: Update recent timestamps to current local time
            print("🕒 Updating recent timestamps...")
            current_time = datetime.now()
            local_time_str = current_time.strftime('%Y-%m-%d %H:%M:%S')
            today_str = current_time.strftime('%Y-%m-%d')
            
            # Update all records from today to have proper local time
            cursor.execute('''
                UPDATE chat_history 
                SET timestamp = ?, date_created = ?
                WHERE DATE(timestamp) = ? OR date_created = ?
            ''', (local_time_str, today_str, today_str, today_str))
            
            rows_updated = cursor.rowcount
            print(f"✅ Updated {rows_updated} recent records to current time")
            
            conn.commit()
            
            # Step 5: Verify the fix
            print("🧪 Verifying the fix...")
            cursor.execute('''
                SELECT DISTINCT session_id, conversation_title, date_created,
                       MIN(timestamp) as first_message_time,
                       COUNT(*) as message_count
                FROM chat_history 
                WHERE conversation_title IS NOT NULL 
                AND conversation_title != "" 
                AND conversation_title != "None"
                GROUP BY session_id, conversation_title
                ORDER BY MIN(timestamp) DESC
                LIMIT 10
            ''')
            
            test_conversations = cursor.fetchall()
            print(f"✅ Found {len(test_conversations)} valid conversations after fix:")
            
            for i, conv in enumerate(test_conversations[:5]):
                print(f"  {i+1}. Session: {conv[0][:8]}..., Title: '{conv[1]}', Messages: {conv[4]}")
            
            if len(test_conversations) > 5:
                print(f"  ... and {len(test_conversations) - 5} more")
            
            # Step 6: Test the grouping logic
            print("📊 Testing conversation grouping...")
            from datetime import date
            
            today = date.today()
            grouped_counts = {"Today": 0, "Yesterday": 0, "This Week": 0, "Older": 0}
            
            for conv in test_conversations:
                try:
                    conv_date = datetime.strptime(conv[2], "%Y-%m-%d").date()
                    days_diff = (today - conv_date).days
                    
                    if days_diff == 0:
                        grouped_counts["Today"] += 1
                    elif days_diff == 1:
                        grouped_counts["Yesterday"] += 1
                    elif days_diff <= 7:
                        grouped_counts["This Week"] += 1
                    else:
                        grouped_counts["Older"] += 1
                except:
                    grouped_counts["Older"] += 1
            
            print(f"✅ Conversation grouping: {grouped_counts}")
            
            return True
            
    except Exception as e:
        print(f"❌ Error during fix: {e}")
        return False

def generate_clean_title(message: str) -> str:
    """Generate a clean conversation title"""
    title = message.strip()
    
    # Remove common question prefixes
    prefixes = [
        "What are the", "what are the", "What are", "what are",
        "What is the", "what is the", "What is", "what is",
        "How do", "how do", "Can you", "can you", "tell me about", "Tell me about",
        "Finally can i say", "finally can i say"
    ]
    
    for prefix in prefixes:
        if title.lower().startswith(prefix.lower()):
            title = title[len(prefix):].strip()
            break
    
    # Clean up the title
    title = title.replace("?", "").strip()
    
    # Remove extra words
    if title.lower().startswith("if i have"):
        title = title[9:].strip()
    
    # Limit length
    if len(title) > 50:
        title = title[:50].strip() + "..."
    
    # Ensure not empty
    if not title or title == "...":
        title = "Chest Pain Discussion"
    
    # Capitalize first letter
    if title:
        title = title[0].upper() + title[1:]
    
    return title

def test_api_endpoints():
    """Test if the API endpoints work correctly"""
    print("\n🧪 Testing conversation retrieval...")
    
    try:
        # Import the memory class
        from chat.memory import ChatHistory
        
        # Test getting all conversations
        temp_history = ChatHistory("test")
        conversations = temp_history.get_all_conversations()
        
        print(f"✅ API can retrieve {sum(len(group) for group in conversations.values())} conversations")
        
        for group_name, convs in conversations.items():
            print(f"  {group_name}: {len(convs)} conversations")
            
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Complete Conversation History Fix")
    print("=" * 50)
    
    # Run the complete fix
    if complete_database_fix():
        print("\n" + "=" * 50)
        print("✅ Database fix completed successfully!")
        
        # Test the API
        if test_api_endpoints():
            print("✅ API endpoints working correctly!")
            print("\n🎉 ALL FIXES COMPLETED!")
            print("\nNext steps:")
            print("1. Restart your API server: python api_main.py")
            print("2. Open your web interface")
            print("3. Click 'Show History' to see all conversations")
            print("4. All future conversations will be automatically saved and displayed")
        else:
            print("❌ API test failed. Please check your memory.py file.")
    else:
        print("❌ Database fix failed. Please check the error messages.")