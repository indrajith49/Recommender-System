import pandas as pd
import numpy as np
from collections import Counter
import random

# ============================================
# STEP 1: LOAD AND CLEAN YOUR DATA
# ============================================

print(" LOADING YOUR SPOTIFY DATA...")
print("=" * 70)

df = pd.read_csv(r'C:\Users\indra\Downloads\spotify_skz_streaming_4.25_4.26.csv', encoding='latin1')

# Add minutes column if not exists
if 'played_minutes' not in df.columns:
    df['played_minutes'] = df['played_ms'] / 60000

print(f" Loaded {len(df):,} listening events")
print(f" {df['artist_name'].nunique():,} unique artists")
print(f" {df['track_name'].nunique():,} unique songs")

# ============================================
# STEP 2: BUILD USER PROFILE
# ============================================

print("\n" + "=" * 70)
print(" BUILDING YOUR MUSIC PROFILE...")
print("=" * 70)

# Calculate artist popularity
artist_popularity = df['artist_name'].value_counts()
top_artists = artist_popularity.head(10)

print("\n YOUR TOP 10 ARTISTS:")
for i, (artist, count) in enumerate(top_artists.items(), 1):
    print(f"{i:2}. {artist:30} → {count:5,} plays")

# Calculate song popularity
song_popularity = df['track_name'].value_counts()
top_songs = song_popularity.head(10)

print("\n YOUR TOP 10 SONGS:")
for i, (song, count) in enumerate(top_songs.items(), 1):
    artist = df[df['track_name'] == song]['artist_name'].iloc[0]
    print(f"{i:2}. {song[:40]:40} → {count:5,} plays ({artist})")

# ============================================
# STEP 3: RECOMMENDATION FUNCTIONS
# ============================================

print("\n" + "=" * 70)
print(" RECOMMENDATION ENGINE READY!")
print("=" * 70)


