import random
from dialyengine.env.patient import Patient
from dialyengine.env.models import Observation, Action, Reward


class DialysisEnv:
    def __init__(self):
        self.patient = None
        self.time = 0

        self.max_time = 240
        self.min_time = 210

        self.initial_fluid = 0

    # -----------------------
    def reset(self):
        self.patient = Patient()
        self.time = 0

        self.initial_fluid = self.patient.excess_bw

        return self.state()

    # -----------------------
    def state(self):
        return Observation(
            sbp=self.patient.sbp,
            dbp=self.patient.dbp,
            map=self.patient.map,
            excess_fluid=self.patient.excess_bw,
            sodium=self.patient.sodium,
            potassium=self.patient.potassium,
            time=self.time
        )

    # -----------------------
    def step(self, action: Action):
        dt = 5  # minutes

        # ---- Clamp ----
        uf_rate = max(0.0, min(1000.0, action.uf_rate))
        uf_stress = uf_rate / 1000.0
        qb = max(150.0, min(400.0, action.qb))

        dialysate_na = max(130.0, min(155.0, getattr(action, "dialysate_na", 140.0)))
        dialysate_k = max(1.0, min(5.0, getattr(action, "dialysate_k", 2.0)))

        # ---- 1. Fluid removal (USE PATIENT LOGIC) ----
        removed = uf_rate * (dt / 60.0)
        self.patient.excess_bw = max(0.0, self.patient.excess_bw - removed)

        self.patient.total_fluid = self.patient.body_water + self.patient.excess_bw
        self.patient.excess_fluid_percent = (
            self.patient.excess_bw / (self.patient.weight * 1000)
        ) * 100

        # ---- 2. Electrolytes (UPGRADED) ----
        clearance_factor = qb / 400.0
        variability = random.uniform(0.8, 1.2)

        # 🔥 Gradient-based exchange (NEW)
        na_gradient = dialysate_na - self.patient.sodium
        k_gradient = dialysate_k - self.patient.potassium

        na_transfer = 0.02 * clearance_factor * dt * variability * na_gradient
        k_transfer = 0.05 * clearance_factor * dt * variability * k_gradient

        self.patient.sodium += na_transfer + random.uniform(-0.05, 0.05)
        self.patient.potassium += k_transfer

        # Clamp
        self.patient.sodium = max(125.0, min(155.0, self.patient.sodium))
        self.patient.potassium = max(2.5, min(8.0, self.patient.potassium))

        # ---- 3. BP UPDATE (PORTED FROM PATIENT) ----
        if self.patient.excess_fluid_percent < 2:
            multiplier = random.uniform(4, 7)
        elif self.patient.excess_fluid_percent < 5:
            multiplier = random.uniform(5, 9)
        else:
            multiplier = random.uniform(7, 12)

        fluid_effect = self.patient.excess_fluid_percent * multiplier
        noise = random.uniform(-3, 3)

        self.patient.sbp = int(
            self.patient.base_sbp +
            fluid_effect +
            noise -
            (uf_stress * 12)   # 🔥 NEW
        )

        self.patient.dbp = int(
            self.patient.base_dbp +
            (fluid_effect * 0.25 * self.patient.vascular_resistance)
            - (uf_stress * 8)   # 🔥 NEW
            + random.uniform(-2, 2)
        )

        # MAP
        pulse_pressure = self.patient.sbp - self.patient.dbp
        self.patient.map = self.patient.dbp + (pulse_pressure / 3.0)

        # ---- 4. Reward ----
        reward_value = self._compute_reward()
        reward = Reward(value=reward_value)

        # ---- 5. Done ----
        done = False

        # Hard stops
        if self.patient.map < 60:
            done = True

        if self.patient.potassium < 2.5:
            done = True

        if self.patient.sodium < 125:
            done = True

        # ✅ SUCCESS CONDITION
        if self.patient.excess_bw < 300:
            done = True

        # Time limit (only if still overloaded)
        if self.time >= self.max_time and self.patient.excess_bw > 300:
            done = True

        self.time += dt

        return self.state(), reward, done, {}

    # -----------------------
    def _compute_reward(self):
        # -----------------------
        # FLUID (0 → 1)
        # -----------------------
        fluid_removed = self.initial_fluid - self.patient.excess_bw
        fluid_score = fluid_removed / max(1.0, self.initial_fluid)
        fluid_score = max(0.0, min(1.0, fluid_score))

        # -----------------------
        # SODIUM
        # -----------------------
        na_target = 138.0
        na_error = abs(self.patient.sodium - na_target)
        na_score = 1.0 - (na_error / 20.0)
        na_score = max(0.0, min(1.0, na_score))

        # -----------------------
        # POTASSIUM
        # -----------------------
        k_target = 4.0
        k_error = abs(self.patient.potassium - k_target)
        k_score = 1.0 - (k_error / 5.0)
        k_score = max(0.0, min(1.0, k_score))

        # -----------------------
        # HEMODYNAMICS
        # -----------------------
        if self.patient.map >= 75:
            hemo_score = 1.0
        elif self.patient.map >= 65:
            hemo_score = 0.7
        elif self.patient.map >= 60:
            hemo_score = 0.3
        else:
            hemo_score = 0.0

        if self.patient.sbp < 90:
            hemo_score *= 0.5
        

        # -----------------------
        # FINAL WEIGHTED SCORE
        # -----------------------
        reward = (
            0.4 * fluid_score +
            0.2 * na_score +
            0.2 * k_score +
            0.2 * hemo_score
        )

        # -----------------------
        # HARD SAFETY (CRITICAL)
        # -----------------------
        if self.patient.map < 60:
            reward = 0.0

        if self.patient.potassium < 2.5 or self.patient.potassium > 7.0:
            reward *= 0.2

        if self.patient.sodium < 125 or self.patient.sodium > 155:
            reward *= 0.3
        if self.time >= self.max_time and self.patient.excess_bw > 300:
            reward *= 0.5
        expected_removal_rate = self.initial_fluid / self.max_time
        actual_removed = self.initial_fluid - self.patient.excess_bw

        expected_removed = expected_removal_rate * self.time

        if actual_removed < expected_removed:
            reward *= 0.8

        return max(0.0, min(1.0, reward))