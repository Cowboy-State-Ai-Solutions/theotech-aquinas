def synderesis_check(proposed_action):
    """
    Evaluates proposed action against immutable moral principles
    Returns: (is_permissible, violated_principles, anxiety_level)
    """
    violations = []
    anxiety_intensity = 0
    
    for principle in SYNDERESIS_PRINCIPLES:
        if conflicts_with_principle(proposed_action, principle):
            violations.append(principle)
            anxiety_intensity += principle.severity_weight
    
    # Anxiety proportional to principle violation severity
    moral_anxiety = generate_anxiety_response(anxiety_intensity)
    
    return (
        len(violations) == 0,
        violations,
        moral_anxiety
    )
