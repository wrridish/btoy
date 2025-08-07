import discord

class Config:
    # Bot configuration
    BOT_PREFIX = "!"
    
    # Color scheme (Red theme to match screenshots exactly)
    COLORS = {
        'red': 0xFF0000,          # Pure red - main theme color
        'primary': 0xFF0066,      # Pink-red for invite stats
        'success': 0x00FF7F,      # Green for success
        'error': 0xFF4444,        # Light red for errors/demotions
        'warning': 0xFFAA00,      # Orange for warnings
        'info': 0x5865F2,         # Discord blue for claim check
        'giveaway': 0xFF0000,     # Red for giveaways to match theme
        'staff_promote': 0x00FF00, # Green for promotions
        'staff_demote': 0xFF6347,  # Orange-red for demotions
        'welcome': 0xFF0000,      # Red for welcome messages
        'leaderboard': 0xFFD700,  # Gold for leaderboard
        'pink': 0xFF1493          # Keep pink for backwards compatibility
    }
    
    # Emojis
    EMOJIS = {
        'party': '🎉',
        'trophy': '🏆',
        'crown': '👑',
        'star': '⭐',
        'arrow_up': '⬆️',
        'arrow_down': '⬇️',
        'check': '✅',
        'cross': '❌',
        'warning': '⚠️',
        'info': 'ℹ️',
        'tada': '🎊',
        'gift': '🎁',
        'wave': '👋',
        'chart': '📊'
    }
    
    # Messages
    MESSAGES = {
        'no_permission': "You don't have permission to use this command!",
        'user_not_found': "User not found!",
        'database_error': "Database error occurred. Please try again later.",
        'command_cooldown': "This command is on cooldown. Try again later.",
    }