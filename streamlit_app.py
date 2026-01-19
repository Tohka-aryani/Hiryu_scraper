#!/usr/bin/env python3
"""
Streamlit Dashboard for Telegram Scraper Results
"""

import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path
from collections import Counter
import re
from st_wordcloud import st_wordcloud
from streamlit_option_menu import option_menu

# Page configuration
st.set_page_config(
    page_title="Telegram Scraper Dashboard",
    page_icon="📱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    /* Ensure text wrapping in dataframe */
    .stDataFrame {
        font-size: 0.9rem;
    }
    .stDataFrame td {
        white-space: normal !important;
        word-wrap: break-word !important;
        max-width: 500px;
    }
    </style>
""", unsafe_allow_html=True)


@st.cache_data
def load_json_file(file_path):
    """Load and parse JSON file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        st.error(f"Error loading file: {str(e)}")
        return None


def prepare_dataframe(data):
    """Prepare DataFrame from JSON data with expanded keywords."""
    if not data or 'messages' not in data:
        return pd.DataFrame()
    
    messages = data['messages']
    
    # Expand messages with multiple keywords into separate rows
    expanded_rows = []
    for msg in messages:
        # If multiple keywords, create a row for each
        keywords = msg.get('matched_keywords', [])
        if not keywords:
            keywords = ['N/A']
        
        for keyword in keywords:
            row = {
                'message_timestamp': msg.get('message_date', ''),
                'message_id': msg.get('message_id', ''),
                'message_text': msg.get('message_text', ''),
                'keyword': keyword,
                'channel_title': msg.get('channel_title', ''),
                'scrape_time': msg.get('scrape_time', ''),
                'scrape_timestamp': msg.get('scrape_timestamp', 0),
                'views': msg.get('views', 0),
                'forwards': msg.get('forwards', 0),
            }
            expanded_rows.append(row)
    
    df = pd.DataFrame(expanded_rows)
    
    # Convert timestamp columns
    if not df.empty:
        if 'message_timestamp' in df.columns:
            df['message_timestamp'] = pd.to_datetime(df['message_timestamp'], errors='coerce')
        if 'scrape_time' in df.columns:
            df['scrape_time'] = pd.to_datetime(df['scrape_time'], errors='coerce')
    
    return df


def create_keyword_timeseries(df):
    """Create bar chart showing keyword counts over scrape time."""
    if df.empty or 'scrape_time' not in df.columns:
        return None
    
    # Group by scrape_time and keyword
    df_grouped = df.groupby(['scrape_time', 'keyword']).size().reset_index(name='count')
    
    # Create plotly bar chart
    fig = px.bar(
        df_grouped,
        x='scrape_time',
        y='count',
        color='keyword',
        title='Keywords Scraped Over Time',
        labels={
            'scrape_time': 'Scrape Timestamp',
            'count': 'Number of Messages',
            'keyword': 'Keyword'
        },
        barmode='group'  # Group bars side by side
    )
    
    fig.update_layout(
        hovermode='x unified',
        height=500,
        xaxis_title="Scrape Timestamp",
        yaxis_title="Number of Messages Found",
        legend_title="Keyword"
    )
    
    return fig


def create_wordcloud_data(df, max_words=100):
    """Prepare word cloud data from message texts for st-wordcloud."""
    if df.empty or 'message_text' not in df.columns:
        return []
    
    # Combine all message texts
    text = ' '.join(df['message_text'].dropna().astype(str))
    
    # Clean text (remove markdown links, special chars)
    text = re.sub(r'\[.*?\]\(.*?\)', '', text)  # Remove markdown links
    text = re.sub(r'http\S+', '', text)  # Remove URLs
    text = re.sub(r'[^\w\s]', ' ', text)  # Remove special characters
    
    if not text.strip():
        return []
    
    # Split into words and count frequencies
    words = text.lower().split()
    # Filter out very short words and common stop words
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'what', 'which', 'who', 'when', 'where', 'why', 'how'}
    words = [w for w in words if len(w) > 2 and w not in stop_words]
    
    # Count word frequencies
    word_counts = Counter(words)
    
    # Convert to format required by st-wordcloud: [{"text": "word", "value": frequency}, ...]
    wordcloud_data = [
        {"text": word, "value": count}
        for word, count in word_counts.most_common(max_words)
    ]
    
    return wordcloud_data


