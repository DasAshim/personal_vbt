from io import BytesIO

import filetype
import base64
import mimetypes
import os
import time
import uuid
from datetime import datetime, timezone, timedelta

import pandas as pd
from django.conf import settings
from decouple import config
from django.http import HttpResponse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.generics import GenericAPIView, CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from acl.models import UserRole
from acl.privilege import CozentusPermission
from acl.models import UserRole
from django.db import connection
from drf_spectacular.utils import extend_schema

from vendor_booking_tool.utility import apply_date_time_range_filters
from shipment_management.azure_storage import AzureBlobStorage
from shipment_management.models import File, InputFile, OutputFile, ShipmentOrder
from shipment_management.serializers import FileInsertSerializer, InputFileListSerializer, ShipmentReadSerializer, ShipmentFilterSerializer, ShipmentOrderInputSerializer

import os
import uuid
import mimetypes
import filetype
import pandas as pd
from datetime import datetime, timezone, timedelta
import numpy as np
from io import BytesIO

from django.http import HttpResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.views import APIView

from shipment_management.utility import get_custom_folder_path, ShipmentStatusEnum

from django.contrib.auth import get_user_model
from django.core.paginator import Paginator

from django.db.models import Count
from master_data_management.models import UserCompany, StatusTransitionRole, StatusTransition
from django.db.models import Q

User = get_user_model()