class MusicRecommender:
    """A simple music recommendation engine based on your listening history"""

    def __init__(self, df):
        self.df = df
        self.all_tracks = df['track_name'].unique()
        self.all_artists = df['artist_name'].unique()

        # Create artist-to-songs mapping
        self.artist_songs = {}
        for artist in self.all_artists:
            songs = df[df['artist_name'] == artist]['track_name'].unique()
            self.artist_songs[artist] = songs

        # Create song-to-artist mapping
        self.song_artist = {}
        for song in self.all_tracks:
            artist = df[df['track_name'] == song]['artist_name'].iloc[0]
            self.song_artist[song] = artist

        # Calculate listening patterns
        self.song_popularity = df['track_name'].value_counts()
        self.artist_popularity = df['artist_name'].value_counts()

        # Find your most listened to artists
        self.favorite_artists = self.artist_popularity.head(5).index.tolist()

        print("\n Recommendation engine initialized!")
        print(f"    {len(self.all_tracks):,} songs available")
        print(f"    {len(self.all_artists):,} artists available")
        print(f"    Your top 5 artists: {', '.join(self.favorite_artists[:5])}")

    def recommend_by_artist(self, artist_name, n=5):
        """Recommend songs by a specific artist you haven't heard yet"""
        if artist_name not in self.artist_songs:
            return f" Artist '{artist_name}' not found in your history"

        # Get all songs by this artist
        all_artist_songs = self.artist_songs[artist_name]

        # Get songs you already listened to
        listened_songs = self.df[self.df['artist_name'] == artist_name]['track_name'].unique()

        # Find songs you haven't listened to
        new_songs = [song for song in all_artist_songs if song not in listened_songs]

        if not new_songs:
            return f" You've listened to ALL songs by {artist_name}! Time to explore more!"

        # Recommend random songs from unlistened ones
        recommendations = random.sample(new_songs, min(n, len(new_songs)))

        return recommendations

    def recommend_by_song(self, song_name, n=5):
        """Recommend songs similar to a song you love"""
        if song_name not in self.song_artist:
            return f" Song '{song_name}' not found in your history"

        # Get the artist of this song
        artist = self.song_artist[song_name]

        # Get other songs by the same artist
        similar_songs = [s for s in self.artist_songs[artist] if s != song_name]

        if not similar_songs:
            return f" '{song_name}' is the only song by {artist} in your history!"

        # Sort by popularity (play count)
        song_counts = self.song_popularity
        similar_songs.sort(key=lambda x: song_counts.get(x, 0), reverse=True)

        return similar_songs[:n]

    def discover_new_artists(self, n=5):
        """Discover artists similar to your favorites"""
        recommendations = []

        # Get all artists you haven't listened to
        listened_artists = set(self.df['artist_name'].unique())

        # For each of your top artists, find similar artists
        for artist in self.favorite_artists:
            # Get albums by this artist
            albums = self.df[self.df['artist_name'] == artist]['album_name'].unique()

            # Find artists in those albums
            for album in albums:
                album_artists = self.df[self.df['album_name'] == album]['artist_name'].unique()
                for a in album_artists:
                    if a not in listened_artists and a not in recommendations:
                        recommendations.append(a)
                        if len(recommendations) >= n:
                            break
                if len(recommendations) >= n:
                    break
            if len(recommendations) >= n:
                break

        return recommendations[:n] if recommendations else ["No new artists found - you've explored everyone!"]

    def forgotten_favorites(self, n=5):
        """Recommend songs you used to love but haven't listened to recently"""
        # Get songs you've listened to at least 3 times
        popular_songs = self.song_popularity[self.song_popularity >= 3]

        # Get the latest listening date for each song
        latest_listen = {}
        for song in popular_songs.index:
            latest = self.df[self.df['track_name'] == song]['end_date'].max()
            latest_listen[song] = latest

        # Sort by latest listen (oldest first - these are forgotten)
        forgotten = sorted(latest_listen.items(), key=lambda x: x[1])

        # Return the top n forgotten favorites
        return [song for song, date in forgotten[:n]] if forgotten else ["No forgotten favorites found!"]

    def get_daily_mix(self, n=10):
        """Create a daily mix with variety"""
        mix = []

        # 1. Some favorite songs (40%)
        favorites = self.song_popularity.head(int(n * 0.4)).index.tolist()
        if favorites:
            mix.extend(random.sample(favorites, min(len(favorites), int(n * 0.4))))

        # 2. Some from your top artists (30%)
        top_artist_songs = []
        for artist in self.favorite_artists[:3]:
            songs = self.df[self.df['artist_name'] == artist]['track_name'].unique()
            top_artist_songs.extend(songs)
        if top_artist_songs:
            mix.extend(random.sample(top_artist_songs, min(len(top_artist_songs), int(n * 0.3))))

        # 3. Some new discoveries (20%)
        new_artists = self.discover_new_artists(int(n * 0.2))
        if new_artists and new_artists != ["No new artists found - you've explored everyone!"]:
            for artist in new_artists:
                if artist in self.artist_songs:
                    songs = self.artist_songs[artist]
                    mix.extend(random.sample(list(songs), min(len(songs), 1)))

        # 4. A forgotten favorite (10%)
        forgotten = self.forgotten_favorites(1)
        if forgotten and forgotten != ["No forgotten favorites found!"]:
            mix.extend(forgotten)

        # Remove duplicates and limit
        mix = list(dict.fromkeys(mix))[:n]

        # If mix is empty, add some top songs
        if not mix:
            mix = self.song_popularity.head(n).index.tolist()

        return mix

    def get_stats(self):
        """Get summary statistics about your listening"""
        return {
            'total_songs': len(self.df),
            'unique_artists': self.df['artist_name'].nunique(),
            'unique_songs': self.df['track_name'].nunique(),
            'top_artist': self.artist_popularity.index[0],
            'top_artist_plays': self.artist_popularity.iloc[0],
            'top_song': self.song_popularity.index[0],
            'top_song_plays': self.song_popularity.iloc[0],
            'total_hours': self.df['played_minutes'].sum() / 60
        }


# ============================================
# STEP 4: CREATE YOUR RECOMMENDER
# ============================================

recommender = MusicRecommender(df)

# ============================================
# STEP 5: GET RECOMMENDATIONS
# ============================================

print("\n" + "=" * 70)
print(" YOUR PERSONALIZED RECOMMENDATIONS")
print("=" * 70)

# 1. Daily Mix
print("\n YOUR DAILY MIX (10 songs):")
print("-" * 70)
daily_mix = recommender.get_daily_mix(10)
for i, song in enumerate(daily_mix, 1):
    artist = recommender.song_artist[song]
    plays = recommender.song_popularity.get(song, 0)
    print(f"{i:2}. {song[:45]:45} → {artist[:20]} ({plays} plays)")

