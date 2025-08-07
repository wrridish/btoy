import sqlite3
import asyncio
from datetime import datetime
import json

class Database:
    def __init__(self, db_path="bot_database.db"):
        self.db_path = db_path
        
    async def create_tables(self):
        """Create all necessary database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # User invites table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_invites (
                user_id INTEGER PRIMARY KEY,
                guild_id INTEGER,
                total_invites INTEGER DEFAULT 0,
                left_invites INTEGER DEFAULT 0,
                fake_invites INTEGER DEFAULT 0,
                bonus_invites INTEGER DEFAULT 0,
                claimed_invites INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Invite codes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invite_codes (
                code TEXT PRIMARY KEY,
                guild_id INTEGER,
                inviter_id INTEGER,
                uses INTEGER DEFAULT 0,
                max_uses INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Giveaways table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS giveaways (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                host_id INTEGER,
                title TEXT,
                prize TEXT,
                entries INTEGER DEFAULT 0,
                winners INTEGER DEFAULT 1,
                end_time TIMESTAMP,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Staff actions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staff_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                user_id INTEGER,
                action_type TEXT,
                old_role TEXT,
                new_role TEXT,
                moderator_id INTEGER,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Welcome settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS welcome_settings (
                guild_id INTEGER PRIMARY KEY,
                channel_id INTEGER,
                message_template TEXT,
                enabled BOOLEAN DEFAULT 1
            )
        """)
        
        # Guild settings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS guild_settings (
                guild_id INTEGER PRIMARY KEY,
                welcome_channel_id INTEGER,
                staff_log_channel_id INTEGER,
                mod_log_channel_id INTEGER
            )
        """)
        
        # Invite relationships table (tracks who invited whom)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invite_relationships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id INTEGER,
                inviter_id INTEGER,
                invited_user_id INTEGER,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Add mod_log_channel_id column if it doesn't exist (migration)
        try:
            cursor.execute("ALTER TABLE guild_settings ADD COLUMN mod_log_channel_id INTEGER")
        except sqlite3.OperationalError:
            # Column already exists
            pass
        
        conn.commit()
        conn.close()
    
    async def get_user_invites(self, user_id, guild_id):
        """Get user invite statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT total_invites, left_invites, fake_invites, bonus_invites, claimed_invites
            FROM user_invites 
            WHERE user_id = ? AND guild_id = ?
        """, (user_id, guild_id))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'total': result[0],
                'left': result[1],
                'fake': result[2],
                'bonus': result[3],
                'claimed': result[4],
                'net': result[0] - result[1] - result[2] + result[3]
            }
        return {'total': 0, 'left': 0, 'fake': 0, 'bonus': 0, 'claimed': 0, 'net': 0}
    
    async def update_user_invites(self, user_id, guild_id, **kwargs):
        """Update user invite statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if user exists
        cursor.execute("SELECT user_id FROM user_invites WHERE user_id = ? AND guild_id = ?", 
                      (user_id, guild_id))
        
        if cursor.fetchone():
            # Update existing record
            set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
            values = list(kwargs.values()) + [user_id, guild_id]
            cursor.execute(f"UPDATE user_invites SET {set_clause} WHERE user_id = ? AND guild_id = ?", 
                          values)
        else:
            # Insert new record
            columns = "user_id, guild_id, " + ", ".join(kwargs.keys())
            placeholders = "?, ?, " + ", ".join(["?" for _ in kwargs])
            values = [user_id, guild_id] + list(kwargs.values())
            cursor.execute(f"INSERT INTO user_invites ({columns}) VALUES ({placeholders})", values)
        
        conn.commit()
        conn.close()
    
    async def get_invite_leaderboard(self, guild_id, limit=10):
        """Get invite leaderboard"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT user_id, total_invites, left_invites, fake_invites, bonus_invites,
                   (total_invites - left_invites - fake_invites + bonus_invites) as net_invites
            FROM user_invites 
            WHERE guild_id = ? AND (total_invites - left_invites - fake_invites + bonus_invites) > 0
            ORDER BY net_invites DESC 
            LIMIT ?
        """, (guild_id, limit))
        
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'user_id': row[0],
                'total': row[1],
                'left': row[2],
                'fake': row[3],
                'bonus': row[4],
                'net': row[5]
            }
            for row in results
        ]
    
    async def add_staff_action(self, guild_id, user_id, action_type, old_role, new_role, moderator_id):
        """Add staff action to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO staff_actions (guild_id, user_id, action_type, old_role, new_role, moderator_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (guild_id, user_id, action_type, old_role, new_role, moderator_id))
        
        conn.commit()
        conn.close()
    
    async def create_giveaway(self, guild_id, host_id, title, prize, entries, winners, end_time):
        """Create a new giveaway"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO giveaways (guild_id, host_id, title, prize, entries, winners, end_time)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (guild_id, host_id, title, prize, entries, winners, end_time))
        
        giveaway_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return giveaway_id
    
    async def get_giveaway(self, giveaway_id):
        """Get giveaway by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM giveaways WHERE id = ?", (giveaway_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'guild_id': result[1],
                'host_id': result[2],
                'title': result[3],
                'prize': result[4],
                'entries': result[5],
                'winners': result[6],
                'end_time': result[7],
                'status': result[8],
                'created_at': result[9]
            }
        return None
    
    async def add_claims(self, user_id, guild_id, amount):
        """Add claims to a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert or update user record
        cursor.execute("""
            INSERT OR IGNORE INTO user_invites 
            (user_id, guild_id, total_invites, left_invites, fake_invites, bonus_invites, claimed_invites)
            VALUES (?, ?, 0, 0, 0, 0, 0)
        """, (user_id, guild_id))
        
        cursor.execute("""
            UPDATE user_invites 
            SET claimed_invites = claimed_invites + ?
            WHERE user_id = ? AND guild_id = ?
        """, (amount, user_id, guild_id))
        
        conn.commit()
        conn.close()

    async def remove_claims(self, user_id, guild_id, amount):
        """Remove claims from a user"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Insert or update user record
        cursor.execute("""
            INSERT OR IGNORE INTO user_invites 
            (user_id, guild_id, total_invites, left_invites, fake_invites, bonus_invites, claimed_invites)
            VALUES (?, ?, 0, 0, 0, 0, 0)
        """, (user_id, guild_id))
        
        cursor.execute("""
            UPDATE user_invites 
            SET claimed_invites = MAX(0, claimed_invites - ?)
            WHERE user_id = ? AND guild_id = ?
        """, (amount, user_id, guild_id))
        
        conn.commit()
        conn.close()

    async def add_invite(self, inviter_id, guild_id, invited_user_id):
        """Add an invite to user's stats and track relationship"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Initialize user record if doesn't exist
        cursor.execute("""
            INSERT OR IGNORE INTO user_invites 
            (user_id, guild_id, total_invites, left_invites, fake_invites, bonus_invites, claimed_invites)
            VALUES (?, ?, 0, 0, 0, 0, 0)
        """, (inviter_id, guild_id))
        
        # Update total invites
        cursor.execute("""
            UPDATE user_invites 
            SET total_invites = total_invites + 1
            WHERE user_id = ? AND guild_id = ?
        """, (inviter_id, guild_id))
        
        # Track the invite relationship
        cursor.execute("""
            INSERT INTO invite_relationships (guild_id, inviter_id, invited_user_id)
            VALUES (?, ?, ?)
        """, (guild_id, inviter_id, invited_user_id))
        
        conn.commit()
        conn.close()

    async def handle_member_leave(self, guild_id, left_user_id):
        """Handle when a member leaves - increment left count for their inviter"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Find who invited this user
        cursor.execute("""
            SELECT inviter_id FROM invite_relationships 
            WHERE guild_id = ? AND invited_user_id = ?
            ORDER BY joined_at DESC LIMIT 1
        """, (guild_id, left_user_id))
        
        result = cursor.fetchone()
        if result:
            inviter_id = result[0]
            
            # Initialize user record if doesn't exist
            cursor.execute("""
                INSERT OR IGNORE INTO user_invites 
                (user_id, guild_id, total_invites, left_invites, fake_invites, bonus_invites, claimed_invites)
                VALUES (?, ?, 0, 0, 0, 0, 0)
            """, (inviter_id, guild_id))
            
            # Increment left_invites count
            cursor.execute("""
                UPDATE user_invites 
                SET left_invites = left_invites + 1
                WHERE user_id = ? AND guild_id = ?
            """, (inviter_id, guild_id))
        
        conn.commit()
        conn.close()

    async def set_welcome_channel(self, guild_id, channel_id):
        """Set welcome channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO guild_settings 
            (guild_id, welcome_channel_id)
            VALUES (?, ?)
        """, (guild_id, channel_id))
        
        conn.commit()
        conn.close()

    async def get_welcome_channel(self, guild_id):
        """Get welcome channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT welcome_channel_id FROM guild_settings 
            WHERE guild_id = ?
        """, (guild_id,))
        
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    async def set_staff_log_channel(self, guild_id, channel_id):
        """Set staff log channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO guild_settings 
            (guild_id, staff_log_channel_id)
            VALUES (?, ?)
        """, (guild_id, channel_id))
        
        conn.commit()
        conn.close()

    async def get_staff_log_channel(self, guild_id):
        """Get staff log channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT staff_log_channel_id FROM guild_settings 
            WHERE guild_id = ?
        """, (guild_id,))
        
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    async def set_mod_log_channel(self, guild_id, channel_id):
        """Set moderation log channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT OR REPLACE INTO guild_settings 
            (guild_id, mod_log_channel_id)
            VALUES (?, ?)
        """, (guild_id, channel_id))
        
        conn.commit()
        conn.close()

    async def get_mod_log_channel(self, guild_id):
        """Get moderation log channel for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT mod_log_channel_id FROM guild_settings 
            WHERE guild_id = ?
        """, (guild_id,))
        
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None

    async def update_giveaway_entries(self, giveaway_id, entry_count):
        """Update giveaway entry count"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE giveaways 
            SET entries = ?
            WHERE id = ?
        """, (entry_count, giveaway_id))
        
        conn.commit()
        conn.close()

    async def end_giveaway(self, giveaway_id):
        """Mark a giveaway as ended"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE giveaways 
            SET status = 'ended'
            WHERE id = ?
        """, (giveaway_id,))
        
        conn.commit()
        conn.close()

    async def get_active_giveaways(self, guild_id):
        """Get all active giveaways for a guild"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM giveaways 
            WHERE guild_id = ? AND status = 'active'
            ORDER BY created_at DESC
        """, (guild_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': row[0],
                'guild_id': row[1],
                'host_id': row[2],
                'title': row[3],
                'prize': row[4],
                'entries': row[5],
                'winners': row[6],
                'end_time': row[7],
                'status': row[8],
                'created_at': row[9]
            }
            for row in results
        ]


