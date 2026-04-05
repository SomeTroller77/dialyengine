def setup_easy(env):
    env.patient.excess_bw = 1000


def setup_medium(env):
    env.patient.excess_bw = 3000


def setup_hard(env):
    env.patient.excess_bw = 5000


# -----------------------
# GRADERS (0.0 → 1.0)
# -----------------------

def grade(env):
    removed = env.initial_fluid - env.patient.excess_bw
    removal_ratio = removed / env.initial_fluid

    if env.patient.map < 65:
        return 0.0

    return float(max(0.0, min(1.0, removal_ratio)))