# 2. Explore a specific artist (try Seungmin!)
print("\n RECOMMENDATIONS BY ARTIST (Seungmin):")
print("-" * 70)
seungmin_recs = recommender.recommend_by_artist('Seungmin', 5)
if isinstance(seungmin_recs, list):
    for i, song in enumerate(seungmin_recs, 1):
        print(f"{i:2}. {song}")
else:
    print(seungmin_recs)

# 3. Similar songs to your favorite
print("\n SIMILAR SONGS TO YOUR TOP SONG:")
print("-" * 70)
top_song = recommender.song_popularity.index[0]
similar = recommender.recommend_by_song(top_song, 5)
if isinstance(similar, list):
    print(f"Since you love '{top_song}', try:")
    for i, song in enumerate(similar, 1):
        print(f"{i:2}. {song}")
else:
    print(similar)

# 4. Discover new artists
print("\n NEW ARTISTS TO DISCOVER:")
print("-" * 70)
new_artists = recommender.discover_new_artists(5)
if new_artists:
    for i, artist in enumerate(new_artists, 1):
        print(f"{i:2}. {artist}")
else:
    print("No new artists found - you've explored everyone!")

# 5. Forgotten favorites
print("\n FORGOTTEN FAVORITES (Songs you used to love):")
print("-" * 70)
forgotten = recommender.forgotten_favorites(5)
if forgotten:
    for i, song in enumerate(forgotten, 1):
        artist = recommender.song_artist[song]
        plays = recommender.song_popularity.get(song, 0)
        print(f"{i:2}. {song[:45]:45} → {artist} ({plays} plays)")
else:
    print("No forgotten favorites found!")

# ============================================
# STEP 6: YOUR LISTENING STATS
# ============================================

print("\n" + "=" * 70)
print(" YOUR LISTENING STATS")
print("=" * 70)

stats = recommender.get_stats()
print(f"Total songs: {stats['total_songs']:,}")
print(f"Unique artists: {stats['unique_artists']:,}")
print(f"Unique songs: {stats['unique_songs']:,}")
print(f"Top artist: {stats['top_artist']} ({stats['top_artist_plays']:,} plays)")
print(f"Top song: {stats['top_song']} ({stats['top_song_plays']:,} plays)")
print(f"Total listening time: {stats['total_hours']:.1f} hours")

# ============================================
# STEP 7: SAVE RESULTS (FIXED!)
# ============================================

print("\n" + "=" * 70)
print(" SAVING RECOMMENDATIONS")
print("=" * 70)

# FIX: Pad lists to the same length
max_len = max(len(daily_mix),
              len(seungmin_recs) if isinstance(seungmin_recs, list) else 1,
              len(similar) if isinstance(similar, list) else 1,
              len(new_artists) if isinstance(new_artists, list) else 1,
              len(forgotten) if isinstance(forgotten, list) else 1)


# Convert to lists and pad with empty strings
def pad_list(lst, length):
    if isinstance(lst, str):
        lst = [lst]
    if len(lst) < length:
        lst.extend([''] * (length - len(lst)))
    return lst[:length]


# Prepare each column
daily_mix_padded = pad_list(daily_mix, max_len)
seungmin_padded = pad_list(seungmin_recs, max_len) if isinstance(seungmin_recs, list) else pad_list(
    [str(seungmin_recs)], max_len)
similar_padded = pad_list(similar, max_len) if isinstance(similar, list) else pad_list([str(similar)], max_len)
new_artists_padded = pad_list(new_artists, max_len) if isinstance(new_artists, list) else pad_list([str(new_artists)],
                                                                                                   max_len)
forgotten_padded = pad_list(forgotten, max_len) if isinstance(forgotten, list) else pad_list([str(forgotten)], max_len)

# Create DataFrame
recommendations_df = pd.DataFrame({
    'Daily Mix': daily_mix_padded,
    'Seungmin Recommendations': seungmin_padded,
    'Similar Songs': similar_padded,
    'New Artists': new_artists_padded,
    'Forgotten Favorites': forgotten_padded
})

# Save to CSV
recommendations_df.to_csv('my_spotify_recommendations.csv', index=False)
print(" Recommendations saved to 'my_spotify_recommendations.csv'")

print("\n" + "=" * 70)
print(" RECOMMENDATION ENGINE COMPLETE!")
print("=" * 70)
print("\n Try these functions yourself:")
print("   - recommender.recommend_by_artist('BTS', 5)")
print("   - recommender.recommend_by_song('S-Class', 5)")
print("   - recommender.discover_new_artists(10)")
print("   - recommender.forgotten_favorites(5)")
