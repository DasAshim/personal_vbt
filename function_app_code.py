import pandas as pd
from datetime import datetime, timedelta
import numpy as np


def optimize_cargo_containers(csv_file_path, db_connection=None, prio_index_id=1):
    """
    Optimize cargo shipments into containers based on priority index rules.

    Parameters:
    csv_file_path (str): Path to the input CSV file
    db_connection: Database connection object (optional, will use mock data if None)
    prio_index_id (int): Priority index ID to fetch from database

    Returns:
    pandas.DataFrame: Optimized container assignment data
    """

    # Read the input CSV file
    df = pd.read_csv(csv_file_path)

    # Clean up column names (remove extra spaces)
    df.columns = df.columns.str.strip()

    # Basic data cleaning
    # Convert RCV/PUG to datetime if needed
    if 'RCV/PUG' in df.columns:
        df['RCV/PUG'] = pd.to_datetime(df['RCV/PUG'], format='%d/%m/%Y', errors='coerce')

    # Clean up text columns
    text_columns = ['CUSTOMER', 'SUPPLIER', 'POL', 'Destsite']
    for col in text_columns:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # Handle numeric columns
    numeric_columns = ['VOLUME', 'Qty']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Remove duplicate rows
    df = df.drop_duplicates()

    # Get priority index configuration from database
    prio_config = get_priority_index_config(db_connection, prio_index_id)

    # Apply container optimization
    optimized_df = apply_container_optimization(df, prio_config)

    return optimized_df


def get_priority_index_config(db_connection, prio_index_id):
    """
    Get priority index configuration from database.

    Parameters:
    db_connection: Database connection object
    prio_index_id (int): Priority index ID

    Returns:
    dict: Priority index configuration
    """

    # Mock data for demonstration - replace with actual DB query
    # In real implementation:
    # query = "SELECT * FROM priority_index WHERE index = ?"
    # result = db_connection.execute(query, [prio_index_id]).fetchone()

    mock_config = {
        'index': 1,
        'container_types': [
            {'name': '40HC', 'min_threshold': 54.8, 'max_threshold': 62.0},
            {'name': '40DRY', 'min_threshold': 44.8, 'max_threshold': 54.8},
            {'name': '20DRY', 'min_threshold': 19.9, 'max_threshold': 23.0},
            {'name': 'LCL', 'min_threshold': 0.0, 'max_threshold': 19.9}
        ],
        'grouping_rule': 'POL+CUSTOMER+VOL'  # Group by POL, CUSTOMER, and optimize by volume
    }

    return mock_config


def apply_container_optimization(df, prio_config):
    """
    Apply container optimization logic based on priority index configuration.

    Parameters:
    df (pandas.DataFrame): Input shipment data
    prio_config (dict): Priority index configuration

    Returns:
    pandas.DataFrame: Optimized container assignment
    """

    # Group shipments based on the rule (POL + CUSTOMER)
    df['group_key'] = df['POL'] + '_' + df['CUSTOMER']

    # Sort by volume descending for optimal packing
    df = df.sort_values(['group_key', 'VOLUME'], ascending=[True, False])

    results = []
    bucket_counter = 1

    # Process each group
    for group_key, group_df in df.groupby('group_key'):
        pol, customer = group_key.split('_', 1)

        # Assign containers to shipments in this group
        container_assignments = assign_containers_to_group(
            group_df, prio_config['container_types'], bucket_counter
        )

        # Update bucket counter for next group
        if container_assignments:
            max_bucket = max([ca['bucket'] for ca in container_assignments])
            bucket_counter = max_bucket + 1

        results.extend(container_assignments)

    # Convert results to DataFrame in the target format
    output_df = create_output_dataframe(results)

    return output_df


def assign_containers_to_group(group_df, container_types, start_bucket):
    """
    Assign containers to a group of shipments.

    Parameters:
    group_df (pandas.DataFrame): Group of shipments
    container_types (list): Available container types with thresholds
    start_bucket (int): Starting bucket number for this group

    Returns:
    list: Container assignments
    """

    assignments = []
    current_bucket = start_bucket
    current_container_volume = 0
    current_container_shipments = []
    current_container_type = None
    container_counter = 1

    for _, shipment in group_df.iterrows():
        volume = shipment['VOLUME']

        # Determine best container type for this volume
        best_container = get_best_container_type(volume, container_types)

        # Check if we can add this shipment to current container
        if (current_container_type == best_container['name'] and
                current_container_volume + volume <= best_container['max_threshold']):

            # Add to current container
            current_container_volume += volume
            current_container_shipments.append(shipment)

        else:
            # Finalize current container if it has shipments
            if current_container_shipments:
                assignments.extend(finalize_container(
                    current_container_shipments, current_container_type,
                    current_bucket, container_counter, current_container_volume
                ))
                container_counter += 1
                current_bucket += 1

            # Start new container
            current_container_type = best_container['name']
            current_container_volume = volume
            current_container_shipments = [shipment]

    # Finalize the last container
    if current_container_shipments:
        assignments.extend(finalize_container(
            current_container_shipments, current_container_type,
            current_bucket, container_counter, current_container_volume
        ))

    return assignments


