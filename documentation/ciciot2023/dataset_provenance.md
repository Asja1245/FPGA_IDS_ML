# CICIoT2023 Dataset Provenance and Integrity Verification

**Verification date:** 11 December 2026

## Official source

- Dataset: CICIoT2023
- Institution: Canadian Institute for Cybersecurity (CIC)
- Official portal: https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/
- Official archive: `MERGED_CSV.zip`
- Archive contents: 63 merged CSV files (`Merged01.csv`–`Merged63.csv`)

## Local dataset

The local raw dataset is stored in:

`dataset/CICIoT2023/raw/`

The files were initially obtained from the Hugging Face dataset repository:

`bencorn/CIC-IoT-2023`

## Integrity verification

SHA-256 checksums were calculated for every CSV file in the official ZIP archive using `unzip -p`, and compared with the corresponding local raw CSV file.

**Result: 63 out of 63 files matched exactly.**

Therefore, all 63 local raw CSV files are byte-for-byte identical to their corresponding files in the official CIC archive.

## Conclusion

The local CICIoT2023 raw dataset has been verified against the official CIC `MERGED_CSV.zip` archive. The Hugging Face copy used in this project preserves the contents of all 63 official merged CSV files.

The original raw files remain unchanged. Data cleaning and experiment dataset preparation were performed separately.
