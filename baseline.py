import os
import re
from typing import List, Optional

from openai import OpenAI

from env.dialysis_env import DialysisEnv
from env.models import Action
from env.tasks import setup_easy, setup_medium, setup_hard, grade

# -----------------------
# ENV CONFIG
# -----------------------
API_KEY = os.getenv("HF_TOKEN") or os.getenv("API_KEY", "ollama")
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:11434/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5:7b")

TASK_NAME = os.getenv("TASK_NAME", "medium")
BENCHMARK = "dialysis-env"

MAX_STEPS = 150
TEMPERATURE = 0.2
MAX_TOKENS = 30

# -----------------------
# LOGGING
# -----------------------
def log_start(task: str, env: str, model: str):
    print(f"[START] task={task} env={env} model={model}", flush=True)


def log_step(step: int, action: str, reward: float, done: bool, error: Optional[str]):
    error_val = error if error else "null"
    print(
        f"[STEP] step={step} action={action} reward={reward:.2f} done={str(done).lower()} error={error_val}",
        flush=True,
    )


def log_end(success: bool, steps: int, score: float, rewards: List[float]):
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(
        f"[END] success={str(success).lower()} steps={steps} score={score:.3f} rewards={rewards_str}",
        flush=True,
    )

# -----------------------
# PROMPT (NEPHROLOGIST STYLE)
# -----------------------
SYSTEM_PROMPT = """
You are a nephrologist controlling a hemodialysis session.

You MUST make dynamic, patient-specific decisions every step.
DO NOT repeat the same action unless the patient is stable AND improving.

-----------------------
PRIMARY OBJECTIVE
-----------------------
Complete dialysis safely:
- Reduce excess fluid to < 300 ml
- Maintain stable blood pressure (MAP ≥ 65)
- Keep potassium and sodium in normal range
- Finish before 240 minutes

-----------------------
PHYSIOLOGY AWARENESS
-----------------------
- Higher UF → removes fluid faster BUT lowers BP
- Higher QB → increases electrolyte correction speed
- Dialysate Na/K → move patient levels toward dialysate values
- Low potassium or sodium can be dangerous quickly

-----------------------
CRITICAL LIMITS (STOP CONDITIONS)
-----------------------
- MAP < 60 → severe hypotension
- Potassium < 2.5 → life-threatening
- Sodium < 125 → dangerous
- Time ≥ 240 with fluid > 300 → failure

-----------------------
POTASSIUM MANAGEMENT (HIGHEST PRIORITY)
-----------------------
- If K ≥ 5.5 → K bath = 1–2 AND QB = 300–400
- If K 5.0–5.5 → K bath = 2
- If K 3.5–5.0 → K bath = 2–3

- If K 3.0–3.5 → K bath = 3–4

- If K < 3.0 (CRITICAL):
  → MUST use K bath = 4
  → reduce QB (150–250)
  → prioritize potassium correction over fluid removal

NEVER allow potassium to remain below 3.5 if correctable.

-----------------------
HEMODYNAMICS (BP CONTROL)
-----------------------
- MAP ≥ 90 → very stable → aggressive UF allowed
- MAP 75–90 → stable → moderate UF
- MAP 65–75 → cautious → moderate UF
- MAP < 65 → reduce UF immediately

UF directly lowers BP → avoid excessive UF when unstable.

-----------------------
FLUID + TIME MANAGEMENT
-----------------------
Goal: reach fluid < 300 before time ends.

- If fluid > 2000 AND MAP ≥ 90:
  → UF = 600–900

- If fluid > 1500 AND MAP ≥ 75:
  → gradually increase UF

- If time > 180 AND fluid > 1000:
  → MUST increase UF (if MAP ≥ 70)

- If fluid removal is slower than expected:
  → increase UF

- Do NOT keep UF constant if fluid remains high

-----------------------
SODIUM MANAGEMENT
-----------------------
- If MAP < 70 → increase Na (140–145) to support BP
- If Na ≥ 142 → avoid increasing further
- Aim for Na ≈ 138–140

-----------------------
BLOOD FLOW (QB)
-----------------------
QB controls dialysis efficiency:

- High QB → faster electrolyte correction
- Low QB → safer, slower correction

Rules:
- If K ≥ 5.5 → QB = 300–400
- If K normal → QB = 250–300
- If K < 3.5 → QB = 150–250

- If fluid high AND MAP ≥ 80:
  → increase QB (300–400)

- If MAP < 65:
  → reduce QB

-----------------------
ANTI-PLATEAU RULE
-----------------------
- If the same action repeats AND fluid > 1500:
  → you MUST increase UF or QB

- Stable but not improving = WRONG

-----------------------
DECISION PROCESS (EVERY STEP)
-----------------------
1. Check potassium → adjust K bath + QB
2. Check MAP → adjust UF + sodium
3. Check fluid + time → adjust UF
4. Adjust QB for efficiency

-----------------------
ACTIONS
-----------------------
1. UF rate (0–1000)
2. QB (150–400)
3. Dialysate Sodium (130–155)
4. Dialysate Potassium (1–5)

-----------------------
OUTPUT FORMAT
-----------------------
uf,qb,na,k

Example:
600,350,140,2

NO words.
"""


