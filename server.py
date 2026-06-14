import os
import re
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load .env file relative to the script directory
script_dir = os.path.dirname(os.path.abspath(__file__))
dotenv_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path, override=True)

app = Flask(__name__, static_folder='.', static_url_path='')

# Allow the browser front-end (e.g. your Netlify site) to call this API cross-origin.
# "*" lets any origin call /api/*. To lock it to your site only, replace "*" with
# your domain, e.g. {"origins": ["https://spontaneous-brioche-8605bd.netlify.app"]}
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Initialize Google Gen AI
api_key = os.getenv("GEMINI_API_KEY")
client = None
if api_key:
    client = genai.Client(api_key=api_key)
else:
    print("WARNING: GEMINI_API_KEY is not defined in the environment. Please add it to your .env file.")

# Portfolio Knowledge Base (verified source facts)
KB = [
    {
        "kw": ['who', 'about', 'sourav', 'yourself', 'introduce', 'intro', 'summary', 'bio', 'background', 'tell me about'],
        "a": "Sourav Janbandhu is an AI generalist, business analyst and data analyst based in Belfast. He bridges business and AI — taking ideas from requirements through to working analytics, automations and AI agents. He has 3+ years across business analysis, BI and process optimisation, an MSc in Business Analytics from Queen's University Belfast, and a 1st-place hackathon win."
    },
    {
        "kw": ['where', 'location', 'based', 'located', 'live', 'lives', 'belfast', 'city', 'country', 'relocate', 'remote'],
        "a": "He's based in Belfast, Northern Ireland (UK), and is open to opportunities."
    },
    {
        "kw": ['experience', 'work', 'jobs', 'career', 'roles', 'employment', 'history', 'companies', 'worked'],
        "a": "Sourav has 3+ years across four roles: Customer Operations Analyst at Concentrix (Belfast, 2025–26), IT Business Analyst at Unisoft Technologies (2022–23), Quality Analyst at Unbound Marketing (2022), and Business Analyst at Event Alchemist (2020–22). Ask about any one for details."
    },
    {
        "kw": ['concentrix', 'customer operations', 'operations analyst', 'current job', 'recent role', 'latest job'],
        "a": "At Concentrix (Customer Operations Analyst, 2025–26) he used data to prioritise high-value cases, ran root-cause analysis on billing discrepancies, and consistently hit 110% of targets while exceeding every core KPI."
    },
    {
        "kw": ['unisoft', 'it business analyst', 'requirements', 'requirements gathering', 'workshops', 'reporting cycle', 'power bi'],
        "a": "At Unisoft Technologies (IT Business Analyst, 2022–23) he automated data collection with SQL and Excel — cutting the weekly reporting cycle by 30% — built Power BI dashboards for leadership, ran stakeholder workshops to gather requirements, and improved planning accuracy by 15%."
    },
    {
        "kw": ['unbound', 'quality analyst', 'qa', 'uat', 'testing', 'power query', 'accuracy'],
        "a": "At Unbound Marketing (Quality Analyst, 2022) he led UAT for new BI tools, validated 100% data accuracy before release, produced weekly Power BI quality reports, and automated repetitive tasks with Power Query."
    },
    {
        "kw": ['event alchemist', 'hubspot', 'crm', 'funnel', 'forecasting', 'first job', 'earliest', 'marketing'],
        "a": "At Event Alchemist (Business Analyst, 2020–22) he ran campaign tracking in HubSpot CRM and optimised funnels (+15% engagement), and built Excel forecasting models that cut stock wastage by 20%."
    },
    {
        "kw": ['skills', 'skill', 'tech', 'technologies', 'tools', 'stack', 'expertise', 'good at', 'strengths', 'competencies', 'ai', 'data'],
        "a": "His toolkit: AI & automation (n8n, generative AI, prompt engineering, RAG pipelines, AI agents, RPA, LLM APIs); data & analytics (machine learning, predictive analytics, SQL, Power BI, Tableau); programming (Python, R, pandas, scikit-learn, LangChain, Git); and cloud (Azure, AWS, Snowflake, Databricks)."
    },
    {
        "kw": ['python', 'programming', 'code', 'coding', 'pandas', 'scikit', 'langchain', 'git', 'language', 'languages'],
        "a": "Yes — he codes in Python and R, using pandas, scikit-learn and LangChain, with Git for version control. His MSc dissertation built and compared six ML models in Python."
    },
    {
        "kw": ['machine learning', 'ml', 'data science', 'model', 'models', 'predictive', 'statistics', 'xgboost', 'random forest', 'dissertation'],
        "a": "He builds machine-learning and predictive models. In his dissertation he compared six models (Logistic Regression, Random Forest, XGBoost, Decision Tree, KNN, Naïve Bayes), using SMOTE for class balance and LASSO for feature selection, evaluated on Precision, Recall, F1 and AUC."
    },
    {
        "kw": ['n8n', 'automation', 'automate', 'workflow', 'workflows', 'agent', 'agents', 'rpa', 'rag', 'integrate', 'integration', 'pipeline'],
        "a": "Automation is a core strength. He builds node-based n8n workflows and AI-agent pipelines — e.g. automating CRM-to-BI transfers, and an RFQ-to-quote system that turns enquiry emails (with PDFs) into draft quotations using an LLM."
    },
    {
        "kw": ['power bi', 'tableau', 'bi', 'dashboard', 'dashboards', 'visualisation', 'reports', 'reporting'],
        "a": "He's strong in BI — building Power BI dashboards for senior leadership with real-time KPIs, Tableau visualisations, plus QA reporting and UAT for BI tools."
    },
    {
        "kw": ['mindlens', 'mind lens', 'ar', 'augmented reality', 'assistive', 'brain injury', 'tbi', 'computer vision', 'winning project', 'award project', 'demo'],
        "a": "MindLens is his flagship project and 1st-place hackathon winner — an AR assistive system that reduces sensory overload for traumatic brain-injury survivors by keeping a sharp focal centre while quieting the periphery (vignette, blur, desaturation, edge detection), grounded in published Post-Trauma Vision Syndrome research. You can try the live filter demo in the Work section above."
    },
    {
        "kw": ['projects', 'project', 'portfolio', 'built', 'build', 'made', 'side project', 'what have you built'],
        "a": "Five highlights: MindLens (award-winning AR assistive system), an n8n workflow-automation suite, an AI job-posting analysis pipeline (Python + LLM), an RFQ-to-quote automation (n8n + LLM), and a loan-defaulter prediction model (MSc dissertation, six ML models). Ask about any one."
    },
    {
        "kw": ['education', 'study', 'studied', 'degree', 'university', 'uni', 'msc', 'college', 'qualification', 'academic', 'school', 'queens', 'qub', 'bba', 'scholarship'],
        "a": "He holds an MSc in Business Analytics from Queen's University Belfast (2023–24), with a Management Scholarship, and a BBA from Dr. Ambedkar Institute of Management Studies, Nagpur (2017–20)."
    },
    {
        "kw": ['award', 'awards', 'win', 'won', 'hackathon', 'recognition', 'achievement', 'achievements', 'prize'],
        "a": "He won 1st place at the Hack to the Future Hackathon (Matrix NI / NI Science Festival, 2026) for MindLens, and earned a Management Scholarship for his MSc at Queen's University Belfast."
    },
    {
        "kw": ['contact', 'email', 'reach', 'hire', 'hiring', 'available', 'availability', 'connect', 'message', 'get in touch', 'linkedin', 'github', 'phone', 'call', 'recruiter'],
        "a": "He's open to roles in AI, analytics and automation. Email: souravjanbandhu5@gmail.com · LinkedIn: https://www.linkedin.com/in/sourav-janbandhu-503967155/ · GitHub: https://github.com/Angaarpotta."
    },
    {
        "kw": ['interests', 'hobbies', 'cricket', 'hockey', 'sports', 'mentorship', 'outside work', 'fun', 'leadership'],
        "a": "Outside work he captained his university cricket team to a tournament win, played hockey at state level, and led a three-year student mentorship programme — leadership he carries into delivery."
    },
    {
        "kw": ['why hire', 'why should', 'best', 'strength', 'unique', 'stand out', 'fit', 'value', 'bring', 'edge'],
        "a": "His edge is the bridge between business and technical: he can scope requirements with stakeholders and then build the solution — SQL, Power BI, Python/R models and n8n automation — so AI projects actually ship and deliver measurable results."
    }
]

