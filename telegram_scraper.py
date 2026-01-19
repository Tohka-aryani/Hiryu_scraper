#!/usr/bin/env python3
"""
Telegram Channel Message Scraper using Telethon
Scrapes messages from joined Telegram channels based on specified keywords.
"""

import asyncio
import json
import os
from datetime import datetime
from typing import List, Dict, Optional
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat
from telethon.errors import SessionPasswordNeededError


class TelegramScraper:
    def __init__(self, api_id: int, api_hash: str, session_name: str = 'telegram_scraper'):
        """
        Initialize the Telegram scraper.
        
        Args:
            api_id: Telegram API ID
            api_hash: Telegram API Hash
            session_name: Name for the session file
        """
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name
        self.client = TelegramClient(session_name, api_id, api_hash)
        self.scraped_data = []
    
    async def connect(self):
        """Connect to Telegram."""
        await self.client.start()
        print("Connected to Telegram successfully!")
    
    async def get_joined_channels(self) -> List[Channel]:
        """
        Get all channels the user has joined.
        
        Returns:
            List of Channel objects
        """
        channels = []
        async for dialog in self.client.iter_dialogs():
            if isinstance(dialog.entity, Channel):
                channels.append(dialog.entity)
        return channels
    
    async def search_messages_in_channel(
        self, 
        channel: Channel, 
        keywords: List[str], 
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Search for messages containing keywords in a specific channel.
        
        Args:
            channel: Channel entity to search in
            keywords: List of keywords to search for
            limit: Maximum number of messages to retrieve (None for all)
        
        Returns:
            List of message dictionaries
        """
        found_messages = []
        scrape_time = datetime.now().isoformat()
        
        try:
            # Search for messages containing any of the keywords
            for keyword in keywords:
                async for message in self.client.iter_messages(
                    channel, 
                    search=keyword,
                    limit=limit
                ):
                    if message.text:  # Only process text messages
                        # Check if message contains any keyword (case-insensitive)
                        message_lower = message.text.lower()
                        matched_keywords = [
                            kw for kw in keywords 
                            if kw.lower() in message_lower
                        ]
                        
                        if matched_keywords:
                            message_data = {
                                'channel_id': channel.id,
                                'channel_title': channel.title,
                                'channel_username': getattr(channel, 'username', None),
                                'message_id': message.id,
                                'message_text': message.text,
                                'matched_keywords': matched_keywords,
                                'message_date': message.date.isoformat() if message.date else None,
                                'message_timestamp': message.date.timestamp() if message.date else None,
                                'scrape_time': scrape_time,
                                'scrape_timestamp': datetime.now().timestamp(),
                                'sender_id': message.from_id.user_id if message.from_id else None,
                                'views': message.views,
                                'forwards': message.forwards,
                                'replies': message.replies.replies if message.replies else None,
                            }
                            found_messages.append(message_data)
            
            # Remove duplicates (same message might match multiple keywords)
            seen = set()
            unique_messages = []
            for msg in found_messages:
                msg_key = (msg['channel_id'], msg['message_id'])
                if msg_key not in seen:
                    seen.add(msg_key)
                    unique_messages.append(msg)
            
            return unique_messages
            
        except Exception as e:
            print(f"Error searching in channel {channel.title}: {str(e)}")
            return []
    
    async def scrape_channels(
        self, 
        keywords: List[str], 
        channel_names: Optional[List[str]] = None,
        limit_per_channel: Optional[int] = None
    ) -> List[Dict]:
        """
        Scrape messages from joined channels based on keywords.
        
        Args:
            keywords: List of keywords to search for
            channel_names: Optional list of specific channel names/usernames to search.
                          If None, searches all joined channels.
            limit_per_channel: Maximum number of messages per channel (None for all)
        
        Returns:
            List of scraped message dictionaries
        """
        print("Fetching joined channels...")
        channels = await self.get_joined_channels()
        
        if channel_names:
            # Filter to specific channels
            channels = [
                ch for ch in channels 
                if ch.title in channel_names or getattr(ch, 'username', None) in channel_names
            ]
        
        print(f"Found {len(channels)} channel(s) to search")
        
        all_messages = []
        for i, channel in enumerate(channels, 1):
            print(f"[{i}/{len(channels)}] Searching in: {channel.title}")
            messages = await self.search_messages_in_channel(
                channel, 
                keywords, 
                limit=limit_per_channel
            )
            all_messages.extend(messages)
            print(f"  Found {len(messages)} matching message(s)")
        
        self.scraped_data = all_messages
        return all_messages
    
    def save_to_json(self, filename: str = None):
        """
        Save scraped data to JSON file.
        
        Args:
            filename: Output filename (default: telegram_scraped_YYYYMMDD_HHMMSS.json)
        """
        if not filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'telegram_scraped_{timestamp}.json'
        
        output_data = {
            'scrape_metadata': {
                'total_messages': len(self.scraped_data),
                'scrape_completed_at': datetime.now().isoformat(),
                'keywords_searched': list(set(
                    kw for msg in self.scraped_data 
                    for kw in msg.get('matched_keywords', [])
                ))
            },
            'messages': self.scraped_data
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        
        print(f"\nData saved to {filename}")
        print(f"Total messages scraped: {len(self.scraped_data)}")
    
    async def disconnect(self):
        """Disconnect from Telegram."""
        await self.client.disconnect()


async def main():
    """Main function to run the scraper."""
    # Load configuration
    config_file = 'config.json'
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            config = json.load(f)
        api_id = config.get('api_id')
        api_hash = config.get('api_hash')
        keywords = config.get('keywords', [])
        channel_names = config.get('channel_names', None)
        limit_per_channel = config.get('limit_per_channel', None)
        output_file = config.get('output_file', None)
    else:
        # Interactive mode
        print("Config file not found. Running in interactive mode...")
        api_id = int(input("Enter your Telegram API ID: "))
        api_hash = input("Enter your Telegram API Hash: ")
        keywords_input = input("Enter keywords (comma-separated): ")
        keywords = [kw.strip() for kw in keywords_input.split(',') if kw.strip()]
        channel_names_input = input("Enter specific channel names/usernames (comma-separated, or press Enter for all): ")
        channel_names = [ch.strip() for ch in channel_names_input.split(',') if ch.strip()] if channel_names_input else None
        limit_input = input("Enter limit per channel (or press Enter for no limit): ")
        limit_per_channel = int(limit_input) if limit_input.strip() else None
        output_file = input("Enter output filename (or press Enter for auto-generated): ").strip() or None
    
    # Initialize scraper
    scraper = TelegramScraper(api_id, api_hash)
    
    try:
        # Connect and scrape
        await scraper.connect()
        await scraper.scrape_channels(keywords, channel_names, limit_per_channel)
        
        # Save results
        scraper.save_to_json(output_file)
        
    except KeyboardInterrupt:
        print("\nScraping interrupted by user.")
    except Exception as e:
        print(f"Error: {str(e)}")
    finally:
        await scraper.disconnect()


if __name__ == '__main__':
    asyncio.run(main())
