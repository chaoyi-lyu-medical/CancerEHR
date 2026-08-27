# Controlled-access release rebuild for the second revision

## Scope

This directory contains a reproducible release rebuild that addresses only
the released-data contradictions identified by Reviewers 2 and 4. It does not
change the restricted source, infer cohort provenance, infer cardiovascular
diagnoses, create ICD-10 codes, assign laboratory units, impute missing values,
translate free text, or add fields unrelated to the requested corrections.

The source archives and source CSV remain unchanged. The pipeline opens the
path supplied with `--source` read-only and refuses to overwrite an existing
output directory.

## Confirmed cohort provenance

The authors confirmed that patients could have any underlying disease, while
their upstream complication record had to contain at least one of eight
cardiovascular categories: coronary heart disease, hypertension, heart failure,
arrhythmia, valvular heart disease, cardiomyopathy, congenital heart disease, or
vascular disease. This is an upstream cohort-construction rule. The release
rebuild retains the supplied cohort of 38,509 patients and does not infer or
reapply that rule from the four diagnosis-text fields in the restricted CSV.

The current 939-column source header contains no explicitly named `并发症` or
`合并症` field and no field named for any of those eight categories. Accordingly,
the pipeline reports this structural fact in aggregate QC but does not
claim that the upstream rule can be reconstructed from this CSV alone.

## Implemented corrections

1. A single global `patient_pseudo_id` is generated with domain-separated
   HMAC-SHA-256. The secret is read only from `CWC_EHR_HMAC_KEY`; neither the
   secret nor a source-to-release mapping is written.
   The stable pseudonymization namespace is retained from the reviewed rebuild
   so the version 1.0.0 pipeline reproduces the released identifiers exactly.
2. Each patient receives one deterministic HMAC-derived date offset in the
   inclusive range -30 to +30 days. The same offset is applied to admission,
   discharge, and examination dates.
3. `patient_info.csv` has exactly one row per patient. Age is defined as age at
   the earliest admission in the source. Date of birth and address are omitted.
   Sex is retained as the verified source code: 1 denotes male and 2 denotes
   female.
4. `visit_record.csv` has one row per unique source hospital encounter, defined
   by patient, visit number, admission date, and discharge date. Raw department
   and ward names are replaced by consistent opaque HMAC codes.
5. `diagnosis.csv` retains the source field (`outpatient_or_emergency`,
   `discharge_primary`, `pathology`, or `previous_diagnosis`) and removes only
   exact technical repetition after whitespace normalization. No ICD-10 mapping
   is performed.
6. `lab_test.csv` contains release keys, the consistently shifted examination
   date, and laboratory-value columns only. Source laboratory columns that are
   entirely empty are omitted. Values are carried through without unit
   assignment, normalization, or imputation.
7. The five socioeconomic variables are selected from the source only after
   confirming that the source year equals the unshifted examination year.
   `socioeconomic_index.csv` is linked by pseudonymous patient/laboratory keys
   and shifted examination date. Address, province, city, and source year are
   excluded. Genuine blank values remain blank, and the missingness counts are
   reported.
8. The build emits checksums, row and column counts, date ranges, duplicate
   counts, missingness counts, and key-collision checks without row-level data.
9. Before any release files are created, the build checks the unique diagnosis
   and procedure strings for exact source-ID/address matches and common direct-
   identifier patterns. A non-zero result stops the build for manual review.

## Security requirements

- Run the pipeline only in the approved institutional environment.
- Generate a new production secret of at least 32 random bytes and supply it to
  the process through `CWC_EHR_HMAC_KEY`. Do not put the secret in shell history,
  code, a notebook, a log, or the release package.
- Retain the same secret for every table in one release version. Changing the
  secret changes every patient, encounter, laboratory, and department code.
- Treat generated CSV files as controlled-access health data. The script creates
  the output directory with owner-only permissions where supported.
- Do not upload the restricted source, source archives, secret, or any mapping
  table.

## Aggregate-only checks

From the workspace root, a fast test can scan a prefix of the source and write
only non-identifying counts:

```sh
export CWC_EHR_HMAC_KEY='set-a-secure-test-or-production-secret-of-at-least-32-bytes'
python3 rebuild_release.py \
  --source /approved/path/to/restricted_source.csv \
  --mode audit \
  --max-rows 20000 \
  --qc-report qa_sample.json
```

For a complete aggregate audit, omit `--max-rows` and choose a new report path.
The script never overwrites an existing QC report.

## Full release build

The full build path is deliberately gated. After the source digest and
production secret have been approved, run from the workspace root with a new,
empty destination path:

```sh
export CWC_EHR_HMAC_KEY='institution-generated-secret-of-at-least-32-bytes'
python3 rebuild_release.py \
  --source /approved/path/to/restricted_source.csv \
  --mode build \
  --confirm-full-run \
  --expected-source-sha256 '<approved-source-sha256>' \
  --output-dir release_output_v1
```

The expected outputs are:

- `patient_info.csv`
- `visit_record.csv`
- `diagnosis.csv`
- `lab_test.csv`
- `socioeconomic_index.csv`
- `release_manifest.json`
- `quality_control_report.json`

## Release validation and final metadata

The submitted code archive includes `finalize_release_metadata.py`. After a
full build, run it against the newly generated release directory and write the
validated metadata to a new directory:

```sh
python3 finalize_release_metadata.py \
  --release-dir /approved/path/to/release_output_v1 \
  --output-dir /approved/path/to/final_metadata
```

This stage independently rechecks the five data-file checksums, row counts,
patient foreign keys, encounter foreign keys, and laboratory-record foreign
keys. It emits the final `release_manifest.json` and
`quality_control_report.json` without rewriting row files or writing any
patient-level values. Replace the build-stage JSON files with these two final
metadata files when assembling the seven-file repository package. The QC
report contains aggregate evidence only and does not replace institutional
disclosure review.
