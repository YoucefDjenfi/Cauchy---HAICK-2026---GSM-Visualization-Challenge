#!/usr/bin/env python3
"""
Comprehensive data exploration script for the GSM Challenge dataset.
Analyzes all CSV files across all months to understand the data characteristics.
"""

import pandas as pd
import numpy as np
import glob
import os
from datetime import datetime


def get_delimiter(filepath):
    """Determine the delimiter used in a CSV file by checking the first line."""
    with open(filepath, 'r', encoding='utf-8') as f:
        first_line = f.readline()
    if ';' in first_line and ',' not in first_line:
        return ';'
    return ','


def load_all_data(data_root='data'):
    """Load all CSV files from the data directory."""
    all_files = glob.glob(os.path.join(data_root, '**', '*.csv'), recursive=True)
    print(f"Found {len(all_files)} CSV files")
    
    dfs = []
    for f in all_files:
        try:
            delimiter = get_delimiter(f)
            df = pd.read_csv(f, sep=delimiter)
            df['source_file'] = os.path.basename(f)
            df['source_month'] = os.path.basename(os.path.dirname(f))
            dfs.append(df)
            print(f"  Loaded {f}: {df.shape[0]} rows, delimiter='{delimiter}'")
        except Exception as e:
            print(f"  ERROR loading {f}: {e}")
    
    if dfs:
        combined = pd.concat(dfs, ignore_index=True)
        print(f"\nTotal combined rows: {len(combined)}")
        return combined
    return pd.DataFrame()


def explore_data(df):
    """Perform comprehensive data exploration."""
    print("\n" + "="*60)
    print("DATA EXPLORATION RESULTS")
    print("="*60)
    
    # For large datasets, use a sample for detailed analysis
    if len(df) > 1000000:
        sample_df = df.sample(n=1000000, random_state=42)
        print(f"\n*** Using 1M random sample for detailed analysis (full dataset: {len(df)} rows) ***")
    else:
        sample_df = df
    
    # 1. Basic shape and columns
    print(f"\n1. DATASET SHAPE: {df.shape[0]} rows, {df.shape[1]} columns")
    print(f"   Columns: {df.columns.tolist()}")
    
    # 2. Data types
    print("\n2. DATA TYPES:")
    print(df.dtypes)
    
    # 3. Missing values (full dataset)
    print("\n3. MISSING VALUES (full dataset):")
    missing = df.isnull().sum()
    missing_pct = (missing / len(df) * 100).round(2)
    missing_df = pd.DataFrame({'count': missing, 'pct': missing_pct})
    print(missing_df[missing_df['count'] > 0])
    
    # 4. EventDescription
    print("\n4. EVENT DESCRIPTIONS:")
    print(df['EventDescription'].value_counts())
    
    # 5. Date ranges
    print("\n5. DATE RANGES:")
    print(f"   EventStartDate: {df['EventStartDate'].dropna().min()} to {df['EventStartDate'].dropna().max()}")
    print(f"   EventEndDate: {df['EventEndDate'].dropna().min()} to {df['EventEndDate'].dropna().max()}")
    
    # 6. Time ranges
    print("\n6. TIME RANGES:")
    print(f"   EventStartTime: {df['EventStartTime'].dropna().min()} to {df['EventStartTime'].dropna().max()}")
    print(f"   EventEndTime: {df['EventEndTime'].dropna().min()} to {df['EventEndTime'].dropna().max()}")
    
    # 7. EventValue statistics
    print("\n7. EVENT VALUE STATISTICS:")
    print(df['EventValue'].describe())
    
    # 8. Duration analysis
    print("\n8. DURATION ANALYSIS:")
    print(f"   TotalDuration sample: {df['TotalDuration'].head(10).tolist()}")
    
    # 9. Coordinate analysis (use sample)
    print("\n9. COORDINATE ANALYSIS (sample):")
    for col in ['StartLongLat', 'EndLongLat']:
        valid = sample_df[col].dropna()
        print(f"   {col}: {len(valid)} valid, {sample_df[col].isna().sum()} missing")
        if len(valid) > 0:
            coords = valid.str.split(',', expand=True)
            coords[0] = pd.to_numeric(coords[0].str.strip(), errors='coerce')
            coords[1] = pd.to_numeric(coords[1].str.strip(), errors='coerce')
            print(f"     Longitude range: {coords[0].min():.6f} to {coords[0].max():.6f}")
            print(f"     Latitude range: {coords[1].min():.6f} to {coords[1].max():.6f}")
            print(f"     Valid coords: {coords[0].notna().all() and coords[1].notna().all()}")
    
    # 10. Duplicate check (sample-based for large datasets)
    print("\n10. DUPLICATE ROWS:")
    if len(df) > 1000000:
        print("    Skipping full duplicate check (dataset too large), checking sample...")
        sample = df.sample(n=100000, random_state=42)
        print(f"    Sample duplicates: {sample.duplicated().sum()}")
    else:
        print(f"    Total duplicates: {df.duplicated().sum()}")
    
    return df