# class CargoOptimizationAPI(GenericAPIView):
#     """
#     Cargo Container Optimization API - Upload Excel file and get optimized container assignments
#     """
#     is_application_privilege = True
#     parser_classes = (FormParser, MultiPartParser)
#     serializer_class = FileInsertSerializer
#
#     @extend_schema(request=FileInsertSerializer)
#     def post(self, request):
#         serializer = FileInsertSerializer(data=request.data)
#         serializer.is_valid(raise_exception=True)
#         data = serializer.data
#         try:
#             uploaded_file = request.FILES.get("file")
#             if not uploaded_file:
#                 return Response({'error': 'No file provided'}, status=status.HTTP_400_BAD_REQUEST)
#
#             file_name = uploaded_file.name
#             file_size_mb = int(uploaded_file.size)
#
#             # Validate file extension
#             file_extension, file_bytes, updated_file_name = self._validate_file(uploaded_file, file_size_mb)
#
#             # Check if it's an Excel file
#             if file_extension not in ['xlsx', 'xls', 'csv']:
#                 return Response({'error': 'Only Excel (.xlsx, .xls) and CSV files are supported'},
#                                 status=status.HTTP_400_BAD_REQUEST)
#
#             # Validate file structure and data types before processing
#             validation_result = self._validate_file_structure(file_bytes, file_extension)
#             if not validation_result['is_valid']:
#                 return Response({
#                     'error': 'File validation failed',
#                     'message': validation_result['message'],
#                     'details': validation_result['details']
#                 }, status=status.HTTP_400_BAD_REQUEST)
#
#             # Generate blob path and file name
#             new_file_name = self._generate_file_name(file_extension)
#             blob_name = f"{new_file_name}".strip("/")
#
#             # Upload file to Azure
#             azure_storage = AzureBlobStorage()
#             azure_storage.upload_file(file_content=file_bytes, blob_name=blob_name)
#
#             # Process the cargo optimization
#             optimized_data, unpacked_data, summary = self._process_cargo_optimization(file_bytes, file_extension)
#
#             # Generate output file
#             output_file = self._generate_output_file(optimized_data, unpacked_data)
#             output_file_name = f'cargo_optimization_output_{datetime.now().strftime("%Y%m%d_%H%M")}.xlsx'
#
#             # add the File in to DB.
#             file_payload = {
#                 "original_file_name": file_name,
#                 "new_file_name": new_file_name,
#                 "file_size": file_size_mb,
#                 "container_name": config("AZURE_CONTAINER"),
#                 "storage_type": config("STORAGE_TYPE", "HOT"),
#                 "file_path": blob_name,
#                 "output_file_name": output_file_name,
#                 "created_by": request.user.id
#             }
#             file_record = File.objects.create(**file_payload)
#
#             # Save input Excel data to InputFile table
#             input_records_created = self._save_input_data_to_db(file_bytes, file_extension, file_record)
#
#             # Save optimization output data to OutputFile table
#             output_records_created = self._save_output_data_to_db(optimized_data, file_record)
#
#             # Generate optimization statistics
#             optimization_stats = self._get_optimization_stats(optimized_data, unpacked_data)
#
#             # Create response with file download and add file details in headers
#             response = HttpResponse(
#                 output_file,
#                 content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
#             )
#             response['Content-Disposition'] = f'attachment; filename={output_file_name}'
#
#             return response
#
#         except ValueError as ve:
#             return Response({'error': "Processing failed", "message": str(ve)},
#                             status=status.HTTP_400_BAD_REQUEST)
#         except Exception as e:
#             return Response({'error': str(e), "message": "Processing failed"},
#                             status=status.HTTP_400_BAD_REQUEST)
#
#     def _save_output_data_to_db(self, optimized_data, file_record):
#         """
#         Save optimization results to OutputFile table.
#
#         Args:
#             optimized_data: DataFrame containing optimization results
#             file_record: File model instance
#
#         Returns:
#             int: Number of records created
#         """
#         try:
#             if optimized_data.empty:
#                 return 0
#
#             # Create OutputFile records in bulk
#             output_file_records = []
#             for _, row in optimized_data.iterrows():
#                 output_record = OutputFile(
#                     file_id=file_record,
#                     container_ref=self._safe_get_string_value(row, 'Optimized Container Ref'),
#                     container_type=self._safe_get_string_value(row, 'Cont. Type'),
#                     shipment=self._safe_get_string_value(row, 'Shipment'),
#                     customer=self._safe_get_string_value(row, 'Customer'),
#                     supplier=self._safe_get_string_value(row, 'Supplier', ''),
#                     # Not in current output but keeping for model compatibility
#                     cbm=self._safe_get_float_value(row, 'CBM'),
#                     total_cbm=self._safe_get_float_value(row, 'Total CBM'),
#                     qty=self._safe_get_float_value(row, 'Qty'),
#                     total_qty=self._safe_get_float_value(row, 'Total Qty'),
#                     pol=self._safe_get_string_value(row, 'POL'),
#                     pod=self._safe_get_string_value(row, 'Destination'),
#                     min_threshold=self._safe_get_int_value(row, 'Min. Threshold'),
#                     max_threshold=self._safe_get_int_value(row, 'Max. Threshold'),
#                     created_by=file_record.created_by
#                 )
#                 output_file_records.append(output_record)
#
#             # Bulk create records for better performance
#             OutputFile.objects.bulk_create(output_file_records, batch_size=1000)
#
#             return len(output_file_records)
#
#         except Exception as e:
#             # Log the error but don't fail the main process
#             print(f"Error saving output data to database: {str(e)}")
#             return 0
#
#     def _safe_get_string_value(self, row, column_name, default_value=''):
#         """Safely get string value from DataFrame row with length limit."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value) or str(value).strip() == 'nan':
#                     return default_value
#                 # Limit string length based on model field max_length
#                 max_lengths = {
#                     'Optimized Container Ref': 250,
#                     'Cont. Type': 50,
#                     'Shipment': 100,
#                     'Customer': 100,
#                     'Supplier': 100,
#                     'POL': 100,
#                     'Destination': 100
#                 }
#                 max_length = max_lengths.get(column_name, 100)
#                 return str(value).strip()[:max_length]
#             return default_value
#         except:
#             return default_value
#
#     def _safe_get_float_value(self, row, column_name, default_value=None):
#         """Safely get float value from DataFrame row."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value):
#                     return default_value
#                 return float(value)
#             return default_value
#         except:
#             return default_value
#
#     def _safe_get_int_value(self, row, column_name, default_value=None):
#         """Safely get integer value from DataFrame row."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value):
#                     return default_value
#                 return int(float(value))  # Convert to float first to handle decimal strings
#             return default_value
#         except:
#             return default_value
#
#     def _save_input_data_to_db(self, file_bytes, file_extension, file_record):
#         """
#         Save input Excel/CSV data to InputFile table.
#
#         Args:
#             file_bytes: Raw file content
#             file_extension: File extension (xlsx, xls, csv)
#             file_record: File model instance
#
#         Returns:
#             int: Number of records created
#         """
#         try:
#             # Read the file into a DataFrame
#             if file_extension == 'csv':
#                 df = pd.read_csv(BytesIO(file_bytes))
#             else:
#                 df = pd.read_excel(BytesIO(file_bytes))
#
#             # Clean and prepare the data (similar to _load_and_clean_data but for DB saving)
#             df = self._prepare_input_data_for_db(df)
#
#             # Create InputFile records in bulk
#             input_file_records = []
#             for _, row in df.iterrows():
#                 # Map DataFrame columns to InputFile model fields
#                 input_record = InputFile(
#                     file_id=file_record,
#                     shipment=self._safe_get_value(row, 'SHIPMENT'),
#                     customer=self._safe_get_value(row, 'CUSTOMER'),
#                     supplier=self._safe_get_value(row, 'SUPPLIER'),
#                     volume=self._safe_get_numeric_value(row, 'VOLUME'),
#                     quantity=self._safe_get_numeric_value(row, 'Qty'),
#                     pol=self._safe_get_value(row, 'POL'),
#                     pod=self._safe_get_value(row, 'Destsite'),  # Assuming POD maps to Destsite
#                     date=self._safe_get_date_value(row, 'RCV/PUG'),
#                     created_by=file_record.created_by
#                 )
#                 input_file_records.append(input_record)
#
#             # Bulk create records for better performance
#             InputFile.objects.bulk_create(input_file_records, batch_size=1000)
#
#             return len(input_file_records)
#
#         except Exception as e:
#             # Log the error but don't fail the main process
#             print(f"Error saving input data to database: {str(e)}")
#             return 0
#
#     def _prepare_input_data_for_db(self, df):
#         """Prepare input data for database insertion."""
#         # Clean up column names (remove extra spaces)
#         df.columns = df.columns.str.strip()
#
#         # Convert RCV/PUG to datetime
#         if 'RCV/PUG' in df.columns:
#             df['RCV/PUG'] = pd.to_datetime(df['RCV/PUG'], format='%d/%m/%Y', errors='coerce')
#
#         # Clean up text columns
#         text_columns = ['CUSTOMER', 'SUPPLIER', 'POL', 'Destsite', 'SHIPMENT']
#         for col in text_columns:
#             if col in df.columns:
#                 df[col] = df[col].astype(str).str.strip()
#                 # Replace 'nan' string with None/empty
#                 df[col] = df[col].replace('nan', None)
#
#         # Handle numeric columns
#         numeric_columns = ['VOLUME', 'Qty']
#         for col in numeric_columns:
#             if col in df.columns:
#                 df[col] = pd.to_numeric(df[col], errors='coerce')
#
#         # Remove duplicate rows based on shipment if SHIPMENT column exists
#         if 'SHIPMENT' in df.columns:
#             df = df.drop_duplicates(subset=['SHIPMENT'])
#         else:
#             df = df.drop_duplicates()
#
#         return df
#
#     def _safe_get_value(self, row, column_name, default_value=''):
#         """Safely get string value from DataFrame row."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value) or str(value).strip() == 'nan':
#                     return default_value
#                 return str(value).strip()[:100]  # Limit to model field max_length
#             return default_value
#         except:
#             return default_value
#
#     def _safe_get_numeric_value(self, row, column_name, default_value=None):
#         """Safely get numeric value from DataFrame row."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value):
#                     return default_value
#                 return float(value)
#             return default_value
#         except:
#             return default_value
#
#     def _safe_get_date_value(self, row, column_name, default_value=None):
#         """Safely get date value from DataFrame row."""
#         try:
#             if column_name in row.index:
#                 value = row[column_name]
#                 if pd.isna(value):
#                     return default_value
#                 # If it's already a datetime object, return it
#                 if isinstance(value, (pd.Timestamp, datetime)):
#                     return value
#                 # Try to parse as date string
#                 return pd.to_datetime(value, format='%d/%m/%Y', errors='coerce')
#             return default_value
#         except:
#             return default_value
#
#     def _get_optimization_stats(self, optimized_data, unpacked_data):
#         """Generate optimization statistics for the response."""
#         stats = {
#             'total_containers': 0,
#             'total_packed_shipments': 0,
#             'total_unpacked_shipments': 0,
#             'total_packed_cbm': 0,
#             'total_unpacked_cbm': 0,
#             'container_types': {}
#         }
#
#         if not optimized_data.empty:
#             stats['total_containers'] = optimized_data['Optimized Container Ref'].nunique()
#             stats['total_packed_shipments'] = len(optimized_data)
#             stats['total_packed_cbm'] = float(optimized_data['CBM'].sum())
#
#             # Container type breakdown
#             container_breakdown = optimized_data.groupby('Cont. Type').agg({
#                 'Optimized Container Ref': 'nunique',
#                 'CBM': 'sum',
#                 'Qty': 'sum'
#             }).to_dict()
#
#             stats['container_types'] = {
#                 container_type: {
#                     'count': int(container_breakdown['Optimized Container Ref'][container_type]),
#                     'total_cbm': float(container_breakdown['CBM'][container_type]),
#                     'total_qty': int(container_breakdown['Qty'][container_type])
#                 }
#                 for container_type in container_breakdown['Optimized Container Ref'].keys()
#             }
#
#         if not unpacked_data.empty:
#             stats['total_unpacked_shipments'] = len(unpacked_data)
#             stats['total_unpacked_cbm'] = float(unpacked_data['CBM'].sum()) if 'CBM' in unpacked_data.columns else 0
#
#         return stats
#
#     def _validate_file_structure(self, file_bytes, file_extension):
#         """
#         Validate that the uploaded file has the required columns and correct data types.
#
#         Args:
#             file_bytes: Raw file content
#             file_extension: File extension (xlsx, xls, csv)
#
#         Returns:
#             dict: Validation result with is_valid, message, and details
#         """
#         try:
#             # Read the file into a DataFrame
#             if file_extension == 'csv':
#                 df = pd.read_csv(BytesIO(file_bytes))
#             else:
#                 df = pd.read_excel(BytesIO(file_bytes))
#
#             # Clean up column names (remove extra spaces)
#             df.columns = df.columns.str.strip()
#
#             # Define required columns and their expected data types
#             required_columns = {
#                 'SHIPMENT': {
#                     'type': 'string',
#                     'required': True,
#                     'description': 'Shipment identifier'
#                 },
#                 'CUSTOMER': {
#                     'type': 'string',
#                     'required': True,
#                     'description': 'Customer name'
#                 },
#                 'SUPPLIER': {
#                     'type': 'string',
#                     'required': False,
#                     'description': 'Supplier name'
#                 },
#                 'VOLUME': {
#                     'type': 'numeric',
#                     'required': True,
#                     'description': 'Volume in CBM',
#                     'min_value': 0.0,
#                     'max_value': 100.0  # Reasonable max volume for a single shipment
#                 },
#                 'Qty': {
#                     'type': 'numeric',
#                     'required': True,
#                     'description': 'Quantity/Packages',
#                     'min_value': 0,
#                     'max_value': 10000  # Reasonable max quantity
#                 },
#                 'POL': {
#                     'type': 'string',
#                     'required': True,
#                     'description': 'Port of Loading'
#                 },
#                 'Destsite': {
#                     'type': 'string',
#                     'required': True,
#                     'description': 'Destination site'
#                 },
#                 'RCV/PUG': {
#                     'type': 'date',
#                     'required': True,
#                     'description': 'Receive/PUG date (format: dd/mm/yyyy)'
#                 }
#             }
#
#             validation_errors = []
#             validation_warnings = []
#
#             # Check if DataFrame is empty
#             if df.empty:
#                 return {
#                     'is_valid': False,
#                     'message': 'File is empty',
#                     'details': {'error': 'The uploaded file contains no data rows'}
#                 }
#
#             # Check for required columns
#             missing_required_columns = []
#             for col_name, col_info in required_columns.items():
#                 if col_info['required'] and col_name not in df.columns:
#                     missing_required_columns.append(f"{col_name} ({col_info['description']})")
#
#             if missing_required_columns:
#                 validation_errors.append({
#                     'type': 'missing_columns',
#                     'message': f"Missing required columns: {', '.join(missing_required_columns)}",
#                     'available_columns': list(df.columns)
#                 })
#
#             # Check data types and values for existing columns
#             for col_name, col_info in required_columns.items():
#                 if col_name in df.columns:
#                     # Validate data type and values
#                     column_validation = self._validate_column_data(df, col_name, col_info)
#                     if column_validation['errors']:
#                         validation_errors.extend(column_validation['errors'])
#                     if column_validation['warnings']:
#                         validation_warnings.extend(column_validation['warnings'])
#
#             # Check for duplicate shipments
#             if 'SHIPMENT' in df.columns:
#                 duplicate_shipments = df[df.duplicated(subset=['SHIPMENT'], keep=False)]
#                 if not duplicate_shipments.empty:
#                     duplicate_list = duplicate_shipments['SHIPMENT'].unique().tolist()
#                     validation_warnings.append({
#                         'type': 'duplicate_shipments',
#                         'message': f"Found {len(duplicate_list)} duplicate shipments",
#                         'details': f"Duplicate shipments will be removed: {', '.join(map(str, duplicate_list[:5]))}{'...' if len(duplicate_list) > 5 else ''}"
#                     })
#
#             # Check for completely empty rows
#             empty_rows = df.isnull().all(axis=1).sum()
#             if empty_rows > 0:
#                 validation_warnings.append({
#                     'type': 'empty_rows',
#                     'message': f"Found {empty_rows} completely empty rows",
#                     'details': "Empty rows will be removed during processing"
#                 })
#
#             # Compile validation result
#             is_valid = len(validation_errors) == 0
#
#             if is_valid:
#                 message = f"File validation successful. Found {len(df)} rows with {len(df.columns)} columns."
#                 if validation_warnings:
#                     message += f" Note: {len(validation_warnings)} warnings found."
#             else:
#                 message = f"File validation failed with {len(validation_errors)} errors."
#
#             return {
#                 'is_valid': is_valid,
#                 'message': message,
#                 'details': {
#                     'errors': validation_errors,
#                     'warnings': validation_warnings,
#                     'row_count': len(df),
#                     'column_count': len(df.columns),
#                     'columns_found': list(df.columns)
#                 }
#             }
#
#         except Exception as e:
#             return {
#                 'is_valid': False,
#                 'message': 'File validation error',
#                 'details': {
#                     'error': f"Unable to read or validate file: {str(e)}",
#                     'error_type': type(e).__name__
#                 }
#             }
#
#     def _validate_column_data(self, df, column_name, column_info):
#         """
#         Validate individual column data type and values.
#
#         Args:
#             df: DataFrame
#             column_name: Name of the column to validate
#             column_info: Dictionary containing column validation rules
#
#         Returns:
#             dict: Validation result with errors and warnings
#         """
#         errors = []
#         warnings = []
#
#         try:
#             column_data = df[column_name]
#             non_null_data = column_data.dropna()
#
#             # Check for completely null column
#             if len(non_null_data) == 0:
#                 errors.append({
#                     'type': 'empty_column',
#                     'column': column_name,
#                     'message': f"Column '{column_name}' contains no valid data"
#                 })
#                 return {'errors': errors, 'warnings': warnings}
#
#             # Check null percentage
#             null_percentage = (len(column_data) - len(non_null_data)) / len(column_data) * 100
#             if null_percentage > 50:
#                 warnings.append({
#                     'type': 'high_null_percentage',
#                     'column': column_name,
#                     'message': f"Column '{column_name}' has {null_percentage:.1f}% null values"
#                 })
#
#             # Validate based on expected data type
#             if column_info['type'] == 'numeric':
#                 self._validate_numeric_column(non_null_data, column_name, column_info, errors, warnings)
#             elif column_info['type'] == 'string':
#                 self._validate_string_column(non_null_data, column_name, column_info, errors, warnings)
#             elif column_info['type'] == 'date':
#                 self._validate_date_column(non_null_data, column_name, column_info, errors, warnings)
#
#         except Exception as e:
#             errors.append({
#                 'type': 'validation_error',
#                 'column': column_name,
#                 'message': f"Error validating column '{column_name}': {str(e)}"
#             })
#
#         return {'errors': errors, 'warnings': warnings}
#
#     def _validate_numeric_column(self, column_data, column_name, column_info, errors, warnings):
#         """Validate numeric column data."""
#         # Try to convert to numeric
#         numeric_data = pd.to_numeric(column_data, errors='coerce')
#         non_numeric_count = numeric_data.isnull().sum()
#
#         if non_numeric_count > 0:
#             # Get examples of non-numeric values
#             non_numeric_mask = pd.to_numeric(column_data, errors='coerce').isnull()
#             non_numeric_examples = column_data[non_numeric_mask].head(3).tolist()
#
#             if non_numeric_count == len(column_data):
#                 errors.append({
#                     'type': 'invalid_data_type',
#                     'column': column_name,
#                     'message': f"Column '{column_name}' should contain numeric values but contains no valid numbers",
#                     'examples': non_numeric_examples
#                 })
#             else:
#                 warnings.append({
#                     'type': 'partial_invalid_data',
#                     'column': column_name,
#                     'message': f"Column '{column_name}' contains {non_numeric_count} non-numeric values",
#                     'examples': non_numeric_examples
#                 })
#
#         # Check value ranges if specified
#         valid_numeric_data = numeric_data.dropna()
#         if len(valid_numeric_data) > 0:
#             if 'min_value' in column_info:
#                 below_min = valid_numeric_data < column_info['min_value']
#                 if below_min.any():
#                     below_min_count = below_min.sum()
#                     min_example = valid_numeric_data[below_min].min()
#                     warnings.append({
#                         'type': 'value_out_of_range',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' has {below_min_count} values below minimum ({column_info['min_value']})",
#                         'example_value': min_example
#                     })
#
#             if 'max_value' in column_info:
#                 above_max = valid_numeric_data > column_info['max_value']
#                 if above_max.any():
#                     above_max_count = above_max.sum()
#                     max_example = valid_numeric_data[above_max].max()
#                     warnings.append({
#                         'type': 'value_out_of_range',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' has {above_max_count} values above maximum ({column_info['max_value']})",
#                         'example_value': max_example
#                     })
#
#     def _validate_string_column(self, column_data, column_name, column_info, errors, warnings):
#         """Validate string column data."""
#         # Convert to string and check for valid data
#         string_data = column_data.astype(str)
#
#         # Check for very long strings that might cause database issues
#         max_length = 100  # Default max length
#         if column_name in ['SHIPMENT', 'CUSTOMER', 'SUPPLIER', 'POL', 'Destsite']:
#             max_length = 100
#         elif column_name == 'CONTAINER_REF':
#             max_length = 250
#
#         long_strings = string_data.str.len() > max_length
#         if long_strings.any():
#             long_count = long_strings.sum()
#             max_length_found = string_data.str.len().max()
#             warnings.append({
#                 'type': 'string_too_long',
#                 'column': column_name,
#                 'message': f"Column '{column_name}' has {long_count} values longer than {max_length} characters",
#                 'max_length_found': max_length_found
#             })
#
#         # Check for empty strings after stripping
#         empty_strings = string_data.str.strip().str.len() == 0
#         if empty_strings.any():
#             empty_count = empty_strings.sum()
#             warnings.append({
#                 'type': 'empty_strings',
#                 'column': column_name,
#                 'message': f"Column '{column_name}' has {empty_count} empty or whitespace-only values"
#             })
#
#     def _validate_date_column(self, column_data, column_name, column_info, errors, warnings):
#         """Validate date column data."""
#         # Try to parse dates in expected format (dd/mm/yyyy)
#         try:
#             parsed_dates = pd.to_datetime(column_data, format='%d/%m/%Y', errors='coerce')
#             invalid_dates_count = parsed_dates.isnull().sum()
#
#             if invalid_dates_count > 0:
#                 # Get examples of invalid date values
#                 invalid_mask = parsed_dates.isnull()
#                 invalid_examples = column_data[invalid_mask].head(3).tolist()
#
#                 if invalid_dates_count == len(column_data):
#                     errors.append({
#                         'type': 'invalid_date_format',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' should contain dates in dd/mm/yyyy format but contains no valid dates",
#                         'examples': invalid_examples,
#                         'expected_format': 'dd/mm/yyyy (e.g., 15/03/2024)'
#                     })
#                 else:
#                     warnings.append({
#                         'type': 'partial_invalid_dates',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' contains {invalid_dates_count} invalid date values",
#                         'examples': invalid_examples,
#                         'expected_format': 'dd/mm/yyyy (e.g., 15/03/2024)'
#                     })
#
#             # Check for unrealistic dates (e.g., too far in the past or future)
#             valid_dates = parsed_dates.dropna()
#             if len(valid_dates) > 0:
#                 current_year = datetime.now().year
#                 min_reasonable_year = current_year - 5  # 5 years ago
#                 max_reasonable_year = current_year + 2  # 2 years in the future
#
#                 too_old = valid_dates.dt.year < min_reasonable_year
#                 too_future = valid_dates.dt.year > max_reasonable_year
#
#                 if too_old.any():
#                     old_count = too_old.sum()
#                     oldest_date = valid_dates[too_old].min()
#                     warnings.append({
#                         'type': 'unrealistic_date',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' has {old_count} dates older than {min_reasonable_year}",
#                         'example_date': oldest_date.strftime('%d/%m/%Y')
#                     })
#
#                 if too_future.any():
#                     future_count = too_future.sum()
#                     furthest_date = valid_dates[too_future].max()
#                     warnings.append({
#                         'type': 'unrealistic_date',
#                         'column': column_name,
#                         'message': f"Column '{column_name}' has {future_count} dates beyond {max_reasonable_year}",
#                         'example_date': furthest_date.strftime('%d/%m/%Y')
#                     })
#
#         except Exception as e:
#             errors.append({
#                 'type': 'date_validation_error',
#                 'column': column_name,
#                 'message': f"Error validating dates in column '{column_name}': {str(e)}"
#             })
#
#     def _process_cargo_optimization(self, file_bytes, file_extension):
#         """
#         Process the uploaded file through cargo optimization algorithm
#         """
#         # Read the file into a DataFrame
#         if file_extension == 'csv':
#             df = pd.read_csv(BytesIO(file_bytes))
#         else:
#             df = pd.read_excel(BytesIO(file_bytes))
#
#         # Clean and validate the data
#         df = self._load_and_clean_data(df)
#
#         # Get priority indices
#         priority_indices = self._get_all_priority_indices()
#
#         # Apply optimization
#         optimized_df, unpacked_df = self._apply_cascading_optimization(df, priority_indices)
#
#         # Generate summary
#         summary = self._generate_summary(optimized_df, unpacked_df)
#
#         return optimized_df, unpacked_df, summary
#
#     def _load_and_clean_data(self, df):
#         """Load and clean the input data."""
#         # Clean up column names (remove extra spaces)
#         df.columns = df.columns.str.strip()
#
#         # Convert RCV/PUG to datetime
#         if 'RCV/PUG' in df.columns:
#             df['RCV/PUG'] = pd.to_datetime(df['RCV/PUG'], format='%d/%m/%Y', errors='coerce')
#
#         # Clean up text columns
#         text_columns = ['CUSTOMER', 'SUPPLIER', 'POL', 'Destsite']
#         for col in text_columns:
#             if col in df.columns:
#                 df[col] = df[col].astype(str).str.strip()
#
#         # Handle numeric columns
#         numeric_columns = ['VOLUME', 'Qty']
#         for col in numeric_columns:
#             if col in df.columns:
#                 df[col] = pd.to_numeric(df[col], errors='coerce')
#
#         # Remove duplicate rows
#         df = df.drop_duplicates()
#
#         # Add processed flag to track which shipments are packed
#         df['is_packed'] = False
#
#         return df
#
#     def _get_all_priority_indices(self):
#         """Get all priority indices configurations."""
#         return [
#             {
#                 'index': 1,
#                 'container_type': '40FT',
#                 'min_threshold': 50.0,
#                 'max_threshold': 67.0,
#                 'grouping_rule': 'POL+CUSTOMER+DESTINATION',
#                 'description': 'Standard 40ft container grouped by POL+CUSTOMER+DESTINATION'
#             },
#             {
#                 'index': 2,
#                 'container_type': '40HC',
#                 'min_threshold': 54.8,
#                 'max_threshold': 76.0,
#                 'grouping_rule': 'POL+DESTINATION',
#                 'description': '40ft High Cube container grouped by POL+DESTINATION'
#             },
#             {
#                 'index': 3,
#                 'container_type': '40DRY',
#                 'min_threshold': 44.8,
#                 'max_threshold': 54.8,
#                 'grouping_rule': 'POL+CUSTOMER',
#                 'description': '40ft Dry container grouped by POL+CUSTOMER'
#             },
#             {
#                 'index': 4,
#                 'container_type': '20DRY',
#                 'min_threshold': 19.9,
#                 'max_threshold': 23.0,
#                 'grouping_rule': 'POL',
#                 'description': '20ft Dry container grouped by POL only'
#             },
#             {
#                 'index': 5,
#                 'container_type': 'LCL',
#                 'min_threshold': 0.0,
#                 'max_threshold': 19.9,
#                 'grouping_rule': 'CUSTOMER',
#                 'description': 'Less than Container Load grouped by CUSTOMER'
#             }
#         ]
#
#     def _apply_cascading_optimization(self, df, priority_indices):
#         """Apply cascading optimization using multiple priority indices."""
#         all_assignments = []
#         container_counter = 1
#         unpacked_shipments = df.copy()
#
#         print("\n=== Starting Cascading Container Optimization ===")
#
#         # Process each priority index in order
#         for prio_index in priority_indices:
#             print(f"\n--- Processing Priority Index {prio_index['index']}: {prio_index['container_type']} ---")
#             print(f"Rule: {prio_index['grouping_rule']}")
#             print(f"Threshold: {prio_index['min_threshold']} - {prio_index['max_threshold']} CBM")
#
#             # Get only unpacked shipments
#             remaining_shipments = unpacked_shipments[~unpacked_shipments['is_packed']].copy()
#
#             if len(remaining_shipments) == 0:
#                 print("No remaining shipments to process")
#                 break
#
#             print(f"Remaining shipments to process: {len(remaining_shipments)}")
#
#             # Apply this priority index
#             assignments, container_counter, packed_shipment_ids = self._process_priority_index(
#                 remaining_shipments, prio_index, container_counter
#             )
#
#             # Mark processed shipments as packed
#             unpacked_shipments.loc[unpacked_shipments['SHIPMENT'].isin(packed_shipment_ids), 'is_packed'] = True
#
#             # Add assignments to master list
#             all_assignments.extend(assignments)
#
#             print(f"Packed {len(packed_shipment_ids)} shipments in this round")
#             print(f"Created {len(set([a['Optimized Container Ref'] for a in assignments]))} containers")
#
#         # Get final unpacked shipments
#         final_unpacked = unpacked_shipments[~unpacked_shipments['is_packed']].copy()
#         if len(final_unpacked) > 0:
#             print(f"\nWarning: {len(final_unpacked)} shipments could not be packed:")
#             for _, shipment in final_unpacked.iterrows():
#                 print(f"  - {shipment['SHIPMENT']}: {shipment['VOLUME']} CBM")
#
#         print(f"\n=== Optimization Complete ===")
#         print(f"Total assignments created: {len(all_assignments)}")
#         print(f"Unpacked shipments: {len(final_unpacked)}")
#
#         # Convert to output format
#         output_df = self._create_output_dataframe(all_assignments)
#         unpacked_df = self._create_unpacked_dataframe(final_unpacked)
#
#         return output_df, unpacked_df
#
#     def _process_priority_index(self, shipments_df, prio_index, start_container_counter):
#         """Process shipments using a specific priority index configuration."""
#         # Create grouping key based on the rule
#         grouping_key = self._create_grouping_key(shipments_df, prio_index['grouping_rule'])
#         shipments_df['group_key'] = grouping_key
#
#         # Sort by group and volume (descending for optimal packing)
#         shipments_df = shipments_df.sort_values(['group_key', 'VOLUME'], ascending=[True, False])
#
#         assignments = []
#         container_counter = start_container_counter
#         packed_shipment_ids = []
#
#         # Process each group
#         for group_key, group_df in shipments_df.groupby('group_key'):
#             print(f"  Processing group: {group_key} ({len(group_df)} shipments)")
#
#             # Try to pack shipments in this group using current container type
#             group_assignments, container_counter, group_packed_ids = self._pack_group_in_containers(
#                 group_df, prio_index, container_counter
#             )
#
#             assignments.extend(group_assignments)
#             packed_shipment_ids.extend(group_packed_ids)
#
#         return assignments, container_counter, packed_shipment_ids
#
#     def _create_grouping_key(self, df, grouping_rule):
#         """Create grouping key based on the specified rule."""
#         # Parse the grouping rule
#         fields = grouping_rule.split('+')
#
#         # Map rule fields to actual column names
#         field_mapping = {
#             'POL': 'POL',
#             'CUSTOMER': 'CUSTOMER',
#             'DESTINATION': 'Destsite',
#             'SUPPLIER': 'SUPPLIER'
#         }
#
#         # Create grouping key by concatenating specified fields
#         key_parts = []
#         for field in fields:
#             if field in field_mapping and field_mapping[field] in df.columns:
#                 key_parts.append(df[field_mapping[field]].astype(str))
#             else:
#                 print(f"Warning: Field {field} not found, skipping...")
#
#         if key_parts:
#             return key_parts[0].str.cat(key_parts[1:], sep='_') if len(key_parts) > 1 else key_parts[0]
#         else:
#             return pd.Series(['DEFAULT'] * len(df), index=df.index)
#
#     def _pack_group_in_containers(self, group_df, prio_index, start_container_counter):
#         """Pack a group of shipments into containers of specified type."""
#         assignments = []
#         container_counter = start_container_counter
#         packed_shipment_ids = []
#
#         # Initialize current container
#         current_container_volume = 0
#         current_container_shipments = []
#
#         for _, shipment in group_df.iterrows():
#             volume = shipment['VOLUME']
#
#             # Check if shipment fits in current container
#             if self._can_fit_in_container(volume, current_container_volume, prio_index):
#                 # Temporarily add to current container for GroupMix validation
#                 temp_shipments = current_container_shipments + [shipment]
#
#                 # Check GroupMix constraints before adding
#                 if self._validate_groupmix_constraints(temp_shipments):
#                     # Add to current container if constraints are satisfied
#                     current_container_volume += volume
#                     current_container_shipments.append(shipment)
#                 else:
#                     # GroupMix constraint violated, finalize current container first
#                     if current_container_shipments:
#                         container_assignments = self._finalize_container_with_priority(
#                             current_container_shipments, prio_index, container_counter, current_container_volume
#                         )
#                         if container_assignments:  # Only add if constraints were satisfied
#                             assignments.extend(container_assignments)
#                             packed_shipment_ids.extend([s['SHIPMENT'] for s in current_container_shipments])
#                             container_counter += 1
#
#                     # Start new container with current shipment if it fits and meets constraints
#                     if self._can_fit_in_container(volume, 0, prio_index) and self._validate_groupmix_constraints(
#                             [shipment]):
#                         current_container_volume = volume
#                         current_container_shipments = [shipment]
#                     else:
#                         # Can't pack this shipment, leave for next priority index
#                         current_container_volume = 0
#                         current_container_shipments = []
#                         continue
#             else:
#                 # Finalize current container if it has shipments
#                 if current_container_shipments:
#                     container_assignments = self._finalize_container_with_priority(
#                         current_container_shipments, prio_index, container_counter, current_container_volume
#                     )
#                     if container_assignments:  # Only add if constraints were satisfied
#                         assignments.extend(container_assignments)
#                         packed_shipment_ids.extend([s['SHIPMENT'] for s in current_container_shipments])
#                         container_counter += 1
#
#                 # Check if current shipment can fit in a new container and meet GroupMix constraints
#                 if (self._can_fit_in_container(volume, 0, prio_index) and
#                         self._validate_groupmix_constraints([shipment])):
#                     # Start new container with current shipment
#                     current_container_volume = volume
#                     current_container_shipments = [shipment]
#                 else:
#                     # Shipment doesn't fit or violates constraints, skip for this priority
#                     current_container_volume = 0
#                     current_container_shipments = []
#                     continue
#
#         # Finalize the last container
#         if current_container_shipments:
#             container_assignments = self._finalize_container_with_priority(
#                 current_container_shipments, prio_index, container_counter, current_container_volume
#             )
#             if container_assignments:  # Only add if constraints were satisfied
#                 assignments.extend(container_assignments)
#                 packed_shipment_ids.extend([s['SHIPMENT'] for s in current_container_shipments])
#                 container_counter += 1
#
#         return assignments, container_counter, packed_shipment_ids
#
#     def _can_fit_in_container(self, shipment_volume, current_container_volume, prio_index):
#         """Check if a shipment can fit in the container."""
#         new_total_volume = current_container_volume + shipment_volume
#
#         # Check if it fits within container limits
#         if new_total_volume <= prio_index['max_threshold']:
#             # Also check if it meets minimum threshold when it's the first/only shipment
#             if current_container_volume == 0:
#                 return shipment_volume >= prio_index['min_threshold']
#             return True
#
#         return False
#
#     def _finalize_container_with_priority(self, shipments, prio_index, container_num, total_volume):
#         """Finalize container assignment using priority index information."""
#         # Apply GroupMix consolidation constraints before finalizing
#         if not self._validate_groupmix_constraints(shipments):
#             # If GroupMix constraints are violated, return empty assignments
#             # These shipments will be handled in subsequent priority indices
#             return []
#
#         assignments = []
#         container_ref = f"CONT_{container_num:03d}_{prio_index['container_type']}"
#         total_qty = sum([s['Qty'] for s in shipments])
#
#         for shipment in shipments:
#             # Calculate ship date (PUG + 5 days)
#             pug_date = shipment['RCV/PUG']
#             ship_date = pug_date + timedelta(days=5) if pd.notna(pug_date) else None
#
#             assignment = {
#                 'Customer': shipment['CUSTOMER'],
#                 'Shipment': shipment['SHIPMENT'],
#                 'Optimized Container Ref': container_ref,
#                 'Cont. Type': prio_index['container_type'],
#                 'Min. Threshold': prio_index['min_threshold'],
#                 'Max. Threshold': prio_index['max_threshold'],
#                 'Total CBM': total_volume,
#                 'CBM': shipment['VOLUME'],
#                 'POL': shipment['POL'],
#                 'Destination': shipment['Destsite'],
#                 'PUG Date': pug_date.strftime('%d/%m/%Y') if pd.notna(pug_date) else '',
#                 'Ship Date (PUG+5)': ship_date.strftime('%d/%m/%Y') if ship_date else '',
#                 'Qty': shipment['Qty'],
#                 'Total Qty': total_qty,
#                 'GroupMix Status': self._get_groupmix_status(shipments),
#             }
#
#             assignments.append(assignment)
#
#         return assignments
#
#     def _create_output_dataframe(self, assignments):
#         """Create output dataframe in the required format."""
#         if not assignments:
#             return pd.DataFrame()
#
#         # Create DataFrame from assignments
#         df = pd.DataFrame(assignments)
#
#         # Reorder columns to match the output format
#         column_order = [
#             'Customer', 'Shipment', 'Optimized Container Ref', 'Cont. Type',
#             'Min. Threshold', 'Max. Threshold', 'Total CBM', 'CBM',
#             'POL', 'Destination', 'PUG Date', 'Ship Date (PUG+5)', 'Qty', 'Total Qty',
#             'GroupMix Status'
#         ]
#
#         return df[column_order]
#
#     def _create_unpacked_dataframe(self, unpacked_shipments):
#         """Create unpacked dataframe showing shipments that couldn't be assigned to containers."""
#         if unpacked_shipments.empty:
#             return pd.DataFrame()
#
#         # Create a clean dataframe with unpacked shipments
#         unpacked_df = unpacked_shipments.copy()
#
#         # Add reason for not being packed
#         unpacked_df['Reason Not Packed'] = unpacked_df.apply(self._get_unpacked_reason, axis=1)
#
#         # Select relevant columns for output
#         output_columns = [
#             'CUSTOMER', 'SHIPMENT', 'VOLUME', 'Qty', 'POL', 'Destsite',
#             'RCV/PUG', 'SUPPLIER', 'Reason Not Packed'
#         ]
#
#         # Rename columns to match output format
#         column_mapping = {
#             'CUSTOMER': 'Customer',
#             'SHIPMENT': 'Shipment',
#             'VOLUME': 'CBM',
#             'Qty': 'Qty',
#             'POL': 'POL',
#             'Destsite': 'Destination',
#             'RCV/PUG': 'PUG Date',
#             'SUPPLIER': 'Supplier'
#         }
#
#         # Filter existing columns and rename
#         existing_columns = [col for col in output_columns if col in unpacked_df.columns]
#         result_df = unpacked_df[existing_columns].copy()
#         result_df = result_df.rename(columns=column_mapping)
#
#         # Format PUG Date if it exists
#         if 'PUG Date' in result_df.columns:
#             result_df['PUG Date'] = result_df['PUG Date'].apply(
#                 lambda x: x.strftime('%d/%m/%Y') if pd.notna(x) else ''
#             )
#
#         return result_df
#
#     def _get_unpacked_reason(self, shipment):
#         """Determine why a shipment couldn't be packed."""
#         volume = shipment['VOLUME']
#         destination = str(shipment['Destsite']).strip()
#
#         # Check volume constraints - find the actual min and max across all container types
#         priority_indices = self._get_all_priority_indices()
#         min_volume = min([idx['min_threshold'] for idx in priority_indices])  # Should be 0.0 (LCL)
#         max_volume = max([idx['max_threshold'] for idx in priority_indices])  # Should be 76.0 (40HC)
#
#         if volume > max_volume:
#             return f"Volume too large ({volume} CBM > {max_volume} CBM maximum)"
#         elif volume < min_volume:
#             return f"Volume too small ({volume} CBM < {min_volume} CBM minimum)"
#
#         # Check if volume fits any container type individually
#         suitable_containers = []
#         for idx in priority_indices:
#             if idx['min_threshold'] <= volume <= idx['max_threshold']:
#                 suitable_containers.append(idx['container_type'])
#
#         if not suitable_containers:
#             # Find which threshold ranges the volume falls between
#             ranges_info = []
#             for idx in priority_indices:
#                 ranges_info.append(f"{idx['container_type']}: {idx['min_threshold']}-{idx['max_threshold']} CBM")
#
#             return f"Volume ({volume} CBM) doesn't fit any container type. Available ranges: {'; '.join(ranges_info)}"
#
#         # Check GroupMix constraints
#         restricted_destinations = {'Peine', 'Rottendorf', 'Apfelstädt', 'Wittenberge', 'Langenselbold'}
#         if destination in restricted_destinations:
#             return f"GroupMix constraint violation for restricted destination: {destination}"
#
#         # If volume fits containers but still unpacked, likely due to grouping constraints
#         return f"Unable to find suitable grouping (volume fits {', '.join(suitable_containers)} but couldn't be grouped)"
#
#     def _generate_output_file(self, optimized_df, unpacked_df):
#         """Generate Excel output file with unpacked shipments sheet."""
#         output = BytesIO()
#
#         with pd.ExcelWriter(output, engine='openpyxl') as writer:
#             # Write main optimization results
#             optimized_df.to_excel(writer, sheet_name='Optimized Containers', index=False)
#
#             # Write unpacked shipments
#             if not unpacked_df.empty:
#                 unpacked_df.to_excel(writer, sheet_name='Unpacked Shipments', index=False)
#
#             # Create summary sheet
#             summary_df = self._generate_summary(optimized_df, unpacked_df)
#             summary_df.to_excel(writer, sheet_name='Summary', index=False)
#
#             # Create GroupMix violations sheet
#             violations_df = self._get_groupmix_violations(optimized_df)
#             if not violations_df.empty:
#                 violations_df.to_excel(writer, sheet_name='GroupMix Violations', index=False)
#
#         output.seek(0)
#         return output.getvalue()
#
#     def _generate_summary(self, optimized_df, unpacked_df):
#         """Generate optimization summary including unpacked statistics."""
#         summary_data = []
#
#         if not optimized_df.empty:
#             # Container summary by type
#             container_summary = optimized_df.groupby('Cont. Type').agg({
#                 'Optimized Container Ref': 'nunique',
#                 'Total CBM': 'sum',
#                 'Total Qty': 'sum',
#                 'Customer': 'nunique'
#             }).rename(columns={
#                 'Optimized Container Ref': 'Container Count',
#                 'Customer': 'Unique Customers'
#             }).reset_index()
#
#             # Add to summary data
#             for _, row in container_summary.iterrows():
#                 summary_data.append({
#                     'Category': f"{row['Cont. Type']} Containers",
#                     'Count': row['Container Count'],
#                     'Total CBM': row['Total CBM'],
#                     'Total Qty': row['Total Qty'],
#                     'Unique Customers': row['Unique Customers']
#                 })
#
#             # Overall packed summary
#             total_packed_shipments = len(optimized_df)
#             total_packed_cbm = optimized_df['CBM'].sum()
#             total_packed_qty = optimized_df['Qty'].sum()
#
#             summary_data.append({
#                 'Category': 'Total Packed Shipments',
#                 'Count': total_packed_shipments,
#                 'Total CBM': total_packed_cbm,
#                 'Total Qty': total_packed_qty,
#                 'Unique Customers': optimized_df['Customer'].nunique()
#             })
#
#         # Unpacked summary
#         if not unpacked_df.empty:
#             total_unpacked_shipments = len(unpacked_df)
#             total_unpacked_cbm = unpacked_df['CBM'].sum() if 'CBM' in unpacked_df.columns else 0
#             total_unpacked_qty = unpacked_df['Qty'].sum() if 'Qty' in unpacked_df.columns else 0
#
#             summary_data.append({
#                 'Category': 'Unpacked Shipments',
#                 'Count': total_unpacked_shipments,
#                 'Total CBM': total_unpacked_cbm,
#                 'Total Qty': total_unpacked_qty,
#                 'Unique Customers': unpacked_df['Customer'].nunique() if 'Customer' in unpacked_df.columns else 0
#             })
#
#             # Unpacked reasons summary
#             if 'Reason Not Packed' in unpacked_df.columns:
#                 reason_summary = unpacked_df['Reason Not Packed'].value_counts()
#                 for reason, count in reason_summary.items():
#                     summary_data.append({
#                         'Category': f"Unpacked Reason: {reason}",
#                         'Count': count,
#                         'Total CBM': '',
#                         'Total Qty': '',
#                         'Unique Customers': ''
#                     })
#
#         return pd.DataFrame(summary_data)
#
#     def _get_groupmix_violations(self, optimized_df):
#         """Get containers with GroupMix violations for reporting."""
#         if optimized_df.empty:
#             return pd.DataFrame()
#
#         violations = optimized_df[optimized_df['GroupMix Status'].str.contains('VIOLATION', na=False)]
#         return violations[['Optimized Container Ref', 'Destination', 'GroupMix Status']].drop_duplicates()
#
#     @staticmethod
#     def _validate_file(uploaded_file, file_size_mb):
#         """Validate uploaded file."""
#         file_name = uploaded_file.name
#         _, file_extension = os.path.splitext(file_name)
#         file_extension = file_extension.replace(".", "").lower()
#         file_bytes = uploaded_file.read()
#         updated_file_name = file_name
#
#         # If file extension is missing, try using MIME type
#         if not file_extension:
#             def get_mime_type(file_content):
#                 kind = filetype.guess(file_content)
#                 return kind.mime if kind else "Unknown file type"
#
#             content_type = get_mime_type(file_bytes)
#             guessed_extension = mimetypes.guess_extension(content_type)
#             file_extension = guessed_extension.lstrip(".") if guessed_extension else None
#
#             if file_extension:
#                 updated_file_name = f'{uploaded_file.name}.{file_extension}'
#             else:
#                 raise ValueError("Unable to determine file extension. Unsupported file type.")
#
#         return file_extension, file_bytes, updated_file_name
#
#     @staticmethod
#     def _generate_file_name(file_extension):
#         current_datetime = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
#         unique_id = str(uuid.uuid4()).replace("-", "")
#         # Ensure the file extension starts with a dot
#         if not file_extension.startswith("."):
#             file_extension = f".{file_extension}"
#         return f"{current_datetime}_{unique_id}{file_extension.lower()}"
#
#     def _validate_groupmix_constraints(self, shipments):
#         """
#         Validate GroupMix consolidation constraints for hardcoded destination rules.
#
#         Applies the following rules:
#         1. Default Rule (Principle 1): No stuffing for restricted destinations with only one additional destination
#         2. Exception 1 (Principle 2): Limited package inclusion with Haldensleben (≤70 packages)
#         3. Exception 2 (Principle 3): Majority-based inclusion (>50% restricted destinations)
#
#         Args:
#             shipments (list): List of shipments in the container
#
#         Returns:
#             bool: True if GroupMix constraints are satisfied, False otherwise
#         """
#         # Define restricted destinations
#         RESTRICTED_DESTINATIONS = {
#             'Peine', 'Rottendorf', 'Apfelstädt', 'Wittenberge', 'Langenselbold'
#         }
#
#         # Get all unique destinations in this container
#         destinations = set()
#         restricted_packages = 0
#         total_packages = 0
#         has_haldensleben = False
#
#         for shipment in shipments:
#             dest = str(shipment['Destsite']).strip()
#             destinations.add(dest)
#             packages = int(shipment['Qty']) if pd.notna(shipment['Qty']) else 0
#             total_packages += packages
#
#             if dest in RESTRICTED_DESTINATIONS:
#                 restricted_packages += packages
#
#             if dest == 'Haldensleben':
#                 has_haldensleben = True
#
#         # Check if container has any restricted destinations
#         restricted_destinations_in_container = destinations.intersection(RESTRICTED_DESTINATIONS)
#
#         if not restricted_destinations_in_container:
#             # No restricted destinations, GroupMix allowed
#             return True
#
#         if len(destinations) == 1:
#             # Single destination container, always allowed
#             return True
#
#         # Apply consolidation constraint rules
#
#         # Exception 2 (Principle 3): Majority-based inclusion
#         if total_packages > 0 and (restricted_packages / total_packages) > 0.5:
#             return True
#
#         # Exception 1 (Principle 2): Limited package inclusion with Haldensleben
#         if has_haldensleben and restricted_packages <= 70:
#             return True
#
#         # Default Rule (Principle 1): Check if we have restricted destinations with only one additional destination
#         if len(restricted_destinations_in_container) > 0:
#             non_restricted_destinations = destinations - RESTRICTED_DESTINATIONS
#
#             # If we have restricted destinations and only one additional non-restricted destination
#             if len(non_restricted_destinations) == 1:
#                 # This violates the default rule and doesn't meet exceptions
#                 return False
#
#         # If we have multiple non-restricted destinations with restricted ones, allow it
#         # (not explicitly covered in the rules, so we allow)
#         return True
#
#     def _get_groupmix_status(self, shipments):
#         """
#         Get GroupMix status description for reporting purposes.
#
#         Args:
#             shipments (list): List of shipments in the container
#
#         Returns:
#             str: Status description
#         """
#         RESTRICTED_DESTINATIONS = {
#             'Peine', 'Rottendorf', 'Apfelstädt', 'Wittenberge', 'Langenselbold'
#         }
#
#         destinations = set()
#         restricted_packages = 0
#         total_packages = 0
#         has_haldensleben = False
#
#         for shipment in shipments:
#             dest = str(shipment['Destsite']).strip()
#             destinations.add(dest)
#             packages = int(shipment['Qty']) if pd.notna(shipment['Qty']) else 0
#             total_packages += packages
#
#             if dest in RESTRICTED_DESTINATIONS:
#                 restricted_packages += packages
#
#             if dest == 'Haldensleben':
#                 has_haldensleben = True
#
#         restricted_destinations_in_container = destinations.intersection(RESTRICTED_DESTINATIONS)
#
#         if not restricted_destinations_in_container:
#             return "Standard GroupMix"
#
#         if len(destinations) == 1:
#             return "Single Destination"
#
#         # Check which exception applies
#         if total_packages > 0 and (restricted_packages / total_packages) > 0.5:
#             return f"Majority Rule Applied ({restricted_packages}/{total_packages} packages from restricted destinations)"
#
#         if has_haldensleben and restricted_packages <= 70:
#             return f"Haldensleben Exception ({restricted_packages} restricted packages ≤ 70)"
#
#         non_restricted_destinations = destinations - RESTRICTED_DESTINATIONS
#         if len(non_restricted_destinations) == 1:
#             return "CONSTRAINT VIOLATION - Single Additional Destination"
#
#         return "Standard GroupMix with Restricted Destinations"