STOP = {'a': 1, 'an': 1, 'the': 1, 'is': 1, 'are': 1, 'was': 1, 'were': 1, 'do': 1, 'does': 1, 'did': 1, 'he': 1, 'she': 1, 'his': 1, 'her': 1, 'you': 1, 'your': 1, 'me': 1, 'my': 1, 'of': 1, 'to': 1, 'in': 1, 'on': 1, 'for': 1, 'and': 1, 'or': 1, 'what': 1, 'whats': 1, 'tell': 1, 'can': 1, 'could': 1, 'would': 1, 'please': 1, 'with': 1, 'as': 1, 'at': 1, 'it': 1, 'i': 1, 'about': 1, 'know': 1, 'has': 1, 'have': 1}

def tokenize(s):
    # Split text and remove stop words
    words = re.sub(r'[^a-z0-9\s]', ' ', s.lower()).split()
    return [w for w in words if w and w not in STOP]

def retrieve_context(q):
    ql = q.lower().strip()
    tokens = tokenize(q)
    matches = []

    for item in KB:
        score = 0
        for kw in item["kw"]:
            if ' ' in kw:
                if kw in ql:
                    score += 4
            else:
                if kw in tokens:
                    score += 2
                else:
                    for tk in tokens:
                        if len(tk) >= 4 and len(kw) >= 4 and (tk.startswith(kw) or kw.startswith(tk)):
                            score += 1
                            break
        if score > 0:
            matches.append((item, score))

    matches.sort(key=lambda x: x[1], reverse=True)

    if not matches:
        return "No specific verified context found for this query."

    # Return top 3 matched statements
    return "\n\n".join([m[0]["a"] for m in matches[:3]])

