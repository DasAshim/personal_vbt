import pandas as pd
from datetime import datetime, timedelta
import numpy as np


def optimize_cargo_containers(csv_file_path, db_connection=None):
    """
    Optimize cargo shipments into containers using cascading priority index system.

    Parameters:
    csv_file_path (str): Path to the input CSV file
    db_connection: Database connection object (optional, will use mock data if None)

    Returns:
    pandas.DataFrame: Optimized container assignment data
    """

    # Read and clean input data
    df = load_and_clean_data(csv_file_path)

    # Get all priority indices from database (ordered by index)
    priority_indices = get_all_priority_indices(db_connection)

    # Apply cascading container optimization
    optimized_df = apply_cascading_optimization(df, priority_indices)

    return optimized_df


def load_and_clean_data(csv_file_path):
    """
    Load and clean the input CSV data.
    """
    # Read the CSV file
    df = pd.read_csv(csv_file_path)

    # Clean up column names (remove extra spaces)
    df.columns = df.columns.str.strip()

    # Convert RCV/PUG to datetime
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

    # Add processed flag to track which shipments are packed
    df['is_packed'] = False

    print(f"Loaded and cleaned {len(df)} shipment records")
    return df


def get_all_priority_indices(db_connection):
    """
    Get all priority indices from database ordered by index number.

    Parameters:
    db_connection: Database connection object

    Returns:
    list: List of priority index configurations
    """

    # Mock data for demonstration - replace with actual DB query
    # In real implementation:
    # query = "SELECT * FROM priority_index ORDER BY index"
    # results = db_connection.execute(query).fetchall()

    mock_priority_indices = [
        {
            'index': 1,
            'container_type': '40FT',
            'min_threshold': 50.0,
            'max_threshold': 67.0,
            'grouping_rule': 'POL+CUSTOMER+DESTINATION',
            'description': 'Standard 40ft container grouped by POL+CUSTOMER+DESTINATION'
        },
        {
            'index': 2,
            'container_type': '40HC',
            'min_threshold': 54.8,
            'max_threshold': 76.0,
            'grouping_rule': 'POL+DESTINATION',
            'description': '40ft High Cube container grouped by POL+DESTINATION'
        },
        {
            'index': 3,
            'container_type': '40DRY',
            'min_threshold': 44.8,
            'max_threshold': 54.8,
            'grouping_rule': 'POL+CUSTOMER',
            'description': '40ft Dry container grouped by POL+CUSTOMER'
        },
        {
            'index': 4,
            'container_type': '20DRY',
            'min_threshold': 19.9,
            'max_threshold': 23.0,
            'grouping_rule': 'POL',
            'description': '20ft Dry container grouped by POL only'
        },
        {
            'index': 5,
            'container_type': 'LCL',
            'min_threshold': 0.0,
            'max_threshold': 19.9,
            'grouping_rule': 'CUSTOMER',
            'description': 'Less than Container Load grouped by CUSTOMER'
        }
    ]

    print(f"Retrieved {len(mock_priority_indices)} priority index configurations")
    return mock_priority_indices


def apply_cascading_optimization(df, priority_indices):
    """
    Apply cascading optimization using multiple priority indices.

    Parameters:
    df (pandas.DataFrame): Input shipment data
    priority_indices (list): List of priority index configurations

    Returns:
    pandas.DataFrame: Final optimized assignments
    """

    all_assignments = []
    container_counter = 1
    unpacked_shipments = df.copy()

    print("\n=== Starting Cascading Container Optimization ===")

    # Process each priority index in order
    for prio_index in priority_indices:
        print(f"\n--- Processing Priority Index {prio_index['index']}: {prio_index['container_type']} ---")
        print(f"Rule: {prio_index['grouping_rule']}")
        print(f"Threshold: {prio_index['min_threshold']} - {prio_index['max_threshold']} CBM")

        # Get only unpacked shipments
        remaining_shipments = unpacked_shipments[~unpacked_shipments['is_packed']].copy()

        if len(remaining_shipments) == 0:
            print("No remaining shipments to process")
            break

        print(f"Remaining shipments to process: {len(remaining_shipments)}")

        # Apply this priority index
        assignments, container_counter, packed_shipment_ids = process_priority_index(
            remaining_shipments, prio_index, container_counter
        )

        # Mark processed shipments as packed
        unpacked_shipments.loc[unpacked_shipments['SHIPMENT'].isin(packed_shipment_ids), 'is_packed'] = True

        # Add assignments to master list
        all_assignments.extend(assignments)

        print(f"Packed {len(packed_shipment_ids)} shipments in this round")
        print(f"Created {len(set([a['Optimized Container Ref'] for a in assignments]))} containers")

    # Check for any remaining unpacked shipments
    final_unpacked = unpacked_shipments[~unpacked_shipments['is_packed']]
    if len(final_unpacked) > 0:
        print(f"\nWarning: {len(final_unpacked)} shipments could not be packed:")
        for _, shipment in final_unpacked.iterrows():
            print(f"  - {shipment['SHIPMENT']}: {shipment['VOLUME']} CBM")

    print(f"\n=== Optimization Complete ===")
    print(f"Total assignments created: {len(all_assignments)}")

    # Convert to output format
    output_df = create_output_dataframe(all_assignments)
    return output_df


