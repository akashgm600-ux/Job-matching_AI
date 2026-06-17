# 🎯 TalentMatch AI: Redrob Candidate Ranker

TalentMatch AI is a premium, multi-dimensional candidate discovery and ranking system designed for the Redrob Hackathon. It moves beyond superficial keyword matching to evaluate candidates on a holistic scale, factoring in **functional skills depth**, **career stability**, **implicit behavioral signals**, and **platform activity**.

The repository is structured as a fully reproducible submission pipeline accompanied by an interactive **Streamlit Sandbox UI** for recruiter evaluation.

---

## 🚀 Getting Started

### 1. Setup Environment
Ensure Python 3.10+ is installed. Install the dependencies listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 2. Run the Ranker (Reproduce Submission)
Execute the following command to rank the entire 100,000 candidate pool. The script automatically filters honeypots and outputs the top 100 candidates to `submission.csv` within **15 seconds** on CPU:
```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```

### 3. Launch the Interactive Sandbox UI
Run the Streamlit application to visually inspect candidates, view career timelines, analyze skills, and test custom matching (including a live Gemini AI resume parser):
```bash
streamlit run app.py
```

---

## 🧠 Core Methodology & Architecture

TalentMatch AI is built on a rule-based expert system that enforces **strict disqualifications** and **non-linear behavioral scaling** to deliver a shortlist recruiters can trust.

### 1. Multi-Stage Honeypot & Trap Filtering
The ranker scans candidates for logical contradictions and filters them before scoring:
* **YoE vs. Timeline Mismatches**: Flags profiles where stated Years of Experience (YoE) is mathematically impossible relative to their career history start dates (e.g., claiming 15 YoE when their first job started in 2024).
* **Zero-Duration Experts**: Flags keyword stuffers claiming `expert` proficiency in 3+ skills with `0 months` of usage.
* **Technology Release Limits**: Cross-references skill usage durations with actual technology release dates (e.g., flagging candidates claiming >48 months for LangChain/ChatGPT or >40 months for GPT-4).
* **Education date inversions**: Detects and excludes profiles with inverted graduation years (e.g., start year > end year).

### 2. Hard Exclusions (Role Drifts)
* **Consulting Firm Only**: Candidates whose entire career was spent at IT consultancies (TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini) are excluded. Candidates currently at these firms with prior product experience remain in scope.
* **Non-Tech Titles**: Excludes non-engineering current titles (e.g. HR, Sales, Marketing, Graphic Designers) unless they have a clear history of tech roles.
* **pure CV/Speech Drift**: Candidates with CV or speech recognition expertise are down-weighted/excluded if they lack any NLP, Search, or Retrieval experience.

### 3. Scoring Architecture (Max 115 Base Points)
* **Functional Skills (Max 45)**: Scores core requirements (Embeddings-based retrieval, Vector DBs, Python, and Ranking Evaluation). Peak weight is assigned to **Ranking Evaluation / LTR** skills. Proficiencies, usage durations, and endorsements are combined.
* **Current Title (Max 25)**: Peak score for AI/ML/NLP/Retrieval roles; moderate score for Backend/Software roles; penalty for pure manager titles without coding descriptions.
* **Years of Experience (Max 20)**: Optimal scores for 5–9 years of experience.
* **Tenure & Stability (Max 10)**: Rewards long average tenure per company (>30 months) to filter out short-term job hoppers.
* **Education Tier & Degree (Max 10)**: Rewards Tier-1/2 institutions and advanced CS/ML degrees.
* **Location (Max 5)**: Boosts Noida/Pune local candidates and Indian relocation candidates.

### 4. Behavioral Multipliers (Engagement & Availability)
The base score is modified by platform activity:
* **Notice Period**: Boosts candidates with $\le$30-day notice; penalizes $\ge$90-day notice.
* **Recruiter Response Rate**: Down-weights candidates who reply to fewer than 20% of messages (and drastically down-weights for <6%).
* **Last Active Date**: Multiplies score for active users (active in last 30 days) and heavily penalizes users inactive for >6 months.
* **Open to Work**: Boosts active search candidates.
* **GitHub Activity Score**: Boosts high open-source contributors and slightly down-weights profiles with no linked GitHub.

---

## 🎯 Verification & Format Compliance
The output `submission.csv` is validated using `validate_submission.py` and complies 100% with the hackathon rules:
* Exactly **100 rows** of candidate data.
* Scores are **monotonically non-increasing** as rank increases.
* Tied scores are broken deterministically by `candidate_id` ascending.
* Includes rich, **non-templated recruiter reasonings** highlighting candidate strengths, facts, and potential concerns (e.g., notice periods, locations).
