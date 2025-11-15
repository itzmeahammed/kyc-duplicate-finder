# 🧾 KYC Duplicate Finder — Advanced Identity Verification System

A powerful Streamlit application for detecting duplicate users and fraudulent identity documents in KYC (Know Your Customer) and banking compliance workflows. The system ingests multiple identity documents (Passport, Aadhaar, PAN, Driving Licence), extracts key information, and performs intelligent pairwise comparisons to flag duplicates, mismatches, and potential fraud.

## ✨ Features

### 📄 Document Processing
- **Multi-format Support**: Upload JPG, PNG images or PDF documents
- **Batch Processing**: Process multiple documents simultaneously
- **OCR Extraction**: Tesseract-based text extraction from identity documents
- **PDF Handling**: Automatic PDF to image conversion using pdfplumber

### 🔍 Advanced Detection
- **Face Recognition**: OpenCV HaarCascade face detection
- **Perceptual Hashing**: pHash algorithm for photo similarity matching
- **Smart Parsing**: Intelligent parsers for Indian ID documents (Aadhaar, PAN, Driving Licence, Passport)
- **Regex Patterns**: Heuristic-based field extraction and validation
- **Fuzzy Matching**: RapidFuzz for flexible name and text matching

### 📊 Intelligent Analysis
- **Weighted Scoring**: Multi-factor similarity scoring
  - Name Similarity: 50% weight
  - Date of Birth Match: 30% weight
  - Photo Similarity: 20% weight
- **Pairwise Comparisons**: Comprehensive cross-document analysis
- **Duplicate Detection**: Automatic flagging of potential duplicate users
- **Mismatch Alerts**: Identifies inconsistencies across documents
- **Fraud Detection**: Flags suspicious patterns and anomalies

### 🎨 User Interface
- **Tabbed Interface**: Organized workflow with multiple tabs
- **Real-time Visualization**: Live processing and results display
- **Configurable Thresholds**: Adjustable similarity and matching thresholds
- **JSON Reports**: Downloadable detailed analysis reports
- **Clean Dashboard**: Intuitive and user-friendly design

### ⚙️ Customization
- **Threshold Tuning**: Adjustable similarity thresholds in sidebar
- **Flexible Parsing**: Adaptable document parsing rules
- **Extensible Architecture**: Easy to add new document types

## 🛠️ Tech Stack

### Core Framework
- **Streamlit**: Interactive web application framework
- **Python 3.8+**: Programming language

### Image & Document Processing
- **Pillow (PIL)**: Image manipulation and processing
- **OpenCV**: Computer vision and face detection
- **pdfplumber**: PDF document parsing
- **ImageHash**: Perceptual hashing for image similarity

### Text Processing & Matching
- **Tesseract OCR**: Optical character recognition
- **RapidFuzz**: Fuzzy string matching and comparison
- **dateparser**: Date parsing and normalization
- **Regex**: Pattern matching for field extraction

### Data Processing
- **NumPy**: Numerical computing
- **Pandas**: Data manipulation and analysis

## 📋 Requirements

### System Requirements
- Python 3.8 or higher
- 2GB RAM minimum (4GB recommended)
- Modern web browser

### External Dependencies
- **Tesseract OCR** (required for text extraction)
- **OpenCV Haarcascades** (bundled with cv2)
- **Poppler** (optional, for enhanced PDF processing)

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone git@github.com:itzmeahammed/kyc-duplicate-finder.git
cd kyc_duplicate_detector
```

### 2. Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 4. Install System Tools

#### Tesseract OCR (Required)
- **Windows**: Download from https://github.com/UB-Mannheim/tesseract/wiki
  - Install and note the installation path
  - Update path in app.py if needed: `pytesseract.pytesseract.pytesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'`

- **macOS**: 
  ```bash
  brew install tesseract
  ```

- **Linux (Debian/Ubuntu)**:
  ```bash
  sudo apt-get install tesseract-ocr
  ```

#### OpenCV (Included)
- Haarcascades are bundled via `cv2.data.haarcascades` path

#### Poppler (Optional)
- For enhanced PDF processing
- **Windows**: Download from https://github.com/oschwartz10612/poppler-windows/releases/
- **macOS**: `brew install poppler`
- **Linux**: `sudo apt-get install poppler-utils`

