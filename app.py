import streamlit as st
import json
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import requests

# Import the core ranking logic to keep it DRY
from rank import process_candidate, is_honeypot

st.set_page_config(
    page_title="TalentMatch AI",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling for Premium Look
st.markdown("""
<style>
    .main {
        background-color: #0f111a;
        color: #e2e8f0;
    }
    .stApp {
        background-color: #0f111a;
    }
    h1, h2, h3 {
        color: #38bdf8 !important;
        font-family: 'Outfit', 'Inter', sans-serif;
    }
    .card {
        background: rgba(30, 41, 59, 0.5);
        border: 1px solid rgba(56, 189, 248, 0.2);
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 15px;
        backdrop-filter: blur(10px);
    }
    .badge {
        background-color: #0369a1;
        color: #e0f2fe;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 0.85em;
        font-weight: bold;
        margin-right: 5px;
    }
    .badge-alert {
        background-color: #7f1d1d;
        color: #fee2e2;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 0.85em;
        font-weight: bold;
        margin-right: 5px;
    }
    .badge-success {
        background-color: #064e3b;
        color: #d1fae5;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 0.85em;
        font-weight: bold;
        margin-right: 5px;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: bold;
        color: #38bdf8;
    }
</style>
""", unsafe_allow_html=True)

# Find data paths
CHALLENGE_DIR = "./[PUB] India_runs_data_and_ai_challenge/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge"
SAMPLE_CANDIDATES_PATH = os.path.join(CHALLENGE_DIR, "sample_candidates.json")
if not os.path.exists(SAMPLE_CANDIDATES_PATH):
    SAMPLE_CANDIDATES_PATH = "./sample_candidates.json"

st.sidebar.title("🎯 TalentMatch AI")
st.sidebar.caption("Multidimensional Recruiter Screening Sandbox")

# Sidebar - Settings
st.sidebar.header("⚙️ System Settings")
api_key = st.sidebar.text_input("Gemini API Key (Optional)", type="password", help="Enter a Gemini key to unlock live AI resume parsing.")

# Sidebar - Info
st.sidebar.markdown("---")
st.sidebar.info("""
**Evaluation Core Engine**:
- Stated vs Actual YoE check
- Technology release date limits
- Redrob behavioral signals multipliers
- Hard exclusions for consultancies/non-tech
""")

# Load candidates helper
def load_sample_candidates():
    if os.path.exists(SAMPLE_CANDIDATES_PATH):
        with open(SAMPLE_CANDIDATES_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

# App Header
st.title("🎯 TalentMatch AI")
st.write("Beyond keywords: Screening candidates based on skills, career timelines, and behavioral signals.")

tabs = st.tabs(["📝 Job Description", "📊 Screen & Rank Candidates", "🔍 Candidate Deep Dive", "⚡ Live AI Parser"])

# Tab 1: Job Description
with tabs[0]:
    st.header("Job Description: Senior AI Engineer — Founding Team")
    st.write("**Company:** Redrob AI | **Location:** Pune/Noida, India (Hybrid) | **Experience:** 5–9 years")
    
    st.markdown("""
    <div class="card">
        <h3>Target Candidate Profile Details</h3>
        <ul>
            <li><b>Must-Haves:</b> Embeddings-based retrieval systems, Vector Databases (Pinecone/Weaviate/Milvus/etc.), Python, Ranking Evaluation (NDCG/MRR/MAP).</li>
            <li><b>Nice-to-Haves:</b> LLM fine-tuning (LoRA/QLoRA), Learning-to-Rank (LTR), Distributed Systems, Open Source contributions.</li>
            <li><b>Hard Exclusions:</b>
                <ul>
                    <li>Consulting-firm-only career history (TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini).</li>
                    <li>Pure research/academic backgrounds without production deployment.</li>
                    <li>LangChain-only experience under 12 months with no pre-LLM ML foundations.</li>
                    <li>Title-chasers (average company tenure &lt; 18 months).</li>
                    <li>Candidates located outside India and unwilling to relocate.</li>
                </ul>
            </li>
        </ul>
    </div>
    """, unsafe_allow_html=True)
    
    # Custom JD Textbox
    jd_text = st.text_area("Analyze Custom Job Description (Only used in Live AI Parser mode)", 
                           value="Senior AI Engineer to lead search and recommendation ranking. Requires vector search, learning to rank, python, and NDCG eval frameworks.", 
                           height=150)

# Tab 2: Screening Dashboard
with tabs[1]:
    st.header("Candidate Screening Console")
    candidates = load_sample_candidates()
    
    if not candidates:
        st.warning("Sample candidates file not found. Please upload a JSON file containing candidate profiles.")
        uploaded_file = st.file_uploader("Upload Candidates JSON", type="json")
        if uploaded_file:
            candidates = json.load(uploaded_file)
            
    if candidates:
        st.write(f"Loaded **{len(candidates)}** candidate profiles from database.")
        
        # Action button
        if st.button("Run Multi-Dimensional Screening"):
            st.write("Initializing matching engine...")
            
            ranked_results = []
            excluded_count = 0
            honeypot_count = 0
            
            # Progress bar
            progress_bar = st.progress(0)
            
            for i, c in enumerate(candidates):
                # Run honeypot check separately for stats
                hp_flag, hp_reason = is_honeypot(c)
                if hp_flag:
                    honeypot_count += 1
                
                res = process_candidate(c)
                if res:
                    # Enrich with profile details for table display
                    res["Name"] = c["profile"]["anonymized_name"]
                    res["Title"] = c["profile"]["current_title"]
                    res["Stated YoE"] = c["profile"]["years_of_experience"]
                    res["Location"] = c["profile"]["location"]
                    ranked_results.append(res)
                else:
                    excluded_count += 1
                progress_bar.progress((i + 1) / len(candidates))
                
            st.success("Screening complete!")
            
            # Stats Cards
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f'<div class="card"><div class="metric-value">{len(ranked_results)}</div><div>Qualified Candidates</div></div>', unsafe_allow_html=True)
            with col2:
                st.markdown(f'<div class="card"><div class="metric-value">{honeypot_count}</div><div>Honeypots Disqualified</div></div>', unsafe_allow_html=True)
            with col3:
                st.markdown(f'<div class="card"><div class="metric-value">{excluded_count - honeypot_count}</div><div>Traps/Gaps Excluded</div></div>', unsafe_allow_html=True)
                
            # Table
            df = pd.DataFrame(ranked_results)
            if not df.empty:
                df = df.sort_values(by="score", ascending=False).reset_index(drop=True)
                df.insert(0, "Rank", df.index + 1)
                
                st.dataframe(df[["Rank", "candidate_id", "Name", "Title", "Stated YoE", "Location", "score", "reasoning"]], use_container_width=True)
                
                # CSV Download
                csv_data = df[["candidate_id", "Rank", "score", "reasoning"]].to_csv(index=False)
                st.download_button(
                    label="📥 Download Shortlist CSV (Validator Ready)",
                    data=csv_data,
                    file_name="sandbox_shortlist.csv",
                    mime="text/csv"
                )
            else:
                st.error("No candidates matched the minimum requirements!")

# Tab 3: Detailed Deep Dive
with tabs[2]:
    st.header("Candidate Profile Scorecard")
    candidates = load_sample_candidates()
    
    if candidates:
        # Candidate selection
        cand_dict = {f"{c['candidate_id']} - {c['profile']['anonymized_name']}": c for c in candidates}
        selected_cand_name = st.selectbox("Select Candidate to Inspect", list(cand_dict.keys()))
        c = cand_dict[selected_cand_name]
        
        # Run process candidate
        hp_flag, hp_reason = is_honeypot(c)
        res = process_candidate(c)
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Profile Info")
            st.markdown(f"**Name:** {c['profile']['anonymized_name']}")
            st.markdown(f"**Current Title:** {c['profile']['current_title']}")
            st.markdown(f"**Location:** {c['profile']['location']}, {c['profile']['country']}")
            st.markdown(f"**Stated Experience:** {c['profile']['years_of_experience']} years")
            st.markdown(f"**Current Company:** {c['profile']['current_company']} ({c['profile']['current_company_size']} size)")
            
            # Honeypot Check Status
            st.markdown("### Honeypot Check")
            if hp_flag:
                st.markdown(f'<span class="badge-alert">⚠️ DISQUALIFIED: {hp_reason}</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="badge-success">✅ LOGIC PASSED (Profile is consistent)</span>', unsafe_allow_html=True)
                
            # Matching score
            st.markdown("### Match Assessment")
            if res:
                st.markdown(f'<div class="card"><div class="metric-value">{res["score"]}</div><div>Match Score</div><p style="font-size: 0.9em; margin-top: 10px;">{res["reasoning"]}</p></div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="card" style="border-color: rgba(239, 68, 68, 0.4);"><div class="metric-value" style="color: #ef4444;">EXCLUDED</div><div>Failed filters or flagged as honeypot.</div></div>', unsafe_allow_html=True)
                
        with col2:
            st.subheader("Multidimensional Signals Analysis")
            
            # 1. Career Timeline Analysis
            st.markdown("#### Career History Timeline")
            total_months = 0
            for job in c["career_history"]:
                total_months += job["duration_months"]
                st.markdown(f"""
                <div style="padding: 10px; border-left: 3px solid #38bdf8; margin-left: 10px; margin-bottom: 8px; background: rgba(30, 41, 59, 0.3);">
                    <b>{job['title']}</b> at {job['company']}<br>
                    <small>{job['start_date']} to {job['end_date'] or 'Present'} ({job['duration_months']} months) | Industry: {job['industry']}</small><br>
                    <p style="font-size: 0.9em; margin-top: 5px; color: #cbd5e1;">{job['description']}</p>
                </div>
                """, unsafe_allow_html=True)
            
            calculated_years = total_months / 12.0
            st.info(f"Stated Experience: **{c['profile']['years_of_experience']}y** | Actual Career Duration: **{calculated_years:.1f}y**")
            
            # 2. Skills Proficiencies
            st.markdown("#### Skills Proficiencies")
            skills_data = [{"Skill": s["name"], "Proficiency": s["proficiency"], "Duration (m)": s["duration_months"], "Endorsements": s["endorsements"]} for s in c["skills"]]
            if skills_data:
                skills_df = pd.DataFrame(skills_data)
                # Plotly Skill durations
                fig = px.bar(
                    skills_df, 
                    x="Skill", 
                    y="Duration (m)", 
                    color="Proficiency",
                    title="Skill Durations & Proficiencies",
                    template="plotly_dark"
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # 3. Behavioral Platform Activity Signals
            st.markdown("#### Behavioral & Platform Activity Signals")
            sig = c["redrob_signals"]
            col_s1, col_s2, col_s3 = st.columns(3)
            with col_s1:
                st.metric("Open to Work", "Yes" if sig["open_to_work_flag"] else "No")
                st.metric("Notice Period", f"{sig['notice_period_days']} days")
                st.metric("Github Activity Score", sig["github_activity_score"])
            with col_s2:
                st.metric("Recruiter Response Rate", f"{sig['recruiter_response_rate']*100:.1f}%")
                st.metric("Interview Completion", f"{sig['interview_completion_rate']*100:.1f}%")
                st.metric("Preferred Mode", sig["preferred_work_mode"].title())
            with col_s3:
                st.metric("Last Active Date", sig["last_active_date"])
                st.metric("Willing to Relocate", "Yes" if sig["willing_to_relocate"] else "No")
                sal_min = sig["expected_salary_range_inr_lpa"]["min"]
                sal_max = sig["expected_salary_range_inr_lpa"]["max"]
                st.metric("Expected Salary", f"{sal_min} - {sal_max} LPA")

# Tab 4: Live AI Parser
with tabs[3]:
    st.header("⚡ Live AI Resume Parser")
    st.write("Unlock live matching using Gemini API. Input a job description, paste a candidate resume, and see cognitive match explanations.")
    
    if not api_key:
        st.warning("🔑 Please enter a Gemini API Key in the left sidebar to unlock this tab.")
    else:
        live_jd = st.text_area("Live Job Description", value=jd_text, height=100)
        live_resume = st.text_area("Paste Candidate Resume / Bio", placeholder="Paste resume text or profile here...", height=200)
        
        if st.button("Run Live AI Matcher"):
            if not live_resume.strip():
                st.error("Please paste a candidate resume first.")
            else:
                with st.spinner("Gemini is analyzing candidate profile..."):
                    # Call Gemini API directly client-side
                    headers = {
                        "Content-Type": "application/json",
                    }
                    # Prompt structure
                    prompt = f"""
                    You are a senior recruiter at a premium tech startup. Analyze the candidate resume against the Job Description.
                    Evaluate them across:
                    1. Functional skill match (core, secondary, gaps).
                    2. Career timeline (growth, tenure stability, job hopping flags).
                    3. Implicit signals (shipper mindset, systems thinker).
                    
                    Provide the output in structured markdown format. Include a Match Score (0 to 100), Gaps, Fit analysis, and a 2-sentence summary reasoning.
                    
                    Job Description:
                    {live_jd}
                    
                    Candidate Resume:
                    {live_resume}
                    """
                    
                    payload = {
                        "contents": [{
                            "parts": [{"text": prompt}]
                        }]
                    }
                    
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
                    
                    try:
                        response = requests.post(url, headers=headers, json=payload)
                        if response.status_code == 200:
                            result = response.json()
                            ai_text = result["candidates"][0]["content"]["parts"][0]["text"]
                            
                            st.subheader("AI Screening Report")
                            st.markdown(ai_text)
                        else:
                            st.error(f"Gemini API returned status code {response.status_code}: {response.text}")
                    except Exception as e:
                        st.error(f"Error calling Gemini API: {e}")
