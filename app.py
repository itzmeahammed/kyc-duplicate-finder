import io
import os
import re
import json
import base64
from dataclasses import dataclass, asdict
from typing import List, Optional, Tuple, Dict

import streamlit as st
from PIL import Image, ImageOps
import numpy as np

# Optional dependencies (we handle import gracefully)
try:
    import cv2
except Exception:
    cv2 = None

try:
    import pytesseract
except Exception:
    pytesseract = None

try:
    import imagehash
except Exception:
    imagehash = None

try:
    import pdfplumber
except Exception:
    pdfplumber = None

try:
    from rapidfuzz import fuzz
except Exception:
    fuzz = None

try:
    import dateparser
except Exception:
    dateparser = None


# ---------------------- Utilities ----------------------
def bytes_to_pil(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data)).convert("RGB")


def pdf_to_images(pdf_bytes: bytes) -> List[Image.Image]:
    """Coarse PDF text+image extraction using pdfplumber (no external poppler dependency).
    We'll rasterize each page to an image using page.to_image().original"""
    imgs = []
    if pdfplumber is None:
        return imgs
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            try:
                # This uses Pillow under the hood to render
                pil = page.to_image(resolution=200).original.convert("RGB")
                imgs.append(pil)
            except Exception:
                # Fallback: skip page
                pass
    return imgs


def ocr_image(pil: Image.Image) -> str:
    if pytesseract is None:
        return ""
    try:
        # Basic config; user can tweak later
        text = pytesseract.image_to_string(pil)
        return text
    except Exception:
        return ""


def detect_face_and_hash(pil: Image.Image) -> Tuple[Optional[Image.Image], Optional[int], Optional[str]]:
    """Returns (face_image, hamming_distance_identity, hash_hex). distance is None here (single image)."""
    if cv2 is None or imagehash is None:
        return (None, None, None)
    try:
        np_img = np.array(pil)
        gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
        # Try Haar cascade from OpenCV data
        cascade_path = None
        try:
            cascade_path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        except Exception:
            cascade_path = None
        if cascade_path and os.path.exists(cascade_path):
            face_cascade = cv2.CascadeClassifier(cascade_path)
        else:
            return (None, None, None)

        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
        if len(faces) == 0:
            return (None, None, None)
        # Take the largest face by area
        x, y, w, h = sorted(faces, key=lambda b: b[2]*b[3], reverse=True)[0]
        face = pil.crop((x, y, x+w, y+h)).resize((256, 256))
        ph = imagehash.phash(face)
        return (face, None, str(ph))
    except Exception:
        return (None, None, None)


def normalize_name(name: str) -> str:
    name = re.sub(r"[^A-Za-z\s]", " ", name).upper()
    name = re.sub(r"\s+", " ", name).strip()
    return name


def parse_date(text: str) -> Optional[str]:
    if dateparser is None:
        # Very rough fallback: try common dd/mm/yyyy or dd-mm-yyyy or yyyy-mm-dd
        m = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", text)
        if m:
            d, mth, y = m.groups()
            return f"{int(y):04d}-{int(mth):02d}-{int(d):02d}"
        m = re.search(r"\b(\d{4})[/-](\d{1,2})[/-](\d{1,2})\b", text)
        if m:
            y, mth, d = m.groups()
            return f"{int(y):04d}-{int(mth):02d}-{int(d):02d}"
        return None
    try:
        dt = dateparser.parse(text, settings={"DATE_ORDER":"DMY"})
        if dt:
            return dt.strftime("%Y-%m-%d")
    except Exception:
        pass
    return None


