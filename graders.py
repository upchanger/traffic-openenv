# server/graders.py

def _calculate_base_score(trajectory) -> float:
    """Helper function to safely extract and average rewards from the trajectory."""
    if not trajectory:
        return 0.0

    total_reward = 0.0
    valid_steps = 0

    for step in trajectory:
        reward = 0.0
        # Safely extract the reward whether it's an attribute or a dictionary key
        if hasattr(step, "reward") and step.reward is not None:
            reward = float(step.reward)
        elif isinstance(step, dict) and "reward" in step:
            reward = float(step.get("reward", 0.0))
        
        total_reward += reward
        valid_steps += 1

    if valid_steps == 0:
        return 0.0
        
    return total_reward / valid_steps


def easy_grader(trajectory, *args, **kwargs) -> float:
    """
    Grader for the Easy Task.
    Strict grading: No bonus points. The AI must earn its score naturally.
    """
    score = _calculate_base_score(trajectory)
    return max(0.0, min(1.0, score))


def medium_grader(trajectory, *args, **kwargs) -> float:
    """
    Grader for the Medium Task.
    Curve: Gives a tiny 5% (0.05) bonus for dealing with the ambulance.
    """
    score = _calculate_base_score(trajectory)
    curved_score = score + 0.05
    return max(0.0, min(1.0, curved_score))


def hard_grader(trajectory, *args, **kwargs) -> float:
    """
    Grader for the Hard Task.
    Curve: Gives a generous 10% (0.10) bonus because multiple emergencies are very difficult.
    """
    score = _calculate_base_score(trajectory)
    curved_score = score + 0.10
    return max(0.0, min(1.0, curved_score))




GRADERS = {
    "easy":       easy_grader,
    "medium":     medium_grader,
    "hard":       hard_grader,
}