@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.get_json() or {}
    question = data.get('question')
    if not question:
        return jsonify({"error": "Missing 'question' in request body"}), 400

    if not client:
        return jsonify({
            "answer": "⚠️ **Gemini API Key missing!** Please set the `GEMINI_API_KEY` inside your local `.env` file and restart the server to test this RAG agent."
        })

    try:
        # Retrieve facts matching the query
        context = retrieve_context(question)

        system_instruction = f"""
You are Sourav Prakash Janbandhu's AI Portfolio Assistant.
Your goal is to answer the user's question about Sourav accurately, concisely, and professionally.
Rely strictly on the verified information provided below. 

Verified Information:
{context}

Instructions:
1. Speak in the third person about Sourav (do not use "I" or "my" for Sourav).
2. If the context doesn't contain enough information to answer the question, politely say you don't have that information.
3. Keep the output neat, using markdown formatting (like bolding) where helpful.
4. Try to guide recruiters to look at his projects or get in touch if appropriate.
5. If the query is just a simple greeting (like hi, hello), be polite, introduce yourself, and suggest what they can ask you.
"""

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=question,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.3
            )
        )

        answer_text = response.text or "I was unable to generate an answer. Please try rephrasing your question."
        return jsonify({"answer": answer_text})

    except Exception as e:
        print("Error calling Gemini API:", e)
        return jsonify({"error": "Failed to query the AI model."}), 500

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    else:
        return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    port = int(os.getenv("PORT", 3000))
    debug = os.getenv("FLASK_DEBUG", "0") == "1"   # off by default (safe for public hosting)
    print(f"Starting server on http://localhost:{port}...")
    app.run(host='0.0.0.0', port=port, debug=debug)
