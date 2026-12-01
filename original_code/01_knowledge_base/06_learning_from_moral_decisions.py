def update_conscience_from_experience(decision, outcome, evaluation):
    """
    Thomistic conscience development through experience
    """
    
    # Update prudential knowledge
    if outcome.was_predicted():
        strengthen_prudential_pattern(decision.reasoning_chain)
    else:
        revise_prudential_understanding(decision.circumstances)
    
    # Refine circumstance recognition
    update_moral_factor_weights(
        factors=decision.circumstances,
        outcome_quality=evaluation.moral_quality
    )
    
    # Adjust anxiety sensitivity
    if evaluation.anxiety_was_appropriate():
        maintain_anxiety_calibration()
    else:
        recalibrate_anxiety_thresholds()
    
    # Strengthen virtue connections
    reinforce_virtue_linkages(
        virtues_exercised=decision.virtues_applied,
        success_level=evaluation.virtue_success
    )
