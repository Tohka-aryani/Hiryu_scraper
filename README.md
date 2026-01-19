# Hiryu_scraper (Telegram Message Scraper & Data Analysis UI)

A Python script to scrape messages from joined Telegram channels based on specified keywords using Telethon.

## Features

- 🔍 Search messages in joined Telegram channels by keywords
- 📅 Includes both message posting time and scraping time
- 💾 Saves results in JSON format with structured metadata
- 🎯 Filter by specific channels or search all joined channels
- 📊 Includes message metadata (views, forwards, replies, etc.)
- 📱 Interactive Streamlit dashboard for data visualization

## Prerequisites

1. Python 3.7 or higher
2. Telegram API credentials:
   - Go to https://my.telegram.org/apps
   - Create a new application
   - Get your `api_id` and `api_hash`

## Installation

1. Install required packages:
```bash
pip install -r requirements.txt
```

## Configuration

### Option 1: Using Config File (Recommended)

1. Copy the example config file:
```bash
cp config.json.example config.json
```

2. Edit `config.json` with your credentials and settings:
```json
{
  "api_id": 12345678,
  "api_hash": "your_api_hash_here",
  "keywords": ["keyword1", "keyword2"],
  "channel_names": null,
  "limit_per_channel": 100,
  "output_file": null
}
```

**Configuration Options:**
- `api_id`: Your Telegram API ID
- `api_hash`: Your Telegram API Hash
- `keywords`: List of keywords to search for (required)
- `channel_names`: List of specific channel names/usernames to search (null = all channels)
- `limit_per_channel`: Maximum messages per channel (null = no limit)
- `output_file`: Custom output filename (null = auto-generated with timestamp)

### Option 2: Interactive Mode

If `config.json` doesn't exist, the script will run in interactive mode and prompt you for all settings.

## Usage

Run the scraper:
```bash
python telegram_scraper.py
```

On first run, you'll be asked to:
1. Enter your phone number
2. Enter the verification code sent to Telegram
3. Enter your 2FA password (if enabled)

A session file will be created (`telegram_scraper.session`) so you won't need to authenticate again.

## Streamlit Dashboard

After scraping data, you can visualize it using the interactive Streamlit dashboard:

```bash
streamlit run streamlit_app.py
```

The dashboard includes:

### 📊 Overview Tab
- Keyword distribution charts
- Channel distribution pie chart
- Summary metrics

### 📋 Messages Table Tab
- Filterable table with columns:
  - Message Timestamp
  - Message ID
  - Message Text
  - Keyword
- Filter by keywords and channels
- Download filtered data as CSV

### 📈 Analytics Tab
- Time series chart showing keywords scraped over scrape timestamp
- Daily message count trends
- Top channels statistics

### ☁️ Word Cloud Tab
- Visual word cloud generated from all message texts
- Filter by keyword
- Customizable word count

## Output Format

The script saves results in JSON format with the following structure:

```json
{
  "scrape_metadata": {
    "total_messages": 42,
    "scrape_completed_at": "2024-01-15T10:30:45.123456",
    "keywords_searched": ["keyword1", "keyword2"]
  },
  "messages": [
    {
      "channel_id": 123456789,
      "channel_title": "Channel Name",
      "channel_username": "channelusername",
      "message_id": 123,
      "message_text": "Message content here...",
      "matched_keywords": ["keyword1"],
      "message_date": "2024-01-15T08:00:00+00:00",
      "message_timestamp": 1705310400.0,
      "scrape_time": "2024-01-15T10:30:45.123456",
      "scrape_timestamp": 1705318245.123456,
      "sender_id": 987654321,
      "views": 1000,
      "forwards": 50,
      "replies": 10
    }
  ]
}
```

### Data Fields

- **message_date**: ISO format timestamp of when the message was posted
- **message_timestamp**: Unix timestamp of when the message was posted
- **scrape_time**: ISO format timestamp of when the message was scraped
- **scrape_timestamp**: Unix timestamp of when the message was scraped
- **matched_keywords**: List of keywords that matched this message
- Additional metadata: views, forwards, replies, sender info

## Notes

- The script only searches in channels you have joined
- Messages are deduplicated (same message won't appear multiple times)
- Search is case-insensitive
- The session file stores your authentication - keep it secure
- Large channels may take time to search - be patient!

## Troubleshooting

**"Session file not found"**: This is normal on first run. You'll be prompted to authenticate.

**"No channels found"**: Make sure you've joined at least one Telegram channel.

**"Rate limit exceeded"**: Telegram has rate limits. The script handles this automatically, but you may need to wait between searches.

**Streamlit dashboard not loading**: Make sure you have scraped at least one JSON file using `telegram_scraper.py` first.

## License

This project is provided as-is for educational purposes.
