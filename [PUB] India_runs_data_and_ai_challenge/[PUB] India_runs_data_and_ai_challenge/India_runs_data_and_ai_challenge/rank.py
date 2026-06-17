import json
import os
import re
import csv
from datetime import datetime

# Define paths
folder = r"c:\Users\Akash G M\OneDrive\Desktop\python\Job seeker\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"
candidates_file = os.path.join(folder, "candidates.jsonl")
output_file = os.path.join(folder, "submission.csv")

TARGET_DATE = datetime(2026, 6, 17)

# Consultancy keywords (lowercase)
CONSULTANCIES = {
    "tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini",
    "tata consultancy", "cognizant technology", "wipro technologies", "infosys limited"
}

# Modern tech release limits (months since release in 2026)
TECH_MAX_MONTHS = {
    "LangChain": 48,
    "LlamaIndex": 48,
    "ChatGPT": 48,
    "GPT-4": 40,
    "Pinecone": 72,
    "Qdrant": 60,
    "Weaviate": 96,
}

def is_honeypot(c):
    profile = c["profile"]
    career = c["career_history"]
    skills = c["skills"]
    education = c["education"]
    
    yoe = profile.get("years_of_experience", 0)
    
    # 1. Stated YoE vs Career history duration mismatch (career/yoe < 0.2)
    total_career_months = sum(job.get("duration_months", 0) for job in career)
    total_career_years = total_career_months / 12.0
    if yoe > 0 and total_career_years / yoe < 0.2:
        return True, f"YoE {yoe} vs career duration {total_career_years:.2f}y mismatch"
        
    # 2. Earliest job start date vs YoE span mismatch
    if career:
        start_dates = []
        for job in career:
            s_date = job.get("start_date")
            if s_date:
                try:
                    start_dates.append(datetime.strptime(s_date, "%Y-%m-%d"))
                except:
                    pass
        if start_dates:
            earliest_start = min(start_dates)
            elapsed_years = (TARGET_DATE - earliest_start).days / 365.25
            if yoe > elapsed_years + 2.0:
                return True, f"YoE {yoe} > elapsed time since first job ({elapsed_years:.1f}y)"
                
    # 3. Expert skills with 0 months duration (count >= 3)
    expert_zero = [s["name"] for s in skills if s.get("proficiency") == "expert" and s.get("duration_months", 0) == 0]
    if len(expert_zero) >= 3:
        return True, f"Expert skills with 0 duration: {expert_zero}"
        
    # 4. Modern tech duration limits
    for s in skills:
        sname = s.get("name", "")
        dur = s.get("duration_months", 0)
        for tech, max_dur in TECH_MAX_MONTHS.items():
            if tech.lower() == sname.lower() and dur > max_dur:
                return True, f"Impossible tech duration: {sname} {dur} months"
                
    # 5. Education date inversion
    for edu in education:
        start = edu.get("start_year", 0)
        end = edu.get("end_year", 0)
        if start and end and end < start:
            return True, f"Education date inversion: {start} to {end}"
            
    # 6. Education start vs YoE timeline mismatch
    if education:
        start_years = [edu["start_year"] for edu in education if edu.get("start_year")]
        if start_years:
            earliest_edu_start = min(start_years)
            max_possible_work_years = TARGET_DATE.year - earliest_edu_start
            if yoe > max_possible_work_years + 3.0:
                return True, f"YoE {yoe} started college in {earliest_edu_start}"
                
    return False, ""