# ---------------------- Parsers for Indian IDs ----------------------
def parse_passport(text: str) -> Dict[str, Optional[str]]:
    # Indian passport: 1 letter + 7 digits (e.g., A1234567)
    passport = None
    m = re.search(r"\b([A-Z])\s?(\d{7})\b", text, flags=re.I)
    if m:
        passport = (m.group(1).upper() + m.group(2))
    name = None
    dob = None
    # Heuristics for name/DOB near keywords
    n = re.search(r"\b(Name|Surname|Given Name(?:s)?)[:\s]+([A-Za-z ,.'-]+)", text, flags=re.I)
    if n:
        name = n.group(2)
    d = re.search(r"\b(DOB|Date of Birth|Birth)[:\s]+([0-9A-Za-z/ -]+)", text, flags=re.I)
    if d:
        dob = parse_date(d.group(2))
    return {"id_number": passport, "name": name, "dob": dob}


def parse_pan(text: str) -> Dict[str, Optional[str]]:
    # PAN: 5 letters + 4 digits + 1 letter
    pan = None
    m = re.search(r"\b([A-Z]{5}\d{4}[A-Z])\b", text, flags=re.I)
    if m:
        pan = m.group(1).upper()
    name = None
    n = re.search(r"\b(Name|Permanent Account Number cardholder|Father(?:'s)? Name?)[:\s]+([A-Za-z ,.'-]+)", text, flags=re.I)
    if n:
        name = n.group(2)
    dob = None
    d = re.search(r"\b(DOB|Date of Birth)[:\s]+([0-9A-Za-z/ -]+)\b", text, flags=re.I)
    if d:
        dob = parse_date(d.group(2))
    return {"id_number": pan, "name": name, "dob": dob}


def parse_aadhaar(text: str) -> Dict[str, Optional[str]]:
    # Aadhaar: 12 digits (often grouped 4-4-4)
    aadhaar = None
    m = re.search(r"\b(\d{4}\s?\d{4}\s?\d{4})\b", text)
    if m:
        aadhaar = re.sub(r"\s+", "", m.group(1))
    name = None
    n = re.search(r"\b(Name|Resident|S/O|W/O|D/O)[:\s]+([A-Za-z ,.'-]+)", text, flags=re.I)
    if n:
        name = n.group(2)
    dob = None
    # Aadhaar may have "DOB:" or "Year of Birth:"
    d = re.search(r"\b(DOB|Date of Birth|Year of Birth)[:\s]+([0-9A-Za-z/ -]+)\b", text, flags=re.I)
    if d:
        dob = parse_date(d.group(2))
    return {"id_number": aadhaar, "name": name, "dob": dob}


def parse_dl(text: str) -> Dict[str, Optional[str]]:
    # DL formats vary by state; detect something like TN-12-20110001234 or two letters + numbers
    dl = None
    m = re.search(r"\b([A-Z]{2}\s?-?\d{2}\s?-?\d{4,10})\b", text, flags=re.I)
    if m:
        dl = re.sub(r"\s|-", "", m.group(1)).upper()
    name = None
    n = re.search(r"\b(Name|Holder|DL Holder|Licence Holder)[:\s]+([A-Za-z ,.'-]+)", text, flags=re.I)
    if n:
        name = n.group(2)
    dob = None
    d = re.search(r"\b(DOB|Date of Birth)[:\s]+([0-9A-Za-z/ -]+)\b", text, flags=re.I)
    if d:
        dob = parse_date(d.group(2))
    return {"id_number": dl, "name": name, "dob": dob}


def pick_parser(doc_type: str):
    t = doc_type.lower()
    if "passport" in t:
        return parse_passport
    if "pan" in t:
        return parse_pan
    if "aadhaar" in t or "aadhar" in t:
        return parse_aadhaar
    if "dl" in t or "driving" in t or "license" in t or "licence" in t:
        return parse_dl
    # default: try all
    return None


@dataclass
class KycDoc:
    filename: str
    doc_type: str
    name: Optional[str]
    dob: Optional[str]
    id_number: Optional[str]
    face_hash: Optional[str]
    raw_text: str

    def display_name(self) -> str:
        parts = [self.doc_type.upper()]
        if self.id_number:
            parts.append(self.id_number)
        return " • ".join(parts)


