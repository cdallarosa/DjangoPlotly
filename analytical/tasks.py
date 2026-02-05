# analytical/tasks.py
# Celery tasks for Empower file importing using the new unified key architecture

import os
import logging
from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

# Import the new processing modules from analytical app
from analytical.management.database import process_ars, process_arw

logger = logging.getLogger(__name__)

# ========== EMPOWER CONFIGURATION ==========
EMPOWER_IMPORT_FOLDER = "/mnt/fs2/Chris Dallarosa/Database Imports"
EMPOWER_REPORTED_FOLDER = "/mnt/fs2/DjangoRawData/Empower/Imported"
EMPOWER_ERROR_FOLDER = "/mnt/fs2/DjangoRawData/Empower/Error Files"
EMPOWER_PROCESSED_FILES_LOG = os.path.join(settings.BASE_DIR, 'empower_processed_files.txt')


def load_empower_processed_files():
    """Load list of already processed Empower files"""
    if os.path.exists(EMPOWER_PROCESSED_FILES_LOG):
        with open(EMPOWER_PROCESSED_FILES_LOG, 'r') as f:
            return set(line.strip() for line in f if line.strip())
    return set()


def save_empower_processed_file(filename):
    """Mark an Empower file as processed"""
    with open(EMPOWER_PROCESSED_FILES_LOG, 'a') as f:
        f.write(f"{filename}\n")


@shared_task(name='analytical.import_empower_files', bind=True)
def import_empower_files(self):
    """
    Import Empower .ars and .arw files using the new unified key architecture.

    This task:
    1. Processes .ars files (metadata + peaks) -> EmpowerSampleMetadata, EmpowerPeakResults
    2. Processes .arw files (time series) -> EmpowerTimeSeriesData, EmpowerChromMetadata
    3. Column logbook tracking happens automatically during .ars import
    4. Pressure statistics calculated automatically during .arw import

    No post-processing needed - all operations are integrated into the import scripts.
    """

    # Get database name from settings
    db_name = settings.DATABASES['default']['NAME']

    # Check if import is already running
    if cache.get('empower_import_lock'):
        logger.warning("Empower import already in progress")
        return "Import already in progress"

    # Set lock
    cache.set('empower_import_lock', True, timeout=3600)  # 1 hour timeout

    try:
        # Update task state
        self.update_state(state='PROGRESS', meta={'current': 0, 'total': 100, 'status': 'Starting import...'})

        # Validate directories
        if not os.path.isdir(EMPOWER_IMPORT_FOLDER):
            raise Exception(f"Import folder '{EMPOWER_IMPORT_FOLDER}' does not exist")

        if not os.path.isdir(EMPOWER_REPORTED_FOLDER):
            raise Exception(f"Reported folder '{EMPOWER_REPORTED_FOLDER}' does not exist")

        # Get list of files to process
        processed_files = load_empower_processed_files()
        all_files = os.listdir(EMPOWER_IMPORT_FOLDER)

        ars_files = [f for f in all_files if f.endswith('.ars')]
        arw_files = [f for f in all_files if f.endswith('.arw')]

        total_files = len(ars_files) + len(arw_files)

        if total_files == 0:
            logger.info("No new files to process")
            return "No new files to process"

        logger.info(f"Found {len(ars_files)} .ars files and {len(arw_files)} .arw files to process")

        # Process .ars files (metadata + peaks)
        # Note: The process_files function processes ALL files in the directory at once
        # Column logbook updates happen automatically in process_ars.py
        if ars_files:
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': 10,
                    'total': 100,
                    'status': f'Processing {len(ars_files)} .ars files (metadata + peaks)...'
                }
            )
            logger.info(f"Processing {len(ars_files)} .ars files...")

            ars_results = process_ars.process_files(
                directory=EMPOWER_IMPORT_FOLDER,
                reported_folder=EMPOWER_REPORTED_FOLDER,
                error_folder=EMPOWER_ERROR_FOLDER
            )

            logger.info(
                f"ARS import complete: {ars_results['successful']} successful, "
                f"{ars_results['failed']} failed"
            )

            # Mark all ars files as processed
            for filename in ars_files:
                save_empower_processed_file(filename)

        # Process .arw files (time series data)
        # Pressure statistics calculated automatically in process_arw.py
        if arw_files:
            self.update_state(
                state='PROGRESS',
                meta={
                    'current': 50,
                    'total': 100,
                    'status': f'Processing {len(arw_files)} .arw files (time series)...'
                }
            )
            logger.info(f"Processing {len(arw_files)} .arw files...")

            arw_results = process_arw.process_files(
                directory=EMPOWER_IMPORT_FOLDER,
                reported_folder=EMPOWER_REPORTED_FOLDER,
                error_folder=EMPOWER_ERROR_FOLDER,
                use_orm=True
            )

            logger.info(
                f"ARW import complete: {arw_results['successful']} successful, "
                f"{arw_results['failed']} failed"
            )

            # Mark all arw files as processed
            for filename in arw_files:
                save_empower_processed_file(filename)

        # Update last import time
        cache.set('empower_last_import', timezone.now().isoformat())

        # Complete
        self.update_state(
            state='SUCCESS',
            meta={'current': 100, 'total': 100, 'status': 'Import completed'}
        )

        result_message = (
            f"File import completed successfully! "
            f"Processed {total_files} files ({len(ars_files)} .ars, {len(arw_files)} .arw)"
        )
        logger.info(result_message)
        return result_message

    except Exception as e:
        logger.error(f"Empower import error: {str(e)}", exc_info=True)
        self.update_state(state='FAILURE', meta={'exc': str(e)})
        raise

    finally:
        # Always remove lock
        cache.delete('empower_import_lock')


def get_empower_import_status():
    """Get current Empower import status"""
    status = {
        'folder': EMPOWER_IMPORT_FOLDER,
        'reported_folder': EMPOWER_REPORTED_FOLDER,
        'last_import': cache.get('empower_last_import'),
        'is_locked': cache.get('empower_import_lock') is not None
    }

    if os.path.isdir(EMPOWER_IMPORT_FOLDER):
        processed_files = load_empower_processed_files()
        all_files = os.listdir(EMPOWER_IMPORT_FOLDER)

        status['pending_ars'] = len([f for f in all_files if f.endswith('.ars') and f not in processed_files])
        status['pending_arw'] = len([f for f in all_files if f.endswith('.arw') and f not in processed_files])
        status['total_processed'] = len(processed_files)
        status['files_exist'] = status['pending_ars'] > 0 or status['pending_arw'] > 0
    else:
        status['error'] = 'Import folder not accessible'
        status['files_exist'] = False

    return status


def reset_empower_import_tracking():
    """
    Reset Empower import tracking.
    This clears the processed files log and cache.
    """
    # Clear processed files log
    if os.path.exists(EMPOWER_PROCESSED_FILES_LOG):
        os.remove(EMPOWER_PROCESSED_FILES_LOG)

    # Clear cache
    cache.delete('empower_last_import')
    cache.delete('empower_import_lock')

    logger.info("Empower import tracking reset")
    return "Empower import tracking reset"
