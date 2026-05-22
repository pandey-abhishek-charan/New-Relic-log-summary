"""
Streamlit Frontend for User Registration Portal.
Simple, clean, corporate interface for employee registration.
"""

import streamlit as st
import requests
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
BACKEND_URL = "http://localhost:8000"
REGISTER_ENDPOINT = f"{BACKEND_URL}/register"
TIMEOUT = 10

# Page configuration
st.set_page_config(
    page_title="Employee Portal",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for clean corporate look & custom link-style button
st.markdown("""
    <style>
        .stApp {
            background-color: #f8f9fa;
        }
        h1 {
            color: #1a1a1a;
            font-size: 2em;
            margin-bottom: 1.5em;
            text-align: center;
            font-weight: 600;
        }
        /* Style for standard Streamlit buttons to look corporate */
        div.stButton > button:first-child {
            background-color: #0066cc;
            color: white;
            border: none;
            padding: 0.5em 1em;
            border-radius: 4px;
            font-weight: 500;
        }
        div.stButton > button:first-child:hover {
            background-color: #0052a3;
            color: white;
        }
        /* 🌟 INVISIBLE BUTTON TRICK: Secondary button acts like a simple text link */
        div[data-testid="stMarkdownContainer"] + div div.stButton > button {
            background-color: transparent !important;
            color: #666 !important;
            border: none !important;
            box-shadow: none !important;
            text-decoration: none !important;
            font-size: 0.85em !important;
            margin: 0 auto !important;
            display: block !important;
        }
        div[data-testid="stMarkdownContainer"] + div div.stButton > button:hover {
            color: #1a1a1a !important;
            text-decoration: underline !important;
            background-color: transparent !important;
        }
        .footer-line {
            text-align: center;
            margin-top: 3em;
            border-top: 1px solid #eee;
            padding-top: 1em;
        }
    </style>
""", unsafe_allow_html=True)


def submit_registration(name: str, email: str) -> dict:
    """
    Backend ko registration data bhejta hai aur proper response return karta hai.
    Terminal par har ek step ka log print karega taaki debugging aasan ho.
    """
    try:
        # 1. Payload taiyar karo
        payload = {"name": name, "email": email}
        logger.info(f"📤 [FRONTEND] Backend ko request bhej rahe hain... URL: {REGISTER_ENDPOINT}")
        logger.info(f"📦 [FRONTEND] Payload Data: {payload}")
        
        # 2. HTTP POST Request hit karo (Strict 10 seconds timeout ke saath)
        response = requests.post(
            REGISTER_ENDPOINT,
            json=payload,
            timeout=TIMEOUT
        )
        
        # 3. Request bhejne ke baad status check karo
        logger.info(f"📥 [FRONTEND] Backend se response aaya! Status Code: {response.status_code}")
        
        # 4. JSON Response ko parse karo
        try:
            data = response.json()
            logger.info(f"📋 [FRONTEND] Parsed JSON Data: {data}")
        except ValueError:
            logger.error(f"❌ [FRONTEND] Backend ne sahi JSON response nahi bheja! Raw Text: {response.text}")
            return {
                "success": False,
                "message": f"Server ne invalid data bheja. (Status: {response.status_code})"
            }
            
        # 5. Agar response dictionary hai toh data nikaalo
        if isinstance(data, dict):
            return {
                "success": data.get("success", False),
                "message": data.get("message", "Registration response received.")
            }
        else:
            return {
                "success": False,
                "message": "Backend response format galat hai."
            }

    # =================================================================
    # 🚨 ERROR HANDLING BLOCKS (Jo "Processing..." loop ko todenge)
    # =================================================================
    except requests.exceptions.ConnectionError as ce:
        logger.error(f"❌ [FRONTEND] Connection Failed! Kya FastAPI backend (Uvicorn) port 8000 par chal raha hai?")
        logger.error(f"   Details: {ce}")
        return {
            "success": False,
            "message": "Backend server se connect nahi ho paa rahe hain. Ek baar check karo ki Uvicorn server chal raha hai ya nahi!"
        }
        
    except requests.exceptions.Timeout as te:
        logger.error(f"⏳ [FRONTEND] Request Timeout! Backend ne {TIMEOUT} seconds mein koi jawab nahi diya.")
        logger.error(f"   Details: {te}")
        return {
            "success": False,
            "message": "Server response dene mein bohot samay le raha hai (Timeout). Kripya thodi der baad prayas karein."
        }
        
    except Exception as e:
        logger.error(f"💥 [FRONTEND] Ek unexpected error aayi: {type(e).__name__} -> {str(e)}")
        return {
            "success": False,
            "message": f"Kuch gadbad ho gayi: {type(e).__name__}"
        }

# Main UI Title
st.markdown("<h1>Internal Employee Portal</h1>", unsafe_allow_html=True)

# Registration form container
with st.container(border=True):
    with st.form("registration_form", clear_on_submit=True):
        full_name = st.text_input("Full Name", placeholder="John Doe", max_chars=100)
        email_address = st.text_input("Email Address", placeholder="john@example.com", max_chars=100)
        submit_button = st.form_submit_button("Submit Registration", use_container_width=True)

    if submit_button:
        if not full_name.strip() or not email_address.strip():
            st.error("Please fill in all fields.")
        elif "@" not in email_address:
            st.error("Please enter a valid email address.")
        else:
            with st.spinner("Processing..."):
                result = submit_registration(full_name.strip(), email_address.strip())
            
            if result["success"]:
                st.success(result["message"])
                logger.info(f"✅ Registration successful: {email_address}")
            else:
                st.error(result["message"])
                logger.warning(f"⚠️ Registration error: {email_address}")
                
                # Show debug info if available
                if "debug_info" in result:
                    with st.expander("📋 Technical Details"):
                        st.code(result["debug_info"], language="text")

# Footer Line Divider
st.markdown('<div class="footer-line"></div>', unsafe_allow_html=True)