# Mercury Bank API Python Library

This library is for use with the **Mercury Bank API**.

⚠️ **Disclaimer:**  
This project is incomplete and is provided **as-is**, with no warranties or guarantees of any kind.

---

## Getting Started

### Prerequisites
- Python 3.9+
- `pip`

---

## Setup Instructions

### 1. Create a virtual environment
```bash
python -m venv venv
```

### 2. Activate the virtual environment

**Windows**
```bash
venv\Scripts\activate
```

**Mac / Linux**
```bash
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Create an `.env` file
Copy the example file and update it with your credentials:
```bash
cp .env.example.txt .env
```

Edit `.env` and set your actual `account_id` and API keys.

### 5. Run the sample
```bash
python example.py
```

---

## Notes
- This library is intended as a starting point or reference implementation.
- Use in production at your own risk.
