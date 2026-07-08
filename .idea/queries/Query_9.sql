SET FOREIGN_KEY_CHECKS = 0;

  TRUNCATE TABLE empower_time_series_data;
  TRUNCATE TABLE empower_peak_results;
  TRUNCATE TABLE empower_chrom_metadata;
  TRUNCATE TABLE empower_sample_metadata;

  SET FOREIGN_KEY_CHECKS = 1;