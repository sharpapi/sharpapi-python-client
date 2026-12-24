![SharpAPI GitHub cover](https://sharpapi.com/sharpapi-github-php-bg.jpg)

# SharpAPI Python Client SDK

🚀 **Automate Workflows with AI-Powered API**

## Leverage AI API to Streamline Workflows in E-Commerce, Marketing, Content Management, HR Tech, Travel, and More.

[![PyPI Version](https://img.shields.io/pypi/v/sharpapi-python-client.svg)](https://pypi.org/project/sharpapi-python-client/)
[![License](https://img.shields.io/pypi/l/sharpapi-python-client.svg)](https://github.com/sharpapi/sharpapi-python-client/blob/master/LICENSE)
[![PyPI Downloads](https://img.shields.io/pypi/dm/sharpapi-python-client.svg)](https://pypi.org/project/sharpapi-python-client/)
[![Python Version](https://img.shields.io/pypi/pyversions/sharpapi-python-client.svg)](https://www.python.org/downloads/)

#### Save time on repetitive content analysis and generation tasks that your app users perform daily.
**SharpAPI Python Client SDK** enables developers to integrate advanced artificial intelligence capabilities into their Python applications. This SDK simplifies interaction with the SharpAPI services, providing a seamless way to leverage AI for various use cases.


Visit the [SharpAPI.com Website »](https://sharpapi.com/) for more information.

---

## 📚 Table of Contents

- [📦 Installation](#-installation)
- [🔧 Configuration](#-configuration)
- [💡 Features](#-features)
- [💻 Usage](#-usage)
- [🚨 Errors](#-errors)
- [⏱ Timeouts and Waiting](#-timeouts-and-waiting)
- [🗓 Deprecated Methods](#-deprecated-methods)
- [🧪 Testing](#-testing)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [📞 Contact](#-contact)
- [🔗 Links](#-links)

---

## 📦 Installation

You can install the SharpAPI Python Client SDK via **PyPI** using `pip`:

```bash
pip install sharpapi-python-client
```

Alternatively, if you prefer using **Poetry** for dependency management, you can add it to your project:

```bash
poetry add sharpapi-python-client
```

---

## 🔧 Configuration

### 1. **Obtain Your SharpAPI API Key**

Sign up at [SharpAPI.com](https://sharpapi.com/) to obtain your API key.

### 2. **Pass the Key to the Client**

`SharpApiService` takes the key as an argument; it does not read `.env` files or environment variables itself. Keep the key out of your code, for example in an environment variable:

```bash
export SHARP_API_KEY=your_sharpapi_api_key_here
```

```python
import os

from sharpapi import SharpApiService

sharp_api = SharpApiService(api_key=os.environ["SHARP_API_KEY"])
```

If you keep the key in a `.env` file, load it yourself first (for example with `python-dotenv`'s `load_dotenv()`), and add `.env` to your `.gitignore`.

---

## 💡 Features

The **SharpAPI Python Client SDK** offers a comprehensive suite of AI-powered tools to enhance various aspects of your applications:

### **E-Commerce**
- **Generate Product Descriptions** (`product_description`)
- **Streamline Product Categorization** (`product_categories`)
- **Perform Sentiment Analysis on Product Reviews** (`product_review_sentiment`)

### **Content & Marketing Automation**
- **Translate Text for a Global Audience**, with a glossary and terms to keep (`translate`)
- **Translate Whole Documents**: DOCX, XLSX, JSON, YAML and PO files (`translate_document`)
- **Paraphrase and Proofread Any Text** (`paraphrase`, `proofread`)
- **Detect Spam, AI-Written Content and Addresses** (`detect_spam`, `detect_ai`, `detect_address`)
- **Summarize Content and Generate Keywords/Tags** (`summarize_text`, `generate_keywords`)
- **Generate SEO Meta Tags** (`generate_seo_tags`)

### **HR Tech**
- **Generate Job Descriptions** (`generate_job_description`)
- **Identify Related Job Positions and Skills** (`related_job_positions`, `related_skills`)
- **Parse and Extract Information from Resumes** (`parse_resume`)
- **Score a Resume Against a Job Description** (`resume_job_match_score`)

### **Accounting & Finance**
- **Parse Invoices** (`parse_invoice`)
- **Parse Bank Statements** (`parse_bank_statement`)

The product intro, thank-you email, phone and email detection, and travel methods are deprecated: see [Deprecated Methods](#-deprecated-methods).

---

## 💻 Usage

### 🛠 **Basic Example**

```python
from sharpapi import SharpApiService

# Initialize the SharpApiService with your API key
sharp_api = SharpApiService(api_key='YOUR_SHARP_API_KEY')

try:
    # Example: Generate Product Categories
    status_url = sharp_api.product_categories(
        product_name='Lenovo Chromebook Laptop (2023), 14" FHD Touchscreen Slim 3, 8-Core MediaTek Kompanio 520 CPU, 4GB RAM, 128GB Storage',
        language='German',  # Optional
        max_quantity=400,   # Optional
        voice_tone='Neutral',  # Optional
        context='Optional current e-store categories'  # Optional
    )

    # Fetch and print the results
    result_sharp_api_job = sharp_api.fetch_results(status_url)
    if result_sharp_api_job.get_status() == 'success':
        print(result_sharp_api_job.get_result_dict())
except Exception as e:
    print(f"An error occurred: {e}")
```

### 📦 **Reading the Result**

`fetch_results()` returns a `SharpApiJob`. It returns the job even when the job **failed** or was still running when the wait ran out, so check `get_status()` before you read the result.

- `get_result_dict()` returns the result decoded from JSON (a `dict` or `list`).
- `get_result_json()` returns it as an indented JSON string.
- `get_result_object()` returns it exactly as the API sent it, which is a JSON string you would have to `json.loads()` yourself.

### 🛠 **Advanced Example: Parsing a Resume**

```python
from sharpapi import SharpApiService

# Initialize the SharpApiService with your API key
sharp_api = SharpApiService(api_key='YOUR_SHARP_API_KEY')

try:
    # Parse Resume
    status_url = sharp_api.parse_resume(
        file_path='path/to/sample_resume.pdf',
        language='English'  # Optional
    )

    # Fetch and print the parsed resume data
    parsed_resume = sharp_api.fetch_results(status_url)
    print(parsed_resume.get_result_json())
except Exception as e:
    print(f"An error occurred: {e}")
```

### 🌍 **Translating Text with a Glossary**

`glossary` forces how a term is translated, as a `{source: target}` dict or a list of `{"source": ..., "target": ...}` pairs (up to 200). `do_not_translate` lists terms kept exactly as written, such as brand names (up to 200).

```python
status_url = sharp_api.translate(
    'Send the invoice from SharpAPI to the client.',
    'German',
    glossary={'invoice': 'Rechnung'},
    do_not_translate=['SharpAPI'],
)
```

### 📄 **Translating a Document**

`translate_document()` translates a DOCX, XLSX, JSON, YAML or PO file (up to 20 MB and 100,000 words) and keeps its formatting. It takes the same optional `context`, `voice_tone`, `glossary` and `do_not_translate` as `translate()`. `download_translated_file()` saves the result:

```python
status_url = sharp_api.translate_document('pricing.docx', 'German', glossary={'invoice': 'Rechnung'})
job = sharp_api.fetch_results(status_url)

if job.get_status() == 'success':
    sharp_api.download_translated_file(job, 'pricing.de.docx')
    print(job.get_result_dict()['translated_words'])
```

The download link in the result is valid for 24 hours; `fetch_results()` gives a fresh one each time. The file is deleted 7 days after the job was created, and `download_translated_file()` then raises `TranslatedFileDownloadError`. For JSON, YAML and PO files the result also has the translated file as text in `content`.

### 🏦 **Parsing a Bank Statement**

`parse_bank_statement()` reads a text or scanned PDF, a JPG, PNG or TIFF image, or a CSV export (up to 20 MB and 50 pages). `categories` replaces the built-in transaction categories with your own (up to 50):

```python
status_url = sharp_api.parse_bank_statement('statement.pdf', categories=['Rent', 'Payroll', 'Software'])
job = sharp_api.fetch_results(status_url)

if job.get_status() == 'success':
    statement = job.get_result_dict()
    if not statement['reconciliation']['balanced']:
        print('Check pages', statement['reconciliation']['suspect_pages'])
    for transaction in statement['transactions']:
        print(transaction['date'], transaction['amount'], transaction['category'])
```

A statement that does not add up still finishes with status `success`, so check `reconciliation.balanced` and `suspect_pages`. The result is erased 7 days after the job was created: fetching it after that raises `BankStatementResultExpiredError`, so store the result yourself.

---

## 🚨 Errors

When the API answers with an HTTP error, the client raises `SharpApiError`. It is a subclass of `requests.HTTPError`, so existing `except requests.HTTPError` code keeps working. Its message is the API's own message, and it carries:

- `status_code`;
- `errors`: the field errors of a `422` validation error;
- `reason`, `estimated_words` and `remaining_words`: set on a `402` when an upload needs more words than your quota has left;
- `response_data`: the whole decoded error body.

`translate_document()` and `parse_bank_statement()` check the upload before a job exists, so an unsupported or unreadable file, too many words or pages, or too many categories raise `SharpApiError` straight away.

```python
from sharpapi import SharpApiError

try:
    status_url = sharp_api.parse_bank_statement('statement.pdf')
except SharpApiError as e:
    if e.reason == 'insufficient_quota':
        print(f'Needs {e.estimated_words} words, {e.remaining_words} left.')
    else:
        print(e.status_code, e)
```

---

## ⏱ Timeouts and Waiting

- Each HTTP request times out after `request_timeout` seconds (default 30): `SharpApiService(api_key, request_timeout=60)`. A timeout raises `requests.exceptions.Timeout`.
- `fetch_results()` polls for up to 180 seconds (`api_job_status_polling_wait`). Document translation and bank statements can take 10 minutes or more, so they wait up to 900 seconds (`long_job_polling_wait`).
- Pass `max_wait` to change the wait for one call: `sharp_api.fetch_results(status_url, max_wait=1200)`.

---

## 🗓 Deprecated Methods

These methods call SharpAPI endpoints that stop working on **2027-06-16**. They issue a `DeprecationWarning` now and will be removed in the first release after that date:

- `generate_product_intro`
- `generate_thank_you_email`
- `detect_phones`
- `detect_emails`
- `travel_review_sentiment`
- `tours_and_activities_product_categories`
- `hospitality_product_categories`

---

## 🧪 Testing

This project uses Python's built-in `unittest` framework for testing.

### **Running Tests**

Ensure that you are in the project's root directory and that all dependencies are installed via Poetry or `pip`.

#### **Using Poetry:**

1. **Activate Poetry Shell:**

    ```bash
    poetry shell
    ```

2. **Run Tests:**

    ```bash
    python -m unittest discover tests
    ```

#### **Using pip and Virtual Environment:**

1. **Activate Your Virtual Environment:**

    ```bash
    source venv/bin/activate  # On Windows, use `venv\Scripts\activate`
    ```

2. **Run Tests:**

    ```bash
    python -m unittest discover tests
    ```

---

### **Key Components:**

- **`src/sharpapi/`**: Contains the main SDK code.
  - **`dto/`**: Data Transfer Objects for handling request and response data.
  - **`enums/`**: Enumerations for standardized values across the SDK.
  - **`sharp_api_service.py`**: Core service class to interact with SharpAPI endpoints.
- **`tests/`**: Contains unit tests for the SDK using Python's `unittest` framework.
- **`pyproject.toml`**: Configuration file managed by Poetry for dependencies and packaging.
- **`LICENSE`**: Licensing information.
- **`README.md`**: Project documentation.
- **`venv/`**: Virtual environment directory (should be excluded from version control).

---

## 🤝 Contributing

Contributions are welcome! Whether you're reporting a bug, suggesting an enhancement, or submitting a pull request, your input is valuable to us.

### **How to Contribute:**

1. **Fork the Repository**

    Click the [Fork](https://github.com/sharpapi/sharpapi-python-client/fork) button at the top-right corner of the repository page.

2. **Clone Your Fork**

    ```bash
    git clone https://github.com/yourusername/sharpapi-python-client.git
    cd sharpapi-python-client
    ```

3. **Create a New Branch**

    ```bash
    git checkout -b feature/YourFeatureName
    ```

4. **Make Your Changes**

    Implement your feature or fix. Ensure that your code adheres to the project's coding standards.

5. **Run Tests**

    Ensure all tests pass before committing your changes.

    ```bash
    poetry shell
    python -m unittest discover tests
    ```

6. **Commit Your Changes**

    ```bash
    git commit -m "Add feature XYZ"
    ```

7. **Push to Your Fork**

    ```bash
    git push origin feature/YourFeatureName
    ```

8. **Create a Pull Request**

    Navigate to the original repository and click on "Compare & pull request." Provide a clear description of your changes.

### **Coding Standards:**

- Follow [PEP 8](https://pep8.org/) style guidelines.
- Write clear and concise docstrings for all modules, classes, and methods.
- Ensure that all new features are accompanied by corresponding unit tests.

---

## 📄 License

This project is licensed under the [MIT License](https://github.com/sharpapi/sharpapi-python-client/blob/master/LICENSE).

---

## 📞 Contact

For any questions, support, or inquiries, feel free to reach out:

- **Email**: [contact@sharpapi.com](mailto:contact@sharpapi.com)
- **Website**: [https://sharpapi.com](https://sharpapi.com/)
- **GitHub**: [https://github.com/sharpapi/sharpapi-python-client](https://github.com/sharpapi/sharpapi-python-client)

---

## 📝 Changelog

Please see [CHANGELOG.md](https://github.com/sharpapi/sharpapi-python-client/blob/master/CHANGELOG.md) for more information on what has changed recently.

---

## 📚 Documentation

For detailed usage and API methods, please refer to the [SharpAPI Documentation](https://sharpapi.com/documentation).

---

## 🧰 Additional Resources

- **Poetry Documentation**: [https://python-poetry.org/docs/](https://python-poetry.org/docs/)
- **Python `unittest` Documentation**: [https://docs.python.org/3/library/unittest.html](https://docs.python.org/3/library/unittest.html)
- **SharpAPI Documentation**: [https://sharpapi.com/documentation](https://sharpapi.com/documentation)

---
## Social Media

🚀 For the latest news, tutorials, and case studies, don't forget to follow us on:
- [SharpAPI X (formerly Twitter)](https://x.com/SharpAPI)
- [SharpAPI YouTube](https://www.youtube.com/@SharpAPI)
- [SharpAPI Vimeo](https://vimeo.com/SharpAPI)
- [SharpAPI LinkedIn](https://www.linkedin.com/products/a2z-web-ltd-sharpapicom-automate-with-aipowered-api/)
- [SharpAPI Facebook](https://www.facebook.com/profile.php?id=61554115896974)

---

## 🔗 Links

Learn more about [all SharpAPI APIs](https://sharpapi.com/en/catalog) on SharpAPI.com.

APIs this client calls, on SharpAPI.com:

- [Resume/CV Parsing API](https://sharpapi.com/en/catalog/ai/hr-tech/resume-cv-parsing)
- [Resume/CV Job Match Score API](https://sharpapi.com/en/catalog/ai/hr-tech/resume-cv-job-match-score)
- [Job Description Generator API](https://sharpapi.com/en/catalog/ai/hr-tech/job-description-generator)
- [Related Skills Generator API](https://sharpapi.com/en/catalog/ai/hr-tech/related-skills-generator)
- [Related Job Positions Generator API](https://sharpapi.com/en/catalog/ai/hr-tech/related-job-positions-generator)
- [Product Description Generator API](https://sharpapi.com/en/catalog/ai/e-commerce/product-description-generator)
- [Product Categorization API](https://sharpapi.com/en/catalog/ai/e-commerce/product-categorization)
- [Product Review Sentiment Checker API](https://sharpapi.com/en/catalog/ai/e-commerce/product-review-sentiment-checker)
- [Advanced Text Translator API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/advanced-text-translator)
- [Document Translation API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/document-translator)
- [Paraphrase Text API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/paraphrase-text)
- [Proofread & Grammar Checker API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/proofread-grammar-checker)
- [Summarize Text API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/summarize-text)
- [Keywords/Tags Generator API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/keywords-tags-generator)
- [Spam Detector API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/spam-detector)
- [AI Content Detector API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/ai-content-detector)
- [Address Detector API](https://sharpapi.com/en/catalog/ai/content-marketing-automation/address-detector)
- [SEO & Social Media Tags Generator API](https://sharpapi.com/en/catalog/ai/seo/seo-social-media-tags-generator)
- [Invoice Parsing API](https://sharpapi.com/en/catalog/ai/accounting-finance/invoice-parser)
- [Bank Statement Parser API](https://sharpapi.com/en/catalog/ai/accounting-finance/bank-statement-parser)

SharpAPI is a product of [A2Z WEB PTE. LTD.](https://a2zweb.co/).

---

Happy Coding! 🚀
