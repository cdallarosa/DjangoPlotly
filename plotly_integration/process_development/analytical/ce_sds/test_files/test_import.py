"""
Test script to debug CE-SDS data import issues
"""
import os
import sys
import django

# Setup Django environment
sys.path.append('/')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'djangoProject.settings')
django.setup()

from plotly_integration.models import CESDSTimeSeries, CESDSMetadata
from plotly_integration.process_development.analytical.ce_sds.test_files.process_asc import parse_asc_file


def test_parse_file():
    """Test parsing the ASC file"""
    file_path = r"/plotly_integration/process_development/analytical/ce_sds/test_files/NR FD-003-001 8-13-2025 6-06-25 AM.dat.asc"
    
    print("\n" + "="*60)
    print("TESTING FILE PARSING")
    print("="*60)
    
    try:
        metadata, df = parse_asc_file(file_path)
        
        print("\nMetadata extracted:")
        for key, value in metadata.items():
            print(f"  {key}: {value}")
        
        print(f"\nDataFrame info:")
        print(f"  Shape: {df.shape}")
        print(f"  Columns: {list(df.columns)}")
        print(f"  First 5 rows:")
        print(df.head())
        print(f"\n  Last 5 rows:")
        print(df.tail())
        
        # Check for NaN or infinite values
        print(f"\n  NaN values per column:")
        print(df.isnull().sum())
        print(f"\n  Infinite values check:")
        import numpy as np
        for col in df.columns:
            if col != 'time_min':
                inf_count = np.isinf(df[col]).sum()
                if inf_count > 0:
                    print(f"    {col}: {inf_count} infinite values")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR parsing file: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_database_connection():
    """Test database connectivity"""
    print("\n" + "="*60)
    print("TESTING DATABASE CONNECTION")
    print("="*60)
    
    try:
        # Test metadata table
        count = CESDSMetadata.objects.count()
        print(f"✓ CESDSMetadata table accessible - {count} records")
        
        # Test time series table
        count = CESDSTimeSeries.objects.count()
        print(f"✓ CESDSTimeSeries table accessible - {count} records")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR with database: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_simple_insert():
    """Test a simplified database insert"""
    print("\n" + "="*60)
    print("TESTING SIMPLIFIED DATABASE INSERT")
    print("="*60)
    
    file_path = r"/plotly_integration/process_development/analytical/ce_sds/test_files/NR FD-003-001 8-13-2025 6-06-25 AM.dat.asc"
    
    try:
        # Parse file
        metadata_dict, df = parse_asc_file(file_path)
        
        # Extract key fields
        sample_id_full = metadata_dict.get('Sample ID', ['Unknown'])[0]
        print(f"\nSample ID: {sample_id_full}")
        
        # Try to find existing record
        existing = CESDSMetadata.objects.filter(sample_id_full=sample_id_full).first()
        if existing:
            print(f"Found existing metadata record ID: {existing.id}")
            # Delete existing time series data
            deleted = CESDSTimeSeries.objects.filter(metadata=existing).delete()[0]
            print(f"Deleted {deleted} existing time series records")
            metadata = existing
        else:
            print("Creating new metadata record...")
            
            # Create with minimal required fields
            metadata = CESDSMetadata.objects.create(
                original_file_name=os.path.basename(file_path),
                sample_id_full=sample_id_full,
                sample_id_clean=sample_id_full,
                sample_prefix='NR',
                sample_set_id=12345,  # Simple test ID
                sample_set_name='Test_Set',
                data_file_path=metadata_dict.get('Data File', [''])[0],
                method_path=metadata_dict.get('Method', [''])[0],
                user_name=metadata_dict.get('User Name', [''])[0],
                acquisition_datetime=None,  # Skip datetime parsing for now
                sampling_rate=2.0,
                total_data_points=3601,
                x_axis_title='Minutes',
                y_axis_title='AU',
                x_axis_multiplier=0.016667,
                y_axis_multiplier=1e-006
            )
            print(f"✓ Created metadata record ID: {metadata.id}")
        
        # Insert a small batch of time series data as a test
        print(f"\nInserting first 10 time series records as test...")
        
        test_records = []
        for i in range(min(10, len(df))):
            row = df.iloc[i]
            ts = CESDSTimeSeries(
                metadata=metadata,
                time_min=float(row['time_min']),
                channel_1=float(row['channel_1']),
                channel_2=float(row['channel_2']),
                channel_3=float(row['channel_3'])
            )
            test_records.append(ts)
        
        CESDSTimeSeries.objects.bulk_create(test_records)
        
        # Verify
        count = CESDSTimeSeries.objects.filter(metadata=metadata).count()
        print(f"✓ Successfully inserted {count} test records")
        
        # Now try full dataset
        print(f"\nAttempting full dataset insert ({len(df)} records)...")
        
        # Delete test records first
        CESDSTimeSeries.objects.filter(metadata=metadata).delete()
        
        # Insert all records in batches
        batch_size = 500
        total_inserted = 0
        
        for i in range(0, len(df), batch_size):
            batch_df = df.iloc[i:i+batch_size]
            batch_records = []
            
            for _, row in batch_df.iterrows():
                ts = CESDSTimeSeries(
                    metadata=metadata,
                    time_min=float(row['time_min']),
                    channel_1=float(row['channel_1']),
                    channel_2=float(row['channel_2']),
                    channel_3=float(row['channel_3'])
                )
                batch_records.append(ts)
            
            CESDSTimeSeries.objects.bulk_create(batch_records)
            total_inserted += len(batch_records)
            print(f"  Inserted batch: {total_inserted}/{len(df)} records")
        
        # Final verification
        final_count = CESDSTimeSeries.objects.filter(metadata=metadata).count()
        print(f"\n✓ FINAL: Successfully inserted {final_count} records for {sample_id_full}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR in simple insert: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("CE-SDS IMPORT DEBUGGING")
    print("="*60)
    
    # Run tests
    parse_ok = test_parse_file()
    db_ok = test_database_connection()
    
    if parse_ok and db_ok:
        insert_ok = test_simple_insert()
        
        if insert_ok:
            print("\n✅ ALL TESTS PASSED - Import should work!")
        else:
            print("\n⚠️ Database insert failed - check error messages above")
    else:
        print("\n⚠️ Basic tests failed - fix issues before attempting import")

if __name__ == "__main__":
    main()