def validate_timestamps(df):
    """Validate timestamps and durations."""
    print("\n11. TIMESTAMP CONSTRUCTION & VALIDATION:")
    # Use sample for large datasets to avoid memory issues
    if len(df) > 1000000:
        sample_df = df.sample(n=1000000, random_state=42)
        print(f"   Using 1M random sample for timestamp validation...")
    else:
        sample_df = df
    
    sample_df['start_dt'] = pd.to_datetime(
        sample_df['EventStartDate'] + ' ' + sample_df['EventStartTime'],
        format='%d/%m/%Y %H:%M:%S', errors='coerce'
    )
    sample_df['end_dt'] = pd.to_datetime(
        sample_df['EventEndDate'] + ' ' + sample_df['EventEndTime'],
        format='%d/%m/%Y %H:%M:%S', errors='coerce'
    )

    print(f"   Valid start timestamps: {sample_df['start_dt'].notna().sum()}")
    print(f"   Valid end timestamps: {sample_df['end_dt'].notna().sum()}")
    print(f"   Date range: {sample_df['start_dt'].min()} to {sample_df['start_dt'].max()}")

    # Calculated duration
    sample_df['calc_duration'] = sample_df['end_dt'] - sample_df['start_dt']
    print(f"   Calculated duration stats (seconds):")
    dur_secs = sample_df['calc_duration'].dt.total_seconds()
    print(dur_secs.describe())

    # Midnight crossings
    midnight_cross = (sample_df['calc_duration'] < pd.Timedelta(0)).sum()
    print(f"   Midnight crossings (end < start): {midnight_cross}")

    # Multi-day events - check on full dataset but only count
    multi_day = (df['EventStartDate'] != df['EventEndDate']).sum()
    print(f"   Multi-day events (different start/end dates): {multi_day}")
    if multi_day > 0:
        multi = df[df['EventStartDate'] != df['EventEndDate']]
        print(f"   Example multi-day events:")
        print(multi[['EventStartDate','EventStartTime','EventEndDate','EventEndTime']].head())

    # Duration validation
    print("\n12. DURATION VALIDATION (TotalDuration vs Calculated):")
    sample_df['total_duration_td'] = pd.to_timedelta(sample_df['TotalDuration'], errors='coerce')
    sample_df['duration_diff_sec'] = (sample_df['calc_duration'] - sample_df['total_duration_td']).dt.total_seconds()
    print(f"   Duration difference stats (seconds):")
    print(sample_df['duration_diff_sec'].describe())
    large_diff = (sample_df['duration_diff_sec'].abs() > 60).sum()
    print(f"   Events with >60s discrepancy: {large_diff}")

    return df