class ShipmentCreateAPI(CreateAPIView):
    permission_classes = (CozentusPermission,)

    queryset = ShipmentOrder.objects.all()
    serializer_class = ShipmentOrderInputSerializer

    def perform_create(self, serializer):
        today = datetime.now()
        prefix = 'VBK'
        date_part = today.strftime('%y%m%d')

        today_count = ShipmentOrder.objects.filter(created_on__date=today.date()).count() + 1

        counter = f'{today_count:03d}'

        vendor_booking_number = f'{prefix}{date_part}{counter}'

        serializer.save(vendor_booking_number=vendor_booking_number, created_by=self.request.user.id)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)

        read_serializer = ShipmentReadSerializer(serializer.instance, context={'request': request})
        return Response(read_serializer.data, status=status.HTTP_201_CREATED)

class ShipmentDetailsAPI(RetrieveUpdateDestroyAPIView):
    permission_classes = (CozentusPermission,)

    queryset = ShipmentOrder.objects.all()
    serializer_class = ShipmentReadSerializer
    lookup_field = 'pk'

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return ShipmentOrderInputSerializer
        return ShipmentReadSerializer

    # ALLOWED_TRANSITIONS = {
    #     ("draft", "booked"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("draft", "draft"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("draft", "cancelled"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("booked", "confirmed"): ["origin agent", "supplyx administrator"],
    #     ("booked", "modified"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("booked", "cancelled"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("confirmed", "modified"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("modified", "confirmed"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("confirmed", "shipped"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("confirmed", "cancelled"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("modified", "modified"): ["vendor", "origin agent", "supplyx administrator"],
    #     ("modified", "cancelled"): ["vendor", "origin agent", "supplyx administrator"]
    # }

    # def get_user_roles(self, user):
    #     return [role.lower() for role in user.role_user.select_related("role").values_list("role__role_name", flat=True)]
    #
    # # def get_user_roles(self, user_id=4):
    # #     """
    # #     Fetches user by default ID = 3 and returns their role names in lowercase.
    # #     """
    # #     try:
    # #         user = User.objects.get(id=user_id)
    # #         print(user)
    # #     except User.DoesNotExist:
    # #         return []
    # #
    # #     return [
    # #         role.lower().strip().replace(" ", "_")
    # #         for role in user.role_user.select_related("role").values_list("role__role_name", flat=True)
    # #         if role
    # #     ]
    #
    # def get_status_name(self, status_id: int):
    #     """
    #     Uses ENUM function to return lowercase status name.
    #     """
    #     name = ShipmentStatusEnum.get_module_name_by_id(status_id)
    #     return name.lower() if name else None

    def get_user_role_ids(self, user):
        """Fetch current user's role IDs."""
        return list(
            user.role_user.values_list("role_id", flat=True)
        )

    def get_status_enum_name(self, status_id):
        """Get status name from Enum based on ID."""
        name = ShipmentStatusEnum.get_module_name_by_id(status_id)
        return name.lower() if name else None

    def get_transition(self, current_status_id, new_status_id):
        """Check if a valid status transition exists in DB."""
        try:
            return StatusTransition.objects.get(
                status_from=current_status_id,
                status_to=new_status_id,
                is_active=True
            )
        except StatusTransition.DoesNotExist:
            return None

    def get_allowed_role_ids_for_transition(self, transition):
        """Get allowed role IDs based on DB mapping."""
        return list(
            StatusTransitionRole.objects.filter(
                transition_id=transition.id
            ).values_list("role_id", flat=True)
        )

    # def update(self, request, *args, **kwargs):
    #     instance = self.get_object()
    #
    #     # SUPERUSER BYPASSES ALL RESTRICTIONS
    #     if request.user.is_superuser:
    #         return super().update(request, *args, **kwargs)
    #
    #     current_status_id = instance.vendor_booking_status
    #     new_status_id = request.data.get("vendor_booking_status", current_status_id)
    #
    #     # Convert using ENUM
    #     current_status = ShipmentStatusEnum.get_module_name_by_id(current_status_id).lower()
    #     new_status = ShipmentStatusEnum.get_module_name_by_id(new_status_id).lower()
    #
    #     # Validate transition only if status changes
    #     if current_status != new_status:
    #
    #         user_roles = self.get_user_roles(request.user)
    #
    #         allowed_roles = self.ALLOWED_TRANSITIONS.get((current_status, new_status))
    #
    #         if not allowed_roles:
    #             raise ValidationError({
    #                 "vendor_booking_status":
    #                     f"Transition from '{current_status}' to '{new_status}' is not allowed."
    #             })
    #
    #         if not any(role in allowed_roles for role in user_roles):
    #             raise ValidationError({
    #                 "vendor_booking_status":
    #                     f"Your role(s) {user_roles} are not allowed to change status "
    #                     f"from '{current_status}' to '{new_status}'."
    #             })
    #
    #     return super().update(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()

        #  no superuser bypass: superuser must also follow workflow & role mapping

        current_status_id = instance.vendor_booking_status
        new_status_id = int(request.data.get("vendor_booking_status", current_status_id))

        # No status change → no validation
        if new_status_id == current_status_id:
            return super().update(request, *args, **kwargs)

        if request.user.is_superuser:
            return super().update(request, *args, **kwargs)

        current_status = self.get_status_enum_name(current_status_id)
        new_status = self.get_status_enum_name(new_status_id)

        # VALIDATION 1: Enum check
        if not current_status or not new_status:
            raise ValidationError({
                "vendor_booking_status":
                    f"Invalid status transition: {current_status_id} -> {new_status_id}"
            })

        # VALIDATION 2: Check valid transition in DB
        transition = self.get_transition(current_status_id, new_status_id)
        if not transition:
            raise ValidationError({
                "vendor_booking_status":
                    f"Transition from '{current_status}' to '{new_status}' is not allowed."
            })

        # VALIDATION 3: Check role mapping in DB
        allowed_role_ids = self.get_allowed_role_ids_for_transition(transition)
        user_role_ids = self.get_user_role_ids(request.user)

        if not any(role_id in allowed_role_ids for role_id in user_role_ids):
            raise ValidationError({
                "vendor_booking_status":
                    f"Your role(s) {user_role_ids} are not allowed to change status "
                    f"from '{current_status}' to '{new_status}'. Allowed roles: {allowed_role_ids}"
            })

        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        serializer.save(
            modified_by=self.request.user.id,
            modified_on=datetime.now(timezone.utc)
        )

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save()