def name_similarity(a: Optional[str], b: Optional[str]) -> Optional[int]:
    if not a or not b:
        return None
    A = normalize_name(a)
    B = normalize_name(b)
    if fuzz is None:
        # simple fallback Jaccard-like
        setA = set(A.split())
        setB = set(B.split())
        inter = len(setA & setB)
        uni = len(setA | setB) or 1
        return int(100 * inter / uni)
    return int(fuzz.token_set_ratio(A, B))


def dob_match(a: Optional[str], b: Optional[str]) -> Optional[bool]:
    if not a or not b:
        return None
    return a == b


def hash_distance(h1: Optional[str], h2: Optional[str]) -> Optional[int]:
    if not (h1 and h2):
        return None
    if imagehash is None:
        return None
    try:
        return imagehash.hex_to_hash(h1) - imagehash.hex_to_hash(h2)  # Hamming distance
    except Exception:
        return None


def overall_score(name_sim: Optional[int], dob_eq: Optional[bool], hash_dist: Optional[int]) -> float:
    # weights
    w_name, w_dob, w_photo = 0.5, 0.3, 0.2
    score = 0.0
    max_score = w_name + w_dob + w_photo
    if name_sim is not None:
        score += w_name * (name_sim / 100.0)
    if dob_eq is not None:
        score += w_dob * (1.0 if dob_eq else 0.0)
    if hash_dist is not None:
        # smaller distance => closer match. phash typical 0-64
        photo_component = max(0.0, 1.0 - (hash_dist / 20.0))  # cap at distance 20
        score += w_photo * photo_component
    return round(100.0 * score / max_score, 1)


# ---------------------- Streamlit UI ----------------------
st.set_page_config(
    page_title="Duplicate User Detector — KYC",
    page_icon="🧾",
    layout="wide",
    menu_items={"about": "🔎 Duplicate User Detector for Banking/KYC. Built with Streamlit."}
)

st.title("🧾 Duplicate User Detector — Banking / KYC")
st.caption("Upload multiple IDs (Passport, Aadhaar, PAN, Driving Licence). We’ll extract Name, DOB, face **photo hash**, and flag duplicates/fakes.")

with st.sidebar:
    st.header("➕ Upload documents")
    st.write("You can upload **images (JPG/PNG)** or **PDFs**. For best results, ensure good lighting and clarity.")
    uploads = st.file_uploader("Select one or more files", type=["jpg","jpeg","png","pdf"], accept_multiple_files=True)

    st.subheader("Settings")
    name_threshold = st.slider("Name match threshold (%)", 50, 100, 75, step=1)
    max_hash_dist = st.slider("Max photo hash distance to consider similar", 0, 64, 10, step=1)
    st.caption("Lower distance means more similar faces. pHash distance ≤ 10 is usually a good match.")

    st.subheader("Engines")
    st.write("🔡 OCR: Tesseract (install separately). 🤖 Face detect: OpenCV HaarCascade.")
    st.write("If OCR/face detect isn't installed, the app will still run but with limited capability.")

tab1, tab2, tab3, tab4 = st.tabs(["📥 Process", "📊 Comparisons", "🧑‍⚖️ Verdicts", "📤 Export"])

docs: List[KycDoc] = []