def process_candidate(c):
    profile = c["profile"]
    career = c["career_history"]
    skills = c["skills"]
    signals = c["redrob_signals"]
    education = c["education"]
    
    cid = c["candidate_id"]
    
    # Check honeypot
    honeypot_flag, hp_reason = is_honeypot(c)
    if honeypot_flag:
        return None  # Exclude from ranking completely
        
    # 1. Target Role & Title Check
    current_title = profile.get("current_title", "").lower()
    
    # Hard Exclusions (Non-tech roles or Consulting-only)
    non_tech_keywords = ["hr manager", "recruiter", "marketing", "sales", "graphic designer", 
                          "content writer", "mechanical engineer", "civil engineer", 
                          "accountant", "finance", "legal", "customer support", "operations manager"]
    
    is_non_tech = False
    for kw in non_tech_keywords:
        if kw in current_title:
            is_non_tech = True
            break
            
    # Check history for tech roles
    has_tech_history = False
    for job in career:
        title = job.get("title", "").lower()
        if any(tech_kw in title for tech_kw in ["engineer", "developer", "scientist", "ml", "ai", "programmer", "architect", "nlp", "search"]):
            has_tech_history = True
            break
            
    if is_non_tech and not has_tech_history:
        return None  # Exclude non-tech profiles
        
    # Check country & relocation
    country = profile.get("country", "").strip().lower()
    willing_relocate = signals.get("willing_to_relocate", False)
    location = profile.get("location", "").lower()
    
    # If outside India and unwilling to relocate, exclude
    in_india = any(ind in country or ind in location for ind in ["india", "pune", "noida", "delhi", "bangalore", "mumbai", "hyderabad", "chennai", "kolkata"])
    if not in_india and not willing_relocate:
        return None
        
    # Consultancy check: if their entire career history is consultancies, exclude
    if career:
        all_consultancy = True
        for job in career:
            comp = job.get("company", "").lower()
            if not any(cons in comp for cons in CONSULTANCIES):
                all_consultancy = False
                break
        if all_consultancy:
            return None # Exclude consultancy-only profiles
            
    # Check CV/speech/robotics only
    cv_speech_skills = ["computer vision", "image classification", "speech recognition", "robotics", "speech to text", "object detection", "image segmentation", "gan"]
    nlp_ir_skills = ["nlp", "natural language processing", "information retrieval", "search", "ranking", "recommendation", "embeddings", "text classification", "rag", "vector search", "milvus", "pinecone", "qdrant", "weaviate"]
    
    has_cv_speech = any(any(cv.lower() in s.get("name", "").lower() for cv in cv_speech_skills) for s in skills)
    has_nlp_ir = any(any(nlp.lower() in s.get("name", "").lower() for nlp in nlp_ir_skills) for s in skills)
    
    if has_cv_speech and not has_nlp_ir:
        # Exclude pure CV/speech guys with no NLP/IR
        return None
        
    # --- SCORING ---
    score = 0.0
    
    # A. Years of Experience Score (max 20)
    yoe = profile.get("years_of_experience", 0)
    if 5.0 <= yoe <= 9.0:
        score += 20.0
    elif 4.0 <= yoe < 5.0:
        score += 15.0
    elif 9.0 < yoe <= 12.0:
        score += 15.0
    elif 3.0 <= yoe < 4.0:
        score += 10.0
    elif 12.0 < yoe <= 15.0:
        score += 10.0
    else:
        score += 2.0
        
    # B. Current Title Score (max 25)
    title_score = 0
    if any(k in current_title for k in ["ai", "machine learning", "ml", "nlp", "retrieval", "search", "ranking", "recommendation", "deep learning"]):
        title_score = 25
    elif any(k in current_title for k in ["backend", "software", "full stack", "data engineer", "python"]):
        title_score = 15
        
    # Manager/Architect no-code check: if title is purely managerial and they have high experience, down-weight slightly
    if any(k in current_title for k in ["director", "vp", "head of", "manager"]) and yoe >= 10.0:
        # Check description for hands-on keywords
        current_job_desc = career[0].get("description", "").lower() if career else ""
        if not any(kw in current_job_desc for kw in ["code", "coding", "python", "develop", "implement", "build", "write"]):
            title_score -= 8
            
    score += max(0, title_score)
    
    # C. Skills Match Score (max 45)
    skills_score = 0
    matched_skills = []
    
    # Define weight categories
    core_embed = ["embeddings", "sentence-transformers", "bge", "e5", "semantic search", "vector search"]
    core_db = ["pinecone", "weaviate", "qdrant", "milvus", "opensearch", "elasticsearch", "faiss"]
    core_python = ["python"]
    core_eval = ["ndcg", "mrr", "map", "ranking evaluation", "evaluation framework", "learning to rank", "ltr", "a/b testing"]
    
    nice_fine_tune = ["fine-tuning", "lora", "qlora", "peft", "llm", "large language models", "rag", "transformers"]
    nice_systems = ["distributed systems", "spark", "hadoop", "kubernetes", "docker"]
    
    has_embed = False
    has_db = False
    has_py = False
    has_eval = False
    
    for s in skills:
        sname = s.get("name", "").lower()
        prof = s.get("proficiency", "beginner")
        dur = s.get("duration_months", 0)
        endorse = s.get("endorsements", 0)
        
        # Base weight for proficiency
        prof_mult = {"expert": 1.2, "advanced": 1.0, "intermediate": 0.7, "beginner": 0.4}.get(prof, 0.4)
        
        # Check matching categories
        matched = False
        cat_weight = 0
        
        if any(c in sname for c in core_embed):
            has_embed = True
            cat_weight = 8
            matched = True
        elif any(c in sname for c in core_db):
            has_db = True
            cat_weight = 7
            matched = True
        elif any(c in sname for c in core_python):
            has_py = True
            cat_weight = 6
            matched = True
        elif any(c in sname for c in core_eval):
            has_eval = True
            cat_weight = 10  # Ranking evaluation is critical!
            matched = True
        elif any(c in sname for c in nice_fine_tune):
            cat_weight = 5
            matched = True
        elif any(c in sname for c in nice_systems):
            cat_weight = 3
            matched = True
            
        if matched:
            dur_score = min(3.0, (dur / 12.0) * 0.5)
            end_score = min(2.0, endorse * 0.05)
            skill_points = (cat_weight * prof_mult) + dur_score + end_score
            skills_score += skill_points
            matched_skills.append((s.get("name"), prof))
            
    # Add category coverage bonuses
    if has_embed and has_db:
        skills_score += 5.0
    if has_py:
        skills_score += 3.0
    if has_eval:
        skills_score += 7.0  # Big bonus for ranking evaluation experience
        
    score += min(45.0, skills_score)
    
    # D. Tenure & Stability Score (max 10)
    stability_score = 0
    if career:
        total_career_months = sum(job.get("duration_months", 0) for job in career)
        avg_tenure = total_career_months / len(career)
        if avg_tenure >= 30:
            stability_score = 10
        elif avg_tenure >= 18:
            stability_score = 6
            
    score += stability_score
    
    # E. Education Tier & Field (max 10)
    edu_score = 0
    for edu in education:
        tier = edu.get("tier", "unknown")
        degree = edu.get("degree", "").lower()
        field = edu.get("field_of_study", "").lower()
        
        tier_points = {"tier_1": 7, "tier_2": 5, "tier_3": 3}.get(tier, 1)
        deg_points = 0
        if any(f in field for f in ["computer science", "machine learning", "ai", "data science", "information technology"]):
            deg_points = 3
            if any(d in degree for d in ["m.tech", "ms", "ph.d", "m.e."]):
                deg_points += 2
        edu_score = max(edu_score, tier_points + deg_points)
        
    score += min(10.0, edu_score)
    
    # F. Location Score (max 5)
    loc_score = 0
    pune_noida = any(l in location for l in ["pune", "noida", "delhi", "ncr", "gurgaon", "ghaziabad"])
    if pune_noida:
        loc_score = 5
    elif willing_relocate:
        loc_score = 3
    score += loc_score
    
    # --- BEHAVIORAL MULTIPLIERS ---
    mult = 1.0
    
    # 1. Open to work flag
    if signals.get("open_to_work_flag", False):
        mult *= 1.10
        
    # 2. Recruiter Response Rate
    resp_rate = signals.get("recruiter_response_rate", 1.0)
    if resp_rate > 0.8:
        mult *= 1.05
    elif resp_rate < 0.2:
        mult *= 0.80
    elif resp_rate < 0.06:
        mult *= 0.50  # Downweight inactive responses significantly
        
    # 3. Last Active Date (days since last active in 2026-06-17)
    last_act_s = signals.get("last_active_date")
    if last_act_s:
        try:
            last_act = datetime.strptime(last_act_s, "%Y-%m-%d")
            days_inactive = (TARGET_DATE - last_act).days
            if days_inactive <= 30:
                mult *= 1.05
            elif days_inactive > 180:
                mult *= 0.70  # Inactive > 6 months
            elif days_inactive > 360:
                mult *= 0.50  # Inactive > 1 year
        except:
            pass
            
    # 4. Interview Completion Rate
    int_rate = signals.get("interview_completion_rate", 1.0)
    if int_rate < 0.5:
        mult *= 0.80
    elif int_rate > 0.9:
        mult *= 1.05
        
    # 5. Notice Period
    notice_days = signals.get("notice_period_days", 30)
    if notice_days <= 30:
        mult *= 1.10
    elif notice_days >= 90:
        mult *= 0.85
        
    # 6. GitHub Activity Score
    gh_score = signals.get("github_activity_score", -1)
    if gh_score > 50:
        mult *= 1.05
    elif gh_score == -1:
        mult *= 0.95
        
    final_score = score * mult
    
    # Generate dynamic, non-templated reasoning reflecting actual candidate attributes
    # Must be 1-2 sentences, highlight specific facts, match rank, and mention gaps/concerns if any.
    skills_names = [sm[0] for sm in matched_skills[:3]]
    skills_str = ", ".join(skills_names) if skills_names else "applied ML"
    
    # Create customized comments
    # Title + YoE
    comment = f"{profile.get('current_title')} with {yoe:.1f} years of experience"
    
    # Core strengths
    if has_eval and has_embed:
        comment += f" specializing in ranking evaluation and embedding-based search using {skills_str}."
    elif has_embed:
        comment += f" with hands-on production experience in embeddings and vector databases ({skills_str})."
    else:
        comment += f" with a solid engineering background and skills in {skills_str}."
        
    # Behavioral and availability details
    availability_signals = []
    if signals.get("notice_period_days", 30) <= 30:
        availability_signals.append("sub-30 day notice period")
    if signals.get("open_to_work_flag"):
        availability_signals.append("actively open to work")
    if pune_noida:
        availability_signals.append(f"located in {profile.get('location')}")
        
    # Concerns
    concerns = []
    if signals.get("recruiter_response_rate", 1.0) < 0.3:
        concerns.append("lower recruiter response rate")
    if notice_days >= 90:
        concerns.append(f"{notice_days}-day notice period")
    if not in_india:
        concerns.append("requires relocation to India")
        
    if availability_signals:
        comment += f" Highly available candidate with " + " and ".join(availability_signals) + "."
        
    if concerns:
        comment += f" Gaps include a " + " and ".join(concerns) + "."
        
    # Ensure length and formatting
    sentences = comment.split(". ")
    reasoning = ". ".join(sentences[:2]).strip()
    if not reasoning.endswith("."):
        reasoning += "."
        
    return {
        "candidate_id": cid,
        "score": round(final_score, 4),
        "reasoning": reasoning
    }

