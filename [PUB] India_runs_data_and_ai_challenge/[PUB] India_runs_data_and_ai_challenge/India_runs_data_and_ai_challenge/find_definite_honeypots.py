import json
import os
from datetime import datetime

folder = r"c:\Users\Akash G M\OneDrive\Desktop\python\Job seeker\[PUB] India_runs_data_and_ai_challenge\[PUB] India_runs_data_and_ai_challenge\India_runs_data_and_ai_challenge"
file_path = os.path.join(folder, "candidates.jsonl")

reasons_count = {
    "salary_min_gt_max": 0,
    "edu_start_gt_end": 0,
    "job_start_gt_end": 0,
    "negative_durations": 0,
    "expert_zero_months_any": 0,
    "expert_zero_months_multiple": 0,
    "huge_yoe_vs_span_high": 0,
    "huge_yoe_vs_span_low": 0,
    "out_of_bounds_rates": 0,
}

flagged_candidates = {}

with open(file_path, 'r', encoding='utf-8') as f:
    for idx, line in enumerate(f):
        if not line.strip():
            continue
        c = json.loads(line)
        cid = c["candidate_id"]
        profile = c["profile"]
        career = c["career_history"]
        skills = c["skills"]
        signals = c["redrob_signals"]
        education = c["education"]
        
        reasons = []
        
        # 1. Salary min > max
        sal = signals.get("expected_salary_range_inr_lpa", {})
        if sal and sal.get("min", 0) > sal.get("max", 0):
            reasons.append(f"Salary min ({sal.get('min')}) > max ({sal.get('max')})")
            reasons_count["salary_min_gt_max"] += 1
            
        # 2. Education start > end
        for edu in education:
            if edu.get("start_year", 0) > edu.get("end_year", 0):
                reasons.append(f"Education start ({edu.get('start_year')}) > end ({edu.get('end_year')})")
                reasons_count["edu_start_gt_end"] += 1
                
        # 3. Job start > end
        for job in career:
            s_date = job.get("start_date")
            e_date = job.get("end_date")
            if s_date and e_date:
                if s_date > e_date:
                    reasons.append(f"Job start ({s_date}) > end ({e_date}) at {job.get('company')}")
                    reasons_count["job_start_gt_end"] += 1
            if job.get("duration_months", 0) < 0:
                reasons.append(f"Job duration ({job.get('duration_months')}) is negative")
                reasons_count["negative_durations"] += 1
                
        # 4. Expert / Advanced skill with 0 months
        expert_zero = [s["name"] for s in skills if s["proficiency"] == "expert" and s["duration_months"] == 0]
        if len(expert_zero) > 0:
            reasons_count["expert_zero_months_any"] += 1
            if len(expert_zero) >= 3:
                reasons.append(f"Has {len(expert_zero)} expert skills with 0 months: {expert_zero}")
                reasons_count["expert_zero_months_multiple"] += 1
                
        # 5. YoE vs Earliest job span mismatch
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
                span = 2026 - earliest_job_year # Current year is 2026
                if yoe > span + 2:
                    reasons.append(f"YoE is {yoe} but earliest job started in {earliest_job_year} (max span {span} years)")
                    reasons_count["huge_yoe_vs_span_high"] += 1
                elif yoe < span - 15:
                    # Stated YoE is way too small compared to their career span
                    reasons.append(f"YoE is {yoe} but earliest job started in {earliest_job_year} (career spans {span} years)")
                    reasons_count["huge_yoe_vs_span_low"] += 1

        # 6. Rates out of bounds
        if not (0.0 <= signals.get("recruiter_response_rate", 0.0) <= 1.0) or \
           not (0.0 <= signals.get("interview_completion_rate", 0.0) <= 1.0) or \
           not (-1.0 <= signals.get("offer_acceptance_rate", -1.0) <= 1.0):
            reasons.append("Signals rates out of bounds")
            reasons_count["out_of_bounds_rates"] += 1

        if reasons:
            flagged_candidates[cid] = reasons

print(f"Total processed: {idx+1}")
print(f"Total candidates flagged: {len(flagged_candidates)}")
print(f"Stats:")
for k, v in reasons_count.items():
    print(f"  - {k}: {v}")

# Save the flagged ones
with open(os.path.join(folder, "definite_honeypots.json"), "w") as f:
    json.dump(flagged_candidates, f, indent=2)
print("Saved definite_honeypots.json")