class ShipmentFilterApi(APIView):
    """
    This View class is used to return shipment details with filter and pagination
    """
    permission_classes = (CozentusPermission,)

    serializer_class = ShipmentReadSerializer

    @extend_schema(request=ShipmentFilterSerializer,responses=ShipmentReadSerializer)
    def post(self, request):
        serializer = ShipmentFilterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            # Pagination
            page_size = data.get("page_size") or 50
            page = data.get("page") or 1
            if page < 1 or page_size < 1:
                return Response(
                    {"message": "page and page size should be positive integer"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Filtering mapping
            filter_dict = {
                "vendor_booking_status": "vendor_booking_status",
                "vendor_booking_number": "vendor_booking_number__icontains",
                "shipper": "shipper__icontains",
                "consignee": "consignee__icontains",
                "transportation_mode": "transportation_mode",
                "service_type": "service_type",
                "cargo_type": "cargo_type",
                "hs_code": "hs_code__icontains",
                "cargo_description": "cargo_description__icontains",
                "marks_and_numbers": "marks_and_numbers__icontains",
                "dangerous_goods_notes": "dangerous_goods_notes__icontains",
                "place_of_receipt": "place_of_receipt__icontains",
                "place_of_delivery": "place_of_delivery__icontains",
                "carrier": "carrier__icontains",
                "carrier_booking_number": "carrier_booking_number__icontains",
                "customer": "customer_id",
                "pol": "pol_id",
                "pod": "pod_id",
                "equipment_type": "equipment_type_id",
                "shipment_type": "shipment_type_id",
                "incoterm": "incoterm",
                "payment_terms": "payment_terms",
                "vessel_name": "vessel_name__icontains",
                "vendor":"vendor_id",
                "origin_agent": "origin_agent_id",
                "destination_agent": "destination_agent_id",
                "notify_party_1": "notify_party_1",
                "notify_party_2": "notify_party_2",
                "created_by": "created_by",
                "modified_by": "modified_by",
            }

            # Build filter kwargs dynamically
            query_dict = {
                filter_dict.get(key): value
                for key, value in data.items()
                if value is not None and filter_dict.get(key)
            }

            # query_dict["is_active"] = True
            # queryset = ShipmentOrder.objects.filter(**query_dict).order_by("vendor_booking_number")
            is_supplyx = (request.user.is_superuser or UserRole.objects.filter(user=request.user, role_id=1).exists())
            # return company related list.
            if is_supplyx:
                base_queryset = ShipmentOrder.objects.filter(**query_dict)
            else:
                company_ids = UserCompany.objects.filter(
                    user=request.user, is_active=True
                ).values_list("company_id", flat=True)

                base_queryset = ShipmentOrder.objects.filter(**query_dict).filter(
                    Q(vendor_id__in=company_ids) |
                    Q(origin_agent_id__in=company_ids) |
                    Q(destination_agent_id__in=company_ids)
                )

            base_queryset = apply_date_time_range_filters(base_queryset, data)

            # status counts
            STATUS_MAP = {
                5: "draft",
                10: "booked",
                15: "confirmed",
                25: "shipped",
                20: "modified",
                30: "cancelled",
            }

            # Initialize counters
            status_counts = (
                base_queryset
                .values("vendor_booking_status")
                .annotate(count=Count("id"))
            )

            # Fill final_counts
            final_counts = {value: 0 for value in STATUS_MAP.values()}
            for item in status_counts:
                status_id = item["vendor_booking_status"]
                key = STATUS_MAP.get(status_id)
                if key:
                    final_counts[key] = item["count"]

            # Sorting
            order_by_dict = {
                "vendor_booking_status": "vendor_booking_status",
                "vendor_booking_number": "vendor_booking_number",
                "shipper": "shipper",
                "consignee": "consignee",
                "transportation_mode": "transportation_mode",
                "service_type": "service_type",
                "cargo_type": "cargo_type",
                "hs_code": "hs_code",
                "place_of_receipt": "place_of_receipt",
                "place_of_delivery": "place_of_delivery",
                "carrier": "carrier",
                "customer": "customer_id",
                "pol": "pol_id",
                "pod": "pod_id",
                "created_on": "created_on",
                "modified_on": "modified_on",
                "is_active": "is_active",
            }

            order_by_field = order_by_dict.get(data.get("order_by"))
            if order_by_field and data.get("order_type") == "desc":
                order_by_field = f"-{order_by_field}"
            if order_by_field:
                base_queryset = base_queryset.order_by(order_by_field)

            # Pagination
            paginator = Paginator(base_queryset, page_size)
            if page > paginator.num_pages and page > 1:
                return Response({"message": "Page not found"}, status=status.HTTP_400_BAD_REQUEST)

            page_obj = paginator.get_page(page)
            output_serializer = self.serializer_class(page_obj, many=True, context={"request": request})

            return Response(
                {"count": base_queryset.count(), **final_counts, "results": output_serializer.data},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(str(e), status=status.HTTP_400_BAD_REQUEST)