# Execute ranking
print("Loading candidates and ranking...")
ranked_list = []

with open(candidates_file, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if not line.strip():
            continue
        c = json.loads(line)
        res = process_candidate(c)
        if res:
            ranked_list.append(res)
            
        if idx % 20000 == 0 and idx > 0:
            print(f"Processed {idx} candidates...")
            
print(f"Total valid candidates ranked: {len(ranked_list)}")

# Sort by score descending, break ties by candidate_id ascending
ranked_list.sort(key=lambda x: (-x["score"], x["candidate_id"]))

# Take top 100
top_100 = ranked_list[:100]

# Write to CSV
with open(output_file, 'w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(["candidate_id", "rank", "score", "reasoning"])
    for rank_idx, item in enumerate(top_100, 1):
        writer.writerow([item["candidate_id"], rank_idx, item["score"], item["reasoning"]])
        
print(f"Saved top 100 candidates to {output_file}")

# Validate using the provided validate_submission.py
print("Running validator...")
import sys
sys.path.append(folder)
try:
    from validate_submission import validate_submission
    errors = validate_submission(output_file)
    if errors:
        print("Validation FAILED:")
        for e in errors:
            print(f" - {e}")
    else:
        print("Validation PASSED! Submission is 100% compliant.")
except Exception as ex:
    print(f"Error running validator: {ex}")