with tab1:
    st.subheader("1) Parse each document")
    if uploads:
        for idx, up in enumerate(uploads):
            with st.expander(f"Document {idx+1}: {up.name}", expanded=(idx==0)):
                raw_text = ""
                face_hash = None
                extracted_name = None
                extracted_dob = None
                extracted_id = None

                file_bytes = up.read()
                pages: List[Image.Image] = []

                if up.type == "application/pdf":
                    pages = pdf_to_images(file_bytes)
                    if not pages:
                        st.warning("Couldn't render PDF pages (pdfplumber not installed or failed). Try uploading as image.")
                else:
                    try:
                        pages = [bytes_to_pil(file_bytes)]
                    except Exception:
                        st.error("Unsupported image format.")
                        pages = []

                # Allow user to select document type to improve parsing
                chosen_type = st.selectbox(
                    "Select document type (helps parser)",
                    ["Auto-detect", "Aadhaar", "PAN", "Passport", "Driving Licence"],
                    key=f"doctype_{idx}"
                )

                page_texts = []
                face_hashes = []
                faces_preview = []

                for p_i, pil in enumerate(pages):
                    colA, colB = st.columns([2,1])
                    with colA:
                        st.image(pil, caption=f"Page {p_i+1}", use_column_width=True)
                    with colB:
                        # OCR
                        text = ocr_image(pil)
                        if not text:
                            st.info("OCR text empty (install Tesseract to enable).")
                        page_texts.append(text)

                        face_img, _, hhex = detect_face_and_hash(pil)
                        if face_img is not None:
                            st.image(face_img, caption="Detected face", use_column_width=True)
                            faces_preview.append(face_img)
                        if hhex:
                            face_hashes.append(hhex)
                            st.code(hhex, language="text")

                raw_text = "\n".join(page_texts).strip()

                # Pick a parser
                parser = None
                if chosen_type != "Auto-detect":
                    parser = pick_parser(chosen_type)
                    doc_type = chosen_type
                else:
                    # Try all and use the one that yields an ID number first
                    candidates = [
                        ("Aadhaar", parse_aadhaar(raw_text)),
                        ("PAN", parse_pan(raw_text)),
                        ("Passport", parse_passport(raw_text)),
                        ("Driving Licence", parse_dl(raw_text)),
                    ]
                    # choose the one with id_number present, else first
                    doc_type, parsed = None, None
                    for t, res in candidates:
                        if res.get("id_number"):
                            doc_type, parsed = t, res
                            break
                    if parsed is None:
                        # pick the first as baseline
                        doc_type, parsed = candidates[0]
                    extracted_id = parsed.get("id_number")
                    extracted_name = parsed.get("name")
                    extracted_dob = parsed.get("dob")

                if parser and raw_text:
                    parsed = parser(raw_text)
                    extracted_id = parsed.get("id_number") or extracted_id
                    extracted_name = parsed.get("name") or extracted_name
                    extracted_dob = parsed.get("dob") or extracted_dob

                # If still empty name/dob, try simple heuristics on entire text
                if not extracted_dob:
                    m = re.search(r"\b(DOB|Date of Birth|Birth)[:\s]+([0-9A-Za-z/ -]+)\b", raw_text, flags=re.I)
                    if m:
                        extracted_dob = parse_date(m.group(2))

                if not extracted_name:
                    # Heuristic: line with many letters and spaces near "Name"
                    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
                    for ln in lines:
                        if re.search(r"\bName\b", ln, flags=re.I):
                            cand = re.sub(r"(?i)\bName\b[:\s\-]*", "", ln).strip()
                            if 3 <= len(cand) <= 60:
                                extracted_name = cand
                                break

                # Pick a representative face hash
                face_hash = face_hashes[0] if face_hashes else None

                docs.append(KycDoc(
                    filename=up.name,
                    doc_type=doc_type,
                    name=extracted_name,
                    dob=extracted_dob,
                    id_number=extracted_id,
                    face_hash=face_hash,
                    raw_text=raw_text
                ))

        st.success(f"Processed {len(docs)} document(s). Move to **Comparisons** tab ➡️")
    else:
        st.info("Upload documents in the sidebar to begin.")