def process_priority_index(shipments_df, prio_index, start_container_counter):
    """
    Process shipments using a specific priority index configuration.

    Parameters:
    shipments_df (pandas.DataFrame): Remaining shipments to process
    prio_index (dict): Priority index configuration
    start_container_counter (int): Starting container number

    Returns:
    tuple: (assignments, next_container_counter, packed_shipment_ids)
    """

    # Create grouping key based on the rule
    grouping_key = create_grouping_key(shipments_df, prio_index['grouping_rule'])
    shipments_df['group_key'] = grouping_key

    # Sort by group and volume (descending for optimal packing)
    shipments_df = shipments_df.sort_values(['group_key', 'VOLUME'], ascending=[True, False])

    assignments = []
    container_counter = start_container_counter
    packed_shipment_ids = []

    # Process each group
    for group_key, group_df in shipments_df.groupby('group_key'):
        print(f"  Processing group: {group_key} ({len(group_df)} shipments)")

        # Try to pack shipments in this group using current container type
        group_assignments, container_counter, group_packed_ids = pack_group_in_containers(
            group_df, prio_index, container_counter
        )

        assignments.extend(group_assignments)
        packed_shipment_ids.extend(group_packed_ids)

    return assignments, container_counter, packed_shipment_ids


def create_grouping_key(df, grouping_rule):
    """
    Create grouping key based on the specified rule.

    Parameters:
    df (pandas.DataFrame): Shipments dataframe
    grouping_rule (str): Grouping rule (e.g., 'POL+CUSTOMER+DESTINATION')

    Returns:
    pandas.Series: Grouping keys
    """

    # Parse the grouping rule
    fields = grouping_rule.split('+')

    # Map rule fields to actual column names
    field_mapping = {
        'POL': 'POL',
        'CUSTOMER': 'CUSTOMER',
        'DESTINATION': 'Destsite',
        'SUPPLIER': 'SUPPLIER'
    }

    # Create grouping key by concatenating specified fields
    key_parts = []
    for field in fields:
        if field in field_mapping and field_mapping[field] in df.columns:
            key_parts.append(df[field_mapping[field]].astype(str))
        else:
            print(f"Warning: Field {field} not found, skipping...")

    if key_parts:
        return key_parts[0].str.cat(key_parts[1:], sep='_') if len(key_parts) > 1 else key_parts[0]
    else:
        return pd.Series(['DEFAULT'] * len(df), index=df.index)


def pack_group_in_containers(group_df, prio_index, start_container_counter):
    """
    Pack a group of shipments into containers of specified type.

    Parameters:
    group_df (pandas.DataFrame): Group of shipments
    prio_index (dict): Priority index configuration
    start_container_counter (int): Starting container number

    Returns:
    tuple: (assignments, next_container_counter, packed_shipment_ids)
    """

    assignments = []
    container_counter = start_container_counter
    packed_shipment_ids = []

    # Initialize current container
    current_container_volume = 0
    current_container_shipments = []

    for _, shipment in group_df.iterrows():
        volume = shipment['VOLUME']

        # Check if shipment fits in current container
        if can_fit_in_container(volume, current_container_volume, prio_index):
            # Add to current container
            current_container_volume += volume
            current_container_shipments.append(shipment)
        else:
            # Finalize current container if it has shipments
            if current_container_shipments:
                container_assignments = finalize_container_with_priority(
                    current_container_shipments, prio_index, container_counter, current_container_volume
                )
                assignments.extend(container_assignments)
                packed_shipment_ids.extend([s['SHIPMENT'] for s in current_container_shipments])
                container_counter += 1

            # Check if current shipment can fit in a new container
            if can_fit_in_container(volume, 0, prio_index):
                # Start new container with current shipment
                current_container_volume = volume
                current_container_shipments = [shipment]
            else:
                # Shipment is too big for this container type, skip it
                print(
                    f"    Shipment {shipment['SHIPMENT']} ({volume} CBM) too large for {prio_index['container_type']}")
                continue

    # Finalize the last container
    if current_container_shipments:
        container_assignments = finalize_container_with_priority(
            current_container_shipments, prio_index, container_counter, current_container_volume
        )
        assignments.extend(container_assignments)
        packed_shipment_ids.extend([s['SHIPMENT'] for s in current_container_shipments])
        container_counter += 1

    return assignments, container_counter, packed_shipment_ids


