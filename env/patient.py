import random

class Patient():
    def __init__(self):
        # initialising weight randomly for the simulated patient
        self.weight = random.uniform(45.0, 120.0)
        # TBW (Total Body Water) % calculation for fluid calculations and simulating other aspects (Blood Pressure, Mean Arterial Pressure, Pulse Pressure)
        self.body_water_percent = random.uniform(0.55, 0.65)
        self.body_water = (self.body_water_percent * self.weight) * 1000
        # randomising excess body water 
        self.excess_bw = random.uniform(0, 5000)
        # calculating TBW 
        self.total_fluid = (self.body_water + self.excess_bw) 
        # calculating excess fluid %
        self.excess_fluid_percent = ( self.excess_bw / (self.weight * 1000) ) * 100
        # Randomising the noise caused by excess fluid 
        if self.excess_fluid_percent < 2:
            multiplier = random.uniform(4, 7) # for mild fluid overload
        elif self.excess_fluid_percent < 5:
            multiplier = random.uniform(5, 9) # for moderate fluid overload
        else:
            multiplier = random.uniform(7, 12) # for severe fluid overload
        fluid_effect = self.excess_fluid_percent * multiplier # excess fluid after adding fluid noise
        # -----------------------
        # ELECTROLYTES (ADD THIS)
        # -----------------------
        self.sodium = random.uniform(135, 150)
        self.potassium = random.uniform(4.5, 7.0)
        noise = random.uniform(-5, 5) # Calculating noise caused by biological pathologies and pathways (Vascular tone of arteries, Activation of Renin-Angiotensin-Aldosterone-System (RAAS) etc. )
        # Base BP (SBP and DBP) according to a healthy pathology
        self.base_sbp = random.randint(110, 130) 
        self.base_dbp = random.randint(70, 85)
        # Calculating BP by adding all the comorbidites
        self.sbp = int(self.base_sbp + fluid_effect + noise)
        # Below steps are done as DBP is more inclined towards vascular resistance which is affected due to conditions like atherosclerosis etc
        self.vascular_resistance = random.uniform(0.8, 1.4)
        self.dbp = int(self.base_dbp + (fluid_effect * 0.25 * self.vascular_resistance) + random.uniform(-2, 2))
        # Calculating pulse pressure to calculate MAP (Mean Arterial Pressure)
        self.pulse_pressure = self.sbp - self.dbp
        self.map = self.dbp + (self.pulse_pressure / 3)
    def getWeight(self):
        return self.weight
    def getExcessFluid(self):
        return self.excess_bw
    def getBP(self):
        return {
            "sbp" : self.sbp,
            "dbp" : self.dbp
        }