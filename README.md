# 📚 StudyMate AI — PDF-Based Q&A System

> An intelligent study assistant that lets you upload PDF documents and ask questions about their content using AI.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-2.0+-000000?style=for-the-badge&logo=flask&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Mistral_AI-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 **PDF Upload** | Drag & drop or browse PDF files with automatic text extraction |
| 🤖 **AI Q&A** | Ask questions about document content using Mistral AI |
| 💬 **Chat Interface** | Modern chat-style UI with typing indicators |
| 🌙 **Premium Dark UI** | Glassmorphism design with smooth animations |
| 🔐 **Secure** | API keys stored in environment variables, session-based user isolation |
| 📱 **Responsive** | Works on desktop and mobile devices |

---

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/Rajgowthaman0/StudyMate-AI.git
cd StudyMate-AI
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API key
```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your Hugging Face API key
# Get a free key at: https://huggingface.co/settings/tokens
```

### 4. Run the server
```bash
python app.py
```

### 5. Open the app
- Open `studymate3.html` in your browser
- Or visit `http://127.0.0.1:5000`

---

## 🛠️ Tech Stack

- **Backend**: Python, Flask, Flask-CORS
- **AI Model**: Mistral 7B Instruct (via Hugging Face Inference API)
- **PDF Processing**: pdfplumber
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Design**: Custom CSS with glassmorphism, gradients & micro-animations

---

## 📂 Project Structure

```
StudyMate-AI/
├── app.py              # Flask backend server
├── studymate3.html     # Frontend UI (single-file)
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variables template
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

---

## 🔧 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Server health check |
| `POST` | `/api/upload` | Upload PDF file or raw text |
| `POST` | `/api/ask` | Ask a question about uploaded document |
| `GET` | `/api/document` | Get current document info |
| `POST` | `/api/clear` | Clear uploaded document |

---

## 👨‍💻 Developer

**Rajgowthaman**
- 🔗 GitHub: [@Rajgowthaman0](https://github.com/Rajgowthaman0)
- 💼 Full-Stack Developer & AI Enthusiast
- 🛡️ Skills: Python, Flask, JavaScript, AI/ML, Networking, Cybersecurity

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