with tab2:
    st.subheader("2) Pairwise comparisons")
    if not docs:
        st.info("No documents yet.")
    else:
        # Build comparison table
        rows = []
        for i in range(len(docs)):
            for j in range(i+1, len(docs)):
                A, B = docs[i], docs[j]
                n_sim = name_similarity(A.name, B.name)
                dob_eq = dob_match(A.dob, B.dob)
                h_dist = hash_distance(A.face_hash, B.face_hash)

                verdict_flags = []

                if n_sim is not None and n_sim >= name_threshold:
                    verdict_flags.append("🟢 Name OK")
                elif n_sim is not None:
                    verdict_flags.append("🟠 Name Low")

                if dob_eq is True:
                    verdict_flags.append("🟢 DOB Match")
                elif dob_eq is False:
                    verdict_flags.append("🔴 DOB Mismatch")

                if h_dist is not None:
                    if h_dist <= max_hash_dist:
                        verdict_flags.append(f"🟢 Photo Similar (dist={h_dist})")
                    else:
                        verdict_flags.append(f"🟠 Photo Distant (dist={h_dist})")
                else:
                    verdict_flags.append("⚪ Photo N/A")

                score = overall_score(n_sim, dob_eq, h_dist)

                rows.append({
                    "A": A.display_name(),
                    "B": B.display_name(),
                    "Name Similarity %": n_sim if n_sim is not None else "",
                    "DOB Match": "Yes" if dob_eq is True else ("No" if dob_eq is False else ""),
                    "Photo Hash Dist": h_dist if h_dist is not None else "",
                    "Overall Score": score,
                    "Flags": " | ".join(verdict_flags)
                })

        import pandas as pd
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)
        st.caption("Scores combine name similarity, DOB equality, and photo hash similarity (weighted 50/30/20).")

with tab3:
    st.subheader("3) Verdicts")
    if not docs:
        st.info("No documents yet.")
    else:
        # Simple grouping: assume all docs belong to the same person if median pairwise score >= 70
        # Also flag potential duplicates (same ID numbers)
        import statistics

        # Pairwise scores
        pairs = []
        id_counter = {}
        for i in range(len(docs)):
            for j in range(i+1, len(docs)):
                A, B = docs[i], docs[j]
                n_sim = name_similarity(A.name, B.name)
                dob_eq = dob_match(A.dob, B.dob)
                h_dist = hash_distance(A.face_hash, B.face_hash)
                s = overall_score(n_sim, dob_eq, h_dist)
                pairs.append(s)
        overall = statistics.median(pairs) if pairs else 0.0

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Median Pairwise Score", f"{overall}%")
        with col2:
            if overall >= 80:
                st.success("High confidence: All documents likely belong to the same person.")
            elif overall >= 65:
                st.warning("Moderate confidence: Likely same person, but review flagged fields.")
            else:
                st.error("Low confidence: Potential mismatch or fake/borrowed ID. Manual review recommended.")

        # Duplicate IDs
        for d in docs:
            if d.id_number:
                id_counter.setdefault((d.doc_type, d.id_number), 0)
                id_counter[(d.doc_type, d.id_number)] += 1
        dups = {k:v for k,v in id_counter.items() if v > 1}

        if dups:
            st.warning("⚠️ Duplicate ID numbers detected:")
            for (typ, num), cnt in dups.items():
                st.write(f"- {typ}: **{num}** appears **{cnt}** times")

        st.subheader("Document details")
        for idx, d in enumerate(docs):
            with st.expander(d.display_name(), expanded=False):
                colA, colB = st.columns([2,1])
                with colA:
                    st.write("**Name:**", d.name or "—")
                    st.write("**DOB:**", d.dob or "—")
                    st.write("**ID Number:**", d.id_number or "—")
                with colB:
                    if d.face_hash:
                        st.code(d.face_hash, language="text")
                    else:
                        st.caption("No face/photo hash.")

                if d.raw_text:
                    if st.checkbox("Show Raw OCR Text", key=f"raw_text_{d.filename}_{idx}"):
                        st.text_area("Raw Text", d.raw_text[:5000], height=200)

with tab4:
    st.subheader("4) Export Report")
    if docs:
        export = {
            "documents": [asdict(d) for d in docs]
        }
        json_bytes = json.dumps(export, indent=2).encode("utf-8")
        st.download_button("⬇️ Download JSON Report", json_bytes, file_name="kyc_report.json", mime="application/json")
        st.caption("Include this report in your case notes or send to compliance.")
    else:
        st.info("Process documents first.")
