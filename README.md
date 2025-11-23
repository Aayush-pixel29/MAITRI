# MAITRI: An AI Companion for Astronaut Well-being

MAITRI is a multimodal AI assistant prototype that detects the emotional and physical well-being of crew members using audio-video inputs. It acts as a psychological companion, engaging in short, adaptive conversations to maintain a balanced emotional state. This project is a prototype developed for a hackathon.

---

## 🚀 Features

* **Real-time Video/Audio Streaming:** Captures webcam and microphone data from the browser and streams it to a Python backend.
* **Multimodal Emotion Detection:** Analyzes facial expressions and speech tone (simulated) to determine the user's emotional state.
* **Offline Generative AI:** Uses a compact, local Large Language Model (LLM) to generate empathetic, context-aware responses.
* **Proactive Engagement:** The AI initiates conversations when it detects persistent negative emotions.
* **Session Logging:** Logs key emotional events to a local SQLite database for future analysis.

---

## ⚙️ Tech Stack

* **Frontend:** SvelteKit, Tailwind CSS
* **Backend:** Python, FastAPI
* **AI/ML:** `deepface` for Facial Emotion Recognition, `librosa` for audio analysis, `llama-cpp-python` for the offline LLM.
* **Database:** SQLite
* **Communication:** WebSockets

---

## 🛠️ Setup Instructions

### Prerequisites

* Python 3.9+
* Node.js and npm
* A C++ compiler (required for `llama-cpp-python` installation)
* Git

### 1. Clone the Repository

git clone <your-repo-url>
cd maitri_demo

### 2. Download the LLM Model (Critical Step)

This application requires an offline Large Language Model in GGUF format to function.

1.  We recommend a compact, high-performance model. Download **Phi-3-mini-4k-instruct-q4.gguf**.
    * **Download Link:** [Click here to download from Hugging Face](https://huggingface.co/microsoft/Phi-3-mini-4k-instruct-gguf/resolve/main/Phi-3-mini-4k-instruct-q4.gguf)
2.  Navigate to the `backend/` directory and create a new folder named `models`.
3.  Place the downloaded `.gguf` file inside the `backend/models` folder.

### 3. Setup Backend

# Navigate to the backend directory
cd backend

# Create a Python virtual environment
python -m venv venv
source venv/bin/activate  # On Windows, use `venv\Scripts\activate`

# Install dependencies (This may take some time)
pip install -r requirements.txt

**Note:** `llama-cpp-python` compiles during installation. If you face issues, check its official documentation for platform-specific instructions.

### 4. Setup Frontend

# Open a NEW terminal and navigate to the frontend directory
cd frontend

# Install dependencies
npm install

---

## ▶️ Running the Application

You need **two terminals** open at the same time.

### Terminal 1: Start the Backend Server

* Make sure you are in the `backend` directory and your virtual environment is activated.

uvicorn main:app --host 0.0.0.0 --port 8000

The backend is now running at `http://localhost:8000`.

### Terminal 2: Start the Frontend Application

* Make sure you are in the `frontend` directory.

npm run dev

The frontend is now running at `http://localhost:5173`.

### 3. Open and Use MAITRI

1.  Open your web browser (Chrome or Firefox recommended) and go to **`http://localhost:5173`**.
2.  **Allow** the browser to access your camera and microphone when prompted.
3.  You should see your video feed. Start talking and changing your expression to see MAITRI's real-time analysis and proactive responses.