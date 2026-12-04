# ⚡ CodePulse AI
### AI-Powered Coding Assistant & Personalized Learning Platform

CodePulse AI is a full-stack AI-powered platform that helps developers **analyze, debug, optimize, and understand code** using Google Gemini. It combines intelligent code analysis, personalized learning, and progress tracking in a responsive web application.

🌐 **[Live Demo](https://codepulse-ai-frontend.vercel.app)** | 💻 **[GitHub Repository](https://github.com/buradakavi-varshini/codepulse-ai)**

## 🚀 Key Features

- **AI Code Review:** Analyzes code quality and suggests improvements.
- **Bug Detection:** Identifies potential errors and recommends fixes.
- **Code Explainer:** Explains code logic and programming concepts.
- **Complexity Analyzer:** Estimates time and space complexity.
- **Code Converter:** Converts code between programming languages.
- **DSA Learning Roadmap:** Provides personalized learning recommendations.
- **Progress Tracking:** Tracks coding activity, streaks, and achievements.
- **Google Authentication:** Secure login using Firebase Google Sign-In.

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript, Tailwind CSS |
| Backend | Python, FastAPI, REST APIs |
| Generative AI | Google Gemini API |
| Authentication | Firebase Authentication |
| Database | Cloud Firestore |
| Deployment | Vercel, Render |
| Version Control | Git, GitHub |

## 🏗️ Architecture

```text
User → Frontend (Vercel)
          ↓
    Google Sign-In
          ↓
   FastAPI (Render)
          ↓
    Gemini AI API
          ↓
  AI-Generated Results
          ↓
  Firestore Progress Tracking
```

## 📂 Project Structure

```text
codepulse-ai/
├── backend/
│   ├── main.py
│   ├── requirements.txt
│   └── seed_problems.py
├── frontend/
│   ├── index.html
│   ├── login.html
│   └── dashboard.html
├── .gitignore
└── README.md
```

## ⚙️ Run Locally

**1. Clone the repository**
```bash
git clone https://github.com/buradakavi-varshini/codepulse-ai.git
cd codepulse-ai/backend
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure environment variables**

Set up your Gemini API key and Firebase Admin credentials. Configure the frontend with your Firebase project settings.

**4. Start the backend**
```bash
uvicorn main:app --reload
```

Open the frontend using a local web server and configure its API URL.

## ☁️ Deployment

- **Frontend:** [Vercel](https://codepulse-ai-frontend.vercel.app)
- **Backend:** [Render](https://codepulse-ai-t4uc.onrender.com)
- **Authentication & Database:** Firebase
- **AI Integration:** Google Gemini

## 👩‍💻 Developer

**Varshini Buradakavi**  
B.Tech — Artificial Intelligence & Machine Learning  
KL University | 2027

**[GitHub](https://github.com/buradakavi-varshini)** | **[LinkedIn](https://www.linkedin.com/in/buradakavi-varshini/)**

---

⭐ If you find this project useful, consider starring the repository.