def can_fit_in_container(shipment_volume, current_container_volume, prio_index):
    """
    Check if a shipment can fit in the container.

    Parameters:
    shipment_volume (float): Volume of the shipment
    current_container_volume (float): Current volume in container
    prio_index (dict): Priority index configuration

    Returns:
    bool: True if shipment fits, False otherwise
    """

    new_total_volume = current_container_volume + shipment_volume

    # Check if it fits within container limits
    if new_total_volume <= prio_index['max_threshold']:
        # Also check if it meets minimum threshold when it's the first/only shipment
        if current_container_volume == 0:
            return shipment_volume >= prio_index['min_threshold']
        return True

    return False


def finalize_container_with_priority(shipments, prio_index, container_num, total_volume):
    """
    Finalize container assignment using priority index information.

    Parameters:
    shipments (list): List of shipments in the container
    prio_index (dict): Priority index configuration
    container_num (int): Container number
    total_volume (float): Total volume in container

    Returns:
    list: Finalized assignments
    """

    assignments = []
    container_ref = f"CONT_{container_num:03d}_{prio_index['container_type']}"
    total_qty = sum([s['Qty'] for s in shipments])

    for shipment in shipments:
        # Calculate ship date (PUG + 5 days)
        pug_date = shipment['RCV/PUG']
        ship_date = pug_date + timedelta(days=5) if pd.notna(pug_date) else None

        assignment = {
            'Customer': shipment['CUSTOMER'],
            'Shipment': shipment['SHIPMENT'],
            'Optimized Container Ref': container_ref,
            'Cont. Type': prio_index['container_type'],
            'Min. Threshold': prio_index['min_threshold'],
            'Max. Threshold': prio_index['max_threshold'],
            'Total CBM': total_volume,
            'CBM': shipment['VOLUME'],
            'POL': shipment['POL'],
            'Destination': shipment['Destsite'],
            'PUG Date': pug_date.strftime('%d/%m/%Y') if pd.notna(pug_date) else '',
            'Ship Date (PUG+5)': ship_date.strftime('%d/%m/%Y') if ship_date else '',
            'Qty': shipment['Qty'],
            'Total Qty': total_qty,
            'Priority Index': prio_index['index'],
            'Grouping Rule': prio_index['grouping_rule']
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

    # Remove internal columns
    internal_cols = ['Priority Index', 'Grouping Rule']
    df = df.drop([col for col in internal_cols if col in df.columns], axis=1)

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


# Example usage and testing
if __name__ == "__main__":
    # Load and optimize the cargo data
    optimized_df = optimize_cargo_containers('cargo_opt_input.csv')

    # Display optimization summary
    print(f"\n=== FINAL RESULTS ===")
    print(f"Total optimized records: {len(optimized_df)}")

    # Container type summary
    print(f"\nContainer Summary by Type:")
    container_summary = optimized_df.groupby('Cont. Type').agg({
        'Optimized Container Ref': 'nunique',
        'Total CBM': 'sum',
        'Total Qty': 'sum'
    }).rename(columns={'Optimized Container Ref': 'Container Count'})
    print(container_summary)

    # Detailed container information
    print(f"\nDetailed Container Information:")
    container_details = optimized_df.groupby(['Optimized Container Ref', 'Cont. Type']).agg({
        'Total CBM': 'first',
        'Total Qty': 'first',
        'Customer': lambda x: ', '.join(x.unique()),
        'POL': 'first',
        'Destination': 'first'
    }).reset_index()
    print(container_details)

    # Save to output file
    optimized_df.to_csv('cargo_opt_output_cascading.csv', index=False)
    print(f"\nOutput saved to cargo_opt_output_cascading.csv")

    # Show first few rows
    print(f"\nFirst 10 rows of optimized data:")
    print(optimized_df.head(10).to_string(index=False))