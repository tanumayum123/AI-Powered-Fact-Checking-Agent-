
import os
import re
import requests
from dotenv import load_dotenv
from flask import Flask, request, render_template_string
import google.generativeai as genai

# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()

NEWSAPI_KEY = os.getenv("NEWSAPI_KEY")
GENAI_API_KEY = os.getenv("GENAI_API_KEY")

# ==========================================
# 2. CONFIGURE GEMINI
# ==========================================

model = None

if GENAI_API_KEY:
    genai.configure(api_key=GENAI_API_KEY)
    model = genai.GenerativeModel(
        model_name="gemini-3.8-flash"
    )

# ==========================================
# 3. FLASK APPLICATION
# ==========================================

app = Flask(__name__)

# ==========================================
# 4. HTML TEMPLATE
# ==========================================

HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>FACT CHECKER AI AGENT</title>

    <link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap"
          rel="stylesheet">

    <style>

        body {
            font-family: 'Press Start 2P', cursive;
            background: black;
            color: #00f7ff;
            margin: 0;
            overflow: auto;
            font-size: 0.9rem;
        }

        .snake {
            position: absolute;
            top: 50%;
            left: 0;
            width: 100%;
            height: 10px;
            background: linear-gradient(90deg, #ff00ff, #00f7ff);
            animation: snakeMove 1s linear infinite;
        }

        @keyframes snakeMove {
            0% { transform: translateX(-100%); }
            100% { transform: translateX(100%); }
        }

        .formula-bg {
            position: fixed;
            width: 100%;
            height: 100%;
            z-index: -1;
            pointer-events: none;
            background-image: url('https://i.imgur.com/tH7e7Vk.png');
            background-size: contain;
            opacity: 0.08;
            animation: floatFormulas 10s infinite linear alternate;
        }

        @keyframes floatFormulas {
            0% { transform: translateY(0); }
            100% { transform: translateY(-20px); }
        }

        .morphing-shape {
            position: fixed;
            width: 150px;
            height: 150px;
            background: radial-gradient(circle, #00f7ff, #004f7a);
            opacity: 0.2;
            z-index: 0;
            animation: morph 10s infinite ease-in-out;
            filter: blur(30px);
        }

        .morphing-shape.left {
            top: 20%;
            left: 5%;
        }

        .morphing-shape.right {
            bottom: 20%;
            right: 5%;
            animation-delay: 5s;
        }

        @keyframes morph {
            0%, 100% {
                border-radius: 50%;
                transform: scale(1);
            }
            50% {
                border-radius: 30%;
                transform: scale(1.1);
            }
        }

        .welcome-text {
            position: absolute;
            top: 45%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 1.2rem;
            text-shadow: 0 0 10px #00f7ff;
            text-align: center;
        }

        .container {
            display: none;
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            background: rgba(0, 0, 0, 0.9);
            padding: 20px;
            border-radius: 20px;
            box-shadow: 0 0 30px #00f7ff;
            max-width: 500px;
            width: 90%;
            box-sizing: border-box;
            text-align: center;
            z-index: 2;
        }

        h1 {
            margin-bottom: 20px;
            font-size: 1.2rem;
            text-shadow: 0 0 10px #00f7ff;
            line-height: 1.8;
        }

        textarea {
            display: block;
            box-sizing: border-box;
            width: 100%;
            padding: 10px;
            font-size: 0.75rem;
            background: #111;
            color: #00f7ff;
            border: 2px solid #00f7ff;
            border-radius: 8px;
            margin-bottom: 15px;
            resize: vertical;
        }

        button {
            background: #00f7ff;
            color: black;
            border: none;
            padding: 12px 20px;
            font-size: 0.8rem;
            border-radius: 10px;
            cursor: pointer;
            transition: 0.3s;
            font-family: inherit;
        }

        button:hover {
            background: #ff00ff;
            color: white;
            box-shadow: 0 0 15px #ff00ff;
        }

        .result-box {
            margin-top: 20px;
            padding: 12px;
            line-height: 1.8;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 15px;
            border: 1px solid #00f7ff;
            text-align: left;
            white-space: pre-wrap;
            overflow-wrap: anywhere;
            max-height: 300px;
            overflow-y: auto;
            font-size: 0.7rem;
        }

        .loading-overlay {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.9);
            z-index: 10;
            align-items: center;
            justify-content: center;
            flex-direction: column;
            color: #00f7ff;
            font-size: 0.8rem;
            text-align: center;
        }

        .infinity-loader {
            width: 80px;
            height: 80px;
            border: 8px solid #00f7ff;
            border-top: 8px solid transparent;
            border-radius: 50%;
            animation: rotate 2s linear infinite;
        }

        @keyframes rotate {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

    </style>
</head>

<body>

    <div class="snake" id="snake"></div>
    <div class="formula-bg"></div>

    <div class="morphing-shape left"></div>
    <div class="morphing-shape right"></div>

    <div class="welcome-text" id="welcome">
        FACT CHECKER AI AGENT
    </div>

    <div class="container" id="main-container">

        <h1>FACT CHECKER AI AGENT</h1>

y        <form id="factForm" method="POST">

            <textarea
                name="claim"
                rows="4"
                placeholder="Enter a fact or claim to verify..."
                required>{{ claim }}
            </textarea>

            <button type="submit">CHECK FACT</button>

        </form>

        {% if result %}

        <div class="result-box">

            <strong>Claim:</strong>
            {{ claim }}

            <br><br>

            <strong>Result:</strong>
            {{ result }}

        </div>

        {% endif %}

    </div>

    <div class="loading-overlay" id="loading">

        <div class="infinity-loader"></div>

        <p>VERIFYING YOUR CLAIM...</p>

    </div>

    <script>

        window.onload = function() {

            setTimeout(function() {

                document.getElementById("welcome").style.display = "none";

                document.getElementById("snake").style.display = "none";

                document.getElementById("main-container").style.display = "block";

            }, 1500);

        };

        document.getElementById("factForm").addEventListener(
            "submit",
            function(event) {

                const claim = document.querySelector(
                    'textarea[name="claim"]'
                ).value.trim();

                if (!claim) {
                    event.preventDefault();
                    alert("Please enter a claim.");
                    return;
                }

                const submitButton = document.querySelector(
                    '#factForm button[type="submit"]'
                );

                if (submitButton.disabled) {
                    event.preventDefault();
                    return;
                }

                submitButton.disabled = true;
                submitButton.textContent = "CHECKING...";

                document.getElementById("main-container").style.display = "none";
                document.getElementById("loading").style.display = "flex";

            }
        );

    </script>

</body>
</html>
"""

# ==========================================
# 5. SEARCH NEWS SOURCES
# ==========================================

def query_sources(claim):

    sources = {
        "news": []
    }

    if not NEWSAPI_KEY:
        return sources

    try:

        response = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": claim,
                "apiKey": NEWSAPI_KEY,
                "language": "en",
                "pageSize": 5
            },
            timeout=10
        )

        response.raise_for_status()

        news_data = response.json()

        if news_data.get("status") == "ok":

            sources["news"] = [
                f"{article.get('title', 'Untitled')} "
                f"({article.get('source', {}).get('name', 'Unknown source')})"
                for article in news_data.get("articles", [])
            ]

    except requests.exceptions.RequestException:
        print("NewsAPI request failed.")

    except Exception as e:
        print("News search error:", str(e))

    return sources


# ==========================================
# 6. FACT CHECKING FUNCTION
# ==========================================

def fact_check(claim):

    # Validate input

    if len(claim.strip()) < 5 or len(claim.split()) < 2:

        return {
            "accuracy": 0,
            "verdict": "INVALID",
            "explanation": "Please provide a complete factual statement."
        }

    # Check Gemini API key

    if not GENAI_API_KEY or model is None:

        return {
            "accuracy": 0,
            "verdict": "CONFIGURATION ERROR",
            "explanation": "Gemini API key is missing. Check your .env file."
        }

    # Search news sources

    sources = query_sources(claim)

    # Create Gemini prompt

    prompt = f"""
You are an AI fact-checking assistant.

Analyze the following factual claim carefully.

CLAIM:
"{claim}"

AVAILABLE NEWS HEADLINES:
{sources['news'] if sources['news'] else 'No news articles found.'}

Instructions:

1. Evaluate whether the claim is correct, wrong, or unverifiable.
2. Use your knowledge and the supplied headlines only as context.
3. Do not invent article titles, URLs, sources, or evidence.
4. If the supplied information is insufficient, choose UNVERIFIABLE.
5. Clearly explain the reasoning and distinguish established facts from uncertainty.
6. Do not claim that a headline proves a fact unless it actually supports it.
7. Treat the accuracy percentage as an estimate of confidence, not a measured fact-checking score.

Respond using exactly this format:

Accuracy: [0-100]%
Verdict: [CORRECT, WRONG, UNVERIFIABLE]
Explanation: [Detailed explanation]
"""

    # Send request to Gemini

    try:

        response = model.generate_content(prompt)

        if not response.text:
            raise ValueError("Gemini returned an empty response.")

        raw_text = response.text.strip()

        accuracy = re.search(
            r"Accuracy:\s*(\d+)%",
            raw_text,
            re.IGNORECASE
        )

        verdict = re.search(
            r"Verdict:\s*(CORRECT|WRONG|UNVERIFIABLE)",
            raw_text,
            re.IGNORECASE
        )

        explanation = re.search(
            r"Explanation:\s*(.*)",
            raw_text,
            re.IGNORECASE | re.DOTALL
        )

        verdict_text = (
            verdict.group(1).upper()
            if verdict else "UNVERIFIABLE"
        )

        verdict_map = {
            "CORRECT": "CORRECT ✅",
            "WRONG": "WRONG ❌",
            "UNVERIFIABLE": "NOT VERIFIABLE ❓"
        }

        return {
            "accuracy": min(
                int(accuracy.group(1)), 100
            ) if accuracy else 0,

            "verdict": verdict_map.get(
                verdict_text,
                "NOT VERIFIABLE ❓"
            ),

            "explanation": explanation.group(1).strip()
            if explanation else raw_text
        }

    # Handle API errors

    except Exception as e:

        error_message = str(e)

        print("Gemini API error:", error_message)

        if (
            "429" in error_message
            or "quota" in error_message.lower()
            or "rate limit" in error_message.lower()
        ):

            return {
                "accuracy": None,
                "verdict": "LIMIT REACHED ⚠️",
                "explanation": (
                    "Gemini has reached an API usage limit, so this claim "
                    "was NOT verified. Check your Google AI Studio quota. "
                    "If the RPM limit was reached, wait for its window to reset. "
                    "If the daily RPD limit was reached, wait for the daily reset "
                    "or use a model with available quota. Waiting 60 seconds "
                    "will not fix a daily limit."
                )
            }

        if "403" in error_message or "API_KEY_INVALID" in error_message:

            return {
                "accuracy": None,
                "verdict": "API KEY ERROR ❌",
                "explanation": (
                    "Your Gemini API key is invalid or does not "
                    "have permission to use this model."
                )
            }

        return {
            "accuracy": None,
            "verdict": "ERROR ❌",
            "explanation": (
                "Something went wrong while verifying your claim. "
                "Please check your API settings and try again."
            )
        }


# ==========================================
# 7. FLASK ROUTE
# ==========================================

@app.route("/", methods=["GET", "POST"])
def index():

    result = ""
    claim = ""

    if request.method == "POST":

        claim = request.form.get("claim", "").strip()

        if claim:

            check = fact_check(claim)

            result = check["verdict"] + "\n\n"

            if check["accuracy"] is not None:
                result += f"Accuracy: {check['accuracy']}%\n\n"
            else:
                result += "Accuracy: Not available (claim was not verified)\n\n"

            result += f"Explanation:\n{check['explanation']}"

    return render_template_string(
        HTML,
        result=result,
        claim=claim
    )


# ==========================================
# 8. RUN FLASK SERVER
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
