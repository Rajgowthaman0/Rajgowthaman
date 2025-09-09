import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from huggingface_hub import InferenceClient

# Initialize Flask app and enable CORS for frontend communication.
app = Flask(__name__)
CORS(app)

# Use an environment variable for security. If not set, use the hardcoded key.
# Replace 'YOUR_HUGGINGFACE_API_KEY' with your actual key.
HF_TOKEN = os.environ.get("HUGGINGFACE_API_KEY", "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")

# Initialize the Hugging Face Inference Client with a suitable model.
# The model must support 'text-generation' or 'instruction-following'.
# 'mistralai/Mistral-7B-Instruct-v0.2' is a good, powerful choice.
try:
    client = InferenceClient(model="mistralai/Mistral-7B-Instruct-v0.2", token=HF_TOKEN)
except Exception as e:
    print(f"Error initializing Hugging Face client: {e}")
    client = None

# A simple in-memory dictionary to store document text for each user.
# In a real application, this would be a database.
document_store = {}

@app.route('/api/upload', methods=['POST'])
def upload_text():
    """
    API endpoint to receive and store extracted text from the frontend.
    """
    try:
        data = request.json
        if not data or 'text' not in data:
            return jsonify({"status": "error", "message": "No text data provided."}), 400
        
        # A simple "demo_user" is used as a stand-in for real authentication.
        user_id = "demo_user"
        document_store[user_id] = data['text']
        
        print(f"Text for user '{user_id}' uploaded successfully.")
        return jsonify({"status": "success", "message": "Text uploaded and stored."})
    
    except Exception as e:
        print(f"Error during file upload: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/ask', methods=['POST'])
def ask_question():
    """
    API endpoint to generate an answer using the LLM and the uploaded document text.
    """
    try:
        data = request.json
        question = data.get('question', '').strip()
        user_id = "demo_user"
        
        document_text = document_store.get(user_id, '').strip()

        if not document_text:
            return jsonify({"answer": "Please upload a PDF first."})

        if not question:
            return jsonify({"answer": "Please enter a question."})

        # Construct a clear and direct prompt for the LLM.
        prompt = f"""
        You are an intelligent Q&A assistant. Your task is to answer a user's question based ONLY on the following text. If the answer is not in the text, say "The answer to your question is not in the provided document."

        ---
        DOCUMENT TEXT:
        {document_text}
        ---

        USER QUESTION:
        {question}
        ---

        ANSWER:
        """

        # Generate the response using the Hugging Face client.
        if client:
            print(f"Sending prompt to Hugging Face for user '{user_id}'...")
            response = client.text_generation(prompt, max_new_tokens=256)
            return jsonify({"answer": response})
        else:
            return jsonify({"answer": "AI service is not available. Check the backend logs."}), 503

    except Exception as e:
        print(f"An error occurred during Q&A: {e}")
        return jsonify({"answer": f"An error occurred while processing your request: {str(e)}"}), 500


if __name__ == '__main__':
    # Run the Flask development server.
    app.run(debug=True)