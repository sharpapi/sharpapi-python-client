# Changelog

## 1.3.0

### Added

- `translate_document()` for `POST /content/translate_document` (DOCX, XLSX, JSON, YAML and PO files), and `download_translated_file()`, which saves the translated file without sending the API key to the S3 link.
- `parse_bank_statement()` for `POST /finance/parse_bank_statement`. Fetching a result after it was erased (7 days) raises `BankStatementResultExpiredError`.
- `resume_job_match_score()`, `parse_invoice()`, `product_description()`, `detect_ai()` and `detect_address()`.
- `glossary` and `do_not_translate` on `translate()`. Leaving them out sends the same request as before.
- `SharpApiError`, a `requests.HTTPError` subclass carrying the API message, `status_code`, `errors`, and for a 402 `reason`, `estimated_words` and `remaining_words`.
- `request_timeout` (default 30 seconds) on every HTTP request.
- `SharpApiJob.get_result_dict()`, which decodes the JSON result.
- `fetch_results(status_url, max_wait=None)`. Document translation and bank statements wait up to 900 seconds by default (`long_job_polling_wait`).

### Deprecated

- `generate_product_intro`, `generate_thank_you_email`, `detect_phones`, `detect_emails`, `travel_review_sentiment`, `tours_and_activities_product_categories` and `hospitality_product_categories` issue a `DeprecationWarning`: their endpoints stop working on 2027-06-16.

### Fixed

- `quota()` no longer crashes for subscribers: `trial_ends` is `null` when there is no trial, and timestamps ending in `Z` now parse on Python 3.10. `current_subscription_reset` and `requests_per_minute` are now read too.
- `get_result_json()` no longer encodes the JSON result a second time.
- Uploaded files are closed after the request.
- The User-Agent reports the installed version.
- The README no longer says the client reads `SHARP_API_KEY` from `.env`.

### Changed

- `urllib3` must be 2.8.0 or newer (security fixes).
- `poetry.lock` is no longer tracked.
- Releases are published to PyPI by GitHub Actions.

Earlier releases are listed on [GitHub](https://github.com/sharpapi/sharpapi-python-client/releases).