def validate_coordinates(df):
    """Validate coordinates and compute displacement."""
    print("\n13. COORDINATE VALIDATION:")
    # Use sample for large datasets
    if len(df) > 1000000:
        sample_df = df.sample(n=1000000, random_state=42)
        print(f"   Using 1M random sample for coordinate validation...")
    else:
        sample_df = df
    
    for col in ['StartLongLat', 'EndLongLat']:
        valid = sample_df[col].dropna()
        coords = valid.str.split(',', expand=True)
        coords[0] = pd.to_numeric(coords[0].str.strip(), errors='coerce')
        coords[1] = pd.to_numeric(coords[1].str.strip(), errors='coerce')

        # Check ranges
        lon_invalid = ((coords[0] < -180) | (coords[0] > 180)).sum()
        lat_invalid = ((coords[1] < -90) | (coords[1] > 90)).sum()
        print(f"   {col}: {lon_invalid} invalid longitude, {lat_invalid} invalid latitude")

    # Compare start and end coordinates for same rows
    both_valid = sample_df.dropna(subset=['StartLongLat', 'EndLongLat'])
    if len(both_valid) > 0:
        start_c = both_valid['StartLongLat'].str.split(',', expand=True)
        start_c[0] = pd.to_numeric(start_c[0].str.strip(), errors='coerce')
        start_c[1] = pd.to_numeric(start_c[1].str.strip(), errors='coerce')
        end_c = both_valid['EndLongLat'].str.split(',', expand=True)
        end_c[0] = pd.to_numeric(end_c[0].str.strip(), errors='coerce')
        end_c[1] = pd.to_numeric(end_c[1].str.strip(), errors='coerce')

        identical = ((start_c[0] == end_c[0]) & (start_c[1] == end_c[1])).sum()
        print(f"   Events with identical start/end coordinates: {identical}")

        # Haversine distance for displacement (sample for large datasets)
        from math import radians, sin, cos, sqrt, atan2
        def haversine(lat1, lon1, lat2, lon2):
            R = 6371  # Earth radius in km
            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * atan2(sqrt(a), sqrt(1-a))
            return R * c

        valid_both = start_c[0].notna() & start_c[1].notna() & end_c[0].notna() & end_c[1].notna()
        valid_indices = both_valid[valid_both].index
        
        if len(valid_indices) > 0:
            # Sample for large datasets
            if len(valid_indices) > 100000:
                sample_indices = np.random.choice(valid_indices, size=100000, replace=False)
            else:
                sample_indices = valid_indices
            
            distances = []
            for idx in sample_indices:
                d = haversine(
                    start_c.loc[idx, 1], start_c.loc[idx, 0],
                    end_c.loc[idx, 1], end_c.loc[idx, 0]
                )
                distances.append(d)
            distances = pd.Series(distances)
            print(f"   Displacement distance stats (km) - {'sample' if len(valid_indices) > 100000 else 'full'}:")
            print(distances.describe())
            print(f"   Stationary (< 0.1 km): {(distances < 0.1).sum()}")
            print(f"   Moving (> 1 km): {(distances > 1).sum()}")
            print(f"   Long distance (> 10 km): {(distances > 10).sum()}")

    return df


def temporal_distributions(df):
    """Analyze temporal distributions."""
    # Create timestamps for full dataset (only for temporal analysis)
    print("\n14. MONTHLY DISTRIBUTION:")
    df['start_dt'] = pd.to_datetime(
        df['EventStartDate'] + ' ' + df['EventStartTime'],
        format='%d/%m/%Y %H:%M:%S', errors='coerce'
    )
    monthly = df.groupby(df['start_dt'].dt.to_period('M')).size()
    print(monthly)

    print("\n15. HOURLY DISTRIBUTION:")
    hourly = df.groupby(df['start_dt'].dt.hour).size()
    print(hourly)

    print("\n16. DAY OF WEEK DISTRIBUTION:")
    dow = df.groupby(df['start_dt'].dt.dayofweek).size()
    dow.index = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    print(dow)


def main():
    print("Starting GSM Challenge data exploration...")
    df = load_all_data()
    if not df.empty:
        df = explore_data(df)
        df = validate_timestamps(df)
        df = validate_coordinates(df)
        temporal_distributions(df)
        print("\n" + "="*60)
        print("EXPLORATION COMPLETE")
        print("="*60)
    else:
        print("No data loaded!")


if __name__ == '__main__':
    main()