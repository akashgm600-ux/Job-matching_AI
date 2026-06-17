import json
import os
from datetime import datetime

folder = r"c:\Users\Akash G M\OneDrive\Desktop\python\Job seeker\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"
file_path = os.path.join(folder, "candidates.jsonl")

sus_expert_zero = []
sus_yoe_span = []
sus_yoe_career_low = []

with open(file_path, 'r', encoding='utf-8') as f:
    for line in f:
        if not line.strip():
            continue
        c = json.loads(line)
        cid = c["candidate_id"]
        profile = c["profile"]
        career = c["career_history"]
        skills = c["skills"]
        signals = c["redrob_signals"]
        
        # Expert with 0 months
        expert_zero = [s["name"] for s in skills if s["proficiency"] == "expert" and s["duration_months"] == 0]
        if len(expert_zero) >= 3:
            sus_expert_zero.append((cid, expert_zero))
            
        # YoE vs span
        yoe = profile.get("years_of_experience", 0)
        if career:
            job_years = []
            for job in career:
                s_date = job.get("start_date")
                if s_date:
                    try:
                        job_years.append(datetime.strptime(s_date, "%Y-%m-%d").year)
                    except:
                        pass
            if job_years:
                earliest_job_year = min(job_years)
                span = 2026 - earliest_job_year
                if yoe > span + 2:
                    sus_yoe_span.append((cid, yoe, earliest_job_year, span))
                    
        # YoE vs career low
        total_career_months = sum(job["duration_months"] for job in career)
        total_career_years = total_career_months / 12.0
        if yoe > 0 and total_career_years / yoe < 0.2:
            sus_yoe_career_low.append((cid, yoe, total_career_years))

print(f"Expert zero count: {len(sus_expert_zero)}")
print(f"YoE span count: {len(sus_yoe_span)}")
print(f"YoE career low count: {len(sus_yoe_career_low)}")

# Check intersection
ids_expert = set(x[0] for x in sus_expert_zero)
ids_span = set(x[0] for x in sus_yoe_span)
ids_career = set(x[0] for x in sus_yoe_career_low)

all_sus = ids_expert.union(ids_span).union(ids_career)
print(f"Total unique sus candidates from these three checks: {len(all_sus)}")

# Let's print one from each category
print("\n--- Example Expert Zero ---")
if sus_expert_zero:
    cid = sus_expert_zero[0][0]
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if cid in line:
                c = json.loads(line)
                print(json.dumps(c["skills"], indent=2))
                print(json.dumps(c["profile"], indent=2))
                break

print("\n--- Example YoE Span ---")
if sus_yoe_span:
    cid = sus_yoe_span[0][0]
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if cid in line:
                c = json.loads(line)
                print(f"YoE: {c['profile']['years_of_experience']}")
                print("Career history:")
                for job in c["career_history"]:
                    print(f"  Company: {job['company']}, Title: {job['title']}, Start: {job['start_date']}, End: {job['end_date']}")
                break

print("\n--- Example YoE Career Low ---")
if sus_yoe_career_low:
    cid = sus_yoe_career_low[0][0]
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if cid in line:
                c = json.loads(line)
                print(f"YoE: {c['profile']['years_of_experience']}")
                print("Career history:")
                for job in c["career_history"]:
                    print(f"  Company: {job['company']}, Title: {job['title']}, Start: {job['start_date']}, End: {job['end_date']}, Duration: {job['duration_months']} months")
                break