def get_best_container_type(volume, container_types):
    """
    Get the best container type for a given volume.

    Parameters:
    volume (float): Shipment volume
    container_types (list): Available container types

    Returns:
    dict: Best container type
    """

    # Find the smallest container that can fit the volume
    for container in container_types:
        if volume <= container['max_threshold']:
            return container

    # If no container can fit, return the largest one
    return container_types[0]


def finalize_container(shipments, container_type, bucket, container_num, total_volume):
    """
    Finalize container assignment for a group of shipments.

    Parameters:
    shipments (list): List of shipments in the container
    container_type (str): Container type
    bucket (int): Bucket number
    container_num (int): Container number
    total_volume (float): Total volume in container

    Returns:
    list: Finalized assignments
    """

    assignments = []
    container_ref = f"CONT_{container_num:03d}_{container_type}"
    total_qty = sum([s['Qty'] for s in shipments])

    # Get container thresholds
    container_types = [
        {'name': '40HC', 'min_threshold': 54.8, 'max_threshold': 62.0},
        {'name': '40DRY', 'min_threshold': 44.8, 'max_threshold': 54.8},
        {'name': '20DRY', 'min_threshold': 19.9, 'max_threshold': 23.0},
        {'name': 'LCL', 'min_threshold': 0.0, 'max_threshold': 19.9}
    ]

    container_info = next((ct for ct in container_types if ct['name'] == container_type), None)

    for shipment in shipments:
        # Calculate ship date (PUG + 5 days)
        pug_date = shipment['RCV/PUG']
        ship_date = pug_date + timedelta(days=5) if pd.notna(pug_date) else None

        assignment = {
            'Customer': shipment['CUSTOMER'],
            'Shipment': shipment['SHIPMENT'],
            'Optimized Container Ref': container_ref,
            'Cont. Type': container_type,
            'Min. Threshold': container_info['min_threshold'] if container_info else 0,
            'Max. Threshold': container_info['max_threshold'] if container_info else 0,
            'Total CBM': total_volume,
            'CBM': shipment['VOLUME'],
            'POL': shipment['POL'],
            'Destination': shipment['Destsite'],
            'PUG Date': pug_date.strftime('%d/%m/%Y') if pd.notna(pug_date) else '',
            'Ship Date (PUG+5)': ship_date.strftime('%d/%m/%Y') if ship_date else '',
            'Qty': shipment['Qty'],
            'Total Qty': total_qty,
            'bucket': bucket
        }

        assignments.append(assignment)

    return assignments


def create_output_dataframe(assignments):
    """
    Create output dataframe in the required format.

    Parameters:
    assignments (list): List of container assignments

    Returns:
    pandas.DataFrame: Output dataframe
    """

    if not assignments:
        return pd.DataFrame()

    # Create DataFrame from assignments
    df = pd.DataFrame(assignments)

    # Remove the bucket column as it's not needed in output
    df = df.drop('bucket', axis=1)

    # Reorder columns to match the output format
    column_order = [
        'Customer', 'Shipment', 'Optimized Container Ref', 'Cont. Type',
        'Min. Threshold', 'Max. Threshold', 'Total CBM', 'CBM',
        'POL', 'Destination', 'PUG Date', 'Ship Date (PUG+5)', 'Qty', 'Total Qty'
    ]

    # Add empty columns for the remaining columns in output format
    for i in range(8):  # Add 8 empty columns as shown in the output
        df[f''] = ''

    return df[column_order + [''] * 8]


# Example usage:
if __name__ == "__main__":
    # Load and optimize the cargo data
    optimized_df = optimize_cargo_containers('cargo_opt_input.csv')

    # Display basic info
    print(f"Optimized {len(optimized_df)} shipment records into containers")
    print("\nContainer Summary:")
    container_summary = optimized_df.groupby(['Optimized Container Ref', 'Cont. Type']).agg({
        'Total CBM': 'first',
        'Total Qty': 'first',
        'Customer': 'first',
        'POL': 'first'
    }).reset_index()
    print(container_summary)

    # Save to output file
    optimized_df.to_csv('cargo_opt_output_generated.csv', index=False)
    print("\nOutput saved to cargo_opt_output_generated.csv")

    # Show first few rows
    print("\nFirst few rows of optimized data:")
    print(optimized_df.head(10))