def main():
    """Main Streamlit application."""
    
    # Header
    st.markdown('<h1 class="main-header">📱 Telegram Scraper Dashboard</h1>', unsafe_allow_html=True)
    
    # Sidebar for file selection
    st.sidebar.header("📂 Data Source")
    
    # Find all JSON files in current directory
    json_files = list(Path('.').glob('telegram_scraped_*.json'))
    
    if not json_files:
        st.sidebar.warning("No scraped data files found. Please run the scraper first.")
        st.info("💡 Run `python telegram_scraper.py` to generate scraped data files.")
        return
    
    # Sort by modification time (newest first)
    json_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    selected_file = st.sidebar.selectbox(
        "Select scraped data file:",
        options=json_files,
        format_func=lambda x: f"{x.name} ({datetime.fromtimestamp(x.stat().st_mtime).strftime('%Y-%m-%d %H:%M')})"
    )
    
    # Load data
    data = load_json_file(selected_file)
    
    if data is None:
        st.error("Failed to load data file.")
        return
    
    # Prepare DataFrame
    df = prepare_dataframe(data)
    
    if df.empty:
        st.warning("No messages found in the selected file.")
        return
    
    # Extract metadata
    metadata = data.get('scrape_metadata', {})
    total_messages = metadata.get('total_messages', 0)
    keywords_searched = metadata.get('keywords_searched', [])
    scrape_completed_at = metadata.get('scrape_completed_at', '')
    
    # Display metadata
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Messages", total_messages)
    with col2:
        st.metric("Keywords Searched", len(keywords_searched))
    with col3:
        st.metric("Unique Channels", df['channel_title'].nunique() if 'channel_title' in df.columns else 0)
    with col4:
        st.metric("Scrape Completed", scrape_completed_at.split('T')[0] if scrape_completed_at else 'N/A')
    
    st.divider()
    
    # Option menu for navigation
    selected = option_menu(
        menu_title=None,
        options=["📊 Overview", "📋 Messages Table", "📈 Analytics", "☁️ Word Cloud", "❓ FAQ/About"],
        icons=["bar-chart", "table", "graph-up", "cloud", "question-circle"],
        menu_icon="cast",
        default_index=0,
        orientation="horizontal",
        styles={
            "container": {"padding": "0!important", "background-color": "#fafafa"},
            "icon": {"color": "#1f77b4", "font-size": "18px"},
            "nav-link": {
                "font-size": "16px",
                "text-align": "center",
                "margin": "0px",
                "--hover-color": "#eee",
            },
            "nav-link-selected": {"background-color": "#1f77b4"},
        }
    )
    
    # Overview Tab
    if selected == "📊 Overview":
        st.header("📊 Overview")
        
        # Keyword distribution
        st.subheader("Keyword Distribution")
        keyword_counts = df['keyword'].value_counts()
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            fig_bar = px.bar(
                x=keyword_counts.index,
                y=keyword_counts.values,
                title="Messages per Keyword",
                labels={'x': 'Keyword', 'y': 'Number of Messages'},
                color=keyword_counts.values,
                color_continuous_scale='Blues'
            )
            fig_bar.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig_bar, use_container_width=True)
        
        with col2:
            st.dataframe(
                keyword_counts.reset_index().rename(columns={'index': 'Keyword', 'keyword': 'Count'}),
                use_container_width=True,
                hide_index=True
            )
        
        # Channel distribution
        st.subheader("Channel Distribution")
        channel_counts = df['channel_title'].value_counts().head(10)
        
        fig_pie = px.pie(
            values=channel_counts.values,
            names=channel_counts.index,
            title="Top 10 Channels by Message Count"
        )
        st.plotly_chart(fig_pie, use_container_width=True)
    
    # Messages Table Tab
    elif selected == "📋 Messages Table":
        st.header("📋 Messages Table")
        
        # Date filter
        if 'message_timestamp' in df.columns and not df['message_timestamp'].isna().all():
            min_date = df['message_timestamp'].min().date() if not df['message_timestamp'].isna().all() else datetime.now().date()
            max_date = df['message_timestamp'].max().date() if not df['message_timestamp'].isna().all() else datetime.now().date()
            
            date_range = st.date_input(
                "Filter by Message Date Range:",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="date_filter"
            )
        else:
            date_range = None
            st.info("No date information available in the data.")
        
        # Filters
        col1, col2 = st.columns(2)
        
        with col1:
            selected_keywords = st.multiselect(
                "Filter by Keywords:",
                options=sorted(df['keyword'].unique()),
                default=sorted(df['keyword'].unique())
            )
        
        with col2:
            selected_channels = st.multiselect(
                "Filter by Channels:",
                options=sorted(df['channel_title'].unique()),
                default=sorted(df['channel_title'].unique())
            )
        
        # Apply filters
        filtered_df = df[
            (df['keyword'].isin(selected_keywords)) &
            (df['channel_title'].isin(selected_channels))
        ].copy()
        
        # Apply date filter if available
        if date_range and 'message_timestamp' in filtered_df.columns:
            # Convert message_timestamp to timezone-naive for comparison if it's timezone-aware
            if filtered_df['message_timestamp'].dt.tz is not None:
                # Convert to UTC first, then remove timezone for comparison
                ts_series = filtered_df['message_timestamp'].dt.tz_convert('UTC').dt.tz_localize(None)
            else:
                ts_series = filtered_df['message_timestamp']
            
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_date = pd.Timestamp(date_range[0])
                end_date = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)  # Include the entire end date
                filtered_df = filtered_df[
                    (ts_series >= start_date) &
                    (ts_series < end_date)
                ].copy()
            elif isinstance(date_range, (list, tuple)) and len(date_range) == 1:
                # Single date selected
                selected_date = pd.Timestamp(date_range[0])
                filtered_df = filtered_df[
                    (ts_series.dt.date == selected_date.date())
                ].copy()
        
        # Display table with selected columns
        display_df = filtered_df[['message_timestamp', 'message_id', 'message_text', 'keyword']].copy()
        
        # Format timestamp for display
        if 'message_timestamp' in display_df.columns:
            display_df['message_timestamp'] = display_df['message_timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # Use st.dataframe with text wrapping enabled for message_text
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "message_timestamp": st.column_config.TextColumn(
                    "Message Timestamp",
                    width="small"
                ),
                "message_id": st.column_config.NumberColumn(
                    "Message ID",
                    width="small"
                ),
                "message_text": st.column_config.TextColumn(
                    "Message Text",
                    width="large",
                    help="Full message text with automatic wrapping"
                ),
                "keyword": st.column_config.TextColumn(
                    "Keyword",
                    width="small"
                )
            }
        )
        
        st.caption(f"Showing {len(filtered_df)} of {len(df)} messages")
        
        # Download button
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Filtered Data as CSV",
            data=csv,
            file_name=f"telegram_messages_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    # Analytics Tab
    elif selected == "📈 Analytics":
        st.header("📈 Analytics")
        
        # Time series chart
        st.subheader("Keywords Scraped Over Time")
        timeseries_fig = create_keyword_timeseries(df)
        if timeseries_fig:
            st.plotly_chart(timeseries_fig, use_container_width=True)
        else:
            st.warning("Insufficient data for time series chart.")
        
        # Additional analytics
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Messages Over Time (Daily)")
            if 'message_timestamp' in df.columns:
                df['date'] = df['message_timestamp'].dt.date
                daily_counts = df.groupby('date').size().reset_index(name='count')
                
                fig_daily = px.line(
                    daily_counts,
                    x='date',
                    y='count',
                    title="Daily Message Count",
                    markers=True
                )
                fig_daily.update_layout(height=400)
                st.plotly_chart(fig_daily, use_container_width=True)
        
        with col2:
            st.subheader("Top Channels")
            channel_stats = df.groupby('channel_title').agg({
                'message_id': 'count',
                'views': 'mean',
                'forwards': 'mean'
            }).round(2).sort_values('message_id', ascending=False).head(10)
            
            channel_stats.columns = ['Message Count', 'Avg Views', 'Avg Forwards']
            st.dataframe(channel_stats, use_container_width=True)
    
    # Word Cloud Tab
    elif selected == "☁️ Word Cloud":
        st.header("☁️ Word Cloud")
        
        # Filter options for word cloud
        col1, col2 = st.columns(2)
        
        with col1:
            wc_keyword_filter = st.selectbox(
                "Filter by Keyword (for Word Cloud):",
                options=['All'] + sorted(df['keyword'].unique())
            )
        
        with col2:
            max_words = st.slider("Max Words in Cloud", 50, 300, 100)
        
        # Filter data for word cloud
        wc_df = df if wc_keyword_filter == 'All' else df[df['keyword'] == wc_keyword_filter]
        
        if not wc_df.empty:
            st.subheader(f"Word Cloud {'(All Keywords)' if wc_keyword_filter == 'All' else f'(Keyword: {wc_keyword_filter})'}")
            
            # Generate word cloud data
            wordcloud_data = create_wordcloud_data(wc_df, max_words=max_words)
            
            if wordcloud_data:
                # Display word cloud using st-wordcloud
                st_wordcloud(
                    wordcloud_data,
                    width=800,
                    height=400,
                    key="wordcloud"
                )
            else:
                st.warning("Could not generate word cloud. No valid text found.")
        else:
            st.warning("No messages found for selected keyword.")
    
    # FAQ/About Tab
    elif selected == "❓ FAQ/About":
        st.header("❓ Frequently Asked Questions & About")
        
        # About Section
        st.subheader("📱 About This Application")
        st.markdown("""
        This **Telegram Scraper Dashboard** is an interactive web application built with Streamlit that allows you to:
        - Visualize scraped Telegram channel messages
        - Filter and search messages by keywords, channels, and dates
        - Analyze message trends and patterns
        - Generate word clouds from message content
        
        The application works with data scraped using the `telegram_scraper.py` script, which uses Telethon to search for messages
        in your joined Telegram channels based on specified keywords.
        """)
        
        st.divider()
        
        # FAQ Section
        st.subheader("❓ Frequently Asked Questions")
        
        with st.expander("How do I get started?"):
            st.markdown("""
            1. **Get Telegram API Credentials**: 
               - Visit https://my.telegram.org/apps
               - Create a new application
               - Copy your `api_id` and `api_hash`
            
            2. **Configure the Scraper**:
               - Copy `config.json.example` to `config.json`
               - Add your API credentials and keywords
            
            3. **Run the Scraper**:
               ```bash
               python telegram_scraper.py
               ```
            
            4. **View Results**:
               ```bash
               streamlit run streamlit_app.py
               ```
            """)
        
        with st.expander("What data is included in the scraped messages?"):
            st.markdown("""
            Each scraped message includes:
            - **Message Text**: The full content of the message
            - **Message Timestamp**: When the message was originally posted
            - **Scrape Timestamp**: When the message was scraped
            - **Channel Information**: Channel name and username
            - **Metadata**: Views, forwards, replies (if available)
            - **Matched Keywords**: Which keywords matched this message
            """)
        
        with st.expander("How do I filter messages?"):
            st.markdown("""
            You can filter messages in the **Messages Table** tab using:
            - **Date Range**: Select a date range to filter by message posting date
            - **Keywords**: Select one or more keywords to filter by
            - **Channels**: Select specific channels to view
            
            All filters work together - messages must match all selected criteria.
            """)
        
        with st.expander("What is the difference between message_date and scrape_time?"):
            st.markdown("""
            - **Message Date/Timestamp**: The original date and time when the message was posted on Telegram
            - **Scrape Time/Timestamp**: The date and time when the scraper collected this message
            
            These can be different if you're scraping older messages. The message date tells you when the content
            was originally published, while scrape time tells you when you collected it.
            """)
        
        with st.expander("Can I export the filtered data?"):
            st.markdown("""
            Yes! In the **Messages Table** tab, after applying your filters, you'll find a 
            **"Download Filtered Data as CSV"** button at the bottom of the table. This will export
            all currently filtered messages to a CSV file.
            """)
        
        with st.expander("Why are some messages appearing multiple times?"):
            st.markdown("""
            If a message matches multiple keywords, it will appear once for each matching keyword in the table.
            This allows you to see which keywords matched each message. The original scraper deduplicates
            messages, but the dashboard expands them to show keyword relationships.
            """)
        
        with st.expander("How does the word cloud work?"):
            st.markdown("""
            The word cloud visualizes the most common words found in message texts. It:
            - Removes common stop words (the, a, an, etc.)
            - Filters out very short words (less than 3 characters)
            - Removes markdown links and URLs
            - Shows word frequency through size
            
            You can filter the word cloud by keyword and adjust the maximum number of words displayed.
            """)
        
        with st.expander("What if I don't see any data?"):
            st.markdown("""
            Make sure:
            1. You have run `telegram_scraper.py` and generated at least one JSON file
            2. The JSON file is in the same directory as `streamlit_app.py`
            3. The file name follows the pattern `telegram_scraped_*.json`
            4. The JSON file contains valid message data
            
            Check the sidebar file selector to see available data files.
            """)
        
        st.divider()
        
        # Technical Details
        st.subheader("🔧 Technical Details")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            **Technologies Used:**
            - Streamlit (Web Framework)
            - Telethon (Telegram API)
            - Plotly (Interactive Charts)
            - Pandas (Data Processing)
            - st-wordcloud (Word Cloud Visualization)
            """)
        
        with col2:
            st.markdown("""
            **Data Format:**
            - Input: JSON files from telegram_scraper.py
            - Output: Interactive visualizations and CSV exports
            - Encoding: UTF-8
            """)
        
        st.divider()
        
        # Contact/Support
        st.subheader("💡 Tips")
        st.info("""
        💡 **Pro Tip**: Use the date filter in combination with keyword filters to analyze trends over time.
        
        💡 **Pro Tip**: The Analytics tab shows time series data - use it to identify peak activity periods.
        
        💡 **Pro Tip**: Export filtered data to CSV for further analysis in Excel or other tools.
        """)


if __name__ == "__main__":
    main()
