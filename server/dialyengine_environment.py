from env.dialysis_env import DialysisEnv
from env.models import Action

# Persistent environment instance
env = DialysisEnv()


# -----------------------
# RESET
# -----------------------
def reset():
    obs = env.reset()

    return {
        "sbp": obs.sbp,
        "dbp": obs.dbp,
        "map": obs.map,
        "excess_fluid": obs.excess_fluid,
        "sodium": obs.sodium,
        "potassium": obs.potassium,
        "time": obs.time,
    }


# -----------------------
# STEP
# -----------------------
def step(action_dict):
    """
    Input:
    {
        "uf_rate": float,
        "qb": float,
        "dialysate_na": float,
        "dialysate_k": float
    }
    """

    # Convert JSON → Action object
    action = Action(
        uf_rate=float(action_dict.get("uf_rate", 300.0)),
        qb=float(action_dict.get("qb", 250.0)),
        dialysate_na=float(action_dict.get("dialysate_na", 140.0)),
        dialysate_k=float(action_dict.get("dialysate_k", 2.0)),
    )

    obs, reward, done, info = env.step(action)

    return {
        "observation": {
            "sbp": obs.sbp,
            "dbp": obs.dbp,
            "map": obs.map,
            "excess_fluid": obs.excess_fluid,
            "sodium": obs.sodium,
            "potassium": obs.potassium,
            "time": obs.time,
        },
        "reward": float(reward.value),
        "done": bool(done),
        "info": info,
    }