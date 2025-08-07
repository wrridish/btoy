# Discord Bot Project

## Overview

This is a comprehensive Discord bot built with Python and discord.py that provides invite tracking, giveaway management, staff administration, and server management tools for Discord servers. The bot tracks user invitations with precise statistics matching the provided design, manages giveaways with reaction-based entry, provides staff role management capabilities, and includes welcome messages and claims system. It uses SQLite for data persistence and implements a unified cog-based architecture for organized feature separation.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Language**: Python 3.x with discord.py framework
- **Architecture Pattern**: Unified cog-based system with event-driven invite tracking
- **Bot Framework**: Discord.py with full intents for comprehensive server monitoring
- **Database Layer**: Custom SQLite wrapper class for synchronous data operations
- **Deployment**: Flask-based keep-alive server for hosting on platforms like Replit

### Core Design Decisions

**Unified Cog System**: All features (invites, giveaways, staff management, claims system) are integrated into a single comprehensive cog for better performance and streamlined event handling.

**Centralized Configuration**: All bot settings including color schemes, emojis, and standard messages are stored directly in main.py for easy access and consistent theming across all bot responses.

**Event-Driven Invite Tracking**: The bot caches all guild invites on startup and compares invite usage on member joins to accurately track who invited whom. The invite display exactly matches the provided screenshot design with red borders and proper formatting.

**Database Integration**: Custom `Database` class encapsulates all SQLite operations, providing clean async methods for data access while maintaining separation of concerns between bot logic and data persistence.

### Database Schema Design
- **user_invites**: Tracks comprehensive invite statistics (total, left, fake, bonus, claimed)
- **invite_codes**: Stores invite code metadata and usage tracking
- **giveaways**: Manages giveaway lifecycle and participant data
- **staff_actions**: Audit log for staff promotions and demotions
- **guild_settings**: Welcome channel and staff log channel configuration

### Command Architecture
The bot supports slash commands as the primary interface with the following commands:

**Invite System:**
- `/invites` - Display invite statistics with exact screenshot formatting
- `/claimcheck` - Check claimed invites for a user
- `/addclaims` - Add claims to users (admin only)
- `/removeclaims` - Remove claims from users (admin only)
- `/leaderboard` - Display invite leaderboard

**Staff Management:**
- `/promote` - Promote users with professional embed format showing member avatar and moderator info
- `/demote` - Demote users with professional embed format showing member avatar and moderator info  
- `/setstafflog` - Set dedicated channel for staff promotion/demotion logs

**Comprehensive Giveaway System:**
- `/gcreate` - Create professional giveaways with duration parsing (1h, 30m, 2d)
- `/gend` - End giveaways early and pick winners
- `/greroll` - Reroll giveaways to select new winners
- `/glist` - List all active giveaways

**Server Settings:**
- `/setwelcome` - Set welcome message channel (admin only)
- `/testwelcome` - Test welcome message format with optional member/inviter parameters
- `/setmodlogs` - Set moderation logs channel for server moderation actions
- `/syncinvites` - Sync invite statistics and initialize tracking (admin only)

### Recent Changes (August 2025)
- **Perfect /invites Command**: Updated to exactly match provided screenshot with red border, proper role display, and accurate statistics. Removed role duplication in title format for cleaner display.
- **Full Command Restoration**: Restored all original commands including claims system, staff management, and basic giveaways
- **Comprehensive Giveaway System**: Replaced simple giveaway command with professional bot-style system including /gcreate, /gend, /greroll, /glist with advanced duration parsing and winner selection
- **Staff Management Fix**: Fixed promote/demote commands to properly ping roles using role.mention instead of @role.name
- **Welcome Testing**: Added /testwelcome command for testing welcome message format
- **Database Migration**: Converted from aiosqlite to regular SQLite for better compatibility
- **Integrated Architecture**: Merged separate tracking system into unified cog structure
- **Keep-Alive Integration**: Added Flask server for reliable hosting
- **Command Count**: Successfully synced 14 total commands (August 4, 2025)

## External Dependencies

### Core Dependencies
- **discord.py**: Primary Discord API library for bot functionality
- **SQLite3**: Built-in Python database for local data persistence
- **Flask**: Lightweight web server for keep-alive functionality
- **asyncio**: Asynchronous programming support

### Discord API Integration
- **Full Intents**: Requires privileged intents for member join/leave tracking and invite monitoring
- **Slash Commands**: Modern Discord command interface with autocomplete and validation
- **Embed System**: Rich message formatting with exact design matching for invite stats
- **Reaction Handling**: For giveaway entry and interaction systems

### Hosting Requirements
- **Keep-Alive Server**: Flask server prevents bot from sleeping on free hosting platforms
- **Environment Variables**: Bot token stored securely in DISCORD_BOT_TOKEN
- **File System**: Local SQLite database file for persistent storage