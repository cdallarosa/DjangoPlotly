UPDATE akta_result
SET report_name = TRIM(
    SUBSTRING_INDEX(SUBSTRING_INDEX(result_path, '/', -1), ' ',
        (LENGTH(SUBSTRING_INDEX(result_path, '/', -1)) - LENGTH(SUBSTRING_INDEX(SUBSTRING_INDEX(result_path, '/', -1), ' ', -1))) /
        (LENGTH(SUBSTRING_INDEX(SUBSTRING_INDEX(result_path, '/', -1), ' ', 1)) + 1)
    )
)
WHERE result_path LIKE '%:Chrom.1:Run Log';