## ▶️ Usage

### Running the Application
```bash
streamlit run app.py
```

Then open the local URL shown in your terminal (typically `http://localhost:8501`)

### Workflow
1. **Upload Documents**: Drag & drop or select identity documents (JPG, PNG, PDF)
2. **Configure Settings**: Adjust thresholds in the sidebar
3. **Process**: Click process button to analyze documents
4. **Review Results**: View similarity scores and flags
5. **Export**: Download JSON report for further analysis

### Document Types Supported
- **Aadhaar**: Indian unique identity number
- **PAN**: Permanent Account Number (tax ID)
- **Passport**: International travel document
- **Driving Licence**: Driver's license
- **Custom**: Extensible for other document types

## ⚙️ Configuration & Tuning

### Threshold Settings (Sidebar)
- **Name Similarity Threshold**: Default 80% (adjust for stricter/lenient matching)
- **Photo Hash Distance Threshold**: Default 10 (lower = stricter)
- **DOB Match Tolerance**: Days allowed for date variations

### pHash Distance Interpretation
- **≤ 10**: Usually same person photo (high confidence)
- **10–20**: Borderline - manual review recommended
- **> 20**: Often different person (low confidence)

### OCR Optimization
- Use high-quality scans (300+ DPI recommended)
- Ensure good lighting and contrast
- Crop documents to remove borders
- If OCR fails, try preprocessing the image

### Performance Tips
- Process documents in batches of 5-10 for optimal performance
- Use PDF format for multi-page documents
- Clear cache periodically for better memory usage

## 📊 Output Format

### JSON Report Structure
```json
{
  "documents": [
    {
      "filename": "document.jpg",
      "document_type": "Aadhaar",
      "extracted_data": {
        "name": "John Doe",
        "dob": "1990-01-15",
        "photo_hash": "abc123..."
      }
    }
  ],
  "comparisons": [
    {
      "doc1": "document1.jpg",
      "doc2": "document2.jpg",
      "similarity_score": 0.95,
      "name_similarity": 0.98,
      "dob_match": true,
      "photo_similarity": 0.92,
      "flags": ["DUPLICATE_DETECTED"]
    }
  ]
}
```

## 🔍 Supported Document Parsers

### Aadhaar
- Extracts: Name, DOB, Gender, Address
- Validation: 12-digit number format

### PAN
- Extracts: Name, DOB, PAN number
- Validation: 10-character alphanumeric format

### Passport
- Extracts: Name, DOB, Passport number
- Validation: International format

### Driving Licence
- Extracts: Name, DOB, License number
- Validation: Regional format support

## 🐛 Troubleshooting

### Common Issues

**OCR Not Working**
- Verify Tesseract is installed correctly
- Check installation path in app.py
- Try with high-quality document scans

**Face Detection Failing**
- Ensure photo is clear and frontal
- Check image quality and resolution
- Verify OpenCV is installed

**PDF Processing Issues**
- Use pdfplumber (default) or install poppler
- Ensure PDF is not password-protected
- Try converting PDF to images manually

**Memory Issues**
- Process fewer documents at once
- Clear browser cache
- Restart Streamlit application

**Slow Performance**
- Reduce image resolution
- Disable unnecessary features
- Use faster hardware

## 📚 API Reference

### Main Functions
- `extract_from_document()`: Extract data from single document
- `compare_documents()`: Compare two documents
- `detect_duplicates()`: Find duplicate users
- `generate_report()`: Create JSON report

## 🛡️ Disclaimer & Legal

This tool is designed to **assist** KYC/compliance teams in their verification workflows. 

**Important:**
- Always perform human review before making final decisions
- Use only for authorized KYC and compliance purposes
- Comply with local data protection regulations (GDPR, CCPA, etc.)
- Maintain confidentiality of extracted personal information
- Keep audit logs of all processing activities

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## 📧 Support

For issues, questions, or suggestions, please open an issue on the GitHub repository.

## 🙏 Acknowledgments

- Streamlit team for the excellent framework
- OpenCV community for computer vision tools
- Tesseract team for OCR capabilities
- All open-source contributors

---

**Secure Your KYC Process! 🔐✨**