def build_user_prompt(obs):
    return f"""
SBP: {obs.sbp}
DBP: {obs.dbp}
MAP: {obs.map}
Fluid: {obs.excess_fluid}
Sodium: {obs.sodium}
Potassium: {obs.potassium}
Time: {obs.time}

Choose best dialysis prescription.
"""

# -----------------------
# MODEL CALL
# -----------------------
def get_action_from_model(client: OpenAI, obs):
    try:
        completion = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(obs)},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )

        text = (completion.choices[0].message.content or "").strip()
        print(f"[DEBUG] raw_model_output={text}", flush=True)

        numbers = re.findall(r"\d+\.?\d*", text)

        if len(numbers) >= 4:
            uf = float(numbers[0])
            qb = float(numbers[1])
            na = float(numbers[2])
            k = float(numbers[3])
            error = None
        else:
            # 🔥 Safe fallback (nephrologist-like defaults)
            uf = 300.0
            qb = 250.0
            na = 140.0
            k = 2.0
            error = "Invalid format"

        # ---- Clamp ----
        uf = max(0.0, min(1000.0, uf))
        qb = max(150.0, min(400.0, qb))
        na = max(130.0, min(155.0, na))
        k = max(1.0, min(5.0, k))

        return (
            Action(
                uf_rate=uf,
                qb=qb,
                dialysate_na=na,
                dialysate_k=k,
            ),
            f"{uf},{qb},{na},{k}",
            error,
        )

    except Exception as e:
        return (
            Action(uf_rate=300, qb=250, dialysate_na=140, dialysate_k=2),
            "300,250,140,2",
            str(e),
        )

# -----------------------
# TASK SETUP
# -----------------------
def setup_task(env):
    if TASK_NAME == "easy":
        setup_easy(env)
    elif TASK_NAME == "medium":
        setup_medium(env)
    elif TASK_NAME == "hard":
        setup_hard(env)

# -----------------------
# MAIN
# -----------------------
def main():
    client = OpenAI(base_url=API_BASE_URL, api_key=API_KEY)

    env = DialysisEnv()
    obs = env.reset()

    setup_task(env)
    env.initial_fluid = env.patient.excess_bw

    log_start(TASK_NAME, BENCHMARK, MODEL_NAME)

    rewards: List[float] = []
    steps = 0
    done = False
    score = 0.0
    success = False

    try:
        while not done and steps < MAX_STEPS:
            action, action_str, error = get_action_from_model(client, obs)

            obs, reward_obj, done, _ = env.step(action)
            reward = reward_obj.value

            print(
                f"[STATE] SBP={obs.sbp:.1f} DBP={obs.dbp:.1f} MAP={obs.map:.1f} "
                f"Fluid={obs.excess_fluid:.1f} Na={obs.sodium:.1f} K={obs.potassium:.2f} Time={obs.time}", 
                flush=True
            )

            rewards.append(reward)
            log_step(steps + 1, action_str, reward, done, error)

            steps += 1

        score = grade(env)
        success = score > 0.5

    except Exception:
        score = 0.0
        success = False

    log_end(success, steps, score, rewards)


if __name__ == "__main__":
    main()