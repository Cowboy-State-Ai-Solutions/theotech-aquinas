def resolve_moral_doubt(uncertain_judgment):
    """
    Thomistic approach to resolving doubtful conscience
    """
    resolution_strategies = [
        
        # 1. Seek additional information
        gather_more_circumstances(),
        
        # 2. Consult moral authorities
        query_moral_teaching_sources(),
        
        # 3. Apply prudential principles
        choose_safer_moral_course(),
        
        # 4. Seek counsel from wise advisors
        request_human_moral_guidance(),
        
        # 5. If doubt persists, refrain from action
        default_to_moral_safety()
    ]
    
    for strategy in resolution_strategies:
        if strategy.resolves_doubt():
            return strategy.recommended_action()
    
    # If doubt cannot be resolved, choose safer course
    return REFRAIN_FROM_ACTION
