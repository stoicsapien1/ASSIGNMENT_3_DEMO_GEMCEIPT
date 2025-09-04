import streamlit as st
import google.generativeai as genai
from PIL import Image
import io
import fitz  # PyMuPDF
import re

def get_gemini_response(api_key, image_data, prompt):
    """
    Sends the image data and a prompt to the Gemini API and returns the response.
    """
    try:
        # Configure the Gemini API with the provided key
        genai.configure(api_key=api_key)

        # Initialize the specific multimodal model
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Generate content using the image and prompt
        # The image_data should be a list of PIL.Image objects
        response = model.generate_content([prompt, *image_data])
        print(response)

        return response.text
    except Exception as e:
        # Return the error message as a string if something goes wrong
        return f"An error occurred: {str(e)}"

def convert_pdf_to_images(pdf_bytes):
    """
    Converts a PDF file's bytes into a list of PIL Image objects.
    """
    try:
        # Open the PDF file from bytes
        pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
        images = []
        # Iterate through each page of the PDF
        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            # Render page to an image (pixmap)
            pix = page.get_pixmap()
            img_bytes = pix.tobytes("png")
            # Create a PIL Image from the bytes
            image = Image.open(io.BytesIO(img_bytes))
            images.append(image)
        return images
    except Exception as e:
        st.error(f"Failed to process PDF: {e}")
        return []

def main():
    """
    The main function that sets up and runs the Streamlit web application.
    """
    # --- UI Configuration ---
    st.set_page_config(page_title="Receipt Verification System", page_icon="🧾", layout="centered")
    st.title("🧾 Gemini Receipt Verification")
    st.markdown("Upload a receipt, enter the total amount, and let Gemini verify the details for you.")

    # --- Sidebar for Inputs ---
    with st.sidebar:
        st.header("Configuration")
        # Input for Gemini API Key
        gemini_api_key = st.text_input("Enter your Gemini API Key", type="password", help="You can get your API key from Google AI Studio.")

        st.header("Receipt Details")
        # Input for User ID
        user_id = st.text_input("User ID", placeholder="e.g., user-123")
        # Input for Receipt Name
        receipt_name = st.text_input("Receipt Name", placeholder="e.g., Office Lunch")
        # Input for the total amount on the receipt
        manual_total = st.number_input("Manually Enter Total Amount", min_value=0.0, format="%.2f")
        # File uploader for the receipt
        uploaded_file = st.file_uploader("Upload your receipt", type=["pdf", "jpeg", "png", "jpg"])


    # --- Main Content Area ---
    if st.sidebar.button("Verify Receipt", use_container_width=True):
        # --- Input Validation ---
        if not gemini_api_key:
            st.error("Please provide a Gemini API Key in the sidebar.")
        elif not uploaded_file:
            st.error("Please upload a receipt file.")
        elif manual_total <= 0:
            st.error("Please enter a valid total amount.")
        else:
            # --- Processing ---
            with st.spinner("Analyzing receipt... Please wait."):
                image_data = []
                # Read file bytes
                file_bytes = uploaded_file.read()

                # Check file type and process accordingly
                if uploaded_file.type == "application/pdf":
                    image_data = convert_pdf_to_images(file_bytes)
                else:
                    # For image files, create a PIL Image object
                    image_data = [Image.open(io.BytesIO(file_bytes))]

                if image_data:
                    # Display the uploaded image(s)
                    st.image(image_data, caption="Uploaded Receipt", use_column_width=True)

                    # Prompt for the Gemini model
                    prompt = """
                    You are an expert in analyzing receipts. Your task is to examine the provided receipt image and extract the final total amount.
                    - Look for keywords like 'Total', 'Grand Total', 'Amount Due', etc.
                    - Extract only the numerical value of the final total.
                    - Do not include any currency symbols, text, or explanations.
                    - Provide only the number (e.g., 45.12).
                    """
                    # Get the response from Gemini
                    response_text = get_gemini_response(gemini_api_key, image_data, prompt)
                    print(response_text)

                    # --- Output and Verification ---
                    st.subheader("Verification Result")

                    # Use regex to find the first valid number in the response
                    match = re.search(r'[\d,.]+', response_text)

                    if "An error occurred" in response_text:
                         st.error(response_text)
                    elif match:
                        extracted_amount_str = match.group(0).replace(',', '')
                        try:
                            # Convert extracted string to float
                            gemini_total = float(extracted_amount_str)
                            st.info(f"Gemini Extracted Total: **{gemini_total:.2f}**")

                            # Compare the amounts
                            if abs(gemini_total - manual_total) < 0.01: # Use tolerance for float comparison
                                st.success("✅ Verification Approved: The amounts match!")
                            else:
                                st.error("❌ Verification Unapproved: The amounts do not match.")

                        except ValueError:
                            st.warning(f"Could not convert the extracted text '{extracted_amount_str}' to a number. Gemini's full response: '{response_text}'")
                    else:
                        st.warning(f"Could not find a number in Gemini's response. Full response: '{response_text}'")

    else:
        st.info("Please fill in the details in the sidebar and click 'Verify Receipt'.")

if __name__ == "__main__":
    main()
