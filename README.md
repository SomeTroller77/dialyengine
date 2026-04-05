# DialyEngine — AI-Powered Dialysis Simulation Environment

Millions of people worldwide develop **Chronic Kidney Disease (CKD)** every year. A significant proportion progress to **End-Stage Renal Disease (ESRD)**, where the kidneys can no longer sustain life. At this stage, patients require **hemodialysis** — a life-saving but complex therapy that must carefully balance fluid removal, blood pressure, and electrolytes.

Dialysis is not just a procedure — it is a **dynamic control problem**.

---

## 🧠 What is DialyEngine?

**DialyEngine** is a physiologically-informed simulation environment for hemodialysis, designed to:

* Model real-time patient response to dialysis
* Simulate fluid removal, blood pressure, and electrolyte dynamics
* Enable AI agents (LLMs / RL) to learn dialysis decision-making
* Serve as a benchmark environment for clinical control systems

---

## ⚙️ Core Features

### 🩺 Patient Physiology Simulation

* Fluid overload → affects blood pressure
* Ultrafiltration (UF) → removes fluid but reduces BP
* Sodium & Potassium → evolve via gradient-based exchange
* Mean Arterial Pressure (MAP) dynamically computed

---

### 💧 Fluid Dynamics

* Tracks **excess body water (ml)**
* Models realistic fluid removal over time
* Success condition: **fluid < 300 ml**

---

### ⚡ Electrolyte Modeling

* Sodium and potassium shift based on:

  * Dialysate composition
  * Blood flow rate (QB)
  * Clearance dynamics

---

### ❤️ Hemodynamics

* Blood pressure responds to:

  * Fluid status
  * UF stress (simulated intravascular depletion)
* MAP used as primary safety indicator

---

### 🎯 Reward System (0.0 → 1.0)

Balanced multi-objective optimization:

* Fluid removal (40%)
* Sodium normalization (20%)
* Potassium normalization (20%)
* Hemodynamic stability (20%)

Penalties for:

* Hypotension
* Electrolyte imbalance
* Slow dialysis progression
* Incomplete sessions

---

## 🧪 Environment API (OpenEnv Compatible)

### Reset

```json
POST /reset
```

Returns:

```json
{
  "sbp": 120,
  "dbp": 80,
  "map": 93,
  "excess_fluid": 3000,
  "sodium": 140,
  "potassium": 5.5,
  "time": 0
}
```

---

### Step

```json
POST /step
```

Input:

```json
{
  "uf_rate": 500,
  "qb": 300,
  "dialysate_na": 140,
  "dialysate_k": 2
}
```

Output:

```json
{
  "observation": {...},
  "reward": 0.65,
  "done": false,
  "info": {}
}
```

---

## 🔄 Control Variables

| Parameter       | Range        | Effect                        |
| --------------- | ------------ | ----------------------------- |
| UF Rate         | 0–1000 ml/hr | Fluid removal, ↓ BP           |
| QB (Blood Flow) | 150–400      | Electrolyte clearance         |
| Dialysate Na    | 130–155      | Sodium correction, BP support |
| Dialysate K     | 1–5          | Potassium correction          |

---

## 🧠 Clinical Objective

The agent must learn to:

1. Prevent life-threatening conditions
2. Maintain stable MAP (≥ 65)
3. Correct potassium abnormalities
4. Normalize sodium
5. Remove fluid efficiently before time runs out

---

## 🐳 Running with Docker

### Build

```bash
docker build -t dialyengine_env -f server/Dockerfile .
```

### Run

```bash
docker run -p 8000:8000 dialyengine_env
```

Open:

```
http://localhost:8000/docs
```

---

## 📁 Project Structure

```
dialyengine/
├── env/
│   ├── dialysis_env.py
│   ├── patient.py
│   ├── models.py
│
├── server/
│   ├── dialyengine_environment.py
│   ├── Dockerfile
```

---

## 🚀 Use Cases

* Reinforcement Learning for medical control systems
* LLM-based clinical decision simulation
* Educational tool for dialysis physiology
* Benchmarking adaptive control algorithms

---

## ⚠️ Disclaimer

This is a **simulation environment**, not a medical device.
It is intended for research, experimentation, and educational purposes only.

---

## 🔥 Future Work

* Multi-session dialysis modeling
* Intracellular potassium shifts & rebound
* Personalized patient profiles
* ICU-level instability simulation
* Real-time visualization dashboard

---

## 👨‍💻 Author

Built by a student exploring the intersection of:

* Medicine 🩺
* Systems engineering ⚙️
* Artificial intelligence 🤖

---
